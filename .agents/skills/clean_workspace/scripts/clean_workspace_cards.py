from __future__ import annotations

import re
from collections.abc import Iterable
from pathlib import Path

import clean_workspace_todo
from project_cards import DEFAULT_OWNER, IssueRef

SHORT_REPOSITORIES = {
    "hac": "holon-agentic-coder",
    "coh": "holon-coherence",
    "meta": "holon-agentic-coder-ref-metadata",
}
REFERENCE = r"(?:https://github\.com/)?(?:(?P<owner>[\w.-]+)/)?(?P<repo>[\w.-]+)?(?:#|/issues/)(?P<number>\d+)"
CARD_MARK = re.compile(r"<!--\s*holon-closes:\s*#?(?P<number>\d+)\s*-->")
CLOSING = re.compile(rf"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+{REFERENCE}", re.IGNORECASE)
REFS_CLAUSE = re.compile(r"\brefs?\b\s*:?\s+(?P<list>[^\n]*)", re.IGNORECASE)
LISTED = re.compile(REFERENCE)


def _reference(match: re.Match[str], gh_repo: str) -> IssueRef:
    groups = match.groupdict()
    owner, _, name = gh_repo.rpartition("/")
    named = groups.get("repo")
    repo = SHORT_REPOSITORIES.get(named, named) if named else name
    return IssueRef(repo, int(groups["number"]), groups.get("owner") or owner or DEFAULT_OWNER)


def cards_of_pull(body: str, gh_repo: str) -> set[IssueRef]:
    own = {_reference(match, gh_repo) for pattern in (CARD_MARK, CLOSING) for match in pattern.finditer(body)}
    if own:
        return own
    clauses = [clause.group("list") for clause in REFS_CLAUSE.finditer(body)]
    return {_reference(match, gh_repo) for clause in clauses for match in LISTED.finditer(clause)}


def cards_of_slugs(root: Path, slugs: set[str], gh_repo: str) -> set[IssueRef]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return set()
    owner, _, name = gh_repo.rpartition("/")
    cards: set[IssueRef] = set()
    for intent in clean_workspace_todo._intent_files(todo_dir):
        if not clean_workspace_todo._todo_candidate_slugs(intent) & slugs:
            continue
        ref = clean_workspace_todo.issue_ref_from_intent(intent)
        number = clean_workspace_todo._intent_issue_number(intent)
        if ref is not None:
            cards.add(ref)
        elif number is not None:
            cards.add(IssueRef(name, number, owner or DEFAULT_OWNER))
    return cards


def open_card(cards: Iterable[IssueRef]) -> str | None:
    for card in sorted(cards, key=str):
        state = clean_workspace_todo.issue_state_via_gh(card)
        if state != clean_workspace_todo.CLOSED_ISSUE_STATE:
            return f"card {card} is {state.lower() if state else 'not readable'}"
    return None
