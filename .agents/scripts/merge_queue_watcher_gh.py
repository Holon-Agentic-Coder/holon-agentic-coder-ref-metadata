#!/usr/bin/env python3
from __future__ import annotations

import json
import subprocess
from collections.abc import Callable, Sequence
from typing import Any

import harness_shell
from merge_queue_watcher_post import MergedPull

POLL_QUERY = """
query($owner: String!, $name: String!, $searchQuery: String!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    mergeQueue(branch: "main") {
      entries {
        totalCount
      }
    }
  }
  search(query: $searchQuery, type: ISSUE, first: 100, after: $cursor) {
    pageInfo {
      hasNextPage
      endCursor
    }
    nodes {
      ... on PullRequest {
        number
        mergedAt
        mergeCommit {
          oid
        }
        headRefName
        title
        url
        body
      }
    }
  }
}
""".strip()

GH_SECONDS = 60.0

GhRunner = Callable[[Sequence[str]], str]


def _run_with_limit(command: Sequence[str], **options: Any) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(command, timeout=GH_SECONDS, **options)
    except subprocess.TimeoutExpired as failure:
        raise OSError(f"no answer within {GH_SECONDS:.0f} s") from failure


def run_gh_args(args: Sequence[str]) -> str:
    return harness_shell.gh(*args, runner=_run_with_limit)


def split_repo(repo: str) -> tuple[str, str]:
    owner, sep, name = repo.partition("/")
    if not sep or not owner or not name:
        raise ValueError(f"invalid repository {repo!r}; expected OWNER/NAME")
    return owner, name


def graphql_call(gh_call: GhRunner, repo: str, search_query: str, cursor: str | None) -> dict[str, Any]:
    owner, name = split_repo(repo)
    args = [
        "api",
        "graphql",
        "-f",
        f"query={POLL_QUERY}",
        "-f",
        f"owner={owner}",
        "-f",
        f"name={name}",
        "-f",
        f"searchQuery={search_query}",
    ]
    if cursor is not None:
        args.extend(["-f", f"cursor={cursor}"])
    raw = gh_call(args)
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as error:
        raise RuntimeError(f"gh graphql returned invalid JSON for {repo}: {error}") from error
    if not isinstance(payload, dict) or payload.get("errors"):
        detail = payload.get("errors") if isinstance(payload, dict) else raw
        raise RuntimeError(f"gh graphql error for {repo}: {detail}")
    return payload


def parse_pull_node(node: object) -> MergedPull | None:
    if not isinstance(node, dict):
        return None
    number = node.get("number")
    merged_at = node.get("mergedAt")
    if not isinstance(number, int) or not isinstance(merged_at, str) or not merged_at:
        return None
    commit = node.get("mergeCommit")
    oid = str(commit.get("oid") or "") if isinstance(commit, dict) else ""
    return MergedPull(
        number=number,
        merged_at=merged_at,
        merge_commit=oid,
        head_ref=str(node.get("headRefName") or ""),
        title=str(node.get("title") or ""),
        url=str(node.get("url") or ""),
        body=str(node.get("body") or ""),
    )


def extract_queue_length(data: dict[str, Any]) -> int:
    repo_data = data.get("repository")
    if not isinstance(repo_data, dict):
        return 0
    queue = repo_data.get("mergeQueue")
    if not isinstance(queue, dict):
        return 0
    entries = queue.get("entries")
    if not isinstance(entries, dict):
        return 0
    count = entries.get("totalCount")
    return int(count) if isinstance(count, int) else 0


def _collect_nodes(nodes: object, pulls: dict[int, MergedPull]) -> None:
    if not isinstance(nodes, list):
        return
    for node in nodes:
        parsed = parse_pull_node(node)
        if parsed is not None:
            pulls[parsed.number] = parsed


def _next_page_cursor(search: object, paginate: bool, seen_cursors: set[str]) -> str | None:
    if not paginate or not isinstance(search, dict):
        return None
    page_info = search.get("pageInfo")
    if not isinstance(page_info, dict) or not page_info.get("hasNextPage"):
        return None
    next_cursor = page_info.get("endCursor")
    if not isinstance(next_cursor, str) or not next_cursor or next_cursor in seen_cursors:
        return None
    seen_cursors.add(next_cursor)
    return next_cursor


def collect_pages(gh_call: GhRunner, repo: str, search_query: str, *, paginate: bool) -> tuple[list[MergedPull], int]:
    cursor: str | None = None
    seen_cursors: set[str] = set()
    pulls: dict[int, MergedPull] = {}
    queue_length = 0
    while True:
        payload = graphql_call(gh_call, repo, search_query, cursor)
        data = payload.get("data")
        if not isinstance(data, dict):
            raise RuntimeError(f"gh graphql response missing data for {repo}")
        if cursor is None:
            queue_length = extract_queue_length(data)
        search = data.get("search")
        _collect_nodes(search.get("nodes") if isinstance(search, dict) else None, pulls)
        cursor = _next_page_cursor(search, paginate, seen_cursors)
        if cursor is None:
            break
    return list(pulls.values()), queue_length


def filter_new_merges(
    pulls: Sequence[MergedPull],
    last_seen_merged_at: str,
    last_seen_prs: Sequence[int],
) -> list[MergedPull]:
    seen_at_last = set(last_seen_prs)
    fresh = [
        pr
        for pr in pulls
        if pr.merged_at > last_seen_merged_at or (pr.merged_at == last_seen_merged_at and pr.number not in seen_at_last)
    ]
    return sorted(fresh, key=lambda pr: (pr.merged_at, pr.number))
