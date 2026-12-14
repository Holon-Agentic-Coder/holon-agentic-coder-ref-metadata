from __future__ import annotations

import json
import subprocess
from typing import Any

from flow_progress_models import DEFAULT_PROJECT_ID, REPO_NAME_BY_GITHUB, ProjectCard, RepoTarget

PROJECT_ITEMS_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { "
    "items(first: 100, after: $after) { pageInfo { hasNextPage endCursor } "
    "nodes { id isArchived fieldValues(first: 20) { nodes { "
    "... on ProjectV2ItemFieldSingleSelectValue { name field { ... on ProjectV2FieldCommon { name } } } "
    "... on ProjectV2ItemFieldTextValue { text field { ... on ProjectV2FieldCommon { name } } } "
    "} } content { ... on Issue { number title url state repository { nameWithOwner } } } } } } } }"
)


def normalize_issue_num(raw: object) -> str | None:
    if isinstance(raw, bool):
        return None
    if isinstance(raw, int):
        return str(raw) if raw > 0 else None
    text = str(raw or "").strip().lstrip("#")
    if text.isdigit():
        num = int(text)
        return str(num) if num > 0 else None
    return None


def resolve_repo_name(github_repo: str, repos: list[RepoTarget]) -> str:
    mapping = dict(REPO_NAME_BY_GITHUB)
    for repo in repos:
        if repo.github_repo:
            mapping[repo.github_repo.lower()] = repo.name
    lowered = github_repo.strip().lower()
    if lowered in mapping:
        return mapping[lowered]
    return github_repo.rsplit("/", 1)[-1] if "/" in github_repo else (github_repo or "HAC")


def _extract_fields(node: dict[str, Any]) -> dict[str, str]:
    fv = node.get("fieldValues")
    raw_nodes = fv.get("nodes") if isinstance(fv, dict) else fv
    fields: dict[str, str] = {}
    for entry in raw_nodes if isinstance(raw_nodes, list) else ():
        if not isinstance(entry, dict):
            continue
        field_meta = entry.get("field")
        if not isinstance(field_meta, dict):
            continue
        name = str(field_meta.get("name") or "").strip().lower()
        value = entry.get("name") or entry.get("text") or ""
        if name and value:
            fields[name] = str(value).strip()
    return fields


def parse_project_item(node: dict[str, Any], repos: list[RepoTarget]) -> ProjectCard | None:
    content = node.get("content")
    if not isinstance(content, dict):
        return None
    issue_num = normalize_issue_num(content.get("number"))
    if issue_num is None:
        return None
    fields = _extract_fields(node)
    repo_obj = content.get("repository")
    gh_repo = str(repo_obj.get("nameWithOwner") or "") if isinstance(repo_obj, dict) else ""
    repo_name = resolve_repo_name(gh_repo, repos)
    status = fields.get("status", "").strip().lower()
    title = str(content.get("title") or fields.get("title") or "").strip()
    return ProjectCard(
        issue_num=issue_num,
        repo_name=repo_name,
        title=title or f"Issue #{issue_num}",
        status=status,
        priority=fields.get("priority", "").strip(),
        host=fields.get("host", "").strip(),
        lease_until=fields.get("lease until", "").strip(),
        flow_branch=fields.get("flow branch", "").strip(),
        url=str(content.get("url") or ""),
        issue_state=str(content.get("state") or "OPEN").upper(),
        item_id=str(node.get("id") or ""),
        is_archived=bool(node.get("isArchived")),
    )


def _fetch_page(project_id: str, cursor: str | None) -> dict[str, Any] | None:
    cmd = ["gh", "api", "graphql", "-f", f"query={PROJECT_ITEMS_QUERY}", "-F", f"id={project_id}"]
    if cursor:
        cmd.extend(["-F", f"after={cursor}"])
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        payload = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    if not isinstance(payload, dict) or payload.get("errors"):
        return None
    node = (payload.get("data") or {}).get("node")
    items = node.get("items") if isinstance(node, dict) else None
    return items if isinstance(items, dict) else None


def fetch_project_cards(
    repos: list[RepoTarget],
    *,
    project_id: str = DEFAULT_PROJECT_ID,
    no_gh: bool = False,
) -> list[ProjectCard]:
    if no_gh or not project_id:
        return []
    cards: list[ProjectCard] = []
    cursor: str | None = None
    while True:
        items = _fetch_page(project_id, cursor)
        if items is None:
            return []
        for node in items.get("nodes") or ():
            if isinstance(node, dict) and (card := parse_project_item(node, repos)) is not None:
                cards.append(card)
        page_info = items.get("pageInfo") or {}
        if not page_info.get("hasNextPage") or not page_info.get("endCursor"):
            break
        cursor = str(page_info["endCursor"])
    return cards
