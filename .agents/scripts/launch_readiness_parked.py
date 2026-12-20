from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from launch_readiness_paths import parse_touch_set

PR_NUM_TEXT = re.compile(r"#(\d+)")


def read_json_dict(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def checkpoint_files(worktree: Path) -> list[Path]:
    flow_dir = worktree / ".holon" / "flow"
    return sorted(flow_dir.glob("checkpoint-*.json")) if flow_dir.is_dir() else []


def disk_plan_touch_set(worktree: Path, slug: str | None = None) -> set[str] | None:
    plans_dir = worktree / "plans"
    effective_slug = slug or (worktree.name.removeprefix("flow-") if worktree.name.startswith("flow-") else "")
    if not plans_dir.is_dir() or not effective_slug:
        return None
    pattern = re.compile(rf"I-\d+-{re.escape(effective_slug)}")
    for plan_md in sorted(plans_dir.glob("I-*/P-*.md"), reverse=True):
        if plan_md.name.endswith("_calibration.md") or not pattern.fullmatch(plan_md.parent.name):
            continue
        return parse_touch_set(plan_md.read_text(encoding="utf-8")) or None
    return None


def is_superseded_checkpoint(data: dict) -> bool:
    if data.get("status") == "superseded" or data.get("superseded") or data.get("superseded_by"):
        return True
    ctx = data.get("context")
    return isinstance(ctx, dict) and bool(ctx.get("superseded") or ctx.get("superseded_by"))


def is_parked_checkpoint(data: dict) -> bool:
    if is_superseded_checkpoint(data):
        return False
    if data.get("status") in ("parked", "parked_quota"):
        return True
    admission = data.get("admission")
    return isinstance(admission, dict) and (
        admission.get("state") in ("blocked", "parked") or admission.get("status") in ("blocked", "parked")
    )


def checkpoint_blocked_since(data: dict, cp_path: Path) -> str:
    admission = data.get("admission")
    candidates = [
        admission.get("blocked_since") if isinstance(admission, dict) else None,
        data.get("blocked_since"),
        data.get("updated_at"),
        data.get("created_at"),
    ]
    for candidate in candidates:
        if isinstance(candidate, str) and candidate.strip():
            return candidate.strip()
    return datetime.fromtimestamp(cp_path.stat().st_mtime, UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def blocker_still_active(blocker: object, open_pr_numbers: set[int], active_flow_slugs: set[str]) -> bool:
    if isinstance(blocker, dict):
        number = blocker.get("number")
        if isinstance(number, int) and not isinstance(number, bool):
            return number in open_pr_numbers
        raw_slug = blocker.get("slug")
        worktree_name = Path(str(blocker.get("worktree") or "")).name
        slug = str(raw_slug or worktree_name.removeprefix("flow-"))
        return bool(slug) and slug in active_flow_slugs
    if isinstance(blocker, int) and not isinstance(blocker, bool):
        return blocker in open_pr_numbers
    if isinstance(blocker, str):
        match = PR_NUM_TEXT.search(blocker)
        if match:
            return int(match.group(1)) in open_pr_numbers
        return blocker.removeprefix("flow-") in active_flow_slugs
    return False


def _unblocked_parked_entry(
    worktree: Path, open_pr_numbers: set[int], active_flow_slugs: set[str]
) -> dict[str, str] | None:
    slug = worktree.name.removeprefix("flow-")
    for cp in checkpoint_files(worktree):
        data = read_json_dict(cp)
        if data is None or not is_parked_checkpoint(data):
            continue
        admission = data.get("admission")
        blockers = admission.get("blocked_by") if isinstance(admission, dict) else None
        if isinstance(blockers, list) and any(
            blocker_still_active(item, open_pr_numbers, active_flow_slugs) for item in blockers
        ):
            return None
        return {
            "slug": slug,
            "worktree": str(worktree),
            "blocked_since": checkpoint_blocked_since(data, cp),
            "checkpoint": str(cp),
        }
    return None


def _open_pr_numbers(prs: list[dict], superseded_prs: Iterable[int]) -> set[int]:
    superseded = set(superseded_prs)
    return {
        int(pr["number"])
        for pr in prs
        if pr.get("state") == "OPEN" and isinstance(pr.get("number"), int) and pr["number"] not in superseded
    }


def _active_flow_slugs(
    worktrees: list[Path], prs: list[dict], is_finished_fn: Callable[[str, list[dict]], bool] | None
) -> set[str]:
    slugs = {wt.name.removeprefix("flow-") for wt in worktrees}
    if is_finished_fn is None:
        return slugs
    return {slug for slug in slugs if not is_finished_fn(slug, prs)}


def oldest_unblocked_chain_head(
    local: Path | None,
    prs: list[dict],
    exclude_slugs: Iterable[str] = (),
    superseded_prs: Iterable[int] = (),
    is_finished_fn: Callable[[str, list[dict]], bool] | None = None,
) -> dict[str, str] | None:
    if local is None or not local.is_dir():
        return None
    excluded = {slug for slug in exclude_slugs if slug}
    open_pr_numbers = _open_pr_numbers(prs, superseded_prs)
    worktrees = [wt for wt in sorted(local.glob("flow-*")) if wt.is_dir()]
    active_flow_slugs = _active_flow_slugs(worktrees, prs, is_finished_fn)
    candidates: list[dict[str, str]] = []
    for wt in worktrees:
        slug = wt.name.removeprefix("flow-")
        if slug in excluded or slug not in active_flow_slugs:
            continue
        entry = _unblocked_parked_entry(wt, open_pr_numbers, active_flow_slugs)
        if entry is not None:
            candidates.append(entry)
    return min(candidates, key=lambda item: (item["blocked_since"], item["slug"])) if candidates else None


def format_chain_head(head: dict[str, str] | None) -> str | None:
    if head is None:
        return None
    return (
        f"Oldest unblocked chain head: flow {head['slug']} "
        f"(blocked_since {head['blocked_since']}; checkpoint {head['checkpoint']})"
    )


def disk_parked_for_repo(
    root: Path,
    target_repo_name: str | None,
    exclude_slugs: Iterable[str],
    open_pr_heads: Mapping[Any, Any],
    merged_pr_heads: Mapping[str, Iterable[str]],
    target_repo: str | None,
    flow_holdings_fn: Callable[[Path], tuple[str, set[str]]],
    is_finished_fn: Callable[[str, list[dict]], bool],
    is_superseded_fn: Callable[[Path, str, list[dict], set[int]], bool],
) -> tuple[list[tuple[str, str, set[str]]], str | None]:
    prs = prs_from_heads(open_pr_heads, merged_pr_heads, target_repo)
    found, head = disk_parked_holders(
        root, target_repo_name, exclude_slugs, prs, flow_holdings_fn, is_finished_fn, is_superseded_fn
    )
    return found, format_chain_head(head)


def excluded_slugs_with_live(
    root: Path, own_slug: str, live_keys: set[str], slug_of_fn: Callable[[Path], str]
) -> set[str]:
    excluded = {own_slug}
    for key in live_keys:
        path = Path(key) if Path(key).is_absolute() else root / key
        excluded.add(slug_of_fn(path) if path.is_file() else path.stem)
    return excluded


def repo_dirs_for_root(root: Path, target_repo_name: str | None) -> list[Path]:
    apps_dir = root / "apps"
    if not apps_dir.is_dir():
        return []
    if target_repo_name:
        repo_dir = apps_dir / target_repo_name.rsplit("/", 1)[-1]
        return [repo_dir] if repo_dir.is_dir() else []
    return [entry for entry in sorted(apps_dir.iterdir()) if entry.is_dir()]


def _repo_matches(repo_key: str, target: str | None) -> bool:
    return target is None or repo_key == target or repo_key.rsplit("/", 1)[-1] == target.rsplit("/", 1)[-1]


def prs_from_heads(
    open_pr_heads: Mapping[Any, Any], merged_pr_heads: Mapping[str, Iterable[str]], target_repo: str | None
) -> list[dict]:
    prs: list[dict] = []
    for key, value in open_pr_heads.items():
        if isinstance(key, tuple) and len(key) == 2 and isinstance(key[0], str) and isinstance(value, str):
            if _repo_matches(key[0], target_repo):
                prs.append({"number": int(key[1]), "headRefName": value, "state": "OPEN"})
        elif isinstance(key, str) and isinstance(value, Mapping) and _repo_matches(key, target_repo):
            prs.extend({"number": int(num), "headRefName": str(head), "state": "OPEN"} for num, head in value.items())
    for repo, heads in merged_pr_heads.items():
        if _repo_matches(repo, target_repo):
            prs.extend({"number": 0, "headRefName": str(head), "state": "MERGED"} for head in heads)
    return prs


def disk_parked_holders(
    root: Path,
    target_repo_name: str | None,
    exclude_slugs: Iterable[str],
    prs: list[dict],
    flow_holdings_fn: Callable[[Path], tuple[str, set[str]]],
    is_finished_fn: Callable[[str, list[dict]], bool],
    is_superseded_fn: Callable[[Path, str, list[dict], set[int]], bool],
) -> tuple[list[tuple[str, str, set[str]]], dict[str, str] | None]:
    excluded = {slug for slug in exclude_slugs if slug}
    found: list[tuple[str, str, set[str]]] = []
    heads: list[dict[str, str]] = []
    for repo_dir in repo_dirs_for_root(root, target_repo_name):
        for worktree in sorted(repo_dir.glob("flow-*")):
            if not worktree.is_dir():
                continue
            slug = worktree.name.removeprefix("flow-")
            if slug in excluded or is_finished_fn(slug, prs) or is_superseded_fn(worktree, slug, prs, set()):
                continue
            source, files = flow_holdings_fn(worktree)
            if files:
                found.append((slug, source, files))
        head = oldest_unblocked_chain_head(repo_dir, prs, exclude_slugs=excluded, is_finished_fn=is_finished_fn)
        if head is not None:
            heads.append(head)
    oldest_head = min(heads, key=lambda item: (item["blocked_since"], item["slug"])) if heads else None
    return found, oldest_head


def _state_matches_blocker(state: Mapping[str, Any], needle: str, pr_token: int | None) -> bool:
    if pr_token is not None and pr_token in (state.get("blocking_prs") or []):
        return True
    haystack = " ".join(
        str(part)
        for part in (
            state.get("status") or "",
            state.get("next_action") or "",
            *(state.get("blocking_flows") or []),
            *(state.get("problems") or []),
        )
    ).lower()
    return needle in haystack


def _checkpoint_matches_blocker(data: Mapping[str, Any], needle: str, pr_token: int | None) -> bool:
    admission = data.get("admission")
    blockers = admission.get("blocked_by") if isinstance(admission, dict) else []
    if pr_token is not None and isinstance(blockers, list):
        for item in blockers:
            if isinstance(item, dict) and item.get("number") == pr_token:
                return True
    haystack = json.dumps({"status": data.get("status"), "admission": admission}, sort_keys=True).lower()
    return needle in haystack


def _collect_state_matches(root: Path, needle: str, pr_token: int | None, matches: dict[str, dict[str, Any]]) -> None:
    state_dir = root / ".subagent"
    if not state_dir.is_dir():
        return
    for path in sorted(state_dir.glob("flow_*_state.json")):
        state = read_json_dict(path)
        if state is None or state.get("status") not in {"parked", "parked_quota", "parked_outage"}:
            continue
        if not _state_matches_blocker(state, needle, pr_token):
            continue
        slug = str(state.get("slug") or path.name.removeprefix("flow_").removesuffix("_state.json"))
        matches[slug] = {
            "slug": slug,
            "status": state.get("status"),
            "blocking_prs": state.get("blocking_prs") or [],
            "blocking_flows": state.get("blocking_flows") or [],
            "worktree": state.get("worktree"),
            "next_action": state.get("next_action"),
        }


def _collect_checkpoint_matches(
    root: Path, needle: str, pr_token: int | None, matches: dict[str, dict[str, Any]]
) -> None:
    for repo_dir in repo_dirs_for_root(root, None):
        for worktree in sorted(repo_dir.glob("flow-*")):
            for cp in checkpoint_files(worktree):
                data = read_json_dict(cp)
                if data is None or not is_parked_checkpoint(data):
                    continue
                if not _checkpoint_matches_blocker(data, needle, pr_token):
                    continue
                slug = worktree.name.removeprefix("flow-")
                entry = matches.setdefault(slug, {"slug": slug, "status": data.get("status") or "parked"})
                entry.setdefault("worktree", str(worktree))
                entry["checkpoint"] = str(cp)


def parked_flows_on_blocker(root: Path, query: str) -> list[dict[str, Any]]:
    needle = query.strip().lower()
    if not needle:
        return []
    pr_match = re.fullmatch(r"#?(\d+)", needle)
    pr_token = int(pr_match.group(1)) if pr_match else None
    matches: dict[str, dict[str, Any]] = {}
    _collect_state_matches(root, needle, pr_token, matches)
    _collect_checkpoint_matches(root, needle, pr_token, matches)
    return [matches[key] for key in sorted(matches)]


def _cli(argv: list[str] | None = None) -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Query parked flows by blocker.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--parked-on", required=True, help="PR number (#N / N), flow slug, or cause substring.")
    args = parser.parse_args(argv)
    results = parked_flows_on_blocker(args.root.resolve(), args.parked_on)
    print(json.dumps(results, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(_cli())
