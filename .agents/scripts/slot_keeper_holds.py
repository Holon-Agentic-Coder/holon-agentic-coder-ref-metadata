from __future__ import annotations

import fnmatch
import json
import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

import issue_ref
from flow_targeted_tests import keeper_constraint_hold, targeted_test_flags
from harness_shell import git
from launch_readiness_holders import _is_superseded_flow, finished, flow_holdings
from launch_readiness_parked import disk_parked_for_repo, excluded_slugs_with_live
from slot_keeper_queue import (
    CLOSED_ISSUE_STATES,
    FLOW_SCRIPT_PATH,
    STAMP_FORMAT,
    TOUCH_SET_HEADING,
    Entry,
    Environment,
    Holder,
    MergedPrHeads,
    OpenPrFiles,
    OpenPrHeads,
    default_model,
    stamp,
)

GITHUB_ORIGIN_RE = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
FLOW_REF_RE = re.compile(r"^I-\d+-([^/]+?)(?:/|$)")


def scope_of(intent_path: Path) -> list[str]:
    return list(json.loads(intent_path.read_text()).get("scope", []))


def slug_of(intent_path: Path) -> str:
    return str(json.loads(intent_path.read_text()).get("slug", intent_path.stem))


def _epoch_ts(epoch: Path) -> int:
    try:
        return int(epoch.name[2:].split("-", 1)[0])
    except ValueError:
        return -1


def current_epoch_dir(plans: Path, slug: str) -> Path | None:
    epochs = [d for d in plans.glob("I-*") if d.is_dir() and d.name.endswith(f"-{slug}")]
    return max(epochs, key=_epoch_ts, default=None)


def plan_touch_set(root: Path, slug: str) -> set[str]:
    files: set[str] = set()
    for plans in root.glob(f"apps/*/flow-{slug}/plans"):
        epoch = current_epoch_dir(plans, slug)
        if epoch is None:
            continue
        for plan in epoch.glob("P-*.md"):
            if plan.name.endswith("_calibration.md"):
                continue
            files |= touch_set_in_plan(plan.read_text())
    return files


def touch_set_in_plan(text: str) -> set[str]:
    section = text.split(TOUCH_SET_HEADING, 1)
    if len(section) < 2:
        return set()
    body = re.split(r"^## ", section[1], maxsplit=1, flags=re.MULTILINE)[0]
    return set(re.findall(r"^\s*[-*]\s+`([^`]+)`", body, flags=re.MULTILINE))


def flow_files(root: Path, intent_path: Path) -> set[str]:
    resolved = intent_path if intent_path.is_absolute() else root / intent_path
    if not resolved.exists():
        return set()
    return set(scope_of(resolved)) | plan_touch_set(root, slug_of(resolved))


def paths_overlap(first: str, second: str) -> bool:
    return first == second or fnmatch.fnmatch(first, second) or fnmatch.fnmatch(second, first)


def first_overlap(files: Iterable[str], holders: Iterable[Holder]) -> tuple[str, str] | None:
    for holder in holders:
        for held in sorted(holder.files):
            for mine in sorted(files):
                if paths_overlap(mine, held):
                    return mine, holder.label
    return None


def intent_failure(root: Path, entry: Entry) -> str | None:
    path = Path(entry.intent_path)
    resolved = path if path.is_absolute() else root / path
    if not resolved.exists():
        return "check:intent-missing"
    try:
        scope = scope_of(resolved)
    except (json.JSONDecodeError, OSError):
        return "check:intent-unreadable"
    if not scope:
        return "check:scope-empty"
    if any(item.endswith("/") for item in scope):
        return "check:scope-has-directory"
    if entry.kind == "resume" and not (entry.checkpoint and (root / entry.checkpoint).exists()):
        return "check:checkpoint-missing"
    return keeper_constraint_hold(entry.issue, entry.kind == "resume", resolved)


def open_blocker(root: Path, entry: Entry) -> str | None:
    for issue in entry.blocked_by:
        status = issue_state(issue)
        if status not in CLOSED_ISSUE_STATES:
            return issue
    return None


def issue_state(issue: str) -> str | None:
    return issue_ref.gh_issue_state(issue)


