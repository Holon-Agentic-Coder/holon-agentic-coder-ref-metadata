from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import board_dependencies
import flow_stops
import project_cards

HELD_FOR = timedelta(minutes=60)
FLOW_PREFIX = "flow-"
MAIN = "main"
UNKNOWN = "unknown"
CARD_IN_NAME = re.compile(r"[a-z]+-(\d+)(?:-|$)")
NUMBER = re.compile(r"(\d+)$")
NOT_WORK = frozenset({".git", ".venv", "node_modules", "__pycache__"})


def full_card(card: str) -> str:
    ref = project_cards.parse_issue_ref(card)
    return f"{board_dependencies.ALIASES.get(ref.repo, ref.repo)}#{ref.number}"


def is_by_hand(root: Path, worktree: Path) -> bool:
    inside = worktree.is_dir() and (worktree / ".git").is_file() and worktree.parent.parent == root / "apps"
    return inside and worktree.name != MAIN and not worktree.name.startswith(FLOW_PREFIX)


def _changed_at(path: str) -> float:
    try:
        return os.lstat(path).st_mtime
    except FileNotFoundError:
        return 0.0


def _is_fresh(worktree: Path, oldest: float) -> bool:
    for folder, folders, names in os.walk(worktree):
        folders[:] = [name for name in folders if name not in NOT_WORK]
        if any(_changed_at(os.path.join(folder, name)) >= oldest for name in names if name not in NOT_WORK):
            return True
    return False


def _worktrees(root: Path, card: str, noted: str) -> Iterable[Path]:
    repository, number = card.split("#")
    if noted:
        yield root / noted
    for worktree in sorted((root / "apps" / repository).glob("*")):
        found = CARD_IN_NAME.match(worktree.name)
        if found and found[1] == number:
            yield worktree


def _card_of_log(log: Path) -> str:
    with log.open(encoding="utf-8", errors="replace") as lines:
        found = next((issue for line in lines if (issue := flow_stops.ISSUE.search(line))), None)
    return full_card(found[1]) if found else UNKNOWN


def _work_item_of_checkpoint(saved: Any) -> object:
    return saved["context"]["intent_data"]["work_item"]


def _work_item_of_intent(intent: Any) -> object:
    return intent["work_item"]


def _card_of_intent(path: Path, repository: str, find: Callable[[Any], object]) -> str:
    try:
        found = NUMBER.search(str(find(json.loads(path.read_text(encoding="utf-8")))))
    except (OSError, ValueError, KeyError, TypeError):
        return UNKNOWN
    return f"{repository}#{found[1]}" if found else UNKNOWN


def _cards_of_flow_worktree(root: Path, worktree: Path) -> set[str]:
    log, repository = root / "todo" / f"{worktree.name}.log", worktree.parent.name
    checkpoints = (worktree / ".holon" / "flow").glob("checkpoint-*.json")
    intents = (root / "todo").glob(f"intent-*{worktree.name.removeprefix(FLOW_PREFIX)}.json")
    cards = {_card_of_intent(path, repository, _work_item_of_checkpoint) for path in checkpoints}
    cards |= {_card_of_intent(path, repository, _work_item_of_intent) for path in intents}
    cards |= {_card_of_log(log)} if log.is_file() else set()
    return cards - {UNKNOWN} or {UNKNOWN}


def _claimed(root: Path) -> Iterable[str]:
    for claim in (root / ".subagent" / "flows").glob("*.json"):
        try:
            issue = json.loads(claim.read_text(encoding="utf-8")).get("issue")
        except FileNotFoundError:
            continue
        except ValueError:
            yield UNKNOWN
            continue
        if issue:
            yield full_card(issue)


def has_flow(root: Path, card: str) -> bool:
    if {card, UNKNOWN} & set(_claimed(root)):
        return True
    # why: a flow worktree that names no card could be this card's, and a stopped flow must never be hidden
    for worktree in (root / "apps" / card.split("#")[0]).glob(f"{FLOW_PREFIX}*"):
        if worktree.is_dir() and {card, UNKNOWN} & _cards_of_flow_worktree(root, worktree):
            return True
    return any(_card_of_log(log) == card for log in (root / "todo").glob(f"{FLOW_PREFIX}*.log"))


def holder(root: Path, card: str, noted: str, now: datetime) -> str:
    oldest = (now - HELD_FOR).astimezone(UTC).timestamp()
    for worktree in _worktrees(root, card, noted):
        if is_by_hand(root, worktree) and _is_fresh(worktree, oldest):
            return "" if has_flow(root, card) else str(worktree.relative_to(root))
    return ""
