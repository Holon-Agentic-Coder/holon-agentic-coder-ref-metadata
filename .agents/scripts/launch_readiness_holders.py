from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from harness_shell import gh, git_stdout
from launch_readiness_parked import disk_plan_touch_set, format_chain_head, oldest_unblocked_chain_head
from launch_readiness_paths import intent_files, kept, parse_touch_set

GITHUB_ORIGIN = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
PLAN_BRANCH = re.compile(r"^I-(\d+)-(?P<slug>.+)/P-(\d+)-[^/]+/_$")
PR_LIMIT = "300"


class GhFailure(RuntimeError):
    pass


def github_repo(worktree: Path) -> str | None:
    url = git_stdout(worktree, "remote", "get-url", "origin")
    match = GITHUB_ORIGIN.search(url.strip()) if url else None
    return match.group(1) if match else None


def names_slug(ref: str, slug: str) -> bool:
    return re.search(rf"(^|[-/]){re.escape(slug)}($|/)", ref) is not None


def pull_requests(repo: str) -> list[dict]:
    listed = gh(
        "pr",
        "list",
        "--repo",
        repo,
        "--state",
        "all",
        "--limit",
        PR_LIMIT,
        "--json",
        "number,headRefName,state",
        error=GhFailure,
    )
    try:
        return json.loads(listed)
    except ValueError as error:
        raise GhFailure(f"gh pr list returned unreadable JSON: {error}") from error


def pr_files(repo: str, number: int) -> set[str]:
    return kept(gh("pr", "diff", str(number), "--repo", repo, "--name-only", error=GhFailure).splitlines())


def latest_plan_branch(worktree: Path, slug: str) -> str | None:
    refs = git_stdout(worktree, "for-each-ref", "--format=%(refname:short)", "refs/heads/") or ""
    plans = []
    for ref in refs.split():
        match = PLAN_BRANCH.match(ref)
        if match and match.group("slug") == slug:
            plans.append((int(match.group(1)), int(match.group(3)), ref))
    return max(plans)[2] if plans else None


def plan_touch_set(worktree: Path, slug: str) -> set[str] | None:
    branch = latest_plan_branch(worktree, slug)
    if branch is None:
        return None
    intent_dir, plan_name = branch.split("/")[0], branch.split("/")[1]
    plan_file = f"plans/{intent_dir}/{plan_name}.md"
    markdown = git_stdout(worktree, "show", f"{branch}:{plan_file}")
    touch_set = parse_touch_set(markdown) if markdown else set()
    return touch_set or None


def diff_files(worktree: Path) -> set[str]:
    base = git_stdout(worktree, "merge-base", "origin/main", "HEAD")
    if not base:
        return set()
    return kept((git_stdout(worktree, "diff", "--name-only", base.strip()) or "").splitlines())


