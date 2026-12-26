from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from flow_progress_models import ProcessInfo
from flow_progress_processes import _command_tokens, _extract_flag_value

WRAPPER_SCRIPT = "run_holon_flow.py"
CLOCK_SLACK = timedelta(seconds=120)
ATTEMPT_START_RE = re.compile(r"^\[([0-9T:-]+Z)\] INFO: step start: preflight$", re.MULTILINE)
STEP_RE = re.compile(r"^\[[0-9T:-]+Z\] INFO: step (start|end): (\S+)", re.MULTILINE)
# why: anchored on the timestamp so a step-down sentence quoted inside agent output is not read as the flow's own
STEP_DOWN_RE = re.compile(
    r"^\[[0-9T:-]+Z\] \w+ step-down(?: held)?: .*(?:continuing on|later dispatches of this flow use) "
    r"([\w:/.-]*\w)\.?\s*$",
    re.MULTILINE,
)


@dataclass(frozen=True)
class Wrapper:
    pid: int
    started: datetime
    slug: str
    issue: str
    agent: str
    model: str
    log_path: str


def elapsed(etime: str) -> timedelta:
    days, _, clock = etime.rpartition("-")
    seconds = 0
    for part in clock.split(":"):
        seconds = seconds * 60 + int(part)
    return timedelta(days=int(days or 0), seconds=seconds)


def _intent_slug(path: Path) -> str:
    try:
        intent = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return ""
    return str(intent.get("slug") or "") if isinstance(intent, dict) else ""


def _wrapper(process: ProcessInfo, repo_root: Path, now: datetime) -> Wrapper | None:
    tokens = _command_tokens(process.command)
    script = next((index for index, token in enumerate(tokens[:3]) if token.endswith(WRAPPER_SCRIPT)), None)
    if script is None:
        return None
    intent = next((token for token in tokens[script + 1 : script + 2] if token.endswith(".json")), "")
    checkpoint = _extract_flag_value(tokens, "--checkpoint") or ""
    slug = (_intent_slug(repo_root / intent) if intent else "") or Path(checkpoint).stem.removeprefix("checkpoint-")
    return Wrapper(
        pid=process.pid,
        started=now - elapsed(process.etime),
        slug=slug,
        issue=_extract_flag_value(tokens, "--issue") or "",
        agent=_extract_flag_value(tokens, "--agent") or "",
        model=_extract_flag_value(tokens, "--model") or "",
        log_path=str(repo_root / "todo" / f"flow-{slug}.log") if slug else "",
    )


def read_wrappers(processes: Sequence[ProcessInfo], repo_root: Path, now: datetime | None = None) -> list[Wrapper]:
    moment = now or datetime.now(UTC)
    found = (_wrapper(process, repo_root, moment) for process in processes)
    return [wrapper for wrapper in found if wrapper is not None]


def read_log(log_path: str) -> str:
    if not log_path:
        return ""
    try:
        return Path(log_path).read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def attempt_text(log: str, started: datetime | None = None) -> str:
    starts = list(ATTEMPT_START_RE.finditer(log))
    if not starts:
        return "" if started else log
    last = starts[-1]
    if started and datetime.fromisoformat(last.group(1)) < started - CLOCK_SLACK:
        return ""
    return log[last.start() :]


def current_step(attempt: str) -> str:
    open_steps: list[str] = []
    last = ""
    for kind, name in STEP_RE.findall(attempt):
        last = name
        if kind == "start":
            open_steps.append(name)
        elif name in open_steps:
            open_steps.remove(name)
    if open_steps:
        return open_steps[-1]
    return f"after {last}" if last else "starting"


def stepped_down_model(attempt: str) -> str:
    found = STEP_DOWN_RE.findall(attempt)
    return found[-1] if found else ""
