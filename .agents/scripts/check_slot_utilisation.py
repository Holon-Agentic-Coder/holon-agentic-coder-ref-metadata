#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Iterable, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import harness_bootstrap
import flow_registry
from harness_shell import utc_now
from slot_keeper_holds import bean_status, intent_failure, open_blocker, scope_of, slug_of
from slot_keeper_queue import (
    CLOSED_BEAN_STATUSES,
    DEFAULT_CAP,
    STAMP_FORMAT,
    Entry,
    live_flow_keys,
    read_queue,
    resolve_runtime_cap,
)

HARNESS_ROOT = harness_bootstrap.ROOT
MIN_WAITING_DRAFTS = 3
DRAFTER_PATTERNS = ("drafter", "draft_intent", "intent-drafter", "intent_drafter")
LOG_STAMP = re.compile(r"^\[(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\]\s*(.*)$")
INTENT_BEAN_RE = re.compile(r"^intent-(\d{4})-")


@dataclass(frozen=True)
class UtilisationReport:
    live_count: int
    cap: int
    drafter_running: bool
    waiting_drafted: tuple[str, ...]
    held_reasons: dict[str, str]
    flagged: bool
    reasons: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["waiting_drafted"] = list(self.waiting_drafted)
        payload["waiting_drafted_count"] = len(self.waiting_drafted)
        payload["reasons"] = list(self.reasons)
        return payload


@dataclass(frozen=True)
class AdmissionDecision:
    admitted: bool
    live_count: int
    cap: int
    reason: str


@dataclass(frozen=True)
class IdleSlotMetrics:
    window_hours: float
    total_slot_hours: float
    busy_slot_hours: float
    idle_slot_hours: float
    idle_share_pct: float
    all_empty_minutes: int
    under_cap_minutes: int
    over_cap_minutes: int
    slot_cap: int = DEFAULT_CAP

    def as_dict(self) -> dict[str, float | int]:
        return asdict(self)


def list_process_lines() -> list[str]:
    output = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True, check=False)
    return output.stdout.splitlines()


def detect_drafter_running(process_lines: Iterable[str], root: Path | None = None) -> bool:
    for line in process_lines:
        lowered = line.lower()
        if "check_slot_utilisation.py" in lowered or lowered.lstrip().startswith("grep "):
            continue
        if any(pattern in lowered for pattern in DRAFTER_PATTERNS):
            return True
    if root is not None:
        marker = root / ".subagent" / "drafter_active"
        if marker.is_file():
            return True
    return False


def _bean_from_intent_name(name: str) -> str | None:
    match = INTENT_BEAN_RE.match(name)
    return match.group(1) if match else None


def _intent_is_active_worktree(root: Path, intent_path: Path) -> bool:
    try:
        slug = slug_of(intent_path)
    except (OSError, ValueError):
        return False
    return any((root / "apps").glob(f"*/flow-{slug}"))


def _queued_entry_reason(root: Path, entry: Entry) -> str | None:
    blocker = open_blocker(root, entry)
    if blocker:
        return f"blocked_by:{blocker}"
    return intent_failure(root, entry)


def collect_waiting_intents(
    root: Path,
    live_keys: set[str],
    queue_path: Path | None = None,
) -> tuple[tuple[str, ...], dict[str, str]]:
    resolved_queue = queue_path or (root / "todo" / "slot-queue.json")
    entries = read_queue(resolved_queue)
    waiting: list[str] = []
    held_reasons: dict[str, str] = {}
    seen_paths: set[str] = set()

    for entry in entries:
        seen_paths.add(entry.intent_path)
        if entry.intent_path in live_keys:
            continue
        if bean_status(root, entry.bean) in CLOSED_BEAN_STATUSES:
            continue
        waiting.append(entry.intent_path)
        reason = _queued_entry_reason(root, entry)
        if reason:
            held_reasons[entry.intent_path] = reason

    todo_dir = root / "todo"
    if todo_dir.is_dir():
        for path in sorted(todo_dir.glob("intent-*.json")):
            rel = f"todo/{path.name}"
            if rel in seen_paths or rel in live_keys:
                continue
            bean_id = _bean_from_intent_name(path.name)
            if bean_id is None or bean_status(root, bean_id) in CLOSED_BEAN_STATUSES:
                continue
            if _intent_is_active_worktree(root, path):
                continue
            try:
                if not scope_of(path):
                    continue
            except (OSError, ValueError):
                continue
            waiting.append(rel)

    return tuple(waiting), held_reasons