def _read_json_dict(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _checkpoint_files(worktree: Path) -> list[Path]:
    flow_dir = worktree / ".holon" / "flow"
    return sorted(flow_dir.glob("checkpoint-*.json")) if flow_dir.is_dir() else []


def _is_superseded_checkpoint(data: dict) -> bool:
    if data.get("status") == "superseded" or data.get("superseded") or data.get("superseded_by"):
        return True
    ctx = data.get("context")
    return isinstance(ctx, dict) and bool(ctx.get("superseded") or ctx.get("superseded_by"))


def _superseded_prs_from_worktrees(local: Path | None) -> set[int]:
    found: set[int] = set()
    if local is None:
        return found
    for worktree in sorted(local.glob("flow-*")):
        for cp in _checkpoint_files(worktree):
            data = _read_json_dict(cp)
            if data is None:
                continue
            raw_ctx = data.get("context")
            ctx = raw_ctx if isinstance(raw_ctx, dict) else {}
            for raw in (data.get("superseded_pull_requests"), ctx.get("superseded_pull_requests")):
                if isinstance(raw, list):
                    found.update(n for n in raw if isinstance(n, int) and not isinstance(n, bool))
    return found


def _checkpoint_slug(worktree: Path, data: dict, slug: str | None = None) -> str | None:
    if slug:
        return slug
    raw_slug = data.get("intent_slug")
    if isinstance(raw_slug, str) and raw_slug:
        return raw_slug
    ctx = data.get("context")
    intent_data = ctx.get("intent_data") if isinstance(ctx, dict) else None
    intent_slug = intent_data.get("slug") if isinstance(intent_data, dict) else None
    if isinstance(intent_slug, str) and intent_slug:
        return intent_slug
    return worktree.name.removeprefix("flow-") if worktree.name.startswith("flow-") else None


def _checkpoint_plan_touch_set(worktree: Path, data: dict, slug: str | None = None) -> set[str] | None:
    raw_ctx = data.get("context")
    ctx = raw_ctx if isinstance(raw_ctx, dict) else {}
    plan_branch = ctx.get("plan_branch")
    if isinstance(plan_branch, str) and plan_branch.count("/") >= 2:
        parts = plan_branch.split("/")
        plan_file = f"plans/{parts[0]}/{parts[1]}.md"
        for ref in (plan_branch, f"refs/remotes/origin/{plan_branch}"):
            markdown = git_stdout(worktree, "show", f"{ref}:{plan_file}")
            if markdown:
                return parse_touch_set(markdown) or None
        disk_plan = worktree / plan_file
        if disk_plan.is_file():
            return parse_touch_set(disk_plan.read_text(encoding="utf-8")) or None
    return disk_plan_touch_set(worktree, slug=_checkpoint_slug(worktree, data, slug))


def _checkpoint_scope_files(data: dict) -> set[str]:
    raw_ctx = data.get("context")
    ctx = raw_ctx if isinstance(raw_ctx, dict) else {}
    intent_data = ctx.get("intent_data")
    return intent_files(intent_data) if isinstance(intent_data, dict) else set()


def _checkpoint_holdings(worktree: Path) -> tuple[str, set[str]] | None:
    for cp in _checkpoint_files(worktree):
        data = _read_json_dict(cp)
        if data is None or _is_superseded_checkpoint(data):
            continue
        plan_files = _checkpoint_plan_touch_set(worktree, data)
        if plan_files:
            return "parked checkpoint plan touch set", plan_files
        scope_files = _checkpoint_scope_files(data)
        if scope_files:
            return "parked checkpoint", scope_files | diff_files(worktree)
    return None


def flow_holdings(worktree: Path) -> tuple[str, set[str]]:
    slug = worktree.name.removeprefix("flow-")
    touch_set = plan_touch_set(worktree, slug)
    if touch_set is not None:
        return "plan touch set", touch_set
    cp_held = _checkpoint_holdings(worktree)
    if cp_held is not None:
        return cp_held
    disk_touch = disk_plan_touch_set(worktree, slug=slug)
    if disk_touch is not None:
        return "disk plan touch set", disk_touch
    return "diff vs origin/main", diff_files(worktree)


def finished(slug: str, prs: list[dict]) -> bool:
    own = [pr for pr in prs if names_slug(pr.get("headRefName", ""), slug)]
    return bool(own) and all(pr.get("state") != "OPEN" for pr in own)


def _is_superseded_flow(worktree: Path, slug: str, prs: list[dict], superseded_prs: set[int]) -> bool:
    for cp in _checkpoint_files(worktree):
        data = _read_json_dict(cp)
        if data is not None and _is_superseded_checkpoint(data):
            return True
    own_open = [pr for pr in prs if pr.get("state") == "OPEN" and names_slug(pr.get("headRefName", ""), slug)]
    if own_open and all(pr["number"] in superseded_prs for pr in own_open):
        return True
    if worktree.parent.parent.name == "apps":
        harness = worktree.parent.parent.parent
        for folder in ("todo", ".subagent"):
            state = _read_json_dict(harness / folder / f"flow_{slug}_state.json")
            if state is not None and state.get("status") == "superseded":
                return True
    return False


def holders_and_chain_head(
    local: Path | None, repo: str, exclude_slugs: Iterable[str], skip_prs: Iterable[int] = ()
) -> tuple[dict[str, set[str]], str | None]:
    excluded = [slug for slug in exclude_slugs if slug]
    skipped = set(skip_prs)
    prs = pull_requests(repo)
    superseded_prs = _superseded_prs_from_worktrees(local)
    skipped |= superseded_prs
    held = _open_pr_holdings(repo, prs, excluded, skipped)
    skipped_heads = [pr.get("headRefName", "") for pr in prs if pr.get("number") in skipped]
    held.update(_flow_worktree_holdings(local, prs, excluded, skipped_heads, superseded_prs))
    chain_head = format_chain_head(
        oldest_unblocked_chain_head(local, prs, exclude_slugs=excluded, superseded_prs=skipped, is_finished_fn=finished)
    )
    return held, chain_head


def chain_head_note(
    local: Path | None, repo: str, exclude_slugs: Iterable[str], skip_prs: Iterable[int] = ()
) -> str | None:
    if local is None or not any(local.glob("flow-*")):
        return None
    prs = pull_requests(repo)
    skipped = set(skip_prs) | _superseded_prs_from_worktrees(local)
    return format_chain_head(
        oldest_unblocked_chain_head(
            local, prs, exclude_slugs=exclude_slugs, superseded_prs=skipped, is_finished_fn=finished
        )
    )


def holders(
    local: Path | None, repo: str, exclude_slugs: Iterable[str], skip_prs: Iterable[int] = ()
) -> dict[str, set[str]]:
    return holders_and_chain_head(local, repo, exclude_slugs, skip_prs)[0]


def _counts_as_open_holder(pr: dict, excluded: list[str], skipped: set[int]) -> bool:
    head = pr.get("headRefName", "")
    if pr.get("state") != "OPEN" or pr["number"] in skipped:
        return False
    return not any(names_slug(head, s) for s in excluded)


def _open_pr_holdings(repo: str, prs: list[dict], excluded: list[str], skipped: set[int]) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    for pr in prs:
        if _counts_as_open_holder(pr, excluded, skipped):
            held[f"PR #{pr['number']} ({pr.get('headRefName', '')})"] = pr_files(repo, pr["number"])
    return held


def _counts_as_flow_holder(
    worktree: Path, prs: list[dict], excluded: list[str], skipped_heads: list[str], superseded_prs: set[int]
) -> bool:
    slug = worktree.name.removeprefix("flow-")
    if not worktree.is_dir() or slug in excluded or finished(slug, prs):
        return False
    if any(names_slug(head, slug) for head in skipped_heads):
        return False
    return not _is_superseded_flow(worktree, slug, prs, superseded_prs)


def _standalone_checkpoint_holdings(
    local: Path | None, prs: list[dict], excluded: list[str], seen_slugs: set[str]
) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    if local is None:
        return held
    for cp in _checkpoint_files(local):
        data = _read_json_dict(cp)
        if data is None or _is_superseded_checkpoint(data):
            continue
        slug = str(data.get("intent_slug") or cp.stem.removeprefix("checkpoint-"))
        if slug in excluded or slug in seen_slugs or finished(slug, prs):
            continue
        files = _checkpoint_plan_touch_set(local, data, slug=slug) or _checkpoint_scope_files(data)
        if files:
            held[f"parked checkpoint {slug}"] = files
    return held


def _flow_worktree_holdings(
    local: Path | None,
    prs: list[dict],
    excluded: list[str],
    skipped_heads: list[str],
    superseded_prs: set[int] | None = None,
) -> dict[str, set[str]]:
    held: dict[str, set[str]] = {}
    seen_slugs: set[str] = set()
    superseded = superseded_prs or set()
    for worktree in sorted(local.glob("flow-*")) if local else []:
        if _counts_as_flow_holder(worktree, prs, excluded, skipped_heads, superseded):
            slug = worktree.name.removeprefix("flow-")
            seen_slugs.add(slug)
            source, files = flow_holdings(worktree)
            held[f"flow {slug} ({source})"] = files
    held.update(_standalone_checkpoint_holdings(local, prs, excluded, seen_slugs))
    return held