def flow_argv(environment: Environment, entry: Entry, own_pr: int | None = None, model: str | None = None) -> list[str]:
    resolved_model = model or environment.model or default_model(environment.agent)
    argv = [
        "uv",
        "run",
        "python",
        FLOW_SCRIPT_PATH,
        entry.intent_path,
        "--target-worktree",
        entry.target_worktree,
        "--agent",
        environment.agent,
        "--model",
        resolved_model,
        "--no-wait-on-overlap",
        *targeted_test_flags(lambda message: print(f"{entry.issue}: {message}", file=sys.stderr)),
    ]
    argv = [*argv, "--checkpoint", str(entry.checkpoint)] if entry.kind == "resume" else [*argv, "--issue", entry.issue]
    resolved_own = entry.own_pr if entry.own_pr is not None else own_pr
    return [*argv, "--supersedes", str(resolved_own)] if resolved_own is not None else argv


def flow_log_path(environment: Environment, entry: Entry) -> Path:
    intent = Path(entry.intent_path)
    resolved = intent if intent.is_absolute() else environment.root / intent
    slug = slug_of(resolved) if resolved.exists() else entry.issue
    return environment.root / "todo" / f"flow-{slug}.log"


def parked_holders(environment: Environment, entries: list[Entry], live_keys: set[str]) -> list[tuple[Entry, Holder]]:
    return [
        (entry, Holder(f"parked:{entry.issue}", frozenset(flow_files(environment.root, Path(entry.intent_path)))))
        for entry in entries
        if entry.kind == "resume" and entry.intent_path not in live_keys
    ]


def live_holders(environment: Environment, keys: set[str]) -> list[Holder]:
    return [
        Holder(f"live:{Path(key).stem}", frozenset(flow_files(environment.root, Path(key)))) for key in sorted(keys)
    ]


def disk_parked_holders(
    environment: Environment, entry: Entry, live_keys: set[str], pr_heads: OpenPrHeads, merged_heads: MergedPrHeads
) -> tuple[list[Holder], str | None]:
    excluded = excluded_slugs_with_live(environment.root, entry_slug(environment.root, entry), live_keys, slug_of)
    found, chain_head = disk_parked_for_repo(
        environment.root,
        target_repo_name(entry.target_worktree),
        excluded,
        pr_heads,
        merged_heads,
        target_repo(entry, environment.root),
        flow_holdings,
        finished,
        _is_superseded_flow,
    )
    return [Holder(f"disk-parked:{slug} ({src})", frozenset(files)) for slug, src, files in found], chain_head


def target_repo_name(target_worktree: str) -> str | None:
    parts = Path(target_worktree).parts
    if "apps" in parts:
        idx = parts.index("apps")
        if idx + 1 < len(parts):
            return parts[idx + 1]
    return None


def target_repo(entry: Entry, root: Path | None = None) -> str | None:
    if (name := target_repo_name(entry.target_worktree)) is not None:
        return name
    if root is None:
        return None
    worktree = Path(entry.target_worktree)
    resolved = worktree if worktree.is_absolute() else root / worktree
    if not resolved.is_dir():
        return None
    remote = git(resolved, "remote", "get-url", "origin")
    match = GITHUB_ORIGIN_RE.search(remote.stdout.strip()) if remote.returncode == 0 else None
    return match.group(1) if match else None


def repo_matches(repo_key: str, target: str | None) -> bool:
    if target is None:
        return True
    return repo_key == target or repo_key.rsplit("/", 1)[-1] == target.rsplit("/", 1)[-1]


def _repo_pr_holders(prs: Mapping[int, Sequence[str]], excluded: set[int]) -> list[Holder]:
    return [Holder(f"pr:{number}", frozenset(files)) for number, files in prs.items() if number not in excluded]


def pull_request_holders(
    pr_files: OpenPrFiles,
    entry: Entry,
    own_prs: Iterable[int] = (),
    root: Path | None = None,
) -> list[Holder]:
    target = target_repo(entry, root)
    excluded = set(own_prs) | ({entry.own_pr} if entry.own_pr is not None else set())
    holders: list[Holder] = []
    legacy: dict[int, Sequence[str]] = {}
    for key, value in pr_files.items():
        if isinstance(key, int) and not isinstance(value, Mapping):
            legacy[key] = value
        elif isinstance(key, tuple) and len(key) == 2 and not isinstance(value, Mapping):
            if repo_matches(key[0], target) and key[1] not in excluded:
                holders.append(Holder(f"pr:{key[1]}", frozenset(value)))
        elif isinstance(key, str) and isinstance(value, Mapping) and repo_matches(key, target):
            holders.extend(_repo_pr_holders(value, excluded))
    if legacy:
        holders.extend(_repo_pr_holders(legacy, excluded))
    return holders