def evaluate_utilisation(
    live_keys: set[str],
    drafter_running: bool,
    waiting_drafted: Sequence[str],
    held_reasons: dict[str, str] | None = None,
    cap: int = DEFAULT_CAP,
) -> UtilisationReport:
    live_count = len(live_keys)
    reasons: list[str] = []
    if live_count < cap and not drafter_running and len(waiting_drafted) < MIN_WAITING_DRAFTS:
        reasons.append(
            f"under-utilised: {live_count}/{cap} live flows, no drafter running, "
            f"only {len(waiting_drafted)} drafted intent(s) waiting (minimum {MIN_WAITING_DRAFTS})"
        )
    if live_count > cap:
        reasons.append(f"over-cap: {live_count}/{cap} live flows running (CF-0187)")
    return UtilisationReport(
        live_count=live_count,
        cap=cap,
        drafter_running=drafter_running,
        waiting_drafted=tuple(waiting_drafted),
        held_reasons=dict(held_reasons or {}),
        flagged=bool(reasons),
        reasons=tuple(reasons),
    )


def check_launch_admission(
    live_keys: set[str],
    candidate_intent: str | None = None,
    cap: int = DEFAULT_CAP,
) -> AdmissionDecision:
    live_count = len(live_keys)
    label = candidate_intent or "candidate"
    if candidate_intent and candidate_intent in live_keys:
        return AdmissionDecision(
            admitted=False,
            live_count=live_count,
            cap=cap,
            reason=f"Refusing launch: {label} is already live ({live_count}/{cap} slots used)",
        )
    if live_count >= cap:
        return AdmissionDecision(
            admitted=False,
            live_count=live_count,
            cap=cap,
            reason=(
                f"Refusing launch: {live_count}/{cap} live flows already running "
                f"(launching {label} would make flow #{live_count + 1}; cap={cap}, CF-0187)"
            ),
        )
    return AdmissionDecision(
        admitted=True,
        live_count=live_count,
        cap=cap,
        reason=f"Admitted launch: {live_count}/{cap} live flows running (next slot {live_count + 1}/{cap})",
    )


