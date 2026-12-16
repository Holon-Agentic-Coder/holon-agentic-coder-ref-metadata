from __future__ import annotations

import json
import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import gh_card_parse
import launch_readiness_parked as parked_helper
import merge_queue_watcher_post as watcher_post
import project_cards
from project_cards import GhRunner

READY_STATUS = "Ready"
IN_PROGRESS_STATUS = "In progress"
ACTIVE_STATUSES = frozenset({READY_STATUS, IN_PROGRESS_STATUS})
DONE_STATUS = "Done"
PRIORITY_ORDER = {"p0": 0, "p1": 1, "p2": 2, "p3": 3}
ATTEMPT_SUFFIX_RE = re.compile(r"-v\d+$")
CARDS_QUERY = (
    "query($id: ID!, $cursor: String) { node(id: $id) { ... on ProjectV2 { items(first: 100, after: $cursor) { "
    "pageInfo { hasNextPage endCursor } nodes { id isArchived "
    "fieldValues(first: 20) { nodes { "
    "... on ProjectV2ItemFieldSingleSelectValue { name field { ... on ProjectV2FieldCommon { name } } } "
    "... on ProjectV2ItemFieldTextValue { text field { ... on ProjectV2FieldCommon { name } } } "
    "... on ProjectV2ItemFieldNumberValue { number field { ... on ProjectV2FieldCommon { name } } } "
    "... on ProjectV2ItemFieldDateValue { date field { ... on ProjectV2FieldCommon { name } } } } } "
    "content { ... on Issue { number title body state url repository { nameWithOwner } } } } } } } }"
)


@dataclass(frozen=True)
class CardContext:
    merged_by_repo: dict[str, list[dict[str, Any]]]
    open_by_repo: dict[str, list[dict[str, Any]]]
    containers: Sequence[str]
    checkpoints: dict[str, tuple[Path, dict[str, Any]]]
    intent_slugs: dict[int, set[str]]
    open_numbers: set[int]
    unfinished: set[tuple[str, int]]


@dataclass(frozen=True)
class Recommendation:
    kind: str
    issue: str
    slug: str
    priority: str
    title: str
    evidence: str


def base_slug(slug: str) -> str:
    return ATTEMPT_SUFFIX_RE.sub("", slug)


def slug_from_head(head_ref: str) -> str | None:
    match = re.match(r"^I-\d+-([^/]+)/", head_ref)
    return match.group(1) if match else None


def fetch_cards(gh: GhRunner = project_cards.run_gh) -> list[dict[str, Any]]:
    cards: list[dict[str, Any]] = []
    cursor = ""
    while True:
        args = ["api", "graphql", "-f", f"query={CARDS_QUERY}", "-f", f"id={project_cards.PROJECT_ID}"]
        if cursor:
            args.extend(["-f", f"cursor={cursor}"])
        items = json.loads(gh(args))["data"]["node"]["items"]
        for node in items["nodes"]:
            content = node.get("content") or {}
            if node.get("isArchived") or not content.get("number"):
                continue
            cards.append(
                {
                    "id": node["id"],
                    "fieldValues": node.get("fieldValues"),
                    "number": content["number"],
                    "title": content.get("title"),
                    "body": content.get("body"),
                    "state": content.get("state"),
                    "url": content.get("url"),
                    "repo": (content.get("repository") or {}).get("nameWithOwner", ""),
                }
            )
        if not items["pageInfo"]["hasNextPage"]:
            return cards
        cursor = str(items["pageInfo"]["endCursor"])


def intent_slugs_by_issue(root: Path) -> dict[int, set[str]]:
    found: dict[int, set[str]] = {}
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return found
    for path in sorted(todo_dir.glob("intent-*.json")):
        data = parked_helper.read_json_dict(path)
        number = data.get("issue_number") if data else None
        if data is None or isinstance(number, bool) or not isinstance(number, int):
            continue
        slugs = found.setdefault(number, set())
        if isinstance(data.get("slug"), str) and data["slug"].strip():
            slugs.add(data["slug"].strip())
    return found


def pr_matches_card(pr: dict[str, Any], repo: str, card: gh_card_parse.Card, slugs: set[str]) -> bool:
    head_slug = slug_from_head(str(pr.get("headRefName") or ""))
    if head_slug and any(head_slug == s or base_slug(head_slug) == base_slug(s) for s in slugs):
        return True
    if repo != card.repo:
        return False
    refs = watcher_post.CLOSING_REF_RE.findall(f"{pr.get('title') or ''}\n{pr.get('body') or ''}")
    return any(int(number) == card.issue_number for _, _, number in refs)