def entry_slug(root: Path, entry: Entry) -> str:
    intent = Path(entry.intent_path)
    resolved = intent if intent.is_absolute() else root / intent
    if resolved.is_file():
        try:
            return str(json.loads(resolved.read_text()).get("slug", resolved.stem))
        except (OSError, ValueError):
            return intent.stem.removeprefix("intent-")
    return intent.stem.removeprefix("intent-")


def branch_matches_slug(ref: str, slug: str) -> bool:
    if not slug:
        return False
    match = FLOW_REF_RE.match(ref)
    if match:
        return match.group(1) == slug
    return re.search(rf"(^|[-/]){re.escape(slug)}($|/)", ref) is not None


def matching_own_prs(entry: Entry, slug: str, pr_heads: OpenPrHeads, root: Path) -> tuple[int, ...]:
    target = target_repo(entry, root)
    own: set[int] = {entry.own_pr} if entry.own_pr is not None else set()
    for key, value in pr_heads.items():
        if isinstance(key, tuple) and len(key) == 2 and isinstance(value, str):
            if repo_matches(key[0], target) and branch_matches_slug(value, slug):
                own.add(key[1])
        elif isinstance(key, str) and isinstance(value, Mapping) and repo_matches(key, target):
            own.update(number for number, head in value.items() if branch_matches_slug(head, slug))
    return tuple(sorted(own))


def origin_main_has_slug(root: Path, entry: Entry, slug: str) -> bool:
    worktree = Path(entry.target_worktree)
    resolved = worktree if worktree.is_absolute() else root / worktree
    if not resolved.is_dir() or not slug:
        return False
    if git(resolved, "rev-parse", "--verify", "-q", "origin/main").returncode != 0:
        return False
    listed = git(resolved, "ls-tree", "--name-only", "origin/main", "intents/", "plans/")
    if listed.returncode != 0:
        return False
    pattern = re.compile(rf"^(?:intents|plans)/I-\d+-{re.escape(slug)}(?:\.jsonl)?$")
    return any(pattern.match(line.strip()) for line in listed.stdout.splitlines())


def fulfilled_reason(root: Path, entry: Entry, merged_heads: MergedPrHeads) -> str | None:
    status = issue_state(entry.issue)
    if status in CLOSED_ISSUE_STATES:
        return f"fulfilled:issue-{status}"
    slug = entry_slug(root, entry)
    target = target_repo(entry, root)
    for repo, heads in merged_heads.items():
        if repo_matches(repo, target) and any(branch_matches_slug(head, slug) for head in heads):
            return "fulfilled:merged-pr"
    return "fulfilled:merged-pr" if origin_main_has_slug(root, entry, slug) else None


def checkpoint_path(root: Path, entry: Entry) -> Path | None:
    if entry.kind != "resume" or not entry.checkpoint:
        return None
    path = Path(entry.checkpoint)
    return path if path.is_absolute() else root / path


def quota_resume_after(root: Path, entry: Entry) -> datetime | None:
    path = checkpoint_path(root, entry)
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict) or data.get("status") != "parked_quota":
        return None
    try:
        return datetime.strptime(str(data.get("resume_after")), STAMP_FORMAT).replace(tzinfo=UTC)
    except ValueError:
        return None


def hold_reason(
    environment: Environment,
    entry: Entry,
    live_keys: set[str],
    launched_count: int,
    reserved: list[Holder],
    pr_holders: list[Holder],
) -> str | None:
    if entry.intent_path in live_keys or entry.checkpoint in live_keys:
        return "already-live"
    resume_after = quota_resume_after(environment.root, entry)
    if resume_after is not None and environment.now() < resume_after:
        return f"parked_quota:until:{stamp(resume_after)}"
    if len(live_keys) + launched_count >= environment.cap:
        return "cap"
    if blocker := open_blocker(environment.root, entry):
        return f"blocked_by:{blocker}"
    if failure := intent_failure(environment.root, entry):
        return failure
    overlap = first_overlap(flow_files(environment.root, Path(entry.intent_path)), [*reserved, *pr_holders])
    return f"overlap:{overlap[0]}:{overlap[1]}" if overlap else None


def ordered(entries: list[Entry]) -> list[Entry]:
    return sorted(entries, key=lambda entry: ("unmet-acceptance" not in entry.labels, entry.kind != "resume"))
