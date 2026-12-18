#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from dataclasses import asdict
from pathlib import Path
from typing import Any

import gh_card_parse
import merge_queue_watcher_post as watcher_post
import post_merge_cards
import project_cards
import slot_keeper_launch_log
import slot_keeper_queue
from project_cards import GhRunner

ROOT = Path(__file__).resolve().parents[2]

DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
)
PrListFetcher = Callable[[str, str], list[dict[str, Any]]]
ContainerLister = Callable[[], list[str]]
CardFetcher = Callable[[], list[dict[str, Any]]]
LiveIntents = Callable[[], set[str]]


def live_intent_paths() -> set[str]:
    return slot_keeper_queue.live_flow_keys(slot_keeper_queue.list_process_lines())


def apply_launch_log(
    recommendations: list[dict[str, Any]], picks: list[slot_keeper_launch_log.LaunchPick], live: set[str]
) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    latest = slot_keeper_launch_log.latest_by_issue(picks)
    refusals = slot_keeper_launch_log.last_refusal_by_issue(picks)
    kept: list[dict[str, Any]] = []
    skipped: list[dict[str, str]] = []
    for rec in recommendations:
        last = latest.get(rec["issue"])
        if last and last.decision == "launched" and last.intent_path in live:
            skipped.append(
                {"issue": rec["issue"], "reason": f"launched {last.timestamp} and still running ({last.intent_path})"}
            )
            continue
        refusal = refusals.get(rec["issue"])
        kept.append(
            {**rec, "last_refusal": {"blocker": refusal.blocker, "timestamp": refusal.timestamp}} if refusal else rec
        )
    return kept, skipped


def fetch_prs(repo: str, state: str) -> list[dict[str, Any]]:
    limit = "200" if state == "merged" else "100"
    fields = (
        "number,headRefName,title,url,body,mergedAt"
        if state == "merged"
        else "number,headRefName,title,url,body,isDraft"
    )
    cmd = ["gh", "pr", "list", "--repo", repo, "--state", state, "--limit", limit, "--json", fields]
    if state == "merged":
        cmd.extend(["--base", "main"])
    res = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=60)
    if res.returncode != 0:
        raise RuntimeError(f"gh pr list --state {state} failed for {repo}: {res.stderr.strip()}")
    data = json.loads(res.stdout or "[]")
    return [pr for pr in data if isinstance(pr, dict)] if isinstance(data, list) else []


