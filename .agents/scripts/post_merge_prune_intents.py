from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import clean_workspace
from cleanup_backup import backup_stamp, bundle_refs, save_worktree
from harness_shell import git

INTENT_SEGMENT = re.compile(r"^I-(\d+)-([^/]+)$")
ATTEMPT_SUFFIX = re.compile(r"-v\d+$")
SUPERSEDES_MARK = re.compile(r"[Ss]upersedes #(\d+)")
FINISHED_PR_STATES = {"MERGED", "CLOSED"}
GITHUB_REMOTE = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?$")


@dataclass
class Intent:
    prefix: str
    timestamp: int
    slug: str
    superseded_attempt: bool
    local: list[str] = field(default_factory=list)
    remote: list[str] = field(default_factory=list)
    worktrees: list[Path] = field(default_factory=list)

    @property
    def flow_branch(self) -> str:
        return f"flow-{self.slug}"


class PullSource(Protocol):
    def pull(self, number: int) -> dict[str, Any]: ...

    def open_head_refs(self) -> set[str]: ...


class GhCli:
    def __init__(self, gh_repo: str) -> None:
        self.gh_repo = gh_repo

    def pull(self, number: int) -> dict[str, Any]:
        out = subprocess.run(
            [
                "gh",
                "pr",
                "view",
                str(number),
                "--repo",
                self.gh_repo,
                "--json",
                "number,state,headRefName,headRefOid,body,comments",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(out.stdout)

    def branch_protected(self, branch: str) -> bool:
        out = subprocess.run(
            ["gh", "api", f"repos/{self.gh_repo}/branches/{branch}", "--jq", ".protected"],
            capture_output=True,
            text=True,
            check=False,
        )
        return out.returncode == 0 and out.stdout.strip() == "true"

    def issue_state(self, number: int) -> str:
        out = subprocess.run(
            ["gh", "issue", "view", str(number), "--repo", self.gh_repo, "--json", "state", "--jq", ".state"],
            capture_output=True,
            text=True,
            check=False,
        )
        return out.stdout.strip() if out.returncode == 0 else ""

    def open_pulls(self) -> list[dict[str, Any]]:
        out = subprocess.run(
            [
                "gh",
                "pr",
                "list",
                "--repo",
                self.gh_repo,
                "--state",
                "open",
                "--limit",
                "500",
                "--json",
                "number,headRefName,body,comments",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(out.stdout)

    def pulls_of_head(self, branch: str) -> list[dict[str, Any]] | None:
        return clean_workspace.pulls_of_head(self.gh_repo, branch)

    def open_head_refs(self) -> set[str]:
        return {str(pull["headRefName"]) for pull in self.open_pulls() if pull.get("headRefName")}

    def close_pull(self, number: int, comment: str) -> None:
        subprocess.run(
            ["gh", "pr", "close", str(number), "--repo", self.gh_repo, "--comment", comment],
            capture_output=True,
            text=True,
            check=True,
        )

    def close(self, number: int, comment: str) -> None:
        self.close_pull(number, comment)


def git_lines(repo: Path | str, *args: str) -> list[str]:
    return [line for line in git(repo, *args, check=True).stdout.splitlines() if line.strip()]


def common_dir(repo: Path | str) -> Path:
    path = Path(git(repo, "rev-parse", "--git-common-dir", check=True).stdout.strip())
    return path if path.is_absolute() else (Path(repo) / path).resolve()


def gh_repo_of(repo: Path | str) -> str:
    url = git(repo, "remote", "get-url", "origin", check=True).stdout.strip()
    match = GITHUB_REMOTE.search(url)
    if not match:
        raise SystemExit(f"post_merge_prune: origin {url!r} is not a GitHub remote; pass --gh-repo")
    return match.group(1)


def local_branches(repo: Path | str) -> list[str]:
    return git_lines(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/")


def origin_branches(repo: Path | str) -> list[str]:
    return [
        line.split("\t", 1)[1].removeprefix("refs/heads/") for line in git_lines(repo, "ls-remote", "--heads", "origin")
    ]


def worktrees(repo: Path | str) -> list[tuple[Path, str]]:
    entries: list[dict[str, str]] = []
    current: dict[str, str] = {}
    for line in git(repo, "worktree", "list", "--porcelain", check=True).stdout.splitlines() + [""]:
        if not line:
            if current.get("worktree"):
                entries.append(current)
            current = {}
            continue
        key, _, value = line.partition(" ")
        current[key] = value
    return [
        (Path(entry["worktree"]), entry.get("branch", "").removeprefix("refs/heads/"))
        for entry in entries
        if "bare" not in entry
    ]


def intent_segment(branch: str) -> str | None:
    return branch.split("/", 1)[0] + "/" if "/" in branch else None


def base_slug(slug: str) -> str:
    return ATTEMPT_SUFFIX.sub("", slug)


def intent_prefix_of_pull(github: PullSource, number: int) -> str | None:
    head = str(github.pull(number).get("headRefName") or "")
    return intent_segment(head)


def gather_intents(repo: Path | str, merged_prefix: str, extra_prefixes: Sequence[str] = ()) -> list[Intent]:
    merged = INTENT_SEGMENT.match(merged_prefix.rstrip("/"))
    if merged is None:
        raise ValueError(f"{merged_prefix!r} is not a flow intent prefix")
    merged_ts, merged_slug = int(merged.group(1)), merged.group(2)
    extra = frozenset(extra_prefixes)
    locals_, remotes = local_branches(repo), origin_branches(repo)
    intents: dict[str, Intent] = {}
    for branch in {*locals_, *remotes}:
        intent = _related_intent(branch, merged_prefix, merged_ts, merged_slug, extra)
        if intent is not None:
            intents.setdefault(intent.prefix, intent)
    for intent in intents.values():
        _attach_branches_and_worktrees(repo, intent, locals_, remotes)
    return sorted(intents.values(), key=lambda intent: intent.timestamp)


def _related_intent(
    branch: str, merged_prefix: str, merged_ts: int, merged_slug: str, extra_prefixes: frozenset[str] = frozenset()
) -> Intent | None:
    prefix = intent_segment(branch)
    match = INTENT_SEGMENT.match(prefix.rstrip("/")) if prefix else None
    if prefix is None or match is None:
        return None
    timestamp, slug = int(match.group(1)), match.group(2)
    is_merged = prefix == merged_prefix
    # why: a renamed -v2 attempt drops slug words, so an explicit supersedes marker names its intent prefix
    is_earlier_attempt = (base_slug(slug) == base_slug(merged_slug) and timestamp < merged_ts) or (
        prefix.rstrip("/") in extra_prefixes
    )
    if not (is_merged or is_earlier_attempt):
        return None
    return Intent(prefix, timestamp, slug, not is_merged)


def _attach_branches_and_worktrees(repo: Path | str, intent: Intent, locals_: list[str], remotes: list[str]) -> None:
    intent.local = sorted(b for b in locals_ if b.startswith(intent.prefix))
    intent.remote = sorted(b for b in remotes if b.startswith(intent.prefix))
    intent.worktrees = [
        path
        for path, branch in worktrees(repo)
        if path.name != "main"
        and (branch.startswith(intent.prefix) or path.name == intent.flow_branch)
        and path.resolve() != Path(repo).resolve()
    ]


def _is_locked(place: Path) -> bool:
    mark = git(place, "rev-parse", "--path-format=absolute", "--git-path", "locked", check=False)
    return mark.returncode == 0 and Path(mark.stdout.strip()).exists()


def local_refusal(repo: Path | str, intent: Intent, processes: list[str]) -> str | None:
    slugs = clean_workspace._expand_slugs({intent.slug})
    lock_dir = common_dir(repo)
    places = intent.worktrees or [lock_dir / intent.flow_branch]
    if any(clean_workspace._has_held_run_lock(lock_dir, place, slugs) for place in places):
        return "live run lock"
    for command in processes:
        if "post_merge_prune.py" in command:
            continue
        if any(clean_workspace._names_slug_in_flow_command(command, slug) for slug in slugs) or any(
            clean_workspace._names_worktree_in_command(command, place) for place in intent.worktrees
        ):
            return f"live process: {command}"
    for place in intent.worktrees:
        if _is_locked(place):
            return f"locked worktree {place}"
        if clean_workspace._has_active_or_parked_checkpoint(place, pr_state="MERGED"):
            return f"parked or active checkpoint in {place}"
    return None


def refusal(repo: Path | str, intent: Intent, open_heads: set[str], processes: list[str]) -> str | None:
    reason = local_refusal(repo, intent, processes)
    if reason is not None:
        return reason
    open_refs = sorted(ref for ref in open_heads if ref.startswith(intent.prefix))
    if open_refs:
        return f"open pull request on {open_refs[0]}"
    return None


def backup(repo: Path | str, intent: Intent, backup_dir: Path, baseline_dir: Path) -> Path | None:
    stamp = backup_stamp()
    flow_local = {intent.flow_branch} & set(local_branches(repo))
    flow_remote = {intent.flow_branch} & set(origin_branches(repo))
    refs = [f"refs/heads/{branch}" for branch in [*intent.local, *flow_local]]
    refs += [f"refs/remotes/origin/{branch}" for branch in [*intent.remote, *flow_remote]]
    bundle = bundle_refs(repo, refs, backup_dir / f"{intent.slug}-{intent.timestamp}-{stamp}.bundle")
    for place in intent.worktrees:
        save_worktree(place, backup_dir, baseline_dir, stamp)
    return bundle


def _resolve_ref(repo: Path | str, *candidates: str) -> str | None:
    for ref in candidates:
        res = git(repo, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False)
        if res.returncode == 0 and res.stdout.strip():
            return ref
    return None


def _has_missing_calibration(repo: Path | str, branch_ref: str, main_ref: str) -> bool:
    ahead = git(repo, "rev-list", "--count", f"{main_ref}..{branch_ref}", check=False)
    if ahead.returncode != 0 or not ahead.stdout.strip().isdigit() or int(ahead.stdout.strip()) == 0:
        return False
    tree = git(repo, "ls-tree", "-r", "--name-only", branch_ref, "--", "plans/", check=False)
    if tree.returncode != 0:
        return False
    cal_files = [path for path in tree.stdout.splitlines() if path.strip().endswith("_calibration.md")]
    return any(git(repo, "cat-file", "-e", f"{main_ref}:{path}", check=False).returncode != 0 for path in cal_files)


def unmerged_calibrated_branches(repo: Path | str, intent: Intent) -> set[str]:
    if intent.superseded_attempt:
        return set()
    main_ref = _resolve_ref(repo, "refs/remotes/origin/main", "refs/heads/main")
    if not main_ref:
        return set()
    preserved = set()
    for branch in sorted({*intent.local, *intent.remote}):
        if not branch.endswith("/calibrated"):
            continue
        refs = []
        if branch in intent.local:
            ref = _resolve_ref(repo, f"refs/heads/{branch}")
            if ref:
                refs.append(ref)
        if branch in intent.remote:
            ref = _resolve_ref(repo, f"refs/remotes/origin/{branch}")
            if ref:
                refs.append(ref)
        if any(_has_missing_calibration(repo, ref, main_ref) for ref in refs):
            preserved.add(branch)
    return preserved


def merged_prefix_for_pull(pull: dict[str, Any], number: int) -> tuple[str | None, str | None]:
    if pull["state"] not in FINISHED_PR_STATES:
        return None, f"PR #{number} is {pull['state']}, not MERGED/CLOSED"
    prefix = intent_segment(pull["headRefName"])
    if not prefix or not INTENT_SEGMENT.match(prefix.rstrip("/")):
        return None, f"PR #{number} head {pull['headRefName']!r} is not a flow intent branch"
    return prefix, None


def merged_prefix(github: PullSource, number: int) -> tuple[str | None, str | None]:
    return merged_prefix_for_pull(github.pull(number), number)