def _parse_stamp(raw: str) -> datetime | None:
    try:
        return datetime.strptime(raw, STAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def _log_spans(log_path: Path) -> list[tuple[datetime, datetime]]:
    spans: list[tuple[datetime, datetime]] = []
    start, last = None, None
    for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
        match = LOG_STAMP.match(line)
        stamp = _parse_stamp(match.group(1)) if match else None
        if not match or stamp is None:
            continue
        body = match.group(2)
        if body.startswith(("===== LAUNCH ", "===== RESUME ")):
            if start is not None and last is not None:
                spans.append((start, last))
            start, last = stamp, stamp
        elif start is not None:
            last = stamp
            if "Released the host power assertion" in body:
                spans.append((start, last))
                start, last = None, None
    if start is not None and last is not None:
        spans.append((start, last))
    return spans


def measure_idle_slot_hours(
    logs_dir: Path,
    window_start: datetime,
    window_end: datetime,
    cap: int | None = None,
) -> IdleSlotMetrics:
    resolved_cap = resolve_runtime_cap(cap=cap, logs_dir=logs_dir)
    if window_end <= window_start or resolved_cap <= 0:
        return IdleSlotMetrics(0.0, 0.0, 0.0, 0.0, 0.0, 0, 0, 0, slot_cap=max(0, resolved_cap))
    total_minutes = max(1, int((window_end - window_start).total_seconds() // 60))
    spans = [
        span
        for log in (sorted(logs_dir.glob("flow-*.log")) if logs_dir.is_dir() else [])
        for span in _log_spans(log)
        if span[1] >= window_start and span[0] <= window_end
    ]
    busy_minutes = idle_minutes = all_empty = under_cap = over_cap = 0
    for minute in range(total_minutes):
        tick = window_start + timedelta(minutes=minute)
        live = sum(1 for s, e in spans if s <= tick <= e)
        busy_minutes += min(live, resolved_cap)
        if live < resolved_cap:
            under_cap += 1
            idle_minutes += resolved_cap - live
        if live == 0:
            all_empty += 1
        if live > resolved_cap:
            over_cap += 1
    return IdleSlotMetrics(
        window_hours=round(total_minutes / 60.0, 2),
        total_slot_hours=round(total_minutes * resolved_cap / 60.0, 2),
        busy_slot_hours=round(busy_minutes / 60.0, 2),
        idle_slot_hours=round(idle_minutes / 60.0, 2),
        idle_share_pct=round(100.0 * idle_minutes / (total_minutes * resolved_cap), 1),
        all_empty_minutes=all_empty,
        under_cap_minutes=under_cap,
        over_cap_minutes=over_cap,
        slot_cap=resolved_cap,
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Check Holon flow slot utilisation and launch admission cap.")
    parser.add_argument("--root", type=Path, default=HARNESS_ROOT)
    parser.add_argument("--cap", "--slot-cap", dest="cap", type=int, default=None)
    parser.add_argument("--drafter-running", action="store_true")
    parser.add_argument("--check-launch-cap", metavar="INTENT", nargs="?", const="candidate", default=None)
    parser.add_argument("--measure-idle", action="store_true")
    parser.add_argument("--hours", type=float, default=24.0)
    parser.add_argument("--json", action="store_true", dest="as_json")
    return parser


def _print_utilisation(report: UtilisationReport, as_json: bool) -> int:
    if as_json:
        print(json.dumps(report.as_dict(), indent=2))
    else:
        state = "FLAGGED" if report.flagged else "CLEAN"
        print(
            f"[{state}] live={report.live_count}/{report.cap} "
            f"drafter_running={report.drafter_running} "
            f"waiting_drafted={len(report.waiting_drafted)}"
        )
        for reason in report.reasons:
            print(reason, file=sys.stderr)
        for intent, reason in sorted(report.held_reasons.items()):
            print(f"held {intent}: {reason}")
    return 1 if report.flagged else 0


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    root = args.root.resolve()
    if args.measure_idle:
        end = utc_now()
        metrics = measure_idle_slot_hours(root / "todo", end - timedelta(hours=args.hours), end, cap=args.cap)
        if args.as_json:
            print(json.dumps(metrics.as_dict(), indent=2))
        else:
            print(
                f"idle_slot_hours={metrics.idle_slot_hours}/{metrics.total_slot_hours} "
                f"({metrics.idle_share_pct}%), slot_cap={metrics.slot_cap}, over_cap_minutes={metrics.over_cap_minutes}"
            )
        return 0
    cap = DEFAULT_CAP if args.cap is None else args.cap
    process_lines = list_process_lines()
    live_keys = flow_registry.filter_active_flow_keys(root / ".subagent", live_flow_keys(process_lines))
    if args.check_launch_cap is not None:
        candidate = None if args.check_launch_cap == "candidate" else args.check_launch_cap
        decision = check_launch_admission(live_keys, candidate, cap=cap)
        stream = sys.stdout if decision.admitted else sys.stderr
        print(decision.reason, file=stream)
        return 0 if decision.admitted else 1
    drafter = args.drafter_running or detect_drafter_running(process_lines, root)
    waiting, held_reasons = collect_waiting_intents(root, live_keys)
    report = evaluate_utilisation(live_keys, drafter, waiting, held_reasons, cap=cap)
    return _print_utilisation(report, args.as_json)


if __name__ == "__main__":
    sys.exit(main())
