from __future__ import annotations

import argparse
import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

import harness_bootstrap
import flow_fallback
import issue_ref
from slot_keeper_launch_log import LaunchPick, PickRecording

HARNESS_ROOT = harness_bootstrap.ROOT

OpenPrFiles = (
    Mapping[int, Sequence[str]] | Mapping[str, Mapping[int, Sequence[str]]] | Mapping[tuple[str, int], Sequence[str]]
)
OpenPrHeads = Mapping[str, Mapping[int, str]] | Mapping[tuple[str, int], str]
MergedPrHeads = Mapping[str, Sequence[str]]

FLOW_SCRIPT = "run_holon_flow.py"
FLOW_SCRIPT_PATH = ".agents/skills/holon_flow/scripts/run_holon_flow.py"
OPTIONS_WITH_VALUE = frozenset(
    {
        "--target-worktree",
        "--agent",
        "--model",
        "--from-stage",
        "--checkpoint",
        "--issue",
        "--overlap-poll-seconds",
        "--supersedes",
    }
)
DEFAULT_CAP = 11
LOCAL_CAP = 3
CAP_ENV_VAR = "HOLON_FLOW_CAP"
LOCAL_RUNTIMES = frozenset({"local", "pi-agent", "vmlx", "ollama", "lmstudio", "mlx", "llama.cpp"})
SLOT_KEEPER_CAP_RE = re.compile(r"\bcap=(\d+)\b")
DEFAULT_AGENT = "antigravity-agent"
DEFAULT_TIER = "top"
DEFAULT_TARGET_WORKTREE = "apps/holon-agentic-coder/main"


def default_model(agent: str = DEFAULT_AGENT) -> str:
    resolved = flow_fallback.resolve_tier_model(agent, DEFAULT_TIER)
    if resolved is None:
        raise RuntimeError(f"could not resolve {DEFAULT_TIER} tier model for agent {agent!r}")
    return resolved


def _latest_keeper_cap(logs_dir: Path | None) -> int | None:
    if logs_dir is None:
        return None
    keeper_log = logs_dir / "slot-keeper.log"
    if not keeper_log.is_file():
        return None
    with contextlib.suppress(OSError):
        for line in reversed(keeper_log.read_text(encoding="utf-8", errors="replace").splitlines()):
            if match := SLOT_KEEPER_CAP_RE.search(line):
                cap = int(match.group(1))
                if cap > 0:
                    return cap
    return None


def resolve_runtime_cap(
    *,
    cap: int | None = None,
    logs_dir: Path | None = None,
    environ: Mapping[str, str] | None = None,
    platform: str | None = None,
) -> int:
    if cap is not None:
        return cap
    env = os.environ if environ is None else environ
    if raw := env.get(CAP_ENV_VAR, "").strip():
        with contextlib.suppress(ValueError):
            parsed = int(raw)
            if parsed > 0:
                return parsed
    if (keeper_cap := _latest_keeper_cap(logs_dir)) is not None:
        return keeper_cap
    runtime = env.get("HOLON_RUNTIME", "").strip().lower()
    provider = env.get("PI_PROVIDER", "").strip().lower()
    plat = sys.platform if platform is None else platform
    if runtime in LOCAL_RUNTIMES or provider in LOCAL_RUNTIMES or plat == "darwin":
        return LOCAL_CAP
    return DEFAULT_CAP


def launch_detached(argv: list[str], cwd: Path, log_path: Path) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("ab") as log:
        subprocess.Popen(
            argv,
            cwd=cwd,
            stdin=subprocess.DEVNULL,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=os.environ.copy(),
        )


def list_process_lines() -> list[str]:
    output = subprocess.run(["ps", "-axo", "command"], capture_output=True, text=True, check=False)
    return output.stdout.splitlines()


def state_snapshot(state_dir: Path) -> dict[str, float]:
    return (
        {path.name: path.stat().st_mtime for path in state_dir.glob("flow_*_state.json")} if state_dir.exists() else {}
    )


def flow_finished_since(previous: dict[str, float], state_dir: Path) -> tuple[bool, dict[str, float]]:
    current = state_snapshot(state_dir)
    return current != previous, current


