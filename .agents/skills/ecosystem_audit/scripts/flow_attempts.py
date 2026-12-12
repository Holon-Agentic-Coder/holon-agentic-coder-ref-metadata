from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

RUNS_LEDGER = "flow_runs.jsonl"
HEADER = re.compile(r"^\[(?P<ts>[^\]]+)\] ===== (?P<kind>LAUNCH|RESUME) run_holon_flow\.py pid=(?P<pid>\d+)")
STAMP = re.compile(r"^\[(?P<ts>\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ)\]")
RUN_END = re.compile(r"step end: holon-run:\S+ \(exit (?P<code>-?\d+)")
REPO_NAMED = re.compile(r"Resolved target repository: (?P<named>[\w.-]+)|/apps/(?P<directory>[\w.-]+)/flow-")
PR_URL = re.compile(r"Found flow PR #\d+: (?P<url>https://github\.com/\S+/pull/\d+)")
CALIBRATION_FILE = re.compile(r"Calibration report included in PR diff: (?P<path>\S+)")
VERIFY_FAILED = "step end: verify (failed"
STAGE_START = "step start: stage:"
HALTED_STATUSES = frozenset({"failed", "blocked", "parked", "parked_quota"})
KILLED = "killed"
EARLIEST = datetime.min.replace(tzinfo=UTC)


def pid_is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, OverflowError):
        return False
    except PermissionError:
        return True
    return True


def timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass(frozen=True)
class Attempt:
    slug: str
    pid: int | None
    start: datetime | None
    end: datetime | None
    exit_code: int | None
    halt_kind: str | None
    reached_stage: bool
    resumed: bool
    repo: str | None = None
    pr_url: str | None = None
    calibration_files: tuple[str, ...] = ()

    @property
    def slot_hours(self) -> float | None:
        if self.start is None or self.end is None:
            return None
        return max(0.0, (self.end - self.start).total_seconds() / 3600)

    @property
    def halted(self) -> bool:
        return self.reached_stage and self.halt_kind is not None


@dataclass
class _Block:
    slug: str
    pid: int
    start: datetime | None
    resumed: bool
    lines: list[str]

    def last_match(self, pattern: re.Pattern[str]) -> re.Match[str] | None:
        found = None
        for line in self.lines:
            found = pattern.search(line) or found
        return found

    def exit_code(self) -> int | None:
        ended = self.last_match(RUN_END)
        if ended is None:
            return None
        code = int(ended.group("code"))
        return 1 if code == 0 and any(VERIFY_FAILED in line for line in self.lines) else code

    def repo(self) -> str | None:
        named = self.last_match(REPO_NAMED)
        return None if named is None else named.group("named") or named.group("directory")

    def end(self) -> datetime | None:
        stamps = [timestamp(found.group("ts")) for line in self.lines if (found := STAMP.match(line))]
        return next((stamp for stamp in reversed(stamps) if stamp is not None), self.start)


def _blocks(slug: str, text: str) -> list[_Block]:
    blocks: list[_Block] = []
    for line in text.splitlines():
        header = HEADER.match(line)
        if header is not None:
            start = timestamp(header.group("ts"))
            blocks.append(_Block(slug, int(header.group("pid")), start, header.group("kind") == "RESUME", [line]))
        elif blocks:
            blocks[-1].lines.append(line)
    return blocks


def _attempt_from_block(
    block: _Block, last: bool, outcome_of_unfinished: Callable[[_Block, bool], str | None]
) -> Attempt:
    exit_code = block.exit_code()
    halt_kind = outcome_of_unfinished(block, last) if exit_code is None else None if exit_code == 0 else "failed"
    pr = block.last_match(PR_URL)
    return Attempt(
        slug=block.slug,
        pid=block.pid,
        start=block.start,
        end=block.end(),
        exit_code=exit_code,
        halt_kind=halt_kind,
        reached_stage=any(STAGE_START in line for line in block.lines),
        resumed=block.resumed,
        repo=block.repo(),
        pr_url=None if pr is None else pr.group("url"),
        calibration_files=tuple(
            found.group("path") for line in block.lines if (found := CALIBRATION_FILE.search(line))
        ),
    )


def checkpoint_completed(harness_root: Path, slug: str) -> bool:
    for checkpoint in harness_root.glob(f"apps/*/flow-{slug}/.holon/flow/checkpoint-{slug}.json"):
        try:
            if json.loads(checkpoint.read_text(encoding="utf-8")).get("current_stage") == "completed":
                return True
        except (OSError, ValueError, AttributeError):
            continue
    return False


