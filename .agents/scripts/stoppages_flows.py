from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import flow_stops
import independent_check
import slot_guard
import slow_watch
import stoppages_github as github
from harness_shell import STAMP_FORMAT

QUIET = timedelta(minutes=30)
JUST_LAUNCHED = timedelta(minutes=1)
SIGNALS = (130, flow_stops.ORDERED_STOP)
ORDERED_BY = re.compile(
    r"^\W*Ordered by:[^\w\n]*(?!(?:nobody|no|none|nothing|not|unknown|unclear|n/a)\b)\w",
    re.MULTILINE | re.IGNORECASE,
)
READY = re.compile(r"\A\W*Ready to merge\b", re.IGNORECASE)
CHECKED = re.compile(
    r"\bindependently verified\b|\bindependent(?:ly)?\b.*?\b(?:pass(?:ed)?|\d+ of \d+ (?:acceptance criteria )?met)\b",
    re.IGNORECASE | re.DOTALL,
)
NOT_DONE = re.compile(r"\b(?:not|never|once|until|must|will|before|after|pending|open|needs?)\b", re.IGNORECASE)
PULL_URL = re.compile(r"github\.com/[\w.-]+/([\w.-]+)/pull/(\d+)")
LOGGED_WAIT = re.compile(
    r"(?<!without )\bwaiting (?:up to |for |\d)|polling every|Overlapping pull request #\d+ is still open",
    re.IGNORECASE,
)
NOT_A_WAIT = re.compile(r"Docker run client|background task")
WAIT_SECONDS = re.compile(r"waiting (?:up to )?(\d+) ?s\b|at most (\d+) s more", re.IGNORECASE)
WAIT_UNTIL = re.compile(r"until (\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)")
LOG_TAIL_CHARS = 20000
WORK_FOLDERS = ("apps", "scripts", "plans", "executions", "docs", ".holon/observability")
SKIPPED_FOLDERS = frozenset({".venv", "node_modules", "__pycache__"})


@dataclass(frozen=True)
class Stoppage:
    card: str
    kind: str
    at: str
    detail: str
    handler: str = ""
    wakes_at: str = ""


@dataclass(frozen=True)
class Flows:
    root: Path
    now: datetime
    runs: Mapping[str, slot_guard.Run]
    rows: Mapping[str, dict[str, Any]]
    ends: Mapping[str, dict[str, Any]]


def stamp(moment: datetime) -> str:
    return moment.astimezone(UTC).strftime(STAMP_FORMAT)


def _last_rows(root: Path) -> dict[str, dict[str, Any]]:
    ledger = root / slot_guard.RUNS
    if not ledger.is_file():
        return {}
    rows = (json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip())
    return {str(row.get("slug")): row for row in rows}


