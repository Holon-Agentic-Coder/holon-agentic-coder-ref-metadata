#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import flow_base_ci
import project_cards
import slot_keeper_queue
import slow_watch
import timestamps

IN_PROGRESS = "In progress"
REPEAT_SECONDS = 1200
NOT_STARTED = timedelta(minutes=10)
LOG_AGE = timedelta(days=3)
REASON_CHARS = 260
STATE = Path(".subagent") / "slot_guard_state.json"
RUNS = Path(".subagent") / "flow_runs.jsonl"
HEADER = re.compile(r"===== (?:LAUNCH|RESUME) run_holon_flow.py pid=(\d+)")
ISSUE = re.compile(r"--issue[ =]'?(?:[\w.-]+/)?([\w.-]+#\d+)")
REASON = re.compile(r"Refusing|HOLD LAUNCHES|Halting|exited with non-zero|Stage \d failed|completed successfully")
FAILURE_MARK = "❌"
BASE_CI_STEP = "preflight:base-ci"
PREFLIGHT_STEP = re.compile(r"^\[([^\]]+)\][^\n]*? step (start|end): (preflight:[\w-]+)", re.MULTILINE)
STAMP = re.compile(r"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\]")
WAITS_FOR = re.compile(r"^\s*(?:[-*]\s+)?\**Waits for:\**[ \t]*([^\n~]+?)\s*$", re.MULTILINE | re.IGNORECASE)
BOARD_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { items(first: 100, after: $after) { "
    "pageInfo { hasNextPage endCursor } nodes { "
    'status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } } '
    "content { ... on Issue { number title body repository { name } } } } } } } }"
)


@dataclass(frozen=True)
class Card:
    title: str
    waits_for: str


@dataclass(frozen=True)
class Run:
    slug: str
    issue: str
    live: bool
    started: bool
    age: timedelta
    reason: str
    written: float
    open_step: str = ""
    step_age: timedelta = timedelta()

    @property
    def waiting(self) -> bool:
        return self.live and not self.started


@dataclass(frozen=True)
class Finding:
    key: str
    text: str
    known_reason: bool = False
    stable: str = ""


def waits_for(body: str) -> str:
    found = WAITS_FOR.search(body)
    return found[1] if found else ""


def cards_in_progress(gh: project_cards.GhRunner) -> dict[str, Card]:
    cards: dict[str, Card] = {}
    cursor = ""
    while True:
        variables = {"id": project_cards.PROJECT_ID, **({"after": cursor} if cursor else {})}
        items = project_cards.graphql(gh, BOARD_QUERY, **variables)["node"]["items"]
        for node in items["nodes"]:
            content = node.get("content")
            if content and (node.get("status") or {}).get("name") == IN_PROGRESS:
                ref = f"{content['repository']['name']}#{content['number']}"
                cards[ref] = Card(str(content["title"])[:70], waits_for(str(content.get("body") or "")))
        if not items["pageInfo"]["hasNextPage"]:
            return cards
        cursor = items["pageInfo"]["endCursor"]


def exit_reason(root: Path, pid: str, after_header: str) -> str:
    logged = after_header.splitlines()
    lines = [line for line in logged if REASON.search(line)] or [line for line in logged if FAILURE_MARK in line]
    reason = lines[-1][:REASON_CHARS] if lines else "no reason in the log"
    ledger = root / RUNS
    if not ledger.is_file():
        return reason
    for text in reversed(ledger.read_text(encoding="utf-8").splitlines()):
        row = json.loads(text) if text.strip() else {}
        if str(row.get("pid")) == pid:
            return f"exit {row.get('exit_code')}, {row.get('halt_kind') or row.get('status')}; {reason}"
    return reason


def open_preflight_step(after_header: str) -> tuple[str, timedelta]:
    opened: dict[str, str] = {}
    for stamp, edge, step in PREFLIGHT_STEP.findall(after_header):
        if edge == "start":
            opened[step] = stamp
        else:
            opened.pop(step, None)
    if not opened:
        return "", timedelta()
    step, stamp = list(opened.items())[-1]
    return step, timestamps.utc_now() - datetime.fromisoformat(stamp)


def read_run(root: Path, log: Path, live_pids: set[str]) -> Run | None:
    text = log.read_text(encoding="utf-8", errors="replace")
    headers = list(HEADER.finditer(text))
    if not headers:
        return None
    last = headers[-1]
    after = text[text.rfind("\n", 0, last.start()) + 1 :]
    issue = ISSUE.search(after.partition("\n")[0])
    stamp = STAMP.match(after)
    age = timestamps.utc_now() - datetime.fromisoformat(stamp[1]) if stamp else timedelta()
    live = last[1] in live_pids
    open_step, step_age = open_preflight_step(after)
    return Run(
        slug=log.stem.removeprefix("flow-"),
        issue=issue[1] if issue else "",
        live=live,
        started="Entering stage:" in after,
        age=age,
        reason="" if live else exit_reason(root, last[1], after),
        written=log.stat().st_mtime,
        open_step=open_step,
        step_age=step_age,
    )


def read_runs(root: Path, live_pids: set[str]) -> list[Run]:
    oldest = timestamps.utc_now().timestamp() - LOG_AGE.total_seconds()
    logs = [
        log
        for log in sorted((root / "todo").glob("flow-*.log"))
        if not log.name.endswith(".engine.log") and log.stat().st_mtime >= oldest
    ]
    return [run for log in logs if (run := read_run(root, log, live_pids))]


def _not_started_finding(ref: str, run: Run) -> Finding | None:
    minutes = int(run.step_age.total_seconds() // 60)
    where = f"{ref}: wrapper of {run.slug}"
    if run.open_step == BASE_CI_STEP:
        limit = flow_base_ci.pending_timeout_seconds()
        if run.step_age.total_seconds() <= limit:
            text = f"{where} waits in {run.open_step} for {minutes} min"
            return Finding(ref, text, known_reason=True, stable=f"{where} waits in {run.open_step}")
        over = f"{where} is over the {int(limit)} s limit of {run.open_step}"
        return Finding(ref, f"{over}, open for {minutes} min", stable=over)
    if run.open_step and run.step_age >= NOT_STARTED:
        stuck = f"{where} is stuck in {run.open_step}"
        return Finding(ref, f"{stuck} for {minutes} min", stable=stuck)
    if run.open_step or run.age < NOT_STARTED:
        return None
    return Finding(ref, f"{where} is up but no stage has started, so it did not start")


def _card_finding(ref: str, card: Card, run: Run | None) -> Finding | None:
    if run is not None and run.live:
        return _not_started_finding(ref, run) if run.waiting else None
    what = f"NOT RUNNING ({run.slug}): {run.reason}" if run else f"no flow found: {card.title}"
    if card.waits_for:
        return Finding(ref, f"{ref}: waits for {card.waits_for}; {what}", known_reason=True)
    return Finding(ref, f"{ref}: In progress, {what}")


def _free_places(runs: Sequence[Run], cap: int) -> Finding | None:
    waiting = sum(run.waiting for run in runs)
    running = sum(run.live for run in runs) - waiting
    if running >= cap:
        return None
    text = f"free places: {running} running, {waiting} waiting, of {cap}"
    return Finding("free places", text, known_reason=running + waiting >= cap)


def findings(cards: Mapping[str, Card] | str, runs: Sequence[Run], cap: int) -> list[Finding]:
    free = _free_places(runs, cap)
    found = [free] if free else []
    if isinstance(cards, str):
        return [*found, Finding("board", f"board: could not be read, so no card is checked: {cards}")]
    of_issue = {run.issue: run for run in sorted(runs, key=lambda run: (run.live, run.written)) if run.issue}
    found.extend(finding for ref, card in cards.items() if (finding := _card_finding(ref, card, of_issue.get(ref))))
    found.extend(
        Finding(ref, f"{ref}: running ({run.slug}), but the card is not In progress")
        for ref, run in of_issue.items()
        if run.live and ref not in cards
    )
    return found


def fresh_findings(state_path: Path, found: Sequence[Finding], now: float) -> list[Finding]:
    told = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    fresh = []
    keep = {}
    for finding in found:
        before = told.get(finding.key)
        repeat = before is not None and not finding.known_reason and now - before["at"] >= REPEAT_SECONDS
        same_as = finding.stable or finding.text
        if before is None or before["text"] != same_as or repeat:
            fresh.append(finding)
            before = {"text": same_as, "at": now}
        keep[finding.key] = before
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(keep), encoding="utf-8")
    return fresh


def render(found: Sequence[Finding]) -> str:
    groups = (("NOBODY WORKS ON IT", False), ("WAITS FOR A KNOWN REASON", True))
    lines: list[str] = []
    for title, known in groups:
        if texts := [finding.text for finding in found if finding.known_reason is known]:
            lines.extend([f"{title}:", *(f"- {text}" for text in texts)])
    return "\n".join(lines)


def look(root: Path, gh: project_cards.GhRunner, cap: int) -> list[Finding]:
    processes = subprocess.run(["ps", "-axo", "pid,command"], capture_output=True, text=True, check=True).stdout
    try:
        cards: Mapping[str, Card] | str = cards_in_progress(gh)
    except (RuntimeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as failure:
        cards = f"{type(failure).__name__}: {failure}"
    return findings(cards, read_runs(root, slow_watch.live_wrapper_pids(processes)), cap)


def main(argv: Sequence[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Report cards and slots that nobody works on; read-only.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--cap", type=int, help="Slot number; defaults to HOLON_FLOW_CAP, else the slot keeper's.")
    parser.add_argument("--once", action="store_true", help="Print what is found now and stop.")
    parser.add_argument("--interval", type=float, default=60)
    args = parser.parse_args(argv)
    cap = slot_keeper_queue.configured_cap(args.cap)
    while True:
        found = look(args.repo_root, gh, cap)
        if not args.once:
            found = fresh_findings(args.repo_root / STATE, found, time.time())
        if found:
            print(render(found), flush=True)
        if found or args.once:
            return 0
        time.sleep(args.interval)


if __name__ == "__main__":
    raise SystemExit(main())
