from __future__ import annotations

import json
import re
import statistics
import subprocess
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Any

PAGE_SIZE = 25
DEFAULT_PR_LIMIT = 150
HEAD_SLUG = re.compile(r"^I-\d+-(?P<slug>[^/]+)/")
RECUT_SUFFIX = re.compile(r"-(?:v|r)\d+$")
CONSENSUS_REVIEW = "Ensemble Consensus Review"
QUERY = """
query($owner: String!, $name: String!, $size: Int!, $cursor: String) {
  repository(owner: $owner, name: $name) {
    pullRequests(first: $size, after: $cursor, orderBy: {field: CREATED_AT, direction: DESC}) {
      pageInfo { hasNextPage endCursor }
      nodes {
        number headRefName state createdAt mergedAt
        reviews(first: 100) { nodes { body } }
        timelineItems(first: 50, itemTypes: [READY_FOR_REVIEW_EVENT, ADDED_TO_MERGE_QUEUE_EVENT]) {
          nodes { __typename ... on ReadyForReviewEvent { createdAt } ... on AddedToMergeQueueEvent { createdAt } }
        }
      }
    }
  }
}
"""
GhRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]
_CACHE: dict[tuple[str, int], list[PrTimeline] | None] = {}


def _timestamp(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


@dataclass(frozen=True)
class PrTimeline:
    number: int
    slug: str
    state: str
    merged_at: datetime | None
    consensus_reviews: int
    ready_at: datetime | None
    enqueued_at: datetime | None

    @property
    def slug_group(self) -> str:
        return RECUT_SUFFIX.sub("", self.slug)

    @property
    def queue_wait_minutes(self) -> float | None:
        if self.enqueued_at is None or self.merged_at is None:
            return None
        return (self.merged_at - self.enqueued_at).total_seconds() / 60

    @property
    def ready_to_queue_minutes(self) -> float | None:
        if self.ready_at is None or self.enqueued_at is None or self.enqueued_at < self.ready_at:
            return None
        return (self.enqueued_at - self.ready_at).total_seconds() / 60


def _event_times(node: dict[str, Any], kind: str) -> list[datetime]:
    events = (node.get("timelineItems") or {}).get("nodes") or []
    return [at for event in events if event.get("__typename") == kind and (at := _timestamp(event.get("createdAt")))]


def _consensus_reviews(node: dict[str, Any]) -> int:
    reviews = (node.get("reviews") or {}).get("nodes") or []
    return sum(CONSENSUS_REVIEW in str(review.get("body") or "") for review in reviews)


def pr_timeline(node: dict[str, Any]) -> PrTimeline | None:
    head = HEAD_SLUG.match(str(node.get("headRefName") or ""))
    if head is None:
        return None
    return PrTimeline(
        number=int(node["number"]),
        slug=head.group("slug"),
        state=str(node.get("state") or ""),
        merged_at=_timestamp(node.get("mergedAt")),
        consensus_reviews=_consensus_reviews(node),
        ready_at=max(_event_times(node, "ReadyForReviewEvent"), default=None),
        enqueued_at=min(_event_times(node, "AddedToMergeQueueEvent"), default=None),
    )


def run_gh(args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["gh", *args], capture_output=True, text=True, check=False, timeout=120)


def _page(repo: str, cursor: str | None, runner: GhRunner) -> dict[str, Any] | None:
    owner, name = repo.split("/", 1)
    args = ["api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}", "-f", f"name={name}"]
    args += ["-F", f"size={PAGE_SIZE}", *(["-f", f"cursor={cursor}"] if cursor else [])]
    try:
        done = runner(args)
        page = json.loads(done.stdout)["data"]["repository"]["pullRequests"] if done.returncode == 0 else None
    except (OSError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError):
        return None
    return page if isinstance(page, dict) else None


def fetch_pr_timelines(repo: str, limit: int = DEFAULT_PR_LIMIT, runner: GhRunner = run_gh) -> list[PrTimeline] | None:
    if (repo, limit) in _CACHE and runner is run_gh:
        return _CACHE[(repo, limit)]
    nodes: list[dict[str, Any]] = []
    cursor: str | None = None
    while len(nodes) < limit:
        page = _page(repo, cursor, runner)
        if page is None:
            return None
        nodes += page.get("nodes") or []
        cursor = (page.get("pageInfo") or {}).get("endCursor")
        if not (page.get("pageInfo") or {}).get("hasNextPage"):
            break
    timelines = [timeline for node in nodes[:limit] if (timeline := pr_timeline(node)) is not None]
    if runner is run_gh:
        _CACHE[(repo, limit)] = timelines
    return timelines


def _median(values: Iterable[float | None]) -> float | None:
    present = [value for value in values if value is not None]
    return round(statistics.median(present), 1) if present else None


def recut_slugs(timelines: list[PrTimeline]) -> set[str]:
    abandoned = {timeline.slug_group for timeline in timelines if timeline.state == "CLOSED"}
    return {timeline.slug for timeline in timelines if timeline.merged_at and timeline.slug_group in abandoned}


def _in_window(timeline: PrTimeline, since: datetime | None) -> bool:
    return since is None or (timeline.merged_at is not None and timeline.merged_at >= since)


def queue_metrics(merged: list[PrTimeline], window: list[PrTimeline]) -> dict[str, Any]:
    queued = [wait for pr in window if (wait := pr.queue_wait_minutes) is not None]
    return {
        "window_queued_prs": len(queued),
        "slice_merge_queue_wait_median": _median(queued),
        "slice_merge_queue_wait_longest": round(max(queued), 1) if queued else None,
        "slice_merge_queue_wait_median_all": _median(pr.queue_wait_minutes for pr in merged),
        "slice_ready_to_queue_median": _median(pr.ready_to_queue_minutes for pr in window),
        "slice_ready_to_queue_median_all": _median(pr.ready_to_queue_minutes for pr in merged),
    }


def timeline_metrics(timelines: list[PrTimeline], slugs: set[str], since: datetime | None = None) -> dict[str, Any]:
    merged = [timeline for timeline in timelines if timeline.merged_at and timeline.slug in slugs]
    window = [pr for pr in merged if _in_window(pr, since)]
    recut = recut_slugs(timelines)
    posted = [float(pr.consensus_reviews) for pr in merged if pr.consensus_reviews]
    return {
        "prs": len(merged),
        "window_prs": len(window),
        "window_merged_slugs": sorted({pr.slug for pr in window}),
        "consensus_reviews_posted_median": _median(posted),
        **queue_metrics(merged, window),
        "slice_recut_rate": round(sum(pr.slug in recut for pr in merged) / len(merged), 3) if merged else None,
        "recut_slugs": sorted(recut & slugs),
    }
