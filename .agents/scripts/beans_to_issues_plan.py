from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from beans_to_issues_parse import (
    BLOCKED_KEYS,
    BLOCKING_KEYS,
    KNOWN_KEYS,
    LABEL_COLORS,
    OPEN_STATUSES,
    ORG,
    PRIORITY,
    REPOS,
    ROUTING_TAGS,
    TYPES,
    as_list,
    bean_ref,
    residual_refs,
    route,
    strip_text,
)


@dataclass
class _PlanState:
    migrated: set[str]
    known: set[str]
    fidelity: dict[str, Counter]
    unmapped: list[dict] = field(default_factory=list)
    edges_blocked: set[tuple[str, str]] = field(default_factory=set)
    edges_parent: set[tuple[str, str]] = field(default_factory=set)
    dropped_edges: list[dict] = field(default_factory=list)

    def note(self, bid: str, field_name: str, issue: str) -> None:
        self.unmapped.append({"bean": bid, "field": field_name, "issue": issue})


def build_plan(beans: dict[str, dict]) -> dict:
    open_beans = {i: b for i, b in beans.items() if b["fm"].get("status") in OPEN_STATUSES}
    routes = {i: route(b) for i, b in open_beans.items()}
    migrated = {i for i, r in routes.items() if r[0]}
    not_migrated = _not_migrated_entries(open_beans, routes)
    fidelity: dict[str, Counter] = {
        k: Counter() for k in ("title", "body", "type", "priority", "status", "tags", "dependencies", "parent")
    }
    state = _PlanState(migrated=migrated, known=set(beans), fidelity=fidelity)
    issues: dict[str, dict] = {}
    label_sets: dict[str | None, dict[str, dict]] = {r: {} for r in REPOS}
    for bid in sorted(migrated):
        issues[bid] = _plan_issue(state, bid, open_beans[bid], routes[bid])
        _register_labels(label_sets[routes[bid][0]], issues[bid]["labels"])
    return {
        "issues": issues,
        "labels": label_sets,
        "blocked_by": sorted(state.edges_blocked),
        "sub_issues": sorted(state.edges_parent),
        "dropped_edges": state.dropped_edges,
        "not_migrated": not_migrated,
        "fidelity": {k: dict(v) for k, v in fidelity.items()},
        "unmapped": state.unmapped,
        "open_total": len(open_beans),
        "routes": {i: routes[i] for i in routes},
    }


def _not_migrated_entries(open_beans: dict[str, dict], routes: dict[str, tuple[str | None, str, str]]) -> list[dict]:
    return [
        {
            "id": i,
            "title": open_beans[i]["fm"].get("title", ""),
            "status": open_beans[i]["fm"].get("status"),
            "reason": routes[i][2],
            "tags": as_list(open_beans[i]["fm"].get("tags")),
        }
        for i in sorted(open_beans)
        if not routes[i][0]
    ]


def _plan_issue(state: _PlanState, bid: str, bean: dict, bean_route: tuple[str | None, str, str]) -> dict:
    fm = bean["fm"]
    stats: Counter = Counter()
    title = _stripped_title(state, bid, fm, stats)
    state.fidelity["title"]["exact" if title == fm.get("title") else "stripped"] += 1
    body = strip_text(bean["body"], state.migrated, stats, state.known, bid)
    state.fidelity["body"]["exact" if body == bean["body"] else "stripped"] += 1
    _note_leftover_refs(state, bid, title + "\n" + body, bean["body"])
    labels = [f"type:{_mapped_type(state, bid, fm)}", f"priority:{_mapped_priority(state, bid, fm)}"]
    labels += _status_labels(state, fm)
    labels += _mapped_tags(state, bid, fm)
    _note_dropped_keys(state, bid, fm)
    _map_dependencies(state, bid, fm)
    _map_parent(state, bid, fm)
    return {
        "bean": bid,
        "repo": f"{ORG}/{bean_route[0]}",
        "route_basis": bean_route[1],
        "title": title,
        "body": body,
        "labels": labels,
        "state": "open",
        "ref_stats": dict(stats),
    }


def _stripped_title(state: _PlanState, bid: str, fm: dict, stats: Counter) -> str:
    title = re.sub(r"\s+", " ", strip_text(fm.get("title", ""), state.migrated, stats, state.known, bid)).strip()
    return re.sub(r"\{\{issue:\d{4}\}\}", "", title).strip() if stats["bean_ref_to_issue"] else title


def _note_leftover_refs(state: _PlanState, bid: str, stripped: str, raw_body: str) -> None:
    left = residual_refs(stripped, state.known)
    if left:
        state.note(bid, "body", "possible bean ids remain: " + ", ".join(sorted(set(left))))
    pre = re.findall(r"(?<![\w&])#\d+", raw_body)
    if pre:
        state.note(
            bid,
            "body",
            f"{len(pre)} existing #N reference(s) "
            f"({', '.join(sorted(set(pre))[:6])}) will auto-link to same-numbered issues",
        )


