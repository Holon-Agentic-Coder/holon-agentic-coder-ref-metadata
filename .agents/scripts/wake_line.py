from __future__ import annotations

import re
from collections.abc import Sequence

import stoppages
import wake_screen
from merge_queue_watcher import DEFAULT_REPOS

START = (
    "[Automatic line from wake_orchestrator.py, not from the maintainer; it approves nothing.] "
    "Stopped work has no handler"
)
END = (
    ", and stoppages come before all other work. List them: "
    "uv run python .agents/scripts/stoppages.py --once ; then take each one with --take CARD --by NAME."
)
REPOSITORIES = "|".join(re.escape(name.split("/")[-1]) for name in DEFAULT_REPOS)
FIXED_NAMES = "|".join((stoppages.BOARD, stoppages.MERGE_WATCHER, stoppages.MERGE_UNTAKEN))
NAMED = re.compile(rf"(?:(?:{REPOSITORIES})#[0-9]{{1,7}}|{FIXED_NAMES}) \[[a-z-]{{1,30}}\]")
TYPED_AT_MOST, LOGGED_AT_MOST = 3, 10


def names_of(stops: Sequence[stoppages.Stoppage], at_most: int = LOGGED_AT_MOST) -> str:
    # why: this text is typed into the conversation, so only a card and a kind of the known form may go into it
    named = [name for stop in stops if NAMED.fullmatch(name := f"{stop.card} [{stop.kind}]")][:at_most]
    left = len(stops) - len(named)
    return ", ".join([*named, *([f"and {left} more"] if left else [])])


def line_for(stops: Sequence[stoppages.Stoppage]) -> str:
    return f"{START} ({names_of(stops, TYPED_AT_MOST)}){END}"


def is_own_line(shown: str, last_typed: str) -> bool:
    # why: a pattern would also match words put into our line; the version before this one kept no copy
    return any(wake_screen.is_same_text(shown, line) for line in (last_typed, START + END) if line)
