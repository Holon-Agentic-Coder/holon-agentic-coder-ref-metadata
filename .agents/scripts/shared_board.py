from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import hand_fix_cards

BOARD = Path(".subagent") / "stoppages_board.json"
RECENT = timedelta(minutes=6)
WAITS_FOR = re.compile(r"^\s*(?:[-*]\s+)?\**Waits for:\**[ \t]*([^\n~]+?)\s*$", re.MULTILINE | re.IGNORECASE)


@dataclass(frozen=True)
class Card:
    title: str
    waits_for: str
    hand_fix: bool = False


def waits_for(body: str) -> str:
    found = WAITS_FOR.search(body)
    return found[1] if found else ""


def cards_of(board: Mapping[str, Any], column: str) -> dict[str, Card]:
    return {
        ref: Card(card["title"], waits_for(card["body"]), hand_fix_cards.is_hand_fix(card["body"]))
        for ref, card in board["cards"].items()
        if card["column"] == column
    }


def recent(root: Path, now: datetime) -> dict[str, Any] | None:
    try:
        board = json.loads((root / BOARD).read_text(encoding="utf-8"))
        age = abs(now - datetime.fromisoformat(board["read_at"]))
        is_known = isinstance(board["cards"], dict) and "wakes_at" in board
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return board if is_known and age < RECENT and (board["good_at"] or not board["error"]) else None


def unread(board: Mapping[str, Any], now: datetime) -> tuple[str, bool]:
    text = f"board: could not be read since {board['failed_since']}, the cards are those of the last good read"
    return f"{text}: {board['error']}", now < datetime.fromisoformat(board["wakes_at"])