def loop_forever(
    run_one_pass: Callable[[], object],
    state_dir: Path,
    interval_seconds: int,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    max_ticks: int | None = None,
) -> None:
    snapshot = state_snapshot(state_dir)
    next_due = clock()
    ticks = 0
    while max_ticks is None or ticks < max_ticks:
        finished, snapshot = flow_finished_since(snapshot, state_dir)
        if finished or clock() >= next_due:
            try:
                run_one_pass()
            except Exception:  # noqa: BLE001
                # why: a bad queue file or a flaky gh read must not kill the keeper loop
                traceback.print_exc()
            next_due = clock() + interval_seconds
        ticks += 1
        sleep(TRIGGER_POLL_SECONDS)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="One slot-keeper pass: refill flow slots from the queue file.")
    parser.add_argument("--root", type=Path, default=HARNESS_ROOT)
    parser.add_argument("--queue", type=Path, default=None)
    parser.add_argument("--log", type=Path, default=None)
    parser.add_argument("--cap", type=int, default=DEFAULT_CAP)
    parser.add_argument("--agent", default=DEFAULT_AGENT)
    parser.add_argument("--model", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check-heartbeat", action="store_true")
    parser.add_argument("--loop-seconds", type=int, default=0)
    return parser


CLOSED_ISSUE_STATES = issue_ref.CLOSED_ISSUE_STATES
TOUCH_SET_HEADING = "## Touch Set"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
HEARTBEAT_LIMIT_SECONDS = 120
TRIGGER_POLL_SECONDS = 5


@dataclass(frozen=True)
class Entry:
    issue: str
    intent_path: str
    kind: str = "new"
    checkpoint: str | None = None
    blocked_by: tuple[str, ...] = ()
    target_worktree: str = DEFAULT_TARGET_WORKTREE
    own_pr: int | None = None
    labels: tuple[str, ...] = ()


@dataclass(frozen=True)
class Holder:
    label: str
    files: frozenset[str]


@dataclass
class PassResult(PickRecording):
    timestamp: str
    live: int
    cap: int
    launched: list[str] = field(default_factory=list)
    held: list[tuple[str, str]] = field(default_factory=list)
    dropped: list[tuple[str, str]] = field(default_factory=list)
    picks: list[LaunchPick] = field(default_factory=list)

    def log_line(self) -> str:
        launched = ",".join(self.launched) or "-"
        held = " ".join(f"{issue}:{reason}" for issue, reason in self.held) or "-"
        line = f"{self.timestamp} live={self.live} cap={self.cap} launched={launched} held={held}"
        if not self.dropped:
            return line
        dropped = " ".join(f"{issue}:{reason}" for issue, reason in self.dropped)
        return f"{line} dropped={dropped}"


@dataclass
class Environment:
    root: Path
    process_lines: Callable[[], list[str]]
    open_pr_files: Callable[[], OpenPrFiles]
    launch: Callable[[list[str], Path, Path], None]
    now: Callable[[], datetime]
    agent: str = DEFAULT_AGENT
    model: str | None = None
    cap: int = DEFAULT_CAP
    open_pr_heads: Callable[[], OpenPrHeads] | None = None
    merged_pr_heads: Callable[[], MergedPrHeads] | None = None
    run_command: Callable[[Sequence[str], Path], tuple[int, str, str]] | None = None
    open_pr_files_by_repo: Callable[[], dict[str, dict[int, list[str]]]] | None = None
    card_gh: Callable[[Sequence[str]], str] | None = None


def stamp(moment: datetime) -> str:
    return moment.strftime(STAMP_FORMAT)


def parse_queue(text: str) -> list[Entry]:
    data = json.loads(text)
    # why: queue files have arrived in both {"queue": ...} and {"entries": ...} shapes
    rows = (data["queue"] if "queue" in data else data.get("entries", [])) if isinstance(data, dict) else data
    return [
        Entry(
            issue=str(row["issue"]),
            intent_path=row["intent_path"],
            kind=row.get("kind", "new"),
            checkpoint=row.get("checkpoint"),
            blocked_by=tuple(str(issue) for issue in row.get("blocked_by", [])),
            target_worktree=row.get("target_worktree", DEFAULT_TARGET_WORKTREE),
            own_pr=row.get("own_pr"),
            labels=tuple(str(label) for label in row.get("labels", [])),
        )
        for row in rows
    ]


def read_queue(path: Path) -> list[Entry]:
    if not path.exists():
        return []
    return parse_queue(path.read_text())


def effective_pr_files(environment: Environment) -> OpenPrFiles:
    return environment.open_pr_files_by_repo() if environment.open_pr_files_by_repo else environment.open_pr_files()


def write_queue(path: Path, entries: Iterable[Entry]) -> None:
    rows = [
        {
            key: list(value) if key == "labels" else value
            for key, value in vars(entry).items()
            if value not in (None, ())
        }
        | {"blocked_by": list(entry.blocked_by)}
        for entry in entries
    ]
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(rows, indent=2) + "\n")
    temporary.replace(path)


def flow_key(line: str) -> str | None:
    if FLOW_SCRIPT not in line:
        return None
    try:
        tokens = shlex.split(line)
    except ValueError:
        return None
    positional, checkpoint = None, None
    start = next((index for index, token in enumerate(tokens) if token.endswith(FLOW_SCRIPT)), None)
    if start is None:
        return None
    index = start + 1
    while index < len(tokens):
        token = tokens[index]
        if token in OPTIONS_WITH_VALUE:
            if token == "--checkpoint" and index + 1 < len(tokens):
                checkpoint = tokens[index + 1]
            index += 2
            continue
        if not token.startswith("--") and positional is None:
            positional = token
        index += 1
    return positional or checkpoint


def live_flow_keys(lines: Iterable[str]) -> set[str]:
    return {key for key in map(flow_key, lines) if key}


def append_log(path: Path, line: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as log:
        log.write(line + "\n")


def last_pass_time(log_path: Path) -> datetime | None:
    if not log_path.exists():
        return None
    lines = [line for line in log_path.read_text().splitlines() if line.strip()]
    if not lines:
        return None
    try:
        return datetime.strptime(lines[-1].split()[0], STAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def heartbeat_problem(log_path: Path, now: datetime) -> str | None:
    last = last_pass_time(log_path)
    if last is None:
        return "slot keeper has never logged a pass"
    silent = (now - last).total_seconds()
    if silent > HEARTBEAT_LIMIT_SECONDS:
        return f"slot keeper silent for {int(silent)}s (limit {HEARTBEAT_LIMIT_SECONDS}s), last pass {stamp(last)}"
    return None


def check_heartbeat(log_path: Path, alert_path: Path, now: datetime) -> int:
    problem = heartbeat_problem(log_path, now)
    if problem is None:
        return 0
    append_log(alert_path, f"{stamp(now)} {problem}")
    print(problem, file=sys.stderr)
    return 3
