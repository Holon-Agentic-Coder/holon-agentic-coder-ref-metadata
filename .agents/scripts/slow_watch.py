#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

import flow_changes
import independent_check
import slow_flows
import stamp
import timestamps

REVIEW_IDLE_MINUTES = 60
QUIET_MINUTES = 30
STOPS = 2
RED_CI = 3
RECENT = timedelta(hours=24)
NOT_CODE = (":(exclude)plans", ":(exclude)executions", ":(exclude)holon-knowledge")
WRAPPER_PID = re.compile(r"===== (?:LAUNCH|RESUME) run_holon_flow.py pid=(\d+)")
FINISHED_LINE = "Pipeline finished at the merge boundary"
RED_CI_LINE = re.compile(r"CI wait .*?\b[1-9]\d* failed")
STOP_LINE = "exited with non-zero"


@dataclass(frozen=True)
class SlowFlow:
    flow: str
    hours: float
    stage: str
    signs: tuple[str, ...]


def stage_and_review_start(events: Sequence[tuple[datetime, str]]) -> tuple[str, datetime | None]:
    stage, review_start = "", None
    for moment, line in events:
        if "Entering stage:" not in line:
            continue
        stage = line.split("Entering stage:")[1].split()[0]
        if stage == "EXECUTE":
            review_start = None
        elif stage == "REVIEW":
            review_start = review_start or moment
    return stage, review_start


def slow_signs(
    slug: str, events: Sequence[tuple[datetime, str]], code_written: datetime | None, now: datetime, live: bool
) -> SlowFlow | None:
    started = slow_flows.first_start("\n".join(line for _, line in events), slug)
    if started is None:
        return None
    lines = [line for moment, line in events if moment >= started]
    stage, review_start = stage_and_review_start(events)
    hours = slow_flows.hours_between(started, now)
    since_code = max((moment for moment in (review_start, code_written) if moment), default=now)
    checks = (
        (hours >= slow_flows.HOURS_LIMIT, slow_flows.OVER_LIMIT),
        (
            stage == "REVIEW" and now - since_code >= timedelta(minutes=REVIEW_IDLE_MINUTES),
            "60 min in review without new code",
        ),
        (sum(STOP_LINE in line for line in lines) >= STOPS, "stopped twice"),
        (live and now - events[-1][0] >= timedelta(minutes=QUIET_MINUTES), "no log line for 30 min"),
        (sum(bool(RED_CI_LINE.search(line)) for line in lines) >= RED_CI, "CI red three times"),
    )
    signs = tuple(sign for found, sign in checks if found)
    return SlowFlow(slug, round(hours, 1), stage, signs) if signs else None


def _output(command: list[str], cwd: Path | None = None) -> str:
    return subprocess.run(command, capture_output=True, text=True, cwd=cwd, check=True).stdout.strip()


def code_written_at(root: Path, slug: str) -> datetime | None:
    for worktree in sorted((root / "apps").glob(f"*/flow-{slug}")):
        log = ["git", "log", "-1", "--no-merges", "--first-parent", "--format=%cI", "HEAD", "--", "."]
        if written := _output([*log, *NOT_CODE], cwd=worktree):
            return datetime.fromisoformat(written)
    return None


def _finished(root: Path, slug: str, log_text: str) -> bool:
    if FINISHED_LINE in WRAPPER_PID.split(log_text)[-1]:
        return True
    state = root / ".subagent" / f"flow_{slug}_state.json"
    if not state.is_file():
        return False
    return json.loads(state.read_text(encoding="utf-8")).get("status") in independent_check.FINISHED_STATUSES


def live_wrapper_pids(processes: str) -> set[str]:
    return {line.split()[0] for line in processes.splitlines() if "run_holon_flow.py" in line}


def snapshot(root: Path, now: datetime, live_pids: set[str]) -> list[SlowFlow]:
    found = []
    for log in sorted((root / "todo").glob("flow-*.log")):
        if log.name.endswith(".engine.log"):
            continue
        slug = log.stem.removeprefix("flow-")
        text = log.read_text(encoding="utf-8", errors="replace")
        pids = WRAPPER_PID.findall(text)
        live = bool(pids) and pids[-1] in live_pids
        recent = now.timestamp() - log.stat().st_mtime < RECENT.total_seconds()
        if not live and (not recent or _finished(root, slug, text)):
            continue
        events = slow_flows.flow_events(root / "todo", slug)
        if events and (slow := slow_signs(slug, events, code_written_at(root, slug), now, live)):
            found.append(slow)
    return sorted(found, key=lambda flow: (-len(flow.signs), flow.flow))


def append_rows(path: Path, rows: Sequence[dict[str, object]]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as ledger:
        ledger.writelines(json.dumps(row) + "\n" for row in rows)


def record(register: Path, flows: Sequence[SlowFlow], target: Path | None = None) -> list[dict[str, object]]:
    known = {(row["flow"], sign) for row in slow_flows.register_rows(register) for sign in row["signs"]}
    fresh = [flow for flow in flows if any((flow.flow, sign) not in known for sign in flow.signs)]
    rows: list[dict[str, object]] = [{"at": stamp.current_stamp(), **asdict(flow)} for flow in fresh]
    append_rows(target or register, rows)
    return rows


def publish(source: Path, checkout: Path) -> list[dict[str, object]]:
    if source.resolve() == checkout.resolve():
        raise SystemExit("slow_watch: run --publish from your own worktree, not from the checkout being read")
    ledger = checkout / slow_flows.REGISTER
    present = slow_flows.file_rows(ledger)
    missing = [row for row in slow_flows.register_rows(source / slow_flows.REGISTER) if row not in present]
    append_rows(ledger, missing)
    return missing


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Add slow flows to the register; read-only towards the flows.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--register", type=Path, help="Register file (default: read ledger and live, write live).")
    parser.add_argument("--publish", action="store_true", help="Copy the repo root's missing rows into this checkout.")
    parser.add_argument("--watch", action="store_true", help="Wait until a flow gets a new sign.")
    parser.add_argument("--interval", type=float, help="Look at this interval instead of waiting for changes.")
    args = parser.parse_args(argv)
    if args.publish:
        for row in publish(args.repo_root, Path(__file__).resolve().parents[2]):
            print(json.dumps(row))
        return 0
    register = args.register or args.repo_root / slow_flows.REGISTER
    target = args.register or args.repo_root / slow_flows.LIVE_REGISTER

    def is_done() -> bool:
        live = live_wrapper_pids(_output(["ps", "-axo", "pid,command"]))
        rows = record(register, snapshot(args.repo_root, timestamps.utc_now(), live), target)
        for row in rows:
            print(json.dumps(row))
        return bool(rows) or not args.watch

    if args.interval is None:
        flow_changes.look_at_each_change(args.repo_root, is_done)
        return 0
    while not is_done():
        time.sleep(args.interval)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
