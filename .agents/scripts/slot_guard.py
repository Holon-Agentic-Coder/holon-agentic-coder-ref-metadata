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
import flow_changes
import flow_stops
import hand_fix_cards
import harness_draft_prs
import independent_check
import linked_objects
import project_cards
import running_suites
import slot_keeper_queue
import slow_watch
import test_guard
import timestamps
from shared_board import Card, cards_of, recent, unread, waits_for

IN_PROGRESS = "In progress"
REPEAT_SECONDS = 1200
NOT_STARTED = timedelta(minutes=10)
LOG_AGE = timedelta(days=3)
REASON_CHARS = 260
STATE = Path(".subagent") / "slot_guard_state.json"
FREE_PLACES = "free places"
SUITE_KEY = "suite "
BOARD_FAILURES = (RuntimeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError)
RUNS = Path(".subagent") / "flow_runs.jsonl"
HEADER = re.compile(r"===== (?:LAUNCH|RESUME) run_holon_flow.py pid=(\d+)")
ISSUE = re.compile(r"--issue[ =]'?(?:[\w.-]+/)?([\w.-]+#\d+)")
REASON = re.compile(r"Refusing|HOLD LAUNCHES|Halting|exited with non-zero|Stage \d failed|completed successfully")
FAILURE_MARK = "❌"
BASE_CI_STEP = "preflight:base-ci"
PREFLIGHT_STEP = re.compile(r"^\[([^\]]+)\][^\n]*? step (start|end): (preflight:[\w-]+)", re.MULTILINE)
STAMP = re.compile(r"^\[(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\]")
BOARD_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { items(first: 100, after: $after) { "
    "pageInfo { hasNextPage endCursor } nodes { "
    'status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } } '
    "content { ... on Issue { number title body repository { name } } } } } } } }"
)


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
    pid: str = ""

    @property
    def waiting(self) -> bool:
        return self.live and not self.started


@dataclass(frozen=True)
class Finding:
    key: str
    text: str
    known_reason: bool = False
    stable: str = ""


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
                body = str(content.get("body") or "")
                cards[ref] = Card(str(content["title"])[:70], waits_for(body), hand_fix_cards.is_hand_fix(body))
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
        pid=last[1],
    )


def read_runs(root: Path, live_pids: set[str]) -> list[Run]:
    oldest = timestamps.utc_now().timestamp() - LOG_AGE.total_seconds()
    logs = [
        log
        for log in sorted((root / "todo").glob("flow-*.log"))
        if not log.name.endswith(".engine.log") and log.stat().st_mtime >= oldest
    ]
    return [run for log in logs if (run := read_run(root, log, live_pids))]


def not_started_finding(ref: str, run: Run) -> Finding | None:
    minutes = int(run.step_age.total_seconds() // 60)
    where = f"{ref}: wrapper of {run.slug}"
    if run.open_step == BASE_CI_STEP:
        limit = flow_base_ci.longest_step_seconds()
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
        return not_started_finding(ref, run) if run.waiting else None
    if run is not None and independent_check.STATUS in run.reason and not card.waits_for:
        return Finding(ref, f"{ref}: {independent_check.WAITS} ({run.slug})", known_reason=True)
    what = f"NOT RUNNING ({run.slug}): {run.reason}" if run else f"no flow found: {card.title}"
    if card.waits_for:
        return Finding(ref, f"{ref}: waits for {card.waits_for}; {what}", known_reason=True)
    return Finding(ref, f"{ref}: In progress, {what}")


def _free_places(runs: Sequence[Run], cap: int, named: int) -> Finding | None:
    waiting = sum(run.waiting for run in runs)
    running = sum(run.live for run in runs) - waiting
    if running >= cap:
        return None
    text = f"free places: {running} running, {waiting} waiting, of {cap}"
    explained = running + waiting + named >= cap
    return Finding(FREE_PLACES, text, known_reason=explained, stable="some place is free with no reason")


def _is_live(run: Run | None) -> bool:
    return run is not None and run.live


def _card_findings(cards: Mapping[str, Card], of_issue: Mapping[str, Run]) -> list[Finding]:
    on_top = hand_fix_cards.on_top_of_limit(ref for ref, card in cards.items() if card.hand_fix)
    idle = sorted(ref for ref in on_top if not _is_live(of_issue.get(ref)))
    limited = {ref: card for ref, card in cards.items() if ref not in idle}
    found = [finding for ref, card in limited.items() if (finding := _card_finding(ref, card, of_issue.get(ref)))]
    text = "hand fix on top of the limit"
    return found + [Finding(ref, f"{ref}: {text}: {cards[ref].title}", known_reason=True) for ref in idle]


def _explains_a_place(finding: Finding, cards: Mapping[str, Card], of_issue: Mapping[str, Run]) -> bool:
    on_top = hand_fix_cards.on_top_of_limit(ref for ref, card in cards.items() if card.hand_fix)
    return finding.known_reason and finding.key not in on_top and not _is_live(of_issue.get(finding.key))


def findings(cards: Mapping[str, Card] | str, runs: Sequence[Run], cap: int, is_read: bool = True) -> list[Finding]:
    of_issue = {run.issue: run for run in sorted(runs, key=lambda run: (run.live, run.written)) if run.issue}
    if isinstance(cards, str):
        free = _free_places(runs, cap, 0)
        board = Finding("board", f"board: could not be read, so no card is checked: {cards}")
        return [*([free] if free else []), board]
    found = _card_findings(cards, of_issue)
    named = sum(_explains_a_place(finding, cards, of_issue) for finding in found)
    free = _free_places(runs, cap, named)
    found.extend(
        Finding(ref, f"{ref}: running ({run.slug}), but the card is not In progress")
        for ref, run in of_issue.items()
        # why: a card that moved after the last good read is not in it, and that is no fault of its flow
        if is_read and run.live and ref not in cards
    )
    return [*([free] if free else []), *found]


def fresh_findings(state_path: Path, found: Sequence[Finding], now: float) -> list[Finding]:
    told = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    fresh = []
    # why: a place that fills and frees again within the repeat time is the same alarm
    keep = {key: seen for key, seen in told.items() if key == FREE_PLACES and now - seen["at"] < REPEAT_SECONDS}
    for finding in found:
        if finding.known_reason:
            continue
        same_as = finding.stable or finding.text
        before = told.get(finding.key)
        if before is None or before["text"] != same_as or now - before["at"] >= REPEAT_SECONDS:
            fresh.append(finding)
            before = {"text": same_as, "at": now}
        keep[finding.key] = before
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(keep), encoding="utf-8")
    return fresh


