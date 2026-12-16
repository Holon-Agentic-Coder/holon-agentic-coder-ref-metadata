from __future__ import annotations

from collections import defaultdict

from prioritise_issues_data import OUT_OF_AUDIT_SCOPE, OVERRIDES
from prioritise_issues_scan import TriageIssue

PRIORITY_ORDER = {"P0": 0, "P1": 1, "P2": 2, "P3": 3}
UNKNOWN_PRIORITY_RANK = 9
OUT_OF_AUDIT_PRIORITY = "P3"
OVERRIDE_BUCKET = 0
PLAIN_BUCKET = 1
OUT_OF_AUDIT_BUCKET = 2


def _bucket(issue: TriageIssue) -> int:
    if issue.out_of_audit:
        return OUT_OF_AUDIT_BUCKET
    return OVERRIDE_BUCKET if issue.has_override else PLAIN_BUCKET


def _table_position(issue: TriageIssue) -> int:
    table = OUT_OF_AUDIT_SCOPE if issue.out_of_audit else OVERRIDES
    return list(table).index(issue.ref) if issue.ref in table else 0


def sort_key(issue: TriageIssue) -> tuple[int, int, int, int, int]:
    return (
        0 if issue.unmet_acceptance else 1,
        _bucket(issue),
        _table_position(issue),
        PRIORITY_ORDER.get(issue.priority, UNKNOWN_PRIORITY_RANK),
        -issue.number,
    )


def open_blockers(issue: TriageIssue, open_refs: set[str]) -> tuple[str, ...]:
    return tuple(ref for ref in issue.blocked_by if ref in open_refs)


def order_after_blockers(sorted_issues: list[TriageIssue]) -> list[TriageIssue]:
    open_refs = {issue.ref for issue in sorted_issues}
    placed: set[str] = set()
    pending = list(sorted_issues)
    ordered: list[TriageIssue] = []
    while pending:
        ready = next((i for i in pending if set(open_blockers(i, open_refs)) <= placed), pending[0])
        pending.remove(ready)
        placed.add(ready.ref)
        ordered.append(ready)
    return ordered


def assign_lanes(ordered: list[TriageIssue]) -> None:
    parent: dict[str, str] = {}

    def find(ref: str) -> str:
        while parent.setdefault(ref, ref) != ref:
            parent[ref] = parent[parent[ref]]
            ref = parent[ref]
        return ref

    owners: dict[str, str] = {}
    for issue in ordered:
        find(issue.ref)
        for path in issue.touches:
            first = owners.setdefault(path, issue.ref)
            parent[find(issue.ref)] = find(first)
    members: dict[str, list[TriageIssue]] = defaultdict(list)
    for issue in ordered:
        members[find(issue.ref)].append(issue)
    lane_number = 0
    for issue in ordered:
        group = members[find(issue.ref)]
        if len(group) < 2:
            continue
        if not group[0].lane:
            lane_number += 1
            for member in group:
                member.lane = f"L{lane_number}"


def rank_issues(issues: list[TriageIssue]) -> list[TriageIssue]:
    for issue in issues:
        if issue.out_of_audit:
            issue.priority = OUT_OF_AUDIT_PRIORITY
    ordered = order_after_blockers(sorted(issues, key=sort_key))
    assign_lanes(ordered)
    return ordered
