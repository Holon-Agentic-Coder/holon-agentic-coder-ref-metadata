#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import json
import re
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

PROJECT_ID = "PVT_kwDOD5xIM84Bvutc"
BEAN_GLOB = "holon-agentic-coder-ref-metadata-[0-9][0-9][0-9][0-9]--*.md"
BEAN_ID_RE = re.compile(r"-(\d{4})--")
STATUS_RE = re.compile(r"^status:\s*(\S+)", re.MULTILINE)
UPDATED_RE = re.compile(r"^updated_at:\s*(\S+)", re.MULTILINE)
CLOSED_STATUSES = frozenset({"completed", "scrapped"})
DONE_STATUS_NAME = "Done"
BATCH_SIZE = 20
DEFAULT_ARCHIVE_INTERVAL_SECONDS = 1800


@dataclass(frozen=True)
class ProjectItemRecord:
    item_id: str
    is_archived: bool
    status_name: str
    updated_at: datetime
    closed_at: datetime | None


def parse_timestamp(raw: str | None) -> datetime:
    if not raw:
        return datetime.min.replace(tzinfo=UTC)
    return datetime.fromisoformat(raw.replace("Z", "+00:00"))


def collect_old_bean_item_ids(
    beans_dir: Path,
    mapping_path: Path,
    *,
    days: int,
    now: datetime | None = None,
) -> set[str]:
    if not beans_dir.is_dir() or not mapping_path.is_file():
        return set()
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    mapping: dict[str, dict[str, Any]] = json.loads(mapping_path.read_text(encoding="utf-8"))
    old_ids: set[str] = set()
    for bean_path in sorted(beans_dir.glob(BEAN_GLOB)):
        id_match = BEAN_ID_RE.search(bean_path.name)
        if not id_match:
            continue
        entry = mapping.get(id_match.group(1))
        if not entry or not entry.get("project_item_id"):
            continue
        text = bean_path.read_text(encoding="utf-8", errors="replace")
        status_match = STATUS_RE.search(text)
        if not status_match or status_match.group(1) not in CLOSED_STATUSES:
            continue
        updated_match = UPDATED_RE.search(text)
        if parse_timestamp(updated_match.group(1) if updated_match else None) < cutoff:
            old_ids.add(str(entry["project_item_id"]))
    return old_ids


def fetch_project_items(project_id: str) -> list[ProjectItemRecord]:
    records: list[ProjectItemRecord] = []
    cursor: str | None = None
    while True:
        after_clause = f', after: "{cursor}"' if cursor else ""
        query = (
            "{ node(id: "
            + json.dumps(project_id)
            + ") { ... on ProjectV2 { items(first: 100"
            + after_clause
            + ") { pageInfo { hasNextPage endCursor } nodes { id isArchived updatedAt "
            'fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name } } '
            "content { ... on Issue { closedAt updatedAt } ... on PullRequest { closedAt updatedAt } } } } } } }"
        )
        proc = subprocess.run(
            ["gh", "api", "graphql", "-f", f"query={query}"],
            capture_output=True,
            text=True,
            check=True,
        )
        data = json.loads(proc.stdout)["data"]["node"]["items"]
        for node in data["nodes"]:
            field_val = node.get("fieldValueByName") or {}
            content = node.get("content") or {}
            raw_closed = content.get("closedAt")
            raw_updated = content.get("updatedAt") or node.get("updatedAt")
            records.append(
                ProjectItemRecord(
                    item_id=str(node["id"]),
                    is_archived=bool(node.get("isArchived")),
                    status_name=str(field_val.get("name") or ""),
                    updated_at=parse_timestamp(raw_updated),
                    closed_at=parse_timestamp(raw_closed) if raw_closed else None,
                )
            )
        page_info = data["pageInfo"]
        if not page_info["hasNextPage"]:
            break
        cursor = str(page_info["endCursor"])
    return records