def render(found: Sequence[Finding]) -> str:
    groups = (("NOBODY WORKS ON IT", False), ("WAITS FOR A KNOWN REASON", True))
    suites = [finding.text for finding in found if finding.key.startswith(SUITE_KEY)]
    cards = [finding for finding in found if not finding.key.startswith(SUITE_KEY)]
    lines = ["WHOLE TEST RUNS ON THIS HOST:", *(f"- {text}" for text in suites)] if suites else []
    for title, known in groups:
        if texts := [finding.text for finding in cards if finding.known_reason is known]:
            lines.extend([f"{title}:", *(f"- {text}" for text in texts)])
    return "\n".join(lines)


def look(root: Path, gh: project_cards.GhRunner, cap: int) -> list[Finding]:
    processes = subprocess.run(["ps", "-axo", "pid,command"], capture_output=True, text=True, check=True).stdout
    runs = read_runs(root, slow_watch.live_wrapper_pids(processes))
    board = recent(root, timestamps.utc_now())
    try:
        cards: Mapping[str, Card] | str = cards_of(board, IN_PROGRESS) if board else cards_in_progress(gh)
    except BOARD_FAILURES as failure:
        cards = f"{type(failure).__name__}: {failure}"
    unreadable = [Finding("board", *unread(board, timestamps.utc_now()))] if board and board["error"] else []
    found = [*findings(cards, runs, cap, not unreadable), *unreadable]
    return [
        *found,
        *stop_findings(root, gh),
        *linked_object_findings(root),
        *suite_findings(),
        *harness_draft_pr_findings(gh),
    ]


def suite_findings() -> list[Finding]:
    try:
        suites = running_suites.running_suites(test_guard.process_table())
    except BOARD_FAILURES as failure:
        return [Finding("suite check", f"test runs: could not be checked: {type(failure).__name__}: {failure}")]
    return [Finding(f"{SUITE_KEY}{suite.pid}", suite.text()) for suite in suites]


def stop_findings(root: Path, gh: project_cards.GhRunner) -> list[Finding]:
    try:
        stops = flow_stops.undiagnosed(root, gh)
    except BOARD_FAILURES as failure:
        return [Finding("flow stops", f"flow stops: could not be checked: {type(failure).__name__}: {failure}")]
    return [Finding(f"stop {stop.card or stop.slug}", stop.mark()) for stop in stops]


def harness_draft_pr_findings(gh: project_cards.GhRunner) -> list[Finding]:
    try:
        drafts = harness_draft_prs.green_draft_prs(gh)
    except BOARD_FAILURES as failure:
        return [Finding("harness drafts", f"harness drafts: could not be checked: {type(failure).__name__}: {failure}")]
    return [
        Finding(
            f"harness draft meta#{pr.number}",
            f"meta#{pr.number}: draft harness PR has green checks and no owner: {pr.title}",
        )
        for pr in drafts
    ]


def linked_object_findings(root: Path) -> list[Finding]:
    advice = "a plain local clone exists, and containers can fail with 'unable to open loose object'"
    return [
        Finding(f"linked objects {name}", f"{name}: {count} git objects have more than one link: {advice}", stable=name)
        for name, count in linked_objects.linked_repositories(root).items()
    ]


def main(argv: Sequence[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Report cards and slots that nobody works on; read-only.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--cap", type=int, help="Slot number; defaults to HOLON_FLOW_CAP, else the slot keeper's.")
    parser.add_argument("--once", action="store_true", help="Print what is found now and stop.")
    parser.add_argument("--interval", type=float, help="Look at this interval instead of waiting for changes.")
    args = parser.parse_args(argv)
    cap = slot_keeper_queue.configured_cap(args.cap)

    def is_done() -> bool:
        found = look(args.repo_root, gh, cap)
        report = args.once or fresh_findings(args.repo_root / STATE, found, time.time())
        if report and found:
            print(render(found), flush=True)
        return bool(report or args.once)

    if args.interval is None:
        flow_changes.look_at_each_change(
            args.repo_root, is_done, lambda: flow_changes.seconds_to_repeat(args.repo_root / STATE, REPEAT_SECONDS)
        )
        return 0
    while not is_done():
        time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
