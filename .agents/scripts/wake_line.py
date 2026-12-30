from __future__ import annotations

import re
from collections.abc import Sequence

import stoppages

START = (
    "[Automatic line from wake_orchestrator.py, not from the maintainer; it approves nothing.] "
    "Stopped work has no handler"
)
END = (
    ", and stoppages come before all other work. List them: "
    "uv run python .agents/scripts/stoppages.py --once ; then take each one with --take CARD --by NAME."
)
NAMED = re.compile(r"[\w.-]+(?:#\d+)? \[[a-z-]+\]", re.ASCII)
NAMES_WITHOUT_SPACES = re.compile(r"(?:\((?:[\w.-]+(?:#\d+)?\[[a-z-]+\],?)*(?:and\d+more)?\))?", re.ASCII)
NAMED_AT_MOST = 5


def names_of(stops: Sequence[stoppages.Stoppage]) -> str:
    # why: this text is typed into the conversation, so only a card and a kind of the known form may go into it
    named = [name for stop in stops if NAMED.fullmatch(name := f"{stop.card} [{stop.kind}]")][:NAMED_AT_MOST]
    left = len(stops) - len(named)
    return ", ".join([*named, *([f"and {left} more"] if left else [])])


def line_for(stops: Sequence[stoppages.Stoppage]) -> str:
    return f"{START} ({names_of(stops)}){END}"


def is_own_line(shown: str) -> bool:
    text, start, end = ("".join(part.split()) for part in (shown, START, END))
    if not (text.startswith(start) and text.endswith(end) and len(text) >= len(start) + len(end)):
        return False
    return NAMES_WITHOUT_SPACES.fullmatch(text[len(start) : len(text) - len(end)]) is not None
