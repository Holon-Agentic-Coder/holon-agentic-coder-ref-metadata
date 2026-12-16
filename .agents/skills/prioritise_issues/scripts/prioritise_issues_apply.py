from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass

import project_cards
from prioritise_issues_scan import TriageIssue

POSITION_TOP_MUTATION = (
    "mutation($project: ID!, $item: ID!) { updateProjectV2ItemPosition("
    "input: {projectId: $project, itemId: $item}) { items(first: 1) { nodes { id } } } }"
)
POSITION_AFTER_MUTATION = (
    "mutation($project: ID!, $item: ID!, $after: ID!) { updateProjectV2ItemPosition("
    "input: {projectId: $project, itemId: $item, afterId: $after}) { items(first: 1) { nodes { id } } } }"
)
EVIDENCE_COMMENT = "Closed by the issue prioritisation pre-triage audit. Evidence: "


@dataclass(frozen=True)
class PriorityChange:
    issue: TriageIssue
    current: str


@dataclass(frozen=True)
class OrderMove:
    issue: TriageIssue
    after: TriageIssue | None


def plan_priority_changes(ordered: list[TriageIssue]) -> list[PriorityChange]:
    return [
        PriorityChange(issue, issue.card_priority)
        for issue in ordered
        if issue.item_id and issue.card_priority != issue.priority
    ]


def plan_order_moves(ordered: list[TriageIssue]) -> list[OrderMove]:
    columns: dict[str, list[TriageIssue]] = defaultdict(list)
    for issue in ordered:
        if issue.item_id:
            columns[issue.status].append(issue)
    moves: list[OrderMove] = []
    for desired in columns.values():
        current = sorted(desired, key=lambda issue: issue.board_index)
        if [i.ref for i in current] == [i.ref for i in desired]:
            continue
        moves.extend(OrderMove(issue, desired[index - 1] if index else None) for index, issue in enumerate(desired))
    return moves


def describe_plan(priorities: list[PriorityChange], moves: list[OrderMove]) -> list[str]:
    lines = [f"priority {c.issue.ref}: {c.current or 'unset'} -> {c.issue.priority}" for c in priorities]
    lines.extend(f"order {m.issue.ref}: after {m.after.ref if m.after else 'top of column'}" for m in moves)
    return lines


def apply_plan(gh: project_cards.GhRunner, priorities: list[PriorityChange], moves: list[OrderMove]) -> None:
    for change in priorities:
        project_cards.set_select_field(gh, change.issue.item_id, project_cards.PRIORITY_FIELD, change.issue.priority)
    for move in moves:
        if move.after is None:
            project_cards.graphql(gh, POSITION_TOP_MUTATION, project=project_cards.PROJECT_ID, item=move.issue.item_id)
        else:
            project_cards.graphql(
                gh,
                POSITION_AFTER_MUTATION,
                project=project_cards.PROJECT_ID,
                item=move.issue.item_id,
                after=move.after.item_id,
            )


def close_solved_issue(gh: project_cards.GhRunner, ref_text: str, evidence: str, apply: bool) -> str:
    ref = project_cards.parse_issue_ref(ref_text)
    if not evidence.strip():
        raise ValueError(f"refusing to close {ref}: concrete evidence is required")
    snapshot = project_cards.issue_snapshot(gh, ref)
    if snapshot is None:
        raise ValueError(f"refusing to close {ref}: issue not found")
    if snapshot.state != "OPEN":
        raise ValueError(f"refusing to close {ref}: issue is already {snapshot.state}")
    unticked, _ = project_cards.acceptance_checkbox_counts(snapshot.body)
    if unticked:
        raise ValueError(f"refusing to close {ref}: {unticked} acceptance checkbox(es) are unticked")
    if apply:
        project_cards.close_issue(gh, ref, EVIDENCE_COMMENT + evidence.strip())
        project_cards.move_card_done(gh, snapshot)
        return f"closed {ref}"
    return f"would close {ref}"
