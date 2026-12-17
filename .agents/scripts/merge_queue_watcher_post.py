#!/usr/bin/env python3
from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

import harness_bootstrap
import harness_root_guard
import post_merge_prune
import project_cards
from project_cards import GhRunner, IssueRef

HARNESS_ROOT = harness_bootstrap.ROOT

FLOW_HEAD_RE = re.compile(r"^I-\d+-(?P<slug>[^/]+)/")
ATTEMPT_SUFFIX_RE = re.compile(r"-v\d+$")
INTENT_FILE_RE = re.compile(r"^intent-(?:\d+-)?(?P<slug>.+)\.json$")
CLOSING_REF_RE = re.compile(
    r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+(?:(?P<owner>[\w.-]+)/)?(?P<repo>[\w.-]+)?#(?P<number>\d+)",
    re.IGNORECASE,
)
LEDGER_PROMOTION_HEAD_PREFIX = "holon-ledger-promote/"
TITLE_REF_RE = re.compile(r"(?<![\w/])#(?P<number>\d+)(?!\d)")


@dataclass(frozen=True)
class MergedPull:
    number: int
    merged_at: str
    merge_commit: str
    head_ref: str
    title: str = ""
    url: str = ""
    body: str = ""


@dataclass(frozen=True)
class IssueUpdate:
    issue: str
    action: str


@dataclass(frozen=True)
class RepoApplyResult:
    repo: str
    issue_updates: list[IssueUpdate]
    pruned: bool
    prune_exit_code: int
    alerts: list[str] = field(default_factory=list)
    steps: list[str] = field(default_factory=list)
    main_ci_state: str = ""


def is_ledger_promotion(pr: MergedPull) -> bool:
    return pr.head_ref.startswith(LEDGER_PROMOTION_HEAD_PREFIX)


def split_ledger_promotions(prs: Sequence[MergedPull]) -> tuple[list[MergedPull], list[MergedPull]]:
    return [pr for pr in prs if not is_ledger_promotion(pr)], [pr for pr in prs if is_ledger_promotion(pr)]


def flow_slug(head_ref: str) -> str | None:
    match = FLOW_HEAD_RE.match(head_ref)
    return match.group("slug") if match else None


def base_slug(slug: str) -> str:
    return ATTEMPT_SUFFIX_RE.sub("", slug)


def _repo_parts(repo: str) -> tuple[str, str]:
    owner, _, name = repo.rpartition("/")
    return owner or project_cards.DEFAULT_OWNER, name


def _intent_issue_ref(payload: dict[str, object], repo: str) -> IssueRef | None:
    number = payload.get("issue_number")
    if isinstance(number, bool) or not isinstance(number, int):
        return None
    owner, name = _repo_parts(repo)
    url = str(payload.get("issue_url") or "")
    url_match = re.search(r"github\.com/([\w.-]+)/([\w.-]+)/issues/\d+", url)
    if url_match:
        owner, name = url_match.group(1), url_match.group(2)
    return IssueRef(name, number, owner)


def _issue_refs_from_intents(root: Path, slug: str, repo: str) -> list[IssueRef]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return []
    target_base = base_slug(slug)
    found: list[IssueRef] = []
    for path in sorted(todo_dir.glob("intent-*.json")):
        name_match = INTENT_FILE_RE.match(path.name)
        if name_match is None or path.name.startswith("intent-coverage-"):
            continue
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(payload, dict):
            continue
        slugs = {str(payload.get("slug") or ""), name_match.group("slug")} - {""}
        if any(candidate == slug or base_slug(candidate) == target_base for candidate in slugs):
            ref = _intent_issue_ref(payload, repo)
            if ref is not None:
                found.append(ref)
    return found