def matching_prs(
    prs_by_repo: dict[str, list[dict[str, Any]]], card: gh_card_parse.Card, slugs: set[str]
) -> list[tuple[str, dict[str, Any]]]:
    return [(repo, pr) for repo, prs in prs_by_repo.items() for pr in prs if pr_matches_card(pr, repo, card, slugs)]


def issue_label(card: gh_card_parse.Card) -> str:
    return f"{card.repo.rsplit('/', 1)[-1]}#{card.issue_number}"


def worktree_checkpoints(root: Path) -> dict[str, tuple[Path, dict[str, Any]]]:
    checkpoints: dict[str, tuple[Path, dict[str, Any]]] = {}
    for wt in sorted(root.glob("apps/*/flow-*")):
        if not wt.is_dir():
            continue
        slug = wt.name.removeprefix("flow-")
        for cp in parked_helper.checkpoint_files(wt):
            data = parked_helper.read_json_dict(cp)
            if data is not None and not parked_helper.is_superseded_checkpoint(data):
                checkpoints[slug] = (cp, data)
                break
    return checkpoints


def container_matches_slug(containers: Sequence[str], slugs: Iterable[str]) -> str | None:
    for slug in slugs:
        for name in containers:
            if slug and slug in name:
                return name
    return None


def checkpoint_ready(
    root: Path,
    slugs: set[str],
    checkpoints: dict[str, tuple[Path, dict[str, Any]]],
    open_nums: set[int],
) -> tuple[str, Path] | None:
    cp_hit = next(((s, checkpoints[s]) for s in sorted(slugs) if s in checkpoints), None)
    if cp_hit is None:
        return None
    slug, (cp_path, cp_data) = cp_hit
    admission = cp_data.get("admission")
    blockers = admission.get("blocked_by") if isinstance(admission, dict) else []
    active_slugs = set(checkpoints.keys())
    if isinstance(blockers, list) and any(
        parked_helper.blocker_still_active(item, open_nums, active_slugs) for item in blockers
    ):
        return None
    return slug, cp_path


def recommend_card(
    root: Path,
    card: gh_card_parse.Card,
    slugs: set[str],
    checkpoints: dict[str, tuple[Path, dict[str, Any]]],
    open_nums: set[int],
    unfinished: set[tuple[str, int]],
) -> Recommendation | None:
    if any((card.repo, blocker) in unfinished for blocker in card.blocked_by):
        return None
    ready_cp = checkpoint_ready(root, slugs, checkpoints, open_nums)
    if ready_cp is not None:
        slug, cp_path = ready_cp
        return Recommendation(
            kind="resume",
            issue=issue_label(card),
            slug=slug,
            priority=card.priority,
            title=card.title,
            evidence=(
                f"checkpoint {cp_path.relative_to(root)}, blockers cleared, no running container, no open or merged PR"
            ),
        )
    if card.status != READY_STATUS:
        return None
    return Recommendation(
        kind="next",
        issue=issue_label(card),
        slug=next(iter(sorted(slugs)), ""),
        priority=card.priority,
        title=card.title,
        evidence=f"card status={card.status}, no open or merged PR, no running container",
    )


def classify_card(
    root: Path,
    card: gh_card_parse.Card,
    context: CardContext,
) -> tuple[str, dict[str, str] | Recommendation | None]:
    slugs = set(context.intent_slugs.get(card.issue_number, set())) | {card.slug}
    label = issue_label(card)
    merged = matching_prs(context.merged_by_repo, card, slugs)
    if merged:
        repo, pr = merged[0]
        return "skipped_merged", {
            "issue": label,
            "reason": f"merged PR #{pr['number']} in {repo} ({pr.get('headRefName', '')})",
        }
    if matching_prs(context.open_by_repo, card, slugs):
        return "open_pr", None
    running_name = container_matches_slug(context.containers, slugs)
    if running_name:
        return "running", {"issue": label, "container": running_name}
    rec = recommend_card(root, card, slugs, context.checkpoints, context.open_numbers, context.unfinished)
    return "recommendation", rec
