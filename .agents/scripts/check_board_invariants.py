#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable, Sequence
from dataclasses import dataclass

import board_dependencies
import hand_fix_cards
import project_cards
import slot_keeper_queue

PAGE_SIZE = 100
IN_PROGRESS_STATUS = "In progress"
UNMET_LABEL = "unmet-acceptance"
UNDELIVERED_CLOSE_REASONS = frozenset({"NOT_PLANNED", "DUPLICATE"})
PULL_REQUEST_SECTION_RE = re.compile(r"^## Pull request\b(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL | re.IGNORECASE)
PR_URL_RE = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+")
STATUS_LABELS = frozenset(
    {"ready", "in progress", "in-progress", "in_progress", "in review", "in-review", "in_review", "blocked", "done"}
)
ITEMS_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { "
    f"items(first: {PAGE_SIZE}, after: $after) {{ pageInfo {{ hasNextPage endCursor }} nodes {{ "
    "isArchived "
    'fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name updatedAt } } '
    'priority: fieldValueByName(name: "Priority") { ... on ProjectV2ItemFieldSingleSelectValue { name } } '
    "content { ... on Issue { number title state stateReason body comments(first: 100) { nodes { body } } "
    "repository { name owner { login } } "
    "labels(first: 50) { nodes { name } } "
    "parent { number repository { name } } "
    "subIssues(first: 50) { nodes { number state repository { name } } } "
    "blockedBy(first: 20) { nodes { number state repository { name } } } } } "
    "} } } } }"
)


BLOCKED_SECTION = re.compile(r"^## Blocked\s*$", re.MULTILINE)


@dataclass(frozen=True)
class BoardCard:
    ref: str
    state: str
    status: str
    labels: tuple[str, ...]
    unticked_acceptance: int
    pull_request_urls: tuple[str, ...] = ()
    state_reason: str = ""
    unticked_comment_boxes: int = 0
    parent_ref: str = ""
    child_refs: tuple[str, ...] = ()
    open_child_refs: tuple[str, ...] = ()
    has_blocked_section: bool = True
    priority: str = ""
    status_since: str = ""
    body: str = ""
    blocked_by: tuple[str, ...] = ()
    title: str = ""

    @property
    def closed_without_delivery(self) -> bool:
        return self.state == "CLOSED" and self.state_reason in UNDELIVERED_CLOSE_REASONS


@dataclass(frozen=True)
class Violation:
    rule: str
    ref: str
    detail: str

    def __str__(self) -> str:
        return f"{self.rule}: {self.ref}: {self.detail}"


def pull_request_urls(body: str) -> tuple[str, ...]:
    section = PULL_REQUEST_SECTION_RE.search(body)
    return tuple(dict.fromkeys(PR_URL_RE.findall(section.group(1)))) if section else ()


def unticked_boxes_in_comments(content: dict) -> int:
    comments = (content.get("comments") or {}).get("nodes") or []
    return sum(
        1
        for comment in comments
        for line in str((comment or {}).get("body") or "").splitlines()
        if project_cards.UNTICKED_RE.match(line)
    )


def node_ref(node: dict) -> str:
    return f"{node['repository']['name']}#{node['number']}"


def card_relations(content: dict) -> tuple[str, tuple[str, ...], tuple[str, ...]]:
    parent = content.get("parent") or {}
    children = [node for node in (content.get("subIssues") or {}).get("nodes") or [] if node]
    return (
        node_ref(parent) if parent.get("number") else "",
        tuple(node_ref(node) for node in children),
        tuple(node_ref(node) for node in children if node.get("state") == "OPEN"),
    )


def field_name(item: dict, key: str) -> str:
    return str((item.get(key) or {}).get("name") or "")


def is_live_issue_item(item: dict) -> bool:
    return not item.get("isArchived") and bool((item.get("content") or {}).get("number"))


def card_from_item(item: dict) -> BoardCard | None:
    content = item.get("content") or {}
    if not is_live_issue_item(item):
        return None
    unticked, _ = project_cards.acceptance_checkbox_counts(str(content.get("body") or ""))
    labels = tuple(str(node["name"]) for node in (content.get("labels") or {}).get("nodes") or [])
    status = field_name(item, "fieldValueByName")
    parent_ref, child_refs, open_child_refs = card_relations(content)
    return BoardCard(
        ref=f"{content['repository']['name']}#{content['number']}",
        state=str(content.get("state") or ""),
        status=status,
        labels=labels,
        unticked_acceptance=unticked,
        pull_request_urls=pull_request_urls(str(content.get("body") or "")),
        state_reason=str(content.get("stateReason") or ""),
        unticked_comment_boxes=unticked_boxes_in_comments(content),
        parent_ref=parent_ref,
        child_refs=child_refs,
        open_child_refs=open_child_refs,
        has_blocked_section=BLOCKED_SECTION.search(str(content.get("body") or "")) is not None,
        priority=field_name(item, "priority"),
        status_since=str((item.get("fieldValueByName") or {}).get("updatedAt") or ""),
        body=str(content.get("body") or ""),
        blocked_by=board_dependencies.open_blockers(content),
        title=str(content.get("title") or ""),
    )


def fetch_cards(gh: project_cards.GhRunner, project_id: str = project_cards.PROJECT_ID) -> list[BoardCard]:
    cards: list[BoardCard] = []
    cursor = ""
    while True:
        variables = {"id": project_id, **({"after": cursor} if cursor else {})}
        items = (project_cards.graphql(gh, ITEMS_QUERY, **variables).get("node") or {}).get("items") or {}
        cards.extend(card for card in map(card_from_item, items.get("nodes") or []) if card is not None)
        page = items.get("pageInfo") or {}
        if not page.get("hasNextPage"):
            return cards
        cursor = str(page["endCursor"])


def blocked_without_blocked_section(card: BoardCard) -> Violation | None:
    if card.status == "Blocked" and card.state == "OPEN" and not card.has_blocked_section:
        return Violation(
            "blocked-card-explains-itself", card.ref, "in Blocked without a '## Blocked' section in its body"
        )
    return None


def done_with_unticked_acceptance(card: BoardCard) -> Violation | None:
    if card.status == project_cards.DONE_STATUS and card.unticked_acceptance and not card.closed_without_delivery:
        return Violation(
            "definition-of-done", card.ref, f"in Done with {card.unticked_acceptance} unticked acceptance criteria"
        )
    return None


def closed_or_open_state_out_of_sync(card: BoardCard) -> Violation | None:
    if card.status != project_cards.DONE_STATUS:
        return None
    if card.state == "OPEN":
        return Violation("issue-state-board-sync", card.ref, "issue is OPEN but its card sits in Done")
    if card.state == "CLOSED" and card.unticked_acceptance and not card.closed_without_delivery:
        return Violation(
            "issue-state-board-sync", card.ref, "issue is CLOSED with unverified acceptance but sits in Done"
        )
    return None


def closed_issue_with_unticked_comment_box(card: BoardCard) -> Violation | None:
    if card.state == "CLOSED" and not card.closed_without_delivery and card.unticked_comment_boxes:
        return Violation(
            "closed-issue-comment-acceptance",
            card.ref,
            f"issue is CLOSED with {card.unticked_comment_boxes} unticked acceptance criteria in its comments",
        )
    return None


def status_label_on_open_issue(card: BoardCard) -> Violation | None:
    if card.state != "OPEN":
        return None
    found = sorted(label for label in card.labels if label.lower() in STATUS_LABELS)
    if found:
        return Violation("no-status-labels", card.ref, f"open issue carries column-name label(s) {found}")
    return None


def parent_with_every_slice_delivered_left_open(card: BoardCard) -> Violation | None:
    delivered = not card.open_child_refs and not card.unticked_acceptance and not card.unticked_comment_boxes
    if card.state == "OPEN" and card.child_refs and delivered:
        return Violation(
            "parent-complete-open",
            card.ref,
            f"all {len(card.child_refs)} child card(s) closed and all criteria ticked but the parent is OPEN",
        )
    return None


def closed_parent_with_open_child(card: BoardCard) -> Violation | None:
    if card.state == "CLOSED" and card.open_child_refs:
        return Violation(
            "open-child-closed-parent",
            card.ref,
            f"parent is CLOSED but child card(s) {list(card.open_child_refs)} are OPEN",
        )
    return None


def parent_left_in_progress(card: BoardCard) -> Violation | None:
    if card.state == "OPEN" and card.status == IN_PROGRESS_STATUS and card.open_child_refs:
        return Violation(
            "parent-in-progress",
            card.ref,
            f"parent with open child card(s) {list(card.open_child_refs)} sits in In progress; move it to Backlog",
        )
    return None


def in_progress_over_cap(running: Sequence[BoardCard], cap: int) -> list[Violation]:
    if len(running) <= cap:
        return []
    return [Violation("wip-limit", "board", f"{len(running)} cards In progress, above the slot cap of {cap}")]


def unmet_cards_overtaken(cards: Sequence[BoardCard], running: Sequence[BoardCard]) -> list[Violation]:
    waiting = [
        card
        for card in cards
        if card.state == "OPEN" and card.status == project_cards.READY_STATUS and UNMET_LABEL in card.labels
    ]
    started = [card for card in running if UNMET_LABEL not in card.labels]
    found = []
    for card in waiting:
        later = [other.ref for other in started if card.status_since and other.status_since > card.status_since]
        if later:
            found.append(
                Violation("wip-limit", card.ref, f"unmet-acceptance card waits in Ready while {later} started later")
            )
    return found


def wip_limit_violations(cards: Sequence[BoardCard], cap: int) -> list[Violation]:
    running = hand_fix_cards.counted([c for c in cards if c.state == "OPEN" and c.status == IN_PROGRESS_STATUS])
    return in_progress_over_cap(running, cap) + unmet_cards_overtaken(cards, running)


PRIORITY_LABEL_RE = re.compile(r"^priority:(P\d)$", re.IGNORECASE)


def item_without_status(card: BoardCard) -> Violation | None:
    if not card.status:
        return Violation("item-without-status", card.ref, "Project #2 item has no Status value")
    if card.state != "OPEN":
        return None
    for label in card.labels:
        match = PRIORITY_LABEL_RE.match(label)
        if match and match.group(1).upper() not in card.priority.upper():
            return Violation(
                "item-without-status",
                card.ref,
                f"label {label} has no matching Priority field value (Priority is '{card.priority}')",
            )
    return None


PrMerged = Callable[[str], bool]


def merged_partial_without_unmet_label(card: BoardCard, pr_merged: PrMerged) -> Violation | None:
    if card.state != "OPEN" or card.child_refs or not card.unticked_acceptance or UNMET_LABEL in card.labels:
        return None
    merged = [url for url in card.pull_request_urls if pr_merged(url)]
    if merged:
        return Violation(
            "partial-merge-unmet-acceptance",
            card.ref,
            f"open issue with {card.unticked_acceptance} unticked acceptance criteria and merged PR {merged[0]} "
            f"lacks label {UNMET_LABEL}",
        )
    return None


RULES = (
    done_with_unticked_acceptance,
    closed_or_open_state_out_of_sync,
    status_label_on_open_issue,
    closed_issue_with_unticked_comment_box,
    parent_with_every_slice_delivered_left_open,
    closed_parent_with_open_child,
    blocked_without_blocked_section,
    item_without_status,
    parent_left_in_progress,
)


def violations(
    cards: Sequence[BoardCard],
    pr_merged: PrMerged | None = None,
    cap: int = slot_keeper_queue.DEFAULT_CAP,
    open_pulls: Sequence[board_dependencies.PullRequest] | None = None,
) -> list[Violation]:
    found = [hit for card in cards for rule in RULES if (hit := rule(card)) is not None]
    found.extend(wip_limit_violations(cards, cap))
    if pr_merged is not None:
        found.extend(hit for card in cards if (hit := merged_partial_without_unmet_label(card, pr_merged)) is not None)
    if open_pulls is not None:
        hits = board_dependencies.dependency_findings(cards, open_pulls)
        found.extend(Violation(board_dependencies.RULE, ref, detail) for ref, detail in hits)
    return found


def pr_merged_via_gh(gh: project_cards.GhRunner) -> PrMerged:
    return lambda url: gh(["pr", "view", url, "--json", "state", "--jq", ".state"]).strip() == "MERGED"


def main(argv: list[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Read-only check of Project #2 board-state invariants.")
    parser.add_argument("--json", action="store_true", help="print violations as JSON")
    parser.add_argument("--cap", type=int, default=slot_keeper_queue.configured_cap(), help="slot cap for wip-limit")
    args = parser.parse_args(argv)
    pulls = board_dependencies.fetch_open_pull_requests(gh)
    found = violations(fetch_cards(gh), pr_merged_via_gh(gh), args.cap, pulls)
    if args.json:
        print(json.dumps([violation.__dict__ for violation in found], indent=2))
    else:
        for violation in found:
            print(violation)
        print(f"{len(found)} board invariant violation(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