def log_attempts(harness_root: Path, pid_alive: Callable[[int], bool]) -> dict[str, list[Attempt]]:
    def unfinished(block: _Block, last: bool) -> str | None:
        if last and pid_alive(block.pid):
            return None
        return None if last and checkpoint_completed(harness_root, block.slug) else KILLED

    attempts: dict[str, list[Attempt]] = {}
    for log in sorted((harness_root / "todo").glob("flow-*.log")):
        slug = log.name.removeprefix("flow-").removesuffix(".log")
        blocks = _blocks(slug, log.read_text(encoding="utf-8", errors="replace"))
        found = [_attempt_from_block(block, index == len(blocks) - 1, unfinished) for index, block in enumerate(blocks)]
        if found:
            attempts[slug] = found
    return attempts


def _ledger_attempt(row: dict[str, Any]) -> Attempt:
    exit_code = row.get("exit_code")
    return Attempt(
        slug=str(row.get("slug") or ""),
        pid=row.get("pid") if isinstance(row.get("pid"), int) else None,
        start=timestamp(row.get("start")),
        end=timestamp(row.get("end")),
        exit_code=exit_code if isinstance(exit_code, int) else None,
        halt_kind=row.get("halt_kind"),
        reached_stage=bool(row.get("reached_stage")),
        resumed=row.get("resume_of") is not None,
        pr_url=row.get("pr_url"),
        calibration_files=tuple(row.get("calibration_files") or ()),
    )


def ledger_attempts(state_dir: Path) -> list[Attempt]:
    ledger = state_dir / RUNS_LEDGER
    if not ledger.is_file():
        return []
    rows: list[Attempt] = []
    for line in ledger.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if isinstance(row, dict) and row.get("slug"):
            rows.append(_ledger_attempt(row))
    return rows


def _state_halt_kind(state: dict[str, Any]) -> str | None:
    exit_code = state.get("exit_code")
    status = str(state.get("status") or "").lower()
    halted = (isinstance(exit_code, int) and exit_code != 0) or status.split("-")[0] in HALTED_STATUSES
    return (state.get("halt_kind") or status or "failed") if halted or state.get("halt_kind") else None


def _step_window(steps: list[dict[str, Any]]) -> tuple[datetime | None, datetime | None]:
    starts = [stamp for step in steps if (stamp := timestamp(step.get("start"))) is not None]
    ends = [stamp for step in steps if (stamp := timestamp(step.get("end"))) is not None]
    return min(starts, default=None), max(ends, default=None)


def state_attempt(state: dict[str, Any]) -> Attempt:
    steps = state.get("steps") or []
    names = {str(step.get("step", "")) for step in steps}
    reached = any(name.startswith("stage:") for name in names)
    exit_code = state.get("exit_code")
    start, end = _step_window(steps)
    return Attempt(
        slug=str(state.get("slug") or ""),
        pid=None,
        start=start,
        end=end,
        exit_code=exit_code if isinstance(exit_code, int) else None,
        halt_kind=_state_halt_kind(state),
        reached_stage=reached,
        resumed=reached and "stage:intent" not in names and "intent" in (state.get("completed_stages") or []),
        pr_url=state.get("pr_url"),
        calibration_files=tuple(state.get("calibration_files") or ()),
    )


def _merge_ledger(attempts: dict[str, list[Attempt]], rows: Iterable[Attempt]) -> None:
    for row in rows:
        known = attempts.setdefault(row.slug, [])
        index = next((i for i, attempt in enumerate(known) if attempt.pid is not None and attempt.pid == row.pid), None)
        if index is None:
            known.append(row)
        else:
            known[index] = replace(row, repo=known[index].repo, resumed=row.resumed or known[index].resumed)


def _log_slug_of(state_slug: str, attempts: dict[str, list[Attempt]]) -> str | None:
    if state_slug in attempts:
        return state_slug
    return next((slug for slug in attempts if len(state_slug) > 32 and state_slug.startswith(slug)), None)


def _merge_states(attempts: dict[str, list[Attempt]], states: Iterable[dict[str, Any]]) -> None:
    for state in states:
        latest = state_attempt(state)
        slug = _log_slug_of(latest.slug, attempts)
        if slug is None:
            attempts[latest.slug] = [latest]
            continue
        last = attempts[slug][-1]
        attempts[slug][-1] = replace(
            last,
            pr_url=last.pr_url or latest.pr_url,
            calibration_files=last.calibration_files or latest.calibration_files,
        )


def read_states(state_dir: Path) -> list[dict[str, Any]]:
    states = []
    for path in sorted(state_dir.glob("flow_*_state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if isinstance(state, dict) and state.get("slug"):
            states.append(state)
    return states


def collect_attempts(harness_root: Path, pid_alive: Callable[[int], bool] = pid_is_alive) -> dict[str, list[Attempt]]:
    state_dir = harness_root / ".subagent"
    attempts = log_attempts(harness_root, pid_alive)
    _merge_ledger(attempts, ledger_attempts(state_dir))
    _merge_states(attempts, read_states(state_dir))
    for slug, found in attempts.items():
        attempts[slug] = sorted(found, key=lambda attempt: attempt.start or EARLIEST)
    return attempts