def list_running_containers() -> list[str]:
    try:
        res = subprocess.run(
            ["docker", "ps", "--format", "{{.Names}}"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if res.returncode != 0:
        return []
    return [line.strip() for line in res.stdout.splitlines() if line.strip()]


def _open_numbers(open_by_repo: dict[str, list[dict[str, Any]]]) -> set[int]:
    return {int(pr["number"]) for prs in open_by_repo.values() for pr in prs if isinstance(pr.get("number"), int)}


def _priority_order(rec: post_merge_cards.Recommendation) -> tuple[int, str]:
    return post_merge_cards.PRIORITY_ORDER.get(rec.priority.lower(), 9), rec.issue


def _bucket_cards(
    root: Path, open_cards: list[gh_card_parse.Card], context: post_merge_cards.CardContext
) -> dict[str, list[Any]]:
    buckets: dict[str, list[Any]] = {"skipped_merged": [], "running": [], "resume": [], "next": []}
    for card in sorted(open_cards, key=lambda c: (c.repo, c.issue_number)):
        if card.status not in post_merge_cards.ACTIVE_STATUSES:
            continue
        outcome, payload = post_merge_cards.classify_card(root, card, context)
        if outcome in ("skipped_merged", "running"):
            buckets[outcome].append(payload)
        elif isinstance(payload, post_merge_cards.Recommendation):
            buckets[payload.kind].append(payload)
    return buckets


def build_recommendations(
    root: Path,
    *,
    repos: Sequence[str] = DEFAULT_REPOS,
    pr_fetcher: PrListFetcher = fetch_prs,
    container_lister: ContainerLister = list_running_containers,
    card_fetcher: CardFetcher = post_merge_cards.fetch_cards,
    live_intents: LiveIntents = live_intent_paths,
    launch_log: Path | None = None,
) -> dict[str, Any]:
    merged_by_repo = {repo: pr_fetcher(repo, "merged") for repo in repos}
    open_by_repo = {repo: pr_fetcher(repo, "open") for repo in repos}
    open_cards = [
        gh_card_parse.parse_card(p) for p in card_fetcher() if str(p.get("state") or "OPEN").upper() == "OPEN"
    ]
    context = post_merge_cards.CardContext(
        merged_by_repo=merged_by_repo,
        open_by_repo=open_by_repo,
        containers=container_lister(),
        checkpoints=post_merge_cards.worktree_checkpoints(root),
        intent_slugs=post_merge_cards.intent_slugs_by_issue(root),
        open_numbers={
            int(pr["number"]) for prs in open_by_repo.values() for pr in prs if isinstance(pr.get("number"), int)
        },
        unfinished={(c.repo, c.issue_number) for c in open_cards if c.status != post_merge_cards.DONE_STATUS},
    )
    buckets = _bucket_cards(root, open_cards, context)
    recommendations = [*sorted(buckets["resume"], key=_priority_order), *sorted(buckets["next"], key=_priority_order)]
    picks = slot_keeper_launch_log.read_picks(launch_log or slot_keeper_launch_log.launch_log_path(root))
    kept, skipped_launched = apply_launch_log(
        [asdict(r) for r in recommendations], picks, live_intents() if picks else set()
    )
    return {
        "recommendations": kept,
        "skipped_merged": buckets["skipped_merged"],
        "skipped_launched": skipped_launched,
        "running": buckets["running"],
    }


def format_recommendations(report: dict[str, Any]) -> str:
    lines: list[str] = []
    recs = report.get("recommendations", [])
    if not recs:
        lines.append("No ready resume or next issues found from live PR and checkpoint state.")
    for rec in recs:
        prefix = "RESUME" if rec["kind"] == "resume" else "NEXT"
        slug_part = f" ({rec['slug']})" if rec.get("slug") else ""
        lines.append(f"{prefix} issue {rec['issue']}{slug_part} [{rec['priority']}]: {rec['title']}")
        lines.append(f"  evidence: {rec['evidence']}")
        if refusal := rec.get("last_refusal"):
            lines.append(f"  last refusal: {refusal['blocker']} at {refusal['timestamp']}")
    for skipped in report.get("skipped_merged", []):
        lines.append(f"SKIPPED (merged) issue {skipped['issue']}: evidence: {skipped['reason']}")
    for skipped in report.get("skipped_launched", []):
        lines.append(f"SKIPPED (launched) issue {skipped['issue']}: {skipped['reason']}")
    return "\n".join(lines)


def finish_issue(gh: GhRunner, issue: str, pr_number: int) -> watcher_post.IssueUpdate:
    ref = project_cards.parse_issue_ref(issue)
    raw = gh(
        [
            "pr",
            "view",
            str(pr_number),
            "--repo",
            ref.full_repo,
            "--json",
            "number,mergedAt,mergeCommit,headRefName,title,url,body,state",
        ]
    )
    data = json.loads(raw)
    if data.get("state") != "MERGED":
        raise RuntimeError(f"PR #{pr_number} in {ref.full_repo} is not merged")
    pull = watcher_post.MergedPull(
        number=int(data["number"]),
        merged_at=str(data.get("mergedAt") or ""),
        merge_commit=str((data.get("mergeCommit") or {}).get("oid") or ""),
        head_ref=str(data.get("headRefName") or ""),
        title=str(data.get("title") or ""),
        url=str(data.get("url") or ""),
        body=str(data.get("body") or ""),
    )
    return watcher_post.update_issue_for_pr(gh, ref, pull)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Recommend next/resume issues from live PR and checkpoint state.")
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--repo", action="append", dest="repos", default=None)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--finish", metavar="REPO#N", help="Close this issue and move its card to Done when delivered.")
    parser.add_argument("--pr", type=int, help="Merged PR that delivered the issue given to --finish.")
    return parser


def main(
    argv: Sequence[str] | None = None,
    *,
    pr_fetcher: PrListFetcher = fetch_prs,
    container_lister: ContainerLister = list_running_containers,
    card_fetcher: CardFetcher = post_merge_cards.fetch_cards,
    live_intents: LiveIntents = live_intent_paths,
    gh: GhRunner = project_cards.run_gh,
) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    if args.finish:
        if args.pr is None:
            raise SystemExit("post_merge_next: --finish requires --pr")
        update = finish_issue(gh, args.finish, args.pr)
        print(f"issue {update.issue}: {update.action}")
        return 0
    repos = tuple(args.repos) if args.repos else DEFAULT_REPOS
    report = build_recommendations(
        args.root.resolve(),
        repos=repos,
        pr_fetcher=pr_fetcher,
        container_lister=container_lister,
        card_fetcher=card_fetcher,
        live_intents=live_intents,
    )
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_recommendations(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