def _issue_refs_from_text(text: str, repo: str, *, closing_only: bool) -> list[IssueRef]:
    owner, name = _repo_parts(repo)
    refs = [
        IssueRef(m.group("repo") or name, int(m.group("number")), m.group("owner") or owner)
        for m in CLOSING_REF_RE.finditer(text)
    ]
    if not closing_only:
        refs.extend(IssueRef(name, int(m.group("number")), owner) for m in TITLE_REF_RE.finditer(text))
    return refs


def find_issues_for_pr(root: Path, pr: MergedPull, repo: str) -> list[IssueRef]:
    slug = flow_slug(pr.head_ref)
    candidates = _issue_refs_from_intents(root, slug, repo) if slug else []
    candidates += _issue_refs_from_text(f"{pr.title}\n{pr.body}", repo, closing_only=True)
    if not candidates:
        candidates = _issue_refs_from_text(pr.title, repo, closing_only=False)
    return list(dict.fromkeys(candidates))


def update_issue_for_pr(
    gh: GhRunner,
    ref: IssueRef,
    pr: MergedPull,
    *,
    ci_green: bool = True,
    ci_status: str = "",
) -> IssueUpdate:
    snapshot = project_cards.issue_snapshot(gh, ref)
    if snapshot is None:
        return IssueUpdate(str(ref), "missing")
    unticked, _ = project_cards.acceptance_checkbox_counts(snapshot.body)
    short_sha = pr.merge_commit[:7] if pr.merge_commit else "unknown"
    closed = snapshot.state.upper() == "CLOSED"
    if not ci_green:
        note = f"PR #{pr.number} merged ({short_sha}); {ci_status}; issue kept open."
    elif unticked > 0:
        note = f"PR #{pr.number} merged ({short_sha}); {unticked} acceptance item(s) remain open."
    else:
        note = ""
    if note:
        if closed:
            gh(["issue", "reopen", str(ref.number), "--repo", ref.full_repo, "--comment", note])
            if unticked > 0:
                project_cards.release_card(gh, snapshot)
            return IssueUpdate(str(ref), "reopened")
        project_cards.comment_on_issue(gh, ref, note)
        if unticked > 0:
            project_cards.release_card(gh, snapshot)
        return IssueUpdate(str(ref), "noted")
    delivered = f"Delivered via PR #{pr.number} (`{short_sha}`, `{pr.head_ref}`); all acceptance items ticked."
    if not closed:
        project_cards.close_issue(gh, ref, delivered)
    project_cards.move_card_done(gh, snapshot)
    return IssueUpdate(str(ref), "already-closed" if closed else "closed")


def prune_merged_prs(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
) -> int:
    refusal = harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--root", root)
    if refusal:
        raise RuntimeError(refusal)
    repo_name = repo.rsplit("/", 1)[-1]
    repo_dir = root / "apps" / repo_name
    if not prs or not repo_dir.is_dir():
        return 0
    argv = [
        "--repo",
        str(repo_dir),
        *[arg for pr in prs for arg in ("--pr", str(pr.number))],
        "--gh-repo",
        repo,
        "--harness-root",
        str(root),
        "--backup-dir",
        str(root / "todo" / "stale-worktree-backups"),
        "--no-sweep",
    ]
    if dry_run:
        argv.append("--dry-run")
    return post_merge_prune.main(argv, github=github, processes=processes)


def apply_repo_batch(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
    issue_gh: GhRunner = project_cards.run_gh,
) -> RepoApplyResult:
    prs, _promotions = split_ledger_promotions(prs)
    updates: list[IssueUpdate] = []
    if not dry_run:
        for pr in prs:
            for ref in find_issues_for_pr(root, pr, repo):
                updates.append(update_issue_for_pr(issue_gh, ref, pr))
    repo_dir = root / "apps" / repo.rsplit("/", 1)[-1]
    pruned = bool(prs and repo_dir.is_dir())
    exit_code = prune_merged_prs(root, repo, prs, dry_run=dry_run, github=github, processes=processes)
    return RepoApplyResult(repo=repo, issue_updates=updates, pruned=pruned, prune_exit_code=exit_code)
