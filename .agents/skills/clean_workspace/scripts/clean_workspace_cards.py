from __future__ import annotations

import functools
import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import clean_workspace_todo
from clean_workspace_common import _read_checkpoint_json
from clean_workspace_flows import _expand_slugs
from harness_shell import run_cmd
from project_cards import DEFAULT_OWNER, IssueRef

# why: a number in "Refs" may be a merged pull request, whose state never becomes CLOSED
FINISHED_CARD_STATES = frozenset({clean_workspace_todo.CLOSED_ISSUE_STATE, "MERGED"})
PULL_LIMIT = 10000
INTENT_HEAD = re.compile(r"^(I-\d+-([^/]+))(?:/|$)")
Pull = dict[str, Any]

SHORT_REPOSITORIES = {
    "hac": "holon-agentic-coder",
    "coh": "holon-coherence",
    "meta": "holon-agentic-coder-ref-metadata",
}
REFERENCE = r"[\[(*_]*(?:https://github\.com/)?(?:(?P<owner>[\w.-]+)/)?(?P<repo>[\w.-]+)?(?:#|/issues/)(?P<number>\d+)"
CARD_MARK = re.compile(r"<!--\s*holon-closes:\s*#?(?P<number>\d+)\s*-->")
CLOSING = re.compile(rf"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+{REFERENCE}", re.IGNORECASE)
REFS_CLAUSE = re.compile(r"\brefs?\b\s*:?\s+(?P<list>[^\n]*(?:\n[ \t]*[-*][ \t][^\n]*)*)", re.IGNORECASE)
LISTED = re.compile(REFERENCE)


@functools.cache
def pulls_of_repository(gh_repo: str) -> tuple[Pull, ...] | None:
    # why: GitHub's "in:head" search misses most flow branches, so the complete list is read once per run
    listing = ["gh", "pr", "list", "--repo", gh_repo, "--state", "all", "--limit", str(PULL_LIMIT)]
    code, stdout, _ = run_cmd([*listing, "--json", "number,state,body,headRefName"])
    try:
        pulls = json.loads(stdout) if code == 0 else None
    except ValueError:
        return None
    return tuple(pulls) if isinstance(pulls, list) and len(pulls) < PULL_LIMIT else None


def _head(pull: Pull) -> str:
    return str(pull.get("headRefName") or "")


def pulls_of_head(gh_repo: str, branch: str) -> list[Pull] | None:
    pulls = pulls_of_repository(gh_repo)
    if pulls is None:
        return None
    intent = INTENT_HEAD.match(branch)
    if intent is None:
        return [pull for pull in pulls if _head(pull) == branch]
    return [pull for pull in pulls if _head(pull).split("/", 1)[0] == intent.group(1)]


def pulls_of_slugs(gh_repo: str, slugs: set[str]) -> list[Pull] | None:
    pulls = pulls_of_repository(gh_repo)
    if pulls is None:
        return None
    heads = [(pull, INTENT_HEAD.match(_head(pull))) for pull in pulls]
    return [pull for pull, head in heads if head and _expand_slugs({head.group(2)}) & slugs]


def pulls_of_flow(gh_repo: str, branch: str, slugs: set[str]) -> tuple[list[Pull], list[Pull]] | None:
    own, same_slug = pulls_of_head(gh_repo, branch), pulls_of_slugs(gh_repo, slugs)
    return None if own is None or same_slug is None else (own, same_slug)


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
        work_item = (_read_checkpoint_json(intent) or {}).get("work_item")
        numbers = {number if ref is None else None, work_item if type(work_item) is int else None}
        cards |= {IssueRef(name, found, owner or DEFAULT_OWNER) for found in numbers if found is not None}
    return cards


def cards_of_flow(root: Path, gh_repo: str, slugs: set[str], pulls: list[Pull]) -> set[IssueRef]:
    cards = cards_of_slugs(root, slugs, gh_repo)
    for pull in pulls:
        cards |= cards_of_pull(str(pull.get("body") or ""), gh_repo)
    return cards


def open_card(cards: Iterable[IssueRef]) -> str | None:
    for card in sorted(cards, key=str):
        state = clean_workspace_todo.issue_state_via_gh(card)
        if state not in FINISHED_CARD_STATES:
            return f"card {card} is {state.lower() if state else 'not readable'}"
    return None