def select_items_to_archive(
    items: list[ProjectItemRecord],
    old_bean_item_ids: set[str],
    *,
    days: int,
    now: datetime | None = None,
) -> list[str]:
    cutoff = (now or datetime.now(UTC)) - timedelta(days=days)
    selected: list[str] = []
    for item in items:
        if item.is_archived:
            continue
        if item.item_id in old_bean_item_ids:
            selected.append(item.item_id)
            continue
        if item.status_name != DONE_STATUS_NAME:
            continue
        effective_time = item.closed_at or item.updated_at
        if effective_time < cutoff:
            selected.append(item.item_id)
    return selected


def archive_batch(project_id: str, item_ids: list[str]) -> int:
    pid_json = json.dumps(project_id)
    clauses = [
        (
            f"a{idx}: archiveProjectV2Item("
            f"input: {{projectId: {pid_json}, itemId: {json.dumps(item_id)}}}"
            f") {{ item {{ id }} }}"
        )
        for idx, item_id in enumerate(item_ids)
    ]
    mutation = "mutation { " + " ".join(clauses) + " }"
    proc = subprocess.run(
        ["gh", "api", "graphql", "-f", f"query={mutation}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip())
    payload = json.loads(proc.stdout)
    if payload.get("errors"):
        raise RuntimeError(json.dumps(payload["errors"]))
    return len(item_ids)


def archive_stale_done_cards(
    *,
    root: Path,
    days: int = 7,
    project_id: str = PROJECT_ID,
    apply: bool = True,
    batch_size: int = BATCH_SIZE,
    now: datetime | None = None,
    fetch_fn: Callable[[str], list[ProjectItemRecord]] = fetch_project_items,
    archive_fn: Callable[[str, list[str]], int] = archive_batch,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> tuple[int, int]:
    old_bean_ids = collect_old_bean_item_ids(
        root / ".beans",
        root / ".agents" / "beans_to_issues_map.json",
        days=days,
        now=now,
    )
    items = fetch_fn(project_id)
    pending = select_items_to_archive(items, old_bean_ids, days=days, now=now)
    if not apply or not pending:
        return len(pending), 0
    archived = 0
    for start in range(0, len(pending), batch_size):
        chunk = pending[start : start + batch_size]
        archived += archive_fn(project_id, chunk)
        if start + batch_size < len(pending):
            # why: gentle pacing avoids GitHub GraphQL secondary rate limits alongside background import
            sleep_fn(1.5)
    return len(pending), archived


def maybe_archive_stale_done(
    root: Path,
    *,
    days: int = 7,
    interval_seconds: int = DEFAULT_ARCHIVE_INTERVAL_SECONDS,
    project_id: str = PROJECT_ID,
    now_fn: Callable[[], datetime] = lambda: datetime.now(UTC),
    archive_runner: Callable[..., tuple[int, int]] = archive_stale_done_cards,
) -> str | None:
    if days <= 0:
        return None
    state_path = root / ".subagent" / "archive-old-done-state.json"
    now = now_fn()
    if state_path.is_file():
        with contextlib.suppress(OSError, ValueError, TypeError):
            saved = json.loads(state_path.read_text(encoding="utf-8"))
            last_run = parse_timestamp(saved.get("last_run_at"))
            if (now - last_run).total_seconds() < interval_seconds:
                return None
    try:
        candidates, archived = archive_runner(root=root, days=days, project_id=project_id, apply=True, now=now)
    except Exception as exc:  # noqa: BLE001
        # why: project archive errors must never stall merge-queue post-merge polling
        return f"ARCHIVE_DONE error: {exc}"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps({"last_run_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"), "archived": archived}, indent=2) + "\n",
        encoding="utf-8",
    )
    if archived > 0:
        return f"ARCHIVE_DONE archived={archived}/{candidates} (older than {days}d)"
    return None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Archive Project #2 Done cards older than N days.")
    parser.add_argument("--days", type=int, default=7)
    parser.add_argument("--project-id", default=PROJECT_ID)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    args = parser.parse_args(argv)

    candidates, archived = archive_stale_done_cards(
        root=args.root.resolve(),
        days=args.days,
        project_id=args.project_id,
        apply=args.apply,
        batch_size=args.batch_size,
    )
    print(f"candidates={candidates} archived={archived} days={args.days}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