def _mapped_type(state: _PlanState, bid: str, fm: dict) -> str:
    typ = fm.get("type")
    if typ in TYPES:
        state.fidelity["type"]["exact"] += 1
        return typ
    state.fidelity["type"]["defaulted" if not typ else "coerced"] += 1
    fallback = "feature" if typ in ("epic", "milestone") else "task"
    state.note(bid, "type", f"type {typ!r} has no label; used {fallback}")
    return fallback


def _mapped_priority(state: _PlanState, bid: str, fm: dict) -> str:
    pri_raw: Any = fm.get("priority")
    pri = PRIORITY.get(pri_raw)
    if pri_raw is None:
        state.fidelity["priority"]["defaulted"] += 1
        state.note(bid, "priority", "missing; used P2")
        return "P2"
    if pri is None:
        state.fidelity["priority"]["defaulted"] += 1
        state.note(bid, "priority", f"unknown {pri_raw!r}; used P2")
        return "P2"
    if pri_raw == "medium":
        state.fidelity["priority"]["coerced"] += 1
        return pri
    state.fidelity["priority"]["exact"] += 1
    return pri


def _status_labels(state: _PlanState, fm: dict) -> list[str]:
    status = fm.get("status")
    if status in ("in-progress", "draft"):
        state.fidelity["status"]["labelled"] += 1
        return [f"status:{status}"]
    state.fidelity["status"]["exact"] += 1
    return []


def _mapped_tags(state: _PlanState, bid: str, fm: dict) -> list[str]:
    tags: list[str] = []
    for raw in as_list(fm.get("tags")) + as_list(fm.get("labels")):
        t = str(raw).strip().lower()
        if t in ROUTING_TAGS:
            state.fidelity["tags"]["routing_dropped"] += 1
        elif re.fullmatch(r"\d{4}", t):
            state.fidelity["tags"]["bean_id_dropped"] += 1
            state.note(bid, "tags", f"tag {t!r} is a bean id; dropped")
        elif t not in tags:
            tags.append(t)
            state.fidelity["tags"]["exact"] += 1
    return tags


def _register_labels(label_set: dict[str, dict], labels: list[str]) -> None:
    for lab in labels:
        kind = lab.split(":")[0] if lab.split(":")[0] in LABEL_COLORS else "tag"
        label_set[lab] = {"color": LABEL_COLORS[kind], "description": ""}


def _note_dropped_keys(state: _PlanState, bid: str, fm: dict) -> None:
    for k in fm:
        if k not in KNOWN_KEYS:
            state.note(bid, k, "frontmatter key has no issue field; dropped")
    for k in ("created_at", "updated_at"):
        if k in fm:
            state.fidelity.setdefault(k, Counter())["dropped_api_sets_it"] += 1


def _map_dependencies(state: _PlanState, bid: str, fm: dict) -> None:
    blockers = {bean_ref(v) for k in BLOCKED_KEYS for v in as_list(fm.get(k))}
    blocking = {bean_ref(v) for k in BLOCKING_KEYS for v in as_list(fm.get(k))}
    for blocker in sorted(x for x in blockers if x):
        _edge(state.edges_blocked, state.dropped_edges, state.fidelity, state.migrated, bid, blocker, "blocked_by")
    for blocked in sorted(x for x in blocking if x):
        _edge(state.edges_blocked, state.dropped_edges, state.fidelity, state.migrated, blocked, bid, "blocking")


def _map_parent(state: _PlanState, bid: str, fm: dict) -> None:
    parent = bean_ref(fm["parent"]) if fm.get("parent") else None
    if not parent:
        return
    if parent in state.migrated:
        state.edges_parent.add((parent, bid))
        state.fidelity["parent"]["mapped"] += 1
        return
    state.fidelity["parent"]["dropped_not_open"] += 1
    state.dropped_edges.append({"kind": "parent", "child": bid, "parent": parent, "why": "parent not migrated"})


def _edge(
    edges: set[tuple[str, str]],
    dropped: list[dict],
    fidelity: dict[str, Counter],
    migrated: set[str],
    blocked: str,
    blocker: str,
    kind: str,
) -> None:
    if blocked in migrated and blocker in migrated and blocked != blocker:
        edges.add((blocked, blocker))
        fidelity["dependencies"]["mapped"] += 1
    else:
        fidelity["dependencies"]["dropped_not_migrated"] += 1
        dropped.append(
            {"kind": kind, "blocked": blocked, "blocker": blocker, "why": "one side is not an open migrated bean"}
        )
