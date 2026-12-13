from __future__ import annotations

import json
import shlex
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

OpenPrFiles = Mapping[int, Sequence[str]] | Mapping[str, Mapping[int, Sequence[str]]]

FLOW_SCRIPT = "run_holon_flow.py"
FLOW_SCRIPT_PATH = ".agents/skills/holon_flow/scripts/run_holon_flow.py"
OPTIONS_WITH_VALUE = frozenset(
    {"--target-worktree", "--agent", "--model", "--from-stage", "--checkpoint", "--bean", "--overlap-poll-seconds"}
)
DEFAULT_CAP = 8
DEFAULT_AGENT = "antigravity-agent"
DEFAULT_MODEL = "gemini-4-neon"
DEFAULT_TARGET_WORKTREE = "apps/holon-agentic-coder/main"
CLOSED_BEAN_STATUSES = frozenset({"completed", "scrapped"})
TOUCH_SET_HEADING = "## Touch Set"
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True)
class Entry:
    bean: str
    intent_path: str
    kind: str = "new"
    checkpoint: str | None = None
    blocked_by: tuple[str, ...] = ()
    target_worktree: str = DEFAULT_TARGET_WORKTREE
    own_pr: int | None = None


@dataclass(frozen=True)
class Holder:
    label: str
    files: frozenset[str]


@dataclass
class PassResult:
    timestamp: str
    live: int
    cap: int
    launched: list[str] = field(default_factory=list)
    held: list[tuple[str, str]] = field(default_factory=list)

    def log_line(self) -> str:
        launched = ",".join(self.launched) or "-"
        held = " ".join(f"{bean}:{reason}" for bean, reason in self.held) or "-"
        return f"{self.timestamp} live={self.live} cap={self.cap} launched={launched} held={held}"


@dataclass
class Environment:
    root: Path
    process_lines: Callable[[], list[str]]
    open_pr_files: Callable[[], OpenPrFiles]
    launch: Callable[[list[str], Path, Path], None]
    now: Callable[[], datetime]
    agent: str = DEFAULT_AGENT
    model: str = DEFAULT_MODEL
    cap: int = DEFAULT_CAP


def stamp(moment: datetime) -> str:
    return moment.strftime(STAMP_FORMAT)


def parse_queue(text: str) -> list[Entry]:
    data = json.loads(text)
    # why: queue files have arrived in both {"queue": ...} and {"entries": ...} shapes
    rows = (data["queue"] if "queue" in data else data.get("entries", [])) if isinstance(data, dict) else data
    return [
        Entry(
            bean=str(row["bean"]),
            intent_path=row["intent_path"],
            kind=row.get("kind", "new"),
            checkpoint=row.get("checkpoint"),
            blocked_by=tuple(str(bean) for bean in row.get("blocked_by", [])),
            target_worktree=row.get("target_worktree", DEFAULT_TARGET_WORKTREE),
            own_pr=row.get("own_pr"),
        )
        for row in rows
    ]


def read_queue(path: Path) -> list[Entry]:
    if not path.exists():
        return []
    return parse_queue(path.read_text())


def write_queue(path: Path, entries: Iterable[Entry]) -> None:
    rows = [
        {key: value for key, value in vars(entry).items() if value not in (None, ())}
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
