#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence
from dataclasses import dataclass

import project_cards

PAGE_SIZE = 100
STATUS_LABELS = frozenset(
    {"ready", "in progress", "in-progress", "in_progress", "in review", "in-review", "in_review", "blocked", "done"}
)
ITEMS_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { "
    f"items(first: {PAGE_SIZE}, after: $after) {{ pageInfo {{ hasNextPage endCursor }} nodes {{ "
    'fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } } '
    "content { ... on Issue { number state body repository { name owner { login } } "
    "labels(first: 50) { nodes { name } } } } "
    "} } } } }"
)


@dataclass(frozen=True)
class BoardCard:
    ref: str
    state: str
    status: str
    labels: tuple[str, ...]
    unticked_acceptance: int


@dataclass(frozen=True)
class Violation:
    rule: str
    ref: str
    detail: str

    def __str__(self) -> str:
        return f"{self.rule}: {self.ref}: {self.detail}"


def card_from_item(item: dict) -> BoardCard | None:
    content = item.get("content") or {}
    if not content.get("number"):
        return None
    unticked, _ = project_cards.acceptance_checkbox_counts(str(content.get("body") or ""))
    labels = tuple(str(node["name"]) for node in (content.get("labels") or {}).get("nodes") or [])
    status = str((item.get("fieldValueByName") or {}).get("name") or "")
    return BoardCard(
        ref=f"{content['repository']['name']}#{content['number']}",
        state=str(content.get("state") or ""),
        status=status,
        labels=labels,
        unticked_acceptance=unticked,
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


def done_with_unticked_acceptance(card: BoardCard) -> Violation | None:
    if card.status == project_cards.DONE_STATUS and card.unticked_acceptance:
        return Violation(
            "definition-of-done", card.ref, f"in Done with {card.unticked_acceptance} unticked acceptance box(es)"
        )
    return None


def closed_or_open_state_out_of_sync(card: BoardCard) -> Violation | None:
    if card.status != project_cards.DONE_STATUS:
        return None
    if card.state == "OPEN":
        return Violation("issue-state-board-sync", card.ref, "issue is OPEN but its card sits in Done")
    if card.state == "CLOSED" and card.unticked_acceptance:
        return Violation(
            "issue-state-board-sync", card.ref, "issue is CLOSED with unverified acceptance but sits in Done"
        )
    return None


def status_label_on_open_issue(card: BoardCard) -> Violation | None:
    if card.state != "OPEN":
        return None
    found = sorted(label for label in card.labels if label.lower() in STATUS_LABELS)
    if found:
        return Violation("no-status-labels", card.ref, f"open issue carries column-name label(s) {found}")
    return None


RULES = (done_with_unticked_acceptance, closed_or_open_state_out_of_sync, status_label_on_open_issue)


def violations(cards: Sequence[BoardCard]) -> list[Violation]:
    return [found for card in cards for rule in RULES if (found := rule(card)) is not None]


def main(argv: list[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Read-only check of Project #2 board-state invariants.")
    parser.add_argument("--json", action="store_true", help="print violations as JSON")
    args = parser.parse_args(argv)
    found = violations(fetch_cards(gh))
    if args.json:
        print(json.dumps([violation.__dict__ for violation in found], indent=2))
    else:
        for violation in found:
            print(violation)
        print(f"{len(found)} board invariant violation(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
