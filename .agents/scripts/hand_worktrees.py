from __future__ import annotations

import json
import os
import re
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import board_dependencies
import flow_stops
import project_cards

INTENT_START = re.compile(r"intent-(?:(?:[a-z]+-)*[a-z]*\d+-)?")
HELD_FOR = timedelta(minutes=60)
UNKNOWN_FOR = timedelta(days=7)
CLOCK_SLACK_SECONDS = 60.0
FLOW_PREFIX = "flow-"
MAIN = "main"
CARD_IN_NAME = re.compile(r"[a-z]+-(\d+)(?:-|$)")
NUMBER = re.compile(r"(\d+)$")
NOT_WORK = frozenset({".git", ".venv", "node_modules", "__pycache__", ".pytest_cache", ".ruff_cache"})
NOT_BY_HAND = (FLOW_PREFIX, "review-")


def full_card(card: str) -> str:
    ref = project_cards.parse_issue_ref(card)
    return f"{board_dependencies.ALIASES.get(ref.repo, ref.repo)}#{ref.number}"


def is_by_hand(root: Path, worktree: Path) -> bool:
    inside = worktree.is_dir() and (worktree / ".git").is_file() and worktree.parent.parent == root / "apps"
    return inside and worktree.name != MAIN and not worktree.name.startswith(NOT_BY_HAND)


def _changed_at(path: str) -> float:
    try:
        return os.lstat(path).st_mtime
    except FileNotFoundError:
        return 0.0


def _is_fresh(worktree: Path, oldest: float, newest: float) -> bool:
    for folder, folders, names in os.walk(worktree):
        folders[:] = [name for name in folders if name not in NOT_WORK]
        if any(oldest <= _changed_at(os.path.join(folder, name)) <= newest for name in names if name not in NOT_WORK):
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


def _read(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _cards_of_log(log: Path) -> set[str]:
    try:
        with log.open(encoding="utf-8", errors="replace") as lines:
            headers = [line for line in lines if flow_stops.HEADER.search(line)]
    except OSError:
        return set()
    return {full_card(card) for header in headers for card in flow_stops.ISSUE.findall(header)}


def _number(saved: Any, *keys: str) -> str:
    for key in keys:
        saved = saved.get(key) if isinstance(saved, dict) else None
    found = NUMBER.search(str(saved or ""))
    return found[1] if found else ""


class FlowTraces:
    def __init__(self, root: Path) -> None:
        self._root = root
        self._claims = {path.stem: _read(path) for path in (root / ".subagent" / "flows").glob("*.json")}
        self._states = {
            path.name.removeprefix("flow_").removesuffix("_state.json"): path
            for path in (root / ".subagent").glob("flow_*_state.json")
        }
        self._logs: dict[str, list[Path]] = {}
        for path in (root / "todo").glob(f"{FLOW_PREFIX}*.log"):
            # why: one flow writes several logs, such as flow-<slug>.log and flow-<slug>.engine.log
            self._logs.setdefault(path.name.removeprefix(FLOW_PREFIX).split(".")[0], []).append(path)
        self._worktrees = {
            path.name.removeprefix(FLOW_PREFIX): path
            for path in (root / "apps").glob(f"*/{FLOW_PREFIX}*")
            if path.is_dir()
        }
        self._runs = self._read_runs()

    def _read_runs(self) -> dict[str, float]:
        ledger = self._root / flow_stops.RUNS
        lines = ledger.read_text(encoding="utf-8").splitlines() if ledger.is_file() else []
        last: dict[str, float] = {}
        for run in (json.loads(line) for line in lines if line.strip()):
            slug, at = str(run.get("slug")), run.get("end") or run.get("start")
            last[slug] = max(last.get(slug, 0.0), datetime.fromisoformat(at).timestamp() if at else 0.0)
        return last

    def _numbers(self, slug: str) -> set[str]:
        state = _read(self._states[slug]) if slug in self._states else None
        intents = [
            path
            for path in (self._root / "todo").glob(f"intent-*{slug}.json")
            if INTENT_START.fullmatch(path.stem.removesuffix(slug))
        ]
        if isinstance(state, dict) and state.get("intent_path"):
            intents.append(Path(state["intent_path"]))
        found = {_number(_read(path), "work_item") for path in intents}
        if slug in self._worktrees:
            checkpoints = (self._worktrees[slug] / ".holon" / "flow").glob("checkpoint-*.json")
            found |= {_number(_read(path), "context", "intent_data", "work_item") for path in checkpoints}
        return found - {""}

    def _cards(self, slug: str) -> set[str]:
        cards = {card for log in self._logs.get(slug, []) for card in _cards_of_log(log)}
        claim = self._claims.get(slug)
        if isinstance(claim, dict) and project_cards.ISSUE_REF_RE.match(str(claim.get("issue"))):
            cards.add(full_card(claim["issue"]))
        numbers = self._numbers(slug) - {card.split("#")[1] for card in cards}
        # why: an intent names no repository, so its number counts for a card of any of them
        return cards | {f"#{number}" for number in numbers}

    def slugs(self) -> set[str]:
        return {*self._claims, *self._states, *self._logs, *self._worktrees, *self._runs}

    def _last_sign(self, slug: str) -> float:
        places = [found[slug] for found in (self._states, self._worktrees) if slug in found] + self._logs.get(slug, [])
        return max(self._runs.get(slug, 0.0), *(_changed_at(str(path)) for path in places), 0.0)

    def concern(self, card: str, unknown_since: float) -> bool:
        names = {card, f"#{card.split('#')[1]}"}
        for slug in self.slugs():
            cards = self._cards(slug)
            # why: a recent flow that names no card could be this card's, and a stopped flow must never be hidden
            is_unknown = not cards and (slug in self._claims or self._last_sign(slug) >= unknown_since)
            if is_unknown or names & cards:
                return True
        return False


def holder(root: Path, card: str, noted: str, now: datetime) -> str:
    newest = now.astimezone(UTC).timestamp() + CLOCK_SLACK_SECONDS
    oldest = newest - CLOCK_SLACK_SECONDS - HELD_FOR.total_seconds()
    for worktree in _worktrees(root, card, noted):
        if is_by_hand(root, worktree) and _is_fresh(worktree, oldest, newest):
            unknown_since = (now - UNKNOWN_FOR).astimezone(UTC).timestamp()
            return "" if FlowTraces(root).concern(card, unknown_since) else str(worktree.relative_to(root))
    return ""
