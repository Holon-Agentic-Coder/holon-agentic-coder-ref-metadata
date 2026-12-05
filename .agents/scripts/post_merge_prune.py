#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / ".agents" / "skills" / "clean_workspace" / "scripts"))

import clean_workspace  # noqa: E402
import harness_root_guard  # noqa: E402

DEFAULT_BACKUP_DIR = ROOT / "todo" / "stale-worktree-backups"
APPS = ROOT / "apps"
KNOWN_REPOS = ("holon-agentic-coder", "holon-coherence")
INTENT_SEGMENT = re.compile(r"^I-(\d+)-([^/]+)$")
ATTEMPT_SUFFIX = re.compile(r"-v\d+$")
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
    def flow_branch(self):
        return f"flow-{self.slug}"


class GhCli:
    def __init__(self, gh_repo):
        self.gh_repo = gh_repo

    def pull(self, number):
        out = subprocess.run(
            ["gh", "pr", "view", str(number), "--repo", self.gh_repo, "--json", "state,headRefName"],
            capture_output=True,
            text=True,
            check=True,
        )
        return json.loads(out.stdout)

    def open_head_refs(self):
        out = subprocess.run(
            ["gh", "pr", "list", "--repo", self.gh_repo, "--state", "open", "--limit", "500", "--json", "headRefName"],
            capture_output=True,
            text=True,
            check=True,
        )
        return {pull["headRefName"] for pull in json.loads(out.stdout)}


def git(repo, *args, check=True):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=check)


def git_lines(repo, *args):
    return [line for line in git(repo, *args).stdout.splitlines() if line.strip()]


def common_dir(repo):
    path = Path(git(repo, "rev-parse", "--git-common-dir").stdout.strip())
    return path if path.is_absolute() else (Path(repo) / path).resolve()


def gh_repo_of(repo):
    url = git(repo, "remote", "get-url", "origin").stdout.strip()
    match = GITHUB_REMOTE.search(url)
    if not match:
        raise SystemExit(f"post_merge_prune: origin {url!r} is not a GitHub remote; pass --gh-repo")
    return match.group(1)


