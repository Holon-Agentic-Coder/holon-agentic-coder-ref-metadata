from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from beans_to_issues_parse import (
    BLOCKED_KEYS,
    BLOCKING_KEYS,
    ID_PREFIX,
    LABEL_COLORS,
    OPEN_STATUSES,
    ORG,
    PLACEHOLDER_RE,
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

PROJECT_ID = "PVT_kwDOD5xIM84Bvutc"
PROJECT_NUMBER = 2
HARNESS_REPO = "holon-agentic-coder-ref-metadata"
TARGET_REPOS = (*REPOS, HARNESS_REPO)
CLOSED_STATUSES = ("completed", "scrapped")
STATUS_FIELD_ID = "PVTSSF_lADOD5xIM84BvutczhttyTE"
STATUS_OPTIONS = {
    "Backlog": "5b900f26",
    "Ready": "e8b87849",
    "In progress": "b6c7002f",
    "In review": "e90947cf",
    "Blocked": "5bb748ed",
    "Done": "3c3a264c",
}
PRIORITY_FIELD_ID = "PVTSSF_lADOD5xIM84BvutczhttybA"
PRIORITY_OPTIONS = {"P0": "b1813c16", "P1": "75a17fe0", "P2": "2cb6df9e", "P3": "ebacced4"}

CF_TOKEN_RE = re.compile(r"\bCF-(\d{4})\b")
MASK_CF_RE = re.compile(r"\x00CF_([A-J]{4})\x00")
MASK_OCTAL_RE = re.compile(r"\x00OCT_([A-J]{4})\x00")
OCTAL_PERM_RE = re.compile(
    r"(?P<pre>chmod\s+|mode[:=]\s*[\"']?|permissions?\s*\(`?|secrets/`?,\s*|persistent\s+at\s+)(?P<val>0[467][0-7]{2})\b"
    r"|(?P<val2>\b0[467][0-7]{2})"
    r"(?P<post>`?\s+(?:permissions?|env-file|--env-file|parent directory|ephemeral|synthesized|expected))",
    re.IGNORECASE,
)
BEAN_QUOTED_RE = re.compile(r"\b[Bb]eans?\s+(?:#|`?(\d{4})`?)")
HASH_BEAN_RE = re.compile(r"(?<![A-Za-z0-9_&#])#(0\d{3})\b")
TEMPLATE_PREFIX_RE = re.compile(re.escape(ID_PREFIX) + r"(?:<[A-Za-z0-9_-]+>|\*)")
TITLE_PAREN_BEANS_RE = re.compile(r"\s*\(\s*(?:[Bb]eans?\s+)?#?(0\d{3}(?:(?:\s*,\s*|\s+and\s+)#?0\d{3})*)\s*\)")
TITLE_RANGE_RE = re.compile(r"\b[Bb]eans?\s+\d{4}\s*[-–]\s*\d{4}\b")
BACKTICK_PH_RE = re.compile(r"`(\{\{issue:\d{4}\}\}|this issue)`")


def _encode_digits(digits: str) -> str:
    return "".join(chr(ord("A") + int(ch)) for ch in digits)


def _decode_digits(alpha: str) -> str:
    return "".join(str(ord(ch) - ord("A")) for ch in alpha)


@dataclass
class _PlanState:
    all_ids: set[str]
    open_ids: set[str]
    in_review_ids: set[str]
    blocked_lookup: dict[str, set[str]]
    edges_blocked: set[tuple[str, str]] = field(default_factory=set)
    edges_parent: set[tuple[str, str]] = field(default_factory=set)
    unmapped: list[dict[str, str]] = field(default_factory=list)


def route_repo(bean: dict[str, Any]) -> tuple[str, str, str]:
    target, basis, why = route(bean)
    if target is not None:
        return target, basis, why
    return HARNESS_REPO, basis, why


def _mask_tokens(text: str) -> str:
    masked = CF_TOKEN_RE.sub(lambda m: f"\x00CF_{_encode_digits(m.group(1))}\x00", text)

    def _octal(m: re.Match[str]) -> str:
        if m.group("val"):
            return f"{m.group('pre')}\x00OCT_{_encode_digits(m.group('val'))}\x00"
        return f"\x00OCT_{_encode_digits(m.group('val2'))}\x00{m.group('post')}"

    return OCTAL_PERM_RE.sub(_octal, masked)


def _unmask_tokens(text: str) -> str:
    text = MASK_CF_RE.sub(lambda m: f"CF-{_decode_digits(m.group(1))}", text)
    return MASK_OCTAL_RE.sub(lambda m: _decode_digits(m.group(1)), text)


def _normalize_bean_syntax(text: str, known: set[str]) -> str:
    def _quoted(m: re.Match[str]) -> str:
        if m.group(1):
            return f"bean {m.group(1)}"
        return m.group(0)

    text = TEMPLATE_PREFIX_RE.sub("work-item", text)
    text = BEAN_QUOTED_RE.sub(_quoted, text)
    return HASH_BEAN_RE.sub(lambda m: m.group(1) if m.group(1) in known else m.group(0), text)


def sanitize_title(raw_title: str, known: set[str], self_id: str, stats: Counter[str]) -> str:
    text = _mask_tokens(raw_title)

    def _drop_paren(m: re.Match[str]) -> str:
        ids = re.findall(r"0\d{3}", m.group(1))
        return "" if ids and all(i in known for i in ids) else m.group(0)

    text = TITLE_PAREN_BEANS_RE.sub(_drop_paren, text)
    text = TITLE_RANGE_RE.sub("prior work items", text)
    text = _normalize_bean_syntax(text, known)
    text = strip_text(text, known, stats, known, self_id)
    text = BACKTICK_PH_RE.sub(lambda m: m.group(1), text)
    text = re.sub(r"\{\{issue:\d{4}\}\}", "prior work", text)
    text = _unmask_tokens(text)
    return re.sub(r"\s+", " ", text).strip()


def sanitize_body(raw_body: str, known: set[str], self_id: str, stats: Counter[str]) -> str:
    text = _mask_tokens(raw_body)
    text = _normalize_bean_syntax(text, known)
    text = strip_text(text, known, stats, known, self_id)
    text = BACKTICK_PH_RE.sub(lambda m: m.group(1), text)
    return _unmask_tokens(text)


def _mapped_tags(fm: dict[str, Any]) -> list[str]:
    tags: list[str] = []
    for raw in as_list(fm.get("tags")) + as_list(fm.get("labels")):
        tag = str(raw).strip().lower()
        if tag and tag not in ROUTING_TAGS and not re.fullmatch(r"\d{4}", tag) and tag not in tags:
            tags.append(tag)
    return tags


def _register_labels(label_set: dict[str, dict[str, str]], labels: list[str]) -> None:
    for lab in labels:
        kind = lab.split(":")[0] if lab.split(":")[0] in LABEL_COLORS else "tag"
        label_set[lab] = {"color": LABEL_COLORS[kind], "description": ""}


def _build_blocked_lookup(beans: dict[str, dict[str, Any]]) -> dict[str, set[str]]:
    lookup: dict[str, set[str]] = {bid: set() for bid in beans}
    for bid, bean in beans.items():
        fm = bean["fm"]
        for k in BLOCKED_KEYS:
            for ref in (bean_ref(v) for v in as_list(fm.get(k))):
                if ref and ref in beans and ref != bid:
                    lookup[bid].add(ref)
        for k in BLOCKING_KEYS:
            for ref in (bean_ref(v) for v in as_list(fm.get(k))):
                if ref and ref in beans and ref != bid:
                    lookup[ref].add(bid)
    return lookup


def _project_status(state: _PlanState, bid: str, bean_status: str) -> str:
    if bean_status in CLOSED_STATUSES:
        return "Done"
    if bid in state.in_review_ids:
        return "In review"
    if bean_status == "draft":
        return "Backlog"
    if bean_status == "in-progress":
        return "In progress"
    return "Blocked" if (state.blocked_lookup.get(bid, set()) & state.open_ids) else "Ready"


def _collect_edges(state: _PlanState, bid: str, bean: dict[str, Any]) -> None:
    for blocker in sorted(state.blocked_lookup.get(bid, set())):
        state.edges_blocked.add((bid, blocker))
    parent = bean_ref(bean["fm"]["parent"]) if bean["fm"].get("parent") else None
    if parent and parent in state.all_ids and parent != bid:
        state.edges_parent.add((parent, bid))


def _plan_issue(state: _PlanState, bid: str, bean: dict[str, Any]) -> dict[str, Any]:
    fm = bean["fm"]
    repo_short, basis, _ = route_repo(bean)
    stats: Counter[str] = Counter()
    title = sanitize_title(str(fm.get("title", "")), state.all_ids, bid, stats)
    body = sanitize_body(str(bean["body"]), state.all_ids, bid, stats)
    left = residual_refs(_mask_tokens(title + "\n" + body), state.all_ids)
    if left:
        state.unmapped.append({"bean": bid, "field": "text", "issue": "residual bean ids: " + ", ".join(sorted(left))})
    bean_status = str(fm.get("status", "todo"))
    project_status = _project_status(state, bid, bean_status)
    priority = PRIORITY.get(str(fm.get("priority")), "P2")
    typ = fm.get("type")
    mapped_type = str(typ) if typ in TYPES else ("feature" if typ in ("epic", "milestone") else "task")
    labels = [f"type:{mapped_type}", f"priority:{priority}", *_mapped_tags(fm)]
    _collect_edges(state, bid, bean)
    close_reason = "completed" if bean_status == "completed" else ("not planned" if bean_status == "scrapped" else None)
    return {
        "bean": bid,
        "repo": f"{ORG}/{repo_short}",
        "repo_short": repo_short,
        "route_basis": basis,
        "bean_status": bean_status,
        "state": "closed" if bean_status in CLOSED_STATUSES else "open",
        "close_reason": close_reason,
        "project_status": project_status,
        "status_option_id": STATUS_OPTIONS[project_status],
        "priority": priority,
        "priority_option_id": PRIORITY_OPTIONS[priority],
        "title": title,
        "body": body,
        "has_placeholders": bool(PLACEHOLDER_RE.search(body)),
        "labels": labels,
        "ref_stats": dict(stats),
    }


def build_project_plan(
    beans: dict[str, dict[str, Any]],
    in_review_ids: set[str] | None = None,
) -> dict[str, Any]:
    all_ids = set(beans)
    open_ids = {i for i, b in beans.items() if b["fm"].get("status") in OPEN_STATUSES}
    state = _PlanState(
        all_ids=all_ids,
        open_ids=open_ids,
        in_review_ids=set(in_review_ids or ()),
        blocked_lookup=_build_blocked_lookup(beans),
    )
    issues: dict[str, dict[str, Any]] = {}
    label_sets: dict[str, dict[str, dict[str, str]]] = {r: {} for r in TARGET_REPOS}
    for bid in sorted(all_ids):
        iss = _plan_issue(state, bid, beans[bid])
        issues[bid] = iss
        _register_labels(label_sets[iss["repo_short"]], iss["labels"])
    return {
        "project_id": PROJECT_ID,
        "project_number": PROJECT_NUMBER,
        "issues": issues,
        "labels": label_sets,
        "blocked_by": sorted(state.edges_blocked),
        "sub_issues": sorted(state.edges_parent),
        "unmapped": state.unmapped,
        "total": len(issues),
        "open_count": len(open_ids),
        "closed_count": len(issues) - len(open_ids),
    }
