from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from launch_readiness_hygiene import MAX_SLUG_LENGTH

SECTION_RE = re.compile(r"^#{2,3}\s+(.+?)\s*$")
BULLET_RE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(.+?)\s*$")
KV_RE = re.compile(r"^\s*(?:[-*]\s+)?([A-Za-z][A-Za-z0-9 _-]{1,30}):\s*(.+?)\s*$")
ISSUE_NUM_RE = re.compile(r"#?(\d+)")


@dataclass(frozen=True)
class Card:
    issue_number: int
    repo: str
    title: str
    status: str
    priority: str
    predicted_ev: float | None
    host: str
    lease_until: str
    scope: tuple[str, ...]
    out_of_scope: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    constraints: tuple[str, ...]
    goal: str
    rationale: str
    slug: str
    url: str = ""
    item_id: str = ""
    parent_issue: int | None = None
    sub_issues: tuple[int, ...] = ()
    blocked_by: tuple[int, ...] = ()
    target_branch: str = "main"


def _extract_project_fields(payload: Mapping[str, Any]) -> dict[str, Any]:
    raw = payload.get("project_fields")
    fields = {str(k).strip().lower(): v for k, v in raw.items()} if isinstance(raw, Mapping) else {}
    fv = payload.get("fieldValues")
    nodes = fv.get("nodes") if isinstance(fv, Mapping) else fv
    for node in nodes if isinstance(nodes, list) else ():
        if not isinstance(node, Mapping):
            continue
        fi = node.get("field")
        fname = str(fi.get("name") or "") if isinstance(fi, Mapping) else str(node.get("name") or "")
        for key in ("name", "text", "number", "date", "value"):
            if fname and node.get(key) not in (None, ""):
                fields[fname.strip().lower()] = node[key]
                break
    return fields


def _parse_sections(body: str) -> tuple[dict[str, list[str]], dict[str, str]]:
    sections: dict[str, list[str]] = {}
    meta: dict[str, str] = {}
    current = ""
    for line in body.splitlines():
        if m := SECTION_RE.match(line):
            current = m.group(1).strip().lower()
            sections.setdefault(current, [])
        elif not current and (kv := KV_RE.match(line)):
            meta[kv.group(1).strip().lower()] = kv.group(2).strip()
        elif current:
            sections[current].append(line)
    return sections, meta


def _pick(sources: Sequence[Mapping[str, Any]], *keys: str, default: Any = None) -> Any:
    return next((src[k] for k in keys for src in sources if src.get(k) not in (None, "")), default)


def _issue_ids(raw: object) -> tuple[int, ...]:
    if isinstance(raw, list):
        return tuple(dict.fromkeys(int(m.group(1)) for item in raw if (m := ISSUE_NUM_RE.search(str(item)))))
    return tuple(dict.fromkeys(int(m.group(1)) for m in ISSUE_NUM_RE.finditer(raw))) if isinstance(raw, str) else ()


def _list_field(
    sources: Sequence[Mapping[str, Any]],
    sections: Mapping[str, list[str]],
    keys: tuple[str, ...],
    sec_names: tuple[str, ...],
) -> tuple[str, ...]:
    if isinstance(raw := _pick(sources, *keys), list):
        return tuple(str(x) for x in raw)
    for name in sec_names:
        if name in sections:
            items = [m.group(1).strip() for line in sections[name] if (m := BULLET_RE.match(line))]
            return tuple(
                t[1:-1].strip() if t.startswith("`") and t.endswith("`") and t.count("`") == 2 else t for t in items
            )
    return ()


def _parse_ev(raw: object) -> float | None:
    if isinstance(raw, int | float) and not isinstance(raw, bool):
        return float(raw)
    return float(m.group(0)) if isinstance(raw, str) and (m := re.search(r"-?\d+(?:\.\d+)?", raw)) else None


def parse_card(payload: Mapping[str, Any]) -> Card:
    content = payload.get("content")
    merged = {**(content if isinstance(content, Mapping) else {}), **payload}
    sections, meta = _parse_sections(str(merged.get("body") or ""))
    src: tuple[Mapping[str, Any], ...] = (merged, _extract_project_fields(payload), meta)
    num, title = int(_pick(src, "number", "issue_number", default=0)), str(_pick(src, "title", default=""))
    raw_slug = str(_pick(src, "slug", default="")).strip().lower() or f"gh-{num}-{title.lower()}"
    slug = re.sub(r"[^a-z0-9]+", "-", raw_slug).strip("-")[:MAX_SLUG_LENGTH].rstrip("-") or f"gh-{num}"
    parent_raw = _pick(src, "parent_issue", "parent")
    parent = int(m.group(1)) if parent_raw is not None and (m := ISSUE_NUM_RE.search(str(parent_raw))) else None
    goal_prose = " ".join(x.strip() for x in sections.get("goal", ()) if x.strip())
    rat_prose = " ".join(x.strip() for x in sections.get("rationale", ()) if x.strip())
    return Card(
        issue_number=num,
        repo=str(_pick(src, "repo", "repository", default="")),
        title=title,
        status=str(_pick(src, "status", default="Ready")),
        priority=str(_pick(src, "priority", default="P2")),
        predicted_ev=_parse_ev(_pick(src, "predicted_ev", "predicted ev", "ev")),
        host=str(_pick(src, "host", default="")),
        lease_until=str(_pick(src, "lease_until", "lease until", default="")),
        scope=_list_field(src, sections, ("scope",), ("scope",)),
        out_of_scope=_list_field(src, sections, ("out_of_scope",), ("out of scope",)),
        acceptance_criteria=_list_field(
            src, sections, ("acceptance_criteria", "acceptance"), ("acceptance", "acceptance criteria")
        ),
        constraints=_list_field(src, sections, ("constraints",), ("constraints",)),
        goal=goal_prose or str(_pick(src, "goal", default="")),
        rationale=rat_prose or str(_pick(src, "rationale", default="")),
        slug=slug,
        url=str(_pick(src, "url", default="")),
        item_id=str(_pick((payload,), "item_id", "id", default="")),
        parent_issue=parent,
        sub_issues=_issue_ids(_pick(src, "sub_issues", "sub-issues")),
        blocked_by=_issue_ids(_pick(src, "blocked_by", "blocked by")),
        target_branch=str(_pick(src, "target_branch", default="main")),
    )