def local_branches(repo):
    return git_lines(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads/")


def origin_branches(repo):
    return [
        line.split("\t", 1)[1].removeprefix("refs/heads/") for line in git_lines(repo, "ls-remote", "--heads", "origin")
    ]


def worktrees(repo):
    entries, current = [], {}
    for line in git(repo, "worktree", "list", "--porcelain").stdout.splitlines() + [""]:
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


def intent_segment(branch):
    return branch.split("/", 1)[0] + "/" if "/" in branch else None


def base_slug(slug):
    return ATTEMPT_SUFFIX.sub("", slug)


def gather_intents(repo, merged_prefix):
    merged = INTENT_SEGMENT.match(merged_prefix.rstrip("/"))
    merged_ts, merged_slug = int(merged.group(1)), merged.group(2)
    locals_, remotes = local_branches(repo), origin_branches(repo)
    intents = {}
    for branch in {*locals_, *remotes}:
        prefix = intent_segment(branch)
        match = prefix and INTENT_SEGMENT.match(prefix.rstrip("/"))
        if not match:
            continue
        timestamp, slug = int(match.group(1)), match.group(2)
        is_merged = prefix == merged_prefix
        is_earlier_attempt = base_slug(slug) == base_slug(merged_slug) and timestamp < merged_ts
        if is_merged or is_earlier_attempt:
            intents.setdefault(prefix, Intent(prefix, timestamp, slug, not is_merged))
    for intent in intents.values():
        intent.local = sorted(b for b in locals_ if b.startswith(intent.prefix))
        intent.remote = sorted(b for b in remotes if b.startswith(intent.prefix))
        intent.worktrees = [
            path
            for path, branch in worktrees(repo)
            if path.name != "main"
            and (branch.startswith(intent.prefix) or path.name == intent.flow_branch)
            and path.resolve() != Path(repo).resolve()
        ]
    return sorted(intents.values(), key=lambda intent: intent.timestamp)


def refusal(repo, intent, open_heads, processes):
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
        if clean_workspace._has_active_or_parked_checkpoint(place, pr_state="MERGED"):
            return f"parked or active checkpoint in {place}"
    open_refs = sorted(ref for ref in open_heads if ref.startswith(intent.prefix))
    if open_refs:
        return f"open pull request on {open_refs[0]}"
    return None


def backup(repo, intent, backup_dir):
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    bundle = backup_dir / f"{intent.slug}-{intent.timestamp}-{stamp}.bundle"
    refs = [f"refs/heads/{b}" for b in intent.local] + [
        f"refs/remotes/origin/{b}" for b in intent.remote if b not in intent.local
    ]
    git(repo, "bundle", "create", str(bundle), *refs)
    for place in intent.worktrees:
        patch = git(place, "diff", "HEAD", check=False).stdout
        untracked = git(place, "ls-files", "--others", "--exclude-standard", check=False).stdout
        if patch or untracked:
            (backup_dir / f"{intent.slug}-{place.name}-{stamp}.patch").write_text(patch + untracked)
    return bundle


def delete_local_branches(repo, branches):
    if branches:
        git(repo, "branch", "-D", *branches, check=False)


def delete_origin_branches(repo, branches):
    if branches:
        git(repo, "push", "origin", "--delete", *branches, check=False)


def prune_intent(repo, intent, backup_dir):
    if intent.superseded_attempt:
        print(f"backed up {intent.prefix} to {backup(repo, intent, backup_dir)}")
    for place in intent.worktrees:
        git(repo, "worktree", "remove", "--force", str(place), check=False)
    flow_local = [intent.flow_branch] if intent.flow_branch in local_branches(repo) else []
    delete_local_branches(repo, intent.local + flow_local)
    flow_remote = [intent.flow_branch] if intent.flow_branch in origin_branches(repo) else []
    delete_origin_branches(repo, intent.remote + flow_remote)


def remaining(repo, intents):
    git(repo, "worktree", "prune", check=False)
    git(repo, "fetch", "origin", "--prune", check=False)
    locals_, remotes = local_branches(repo), origin_branches(repo)
    left = []
    for intent in intents:
        names = (intent.prefix, intent.flow_branch)
        left += [b for b in locals_ if b.startswith(intent.prefix) or b == intent.flow_branch]
        left += [f"origin/{b}" for b in remotes if b.startswith(names[0]) or b == names[1]]
        left += [f"worktree {place}" for place in intent.worktrees if place.exists()]
    return left


def merged_prefix(github, number):
    pull = github.pull(number)
    if pull["state"] not in FINISHED_PR_STATES:
        return None, f"PR #{number} is {pull['state']}, not MERGED/CLOSED"
    prefix = intent_segment(pull["headRefName"])
    if not prefix or not INTENT_SEGMENT.match(prefix.rstrip("/")):
        return None, f"PR #{number} head {pull['headRefName']!r} is not a flow intent branch"
    return prefix, None


def is_git_directory(path):
    return Path(path).is_dir() and git(path, "rev-parse", "--git-dir", check=False).returncode == 0


def resolve_repo(raw):
    if is_git_directory(raw):
        return raw
    if str(raw) in KNOWN_REPOS and is_git_directory(APPS / str(raw)):
        return APPS / str(raw)
    return None


def build_parser():
    parser = argparse.ArgumentParser(prog="post_merge_prune.py")
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--pr", dest="prs", type=int, action="append", required=True)
    parser.add_argument("--gh-repo")
    parser.add_argument("--backup-dir", type=Path, default=DEFAULT_BACKUP_DIR)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--harness-root", type=Path, default=ROOT)
    parser.add_argument("--todo-recent-hours", type=float, default=clean_workspace.DEFAULT_TODO_RECENT_HOURS)
    return parser


def clean_transients(args, pr_states, slugs, processes, sweep):
    root, dry_run, hours = args.harness_root, args.dry_run, args.todo_recent_hours
    flow_removed, flow_kept = clean_workspace.clean_flow_todo_files(root, slugs, dry_run, hours, commands=processes)
    swept = clean_workspace.clean_todo_files(root, dry_run, hours, commands=processes)[0] if sweep else []
    subagent_kept = []
    subagent_removed = clean_workspace.clean_subagent_files(
        root,
        dry_run,
        lambda gh_repo, number: pr_states.get((gh_repo.rsplit("/", 1)[-1], number)),
        archive=True,
        recent_hours=hours,
        scope=clean_workspace.SubagentScope(only_prs=frozenset(pr_states), only_slugs=frozenset(slugs)),
        kept=subagent_kept,
        commands=processes,
    )
    subagent_removed += clean_workspace.prune_archived_subagent_bundles(root, dry_run)
    report = [f"TODO REMOVED: {name}" for name in flow_removed + swept]
    report += [f"TODO KEPT: {name}" for name in flow_kept]
    report += [f"SUBAGENT REMOVED: {name}" for name in subagent_removed]
    report += [f"SUBAGENT KEPT: {name}" for name in subagent_kept]
    if not flow_removed + swept:
        report.append("TODO REMOVED: nothing")
    for line in report:
        print(line)
    return not any("could not remove" in line for line in report)


def main(argv=None, github=None, processes=None):
    args = build_parser().parse_args(argv)
    repo = resolve_repo(args.repo)
    if repo is None:
        print(
            f"post_merge_prune: --repo {args.repo} is not a git directory; pass apps/<repo> "
            f"(apps/{' or apps/'.join(KNOWN_REPOS)})",
            file=sys.stderr,
        )
        return 2
    refusals = [
        harness_root_guard.real_workspace_refusal("post_merge_prune", label, path)
        for label, path in (("--harness-root", args.harness_root), ("--backup-dir", args.backup_dir))
    ]
    if any(refusals):
        print("\n".join(refusal for refusal in refusals if refusal), file=sys.stderr)
        return 2
    github = github or GhCli(args.gh_repo or gh_repo_of(repo))
    processes = clean_workspace._list_process_commands() if processes is None else processes
    git(repo, "fetch", "origin", "--prune", check=False)
    open_heads = github.open_head_refs()
    failed = False
    targets = []
    repo_key = (args.gh_repo or getattr(github, "gh_repo", None) or Path(repo).resolve().name).rsplit("/", 1)[-1]
    pr_states, cleared_slugs = {}, set()
    for number in args.prs:
        prefix, problem = merged_prefix(github, number)
        if problem:
            print(f"REFUSED: {problem}")
            failed = True
            continue
        intents = gather_intents(repo, prefix)
        reasons = [refusal(repo, intent, open_heads, processes) for intent in intents]
        if not any(reasons):
            pr_states[(repo_key, str(number))] = github.pull(number)["state"]
            cleared_slugs.update(intent.slug for intent in intents)
        for intent, reason in zip(intents, reasons, strict=True):
            targets.append(intent)
            if reason:
                print(f"REFUSED: {intent.prefix} (PR #{number}): {reason}")
                failed = True
            elif args.dry_run:
                kind = "earlier attempt" if intent.superseded_attempt else "merged intent"
                print(f"would delete {kind} {intent.prefix}: local={intent.local} origin={intent.remote}")
                print(f"would remove worktrees {[str(place) for place in intent.worktrees]}")
            else:
                prune_intent(repo, intent, args.backup_dir)
    transients_clean = clean_transients(args, pr_states, cleared_slugs, processes, sweep=not failed)
    if args.dry_run:
        print(f"DRY RUN: {len(targets)} intent(s) matched; nothing deleted")
        return 1 if failed or not transients_clean else 0
    left = remaining(repo, targets)
    for item in left:
        print(f"REMAINING: {item}")
    if left or failed or not transients_clean:
        print("POST-MERGE PRUNE FAILED: a merged intent's branches or files remain; do not report the post-merge done")
        return 1
    print(f"PRUNED CLEAN: {len(targets)} intent(s) gone locally and on origin")
    return 0


if __name__ == "__main__":
    sys.exit(main())