def _ends_by_card(root: Path, rows: Mapping[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    for slug, row in rows.items():
        if not row.get("end") or datetime.fromisoformat(row["end"]) <= flow_stops.RULE_SINCE:
            continue
        card = flow_stops.run_log(root, slug, str(row.get("pid")))[1]
        if card and row["end"] > latest.get(card, {"end": ""})["end"]:
            latest[card] = row
    return latest


def _ended_run(card: str, row: Mapping[str, Any], now: datetime) -> slot_guard.Run:
    ended = datetime.fromisoformat(row["end"])
    reason = f"exit {row.get('exit_code')}, {row.get('halt_kind') or row.get('status')}"
    return slot_guard.Run(
        str(row["slug"]), card, False, True, now - ended, reason, ended.timestamp(), pid=str(row.get("pid"))
    )


def read_flows(root: Path, table: str, now: datetime) -> Flows:
    rows = _last_rows(root)
    ends = _ends_by_card(root, rows)
    # why: the log reader skips logs older than three days, but their cards can still be unfinished
    runs = {card: _ended_run(card, row, now) for card, row in ends.items()}
    found = slot_guard.read_runs(root, slow_watch.live_wrapper_pids(table))
    for run in sorted(found, key=lambda run: (run.live, run.written)):
        if card := run.issue or flow_stops.run_log(root, run.slug, run.pid)[1]:
            runs[card] = run
    return Flows(root, now, runs, rows, ends)


def row_of(flows: Flows, run: slot_guard.Run) -> dict[str, Any] | None:
    row = flows.rows.get(run.slug)
    return row if row and str(row.get("pid")) == run.pid and row.get("end") else None


def pull_of(row: Mapping[str, Any]) -> str:
    found = PULL_URL.search(str(row.get("pr_url") or ""))
    return f"{found[1]}#{found[2]}" if found else ""


def _logged_wait(root: Path, run: slot_guard.Run, now: datetime) -> bool:
    text = (root / "todo" / f"flow-{run.slug}.log").read_text(encoding="utf-8", errors="replace")[-LOG_TAIL_CHARS:]
    stamped = [line for line in text.splitlines() if slot_guard.STAMP.match(line)]
    if not stamped or not LOGGED_WAIT.search(stamped[-1]) or NOT_A_WAIT.search(stamped[-1]):
        return False
    written = datetime.fromisoformat(stamped[-1][1:21])
    if until := WAIT_UNTIL.search(stamped[-1]):
        return now < datetime.fromisoformat(until[1]) + QUIET
    if seconds := WAIT_SECONDS.search(stamped[-1]):
        return now < written + timedelta(seconds=int(seconds[1] or seconds[2])) + QUIET
    return True


def _changed_since(path: str, oldest: float) -> bool:
    try:
        return os.lstat(path).st_mtime >= oldest
    except FileNotFoundError:
        return False


def _wrote_since(root: Path, slug: str, oldest: float) -> bool:
    for worktree in (root / "apps").glob(f"*/flow-{slug}"):
        for top in WORK_FOLDERS:
            for folder, folders, names in os.walk(worktree / top):
                folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS]
                if any(_changed_since(os.path.join(folder, name), oldest) for name in names):
                    return True
    return False


def hung(flows: Flows, card: str, run: slot_guard.Run) -> Stoppage | None:
    if not run.started:
        found = slot_guard.not_started_finding(card, run)
        if found is None or found.known_reason:
            return None
        return Stoppage(card, "hung", stamp(flows.now - (run.step_age or run.age)), found.text)
    logs = [flows.root / "todo" / f"flow-{run.slug}{suffix}" for suffix in (".log", ".engine.log")]
    last = max(log.stat().st_mtime for log in logs if log.is_file())
    oldest = flows.now.timestamp() - QUIET.total_seconds()
    if last > oldest or _logged_wait(flows.root, run, flows.now) or _wrote_since(flows.root, run.slug, oldest):
        return None
    at = stamp(datetime.fromtimestamp(last, UTC))
    return Stoppage(card, "hung", at, f"{run.slug} runs, but has no log line for 30 min and names no wait")


def _says_checked(text: str) -> bool:
    found = (CHECKED.search(sentence) for sentence in github.SENTENCE_END.split(text))
    verdicts = (match.string[: match.end()] for match in found if match)
    return READY.match(text) is not None and any(not NOT_DONE.search(verdict) for verdict in verdicts)


def _checked(facts: Mapping[str, Any], pull: str) -> bool:
    fact = facts.get(pull)
    if fact is None:
        return False
    comments = (comment["body"] for comment in fact["comments"])
    return fact["state"] == "MERGED" or any(_says_checked(text) and fact["head"][:8] in text for text in comments)


def _is_ordered(facts: Mapping[str, Any], card: str, ended: str) -> bool:
    comments = facts.get(card, {"comments": []})["comments"]
    return any(comment["at"] >= ended and ORDERED_BY.search(comment["body"]) for comment in comments)


def is_running(flows: Flows, run: slot_guard.Run | None) -> bool:
    if run is None:
        return False
    # why: a wrapper that starts between the process list and the log read is alive but not yet in the list
    return run.live or (run.age < JUST_LAUNCHED and row_of(flows, run) is None)


def _failure_kind(row: Mapping[str, Any]) -> str:
    if row.get("exit_code") in SIGNALS:
        return "killed"
    if row.get("status") == "parked_quota":
        return "limit"
    if not row.get("reached_stage"):
        return "refused"
    return "parked" if row.get("status") == "parked" else "error"


def run_end(flows: Flows, facts: Mapping[str, Any], card: str, run: slot_guard.Run) -> tuple[bool, Stoppage]:
    row = row_of(flows, run)
    if row is None:
        at = stamp(datetime.fromtimestamp(run.written, UTC))
        return True, Stoppage(card, "killed", at, f"{run.slug}: its process is gone and left no end record")
    if row.get("status") == independent_check.STATUS:
        pull = pull_of(row)
        if _checked(facts, pull):
            return False, Stoppage(card, "finished", row["end"], f"{pull} waits for its merge")
        return True, Stoppage(card, "independent-check", row["end"], f"{pull} waits for its independent check")
    if row.get("exit_code") == 0:
        return False, Stoppage(card, "finished", row["end"], f"{run.slug} is finished")
    kind = _failure_kind(row)
    if kind == "killed" and _is_ordered(facts, card, row["end"]):
        return False, Stoppage(card, "ordered", row["end"], f"{run.slug}: stopped on order")
    return True, Stoppage(card, kind, row["end"], f"{run.slug}: {run.reason}")


def ended_since(flows: Flows, moment: str, cards: Iterable[str]) -> list[str]:
    found = []
    for card, run in flows.runs.items():
        row = row_of(flows, run)
        ended = row["end"] if row else stamp(datetime.fromtimestamp(run.written, UTC))
        if card not in cards and not is_running(flows, run) and ended > moment:
            found.append(card)
    return found


def refused_starts(flows: Flows, cards: Iterable[str]) -> dict[str, dict[str, Any]]:
    return {
        card: row
        for card, row in flows.ends.items()
        if card not in cards and row.get("exit_code") not in (0, *SIGNALS) and not row.get("reached_stage")
    }


def faulty_starts(refused: Mapping[str, dict[str, Any]], facts: Mapping[str, Any]) -> list[Stoppage]:
    found = []
    for card, row in sorted(refused.items()):
        fact = facts.get(card)
        if fact is None or fact["state"] != "CLOSED" or not fact["merged"]:
            continue
        diagnosed = (c["at"] > row["end"] and flow_stops.FLOW_STOP.search(c["body"]) for c in fact["comments"])
        if not any(diagnosed):
            detail = f"{row['slug']}: started again although the card is closed and merged"
            found.append(Stoppage(card, "faulty-start", row["end"], detail))
    return found
