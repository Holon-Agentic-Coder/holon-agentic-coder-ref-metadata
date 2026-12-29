import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path

import clean_workspace
from clean_workspace_common import FINISHED_PR_STATES, format_rel
from clean_workspace_flows import _has_active_or_parked_checkpoint, _is_live_runner, _worktree_slugs
from cleanup_backup import (
    BackupFailed,
    backup_stamp,
    bundle_refs,
    delete_on_origin,
    origin_tips,
    save_records,
    save_worktree,
)
from cleanup_guard import BACKUP_DIRECTORY, CleanupGuard
from project_cards import DEFAULT_OWNER

INTENT_BRANCH = re.compile(r"^I-\d+-[^/]+/")
REGENERATED_DIRECTORIES = frozenset(
    {".holon", ".idea", ".venv", "__pycache__", "node_modules", ".pytest_cache", ".ruff_cache", ".mypy_cache"}
)
REGENERATED_FILES = frozenset({".DS_Store", ".coverage"})
REGENERATED_SUFFIXES = (".iml", ".pyc", ".pyo")
BACKUP_FAILED = "BACKUP FAILED: {name}: {error}; nothing of it is deleted"


@dataclass(frozen=True)
class _CardVerdict:
    keep_reason: str | None
    finished: bool


def _card_verdict(root: Path, gh_repo: str, branch: str, slugs: set[str]) -> _CardVerdict:
    found = clean_workspace.pulls_of_flow(gh_repo, branch, slugs)
    if found is None:
        return _CardVerdict("its pull requests cannot be read", False)
    pulls, same_slug = found
    if any(pull["state"] not in FINISHED_PR_STATES for pull in [*pulls, *same_slug]):
        return _CardVerdict("it has an open pull request", False)
    cards = clean_workspace.cards_of_flow(root, gh_repo, slugs, pulls)
    if not cards and not pulls:
        return _CardVerdict("it names no card and has no pull request", False)
    cards |= clean_workspace.cards_of_flow(root, gh_repo, slugs, same_slug)
    return _CardVerdict(clean_workspace.open_card(cards), True)


def get_merged_intent_trees(gh_repo: str, repo_worktree: Path, root: Path) -> set[str]:
    prefixes = {branch.split("/", 1)[0] for branch in _remote_branches(repo_worktree, ["--list", "origin/I-*"])}
    finished: set[str] = set()
    for prefix in sorted(prefixes):
        verdict = _card_verdict(root, gh_repo, prefix, _worktree_slugs(Path(prefix), f"{prefix}/_"))
        if verdict.keep_reason is None:
            finished.add(prefix)
        else:
            print(f"  • Kept origin/{prefix}: {verdict.keep_reason}")
    return finished


def _remote_branches(repo_worktree: Path, list_args: list[str]) -> list[str]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "branch", "-r", *list_args], cwd=repo_worktree)
    if code != 0 or not stdout:
        return []
    names = [line.strip().removeprefix("origin/") for line in stdout.splitlines()]
    return [name for name in names if name and not name.startswith("HEAD") and name != "main"]


def _delete_remote_branches(
    repo_worktree: Path, label: str, branches: list[str], dry_run: bool, guard: CleanupGuard
) -> list[str]:
    if dry_run:
        return [f"[dry-run] origin/{branch}" for branch in branches]
    target = guard.workspace / BACKUP_DIRECTORY / f"{label.replace('/', '-')}-origin-{backup_stamp()}.bundle"
    tips = origin_tips(repo_worktree, branches)
    try:
        bundle_refs(repo_worktree, [f"refs/remotes/origin/{branch}" for branch in branches], target)
    except BackupFailed as error:
        print(BACKUP_FAILED.format(name=f"origin/{label}", error=error))
        return []
    deleted: list[str] = []
    for branch in branches:
        guard.require_no_live_flow()
        if branch in tips and delete_on_origin(repo_worktree, {branch: tips[branch]}):
            deleted.append(f"origin/{branch}")
    return deleted


def _slugs_held_by_worktrees(repo_worktree: Path) -> set[str] | None:
    code, stdout, _ = clean_workspace.run_cmd(["git", "worktree", "list", "--porcelain"], cwd=repo_worktree)
    if code != 0:
        return None
    held: set[str] = set()
    for block in stdout.split("\n\n"):
        wt_path, branch_ref = _parse_worktree_block(block)
        if wt_path and wt_path != repo_worktree:
            branch = (branch_ref or "").removeprefix("refs/heads/")
            held |= {branch, *_worktree_slugs(wt_path, branch)}
    return held


def clean_remotes(repo_worktree: Path, gh_repo: str, dry_run: bool, root: Path) -> list[str]:
    guard = CleanupGuard(root, repo_worktree)
    deleted: list[str] = []
    # why: a dry run leaves in place the worktrees a real run has removed by now, so it cannot tell which ones were kept
    held = set() if dry_run else _slugs_held_by_worktrees(repo_worktree)
    if held is None:
        print("  • Kept every origin branch: the worktrees cannot be listed")
        return deleted
    for intent in sorted(get_merged_intent_trees(gh_repo, repo_worktree, root)):
        if held & _worktree_slugs(Path(intent), f"{intent}/_"):
            print(f"  • Kept origin/{intent}: its worktree was kept")
            continue
        branches = _remote_branches(repo_worktree, ["--list", f"origin/{intent}/*"])
        deleted += _delete_remote_branches(repo_worktree, intent, branches, dry_run, guard)

    for branch in _remote_branches(repo_worktree, []):
        if INTENT_BRANCH.match(branch) or clean_workspace.get_pr_status(gh_repo, branch) not in FINISHED_PR_STATES:
            continue
        if branch in held:
            print(f"  • Kept origin/{branch}: its worktree was kept")
            continue
        verdict = _card_verdict(root, gh_repo, branch, _worktree_slugs(Path(branch), branch))
        if verdict.keep_reason is not None:
            print(f"  • Kept origin/{branch}: {verdict.keep_reason}")
            continue
        deleted += _delete_remote_branches(repo_worktree, branch, [branch], dry_run, guard)

    if not dry_run and deleted:
        clean_workspace.run_cmd(["git", "fetch", "origin", "--prune"], cwd=repo_worktree)

    return deleted


def _parse_worktree_block(block: str) -> tuple[Path | None, str | None]:
    wt_path: Path | None = None
    branch_ref: str | None = None
    for line in block.splitlines():
        if line.startswith("worktree "):
            wt_path = Path(line.replace("worktree ", "").strip())
        elif line.startswith("branch "):
            branch_ref = line.replace("branch ", "").strip()
    return wt_path, branch_ref


def _has_no_unmerged_work(wt_path: Path, pr_state: str | None) -> bool:
    if pr_state in FINISHED_PR_STATES:
        return True
    a_code, a_out, _ = clean_workspace.run_cmd(["git", "log", "origin/main..HEAD", "--oneline"], cwd=wt_path)
    return a_code == 0 and not a_out.strip()


@dataclass
class _WorktreeSweep:
    bare_dir: Path
    main_worktree: Path
    gh_repo: str
    dry_run: bool
    root: Path
    process_commands: list[str]
    guard: CleanupGuard
    removed_worktrees: list[str] = field(default_factory=list)
    deleted_branches: list[str] = field(default_factory=list)

    def sweep(self, wt_path: Path, branch_name: str) -> None:
        rel_wt = format_rel(wt_path, self.root)
        slugs = _worktree_slugs(wt_path, branch_name)

        if _is_live_runner(self.bare_dir, wt_path, slugs, commands=self.process_commands):
            print(f"⚠️  Skipping live flow worktree: {rel_wt}")
            return

        if not clean_workspace.is_git_clean(wt_path):
            print(f"⚠️  Skipping dirty worktree with uncommitted changes: {rel_wt}")
            return

        verdict = _card_verdict(self.root, self.gh_repo, branch_name, slugs)
        if verdict.keep_reason is not None:
            print(f"⚠️  Keeping {rel_wt}: {verdict.keep_reason}")
            return
        pr_state = clean_workspace.get_pr_status(self.gh_repo, branch_name) or ("CLOSED" if verdict.finished else None)
        if _has_active_or_parked_checkpoint(wt_path, pr_state=pr_state):
            print(f"⚠️  Skipping worktree with active/parked checkpoint: {rel_wt}")
            return

        if not _has_no_unmerged_work(wt_path, pr_state):
            return

        if self.dry_run:
            self.removed_worktrees.append(f"[dry-run] {rel_wt}")
            self.deleted_branches.append(f"[dry-run] {branch_name}")
            return
        self.remove(wt_path, rel_wt, branch_name)

    def _related_branches(self, wt_path: Path, branch_name: str) -> list[str]:
        listing = ["git", "for-each-ref", "--format=%(refname:short)", "refs/heads/"]
        _, stdout, _ = clean_workspace.run_cmd(listing, cwd=self.main_worktree)
        related = {branch_name}
        if wt_path.name.startswith("flow-"):
            related |= {wt_path.name} & set(stdout.split())
        if INTENT_BRANCH.match(branch_name):
            intent = f"{branch_name.split('/', 1)[0]}/"
            related |= {branch for branch in stdout.split() if branch.startswith(intent)}
        return sorted(related - {"main"})

    def _back_up(self, wt_path: Path, branches: list[str]) -> None:
        backup_dir, stamp = self.guard.workspace / BACKUP_DIRECTORY, backup_stamp()
        save_worktree(wt_path, backup_dir, self.guard.baseline_dir, stamp)
        refs = [f"refs/heads/{branch}" for branch in branches]
        bundle_refs(self.main_worktree, refs, backup_dir / f"{wt_path.name}-{stamp}.bundle")

    def remove(self, wt_path: Path, rel_wt: str, branch_name: str) -> None:
        branches = self._related_branches(wt_path, branch_name)
        try:
            self._back_up(wt_path, branches)
        except BackupFailed as error:
            print(BACKUP_FAILED.format(name=rel_wt, error=error))
            return
        self.guard.require_no_live_flow()
        r_code, _, _ = clean_workspace.run_cmd(
            ["git", "worktree", "remove", "--force", str(wt_path)], cwd=self.main_worktree
        )
        if wt_path.exists():
            shutil.rmtree(wt_path, ignore_errors=True)

        if r_code == 0 or not wt_path.exists():
            self.removed_worktrees.append(rel_wt)

        for branch in branches:
            self.guard.require_no_live_flow()
            b_code, _, _ = clean_workspace.run_cmd(["git", "branch", "-D", branch], cwd=self.main_worktree)
            if b_code == 0:
                self.deleted_branches.append(branch)


def clean_worktrees(
    bare_dir: Path,
    main_worktree: Path,
    gh_repo: str,
    dry_run: bool,
    root: Path,
) -> tuple[list[str], list[str]]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "--git-dir", str(bare_dir), "worktree", "list", "--porcelain"])
    if code != 0 or not stdout:
        return [], []

    worktree_sweep = _WorktreeSweep(
        bare_dir,
        main_worktree,
        gh_repo,
        dry_run,
        root,
        clean_workspace._list_process_commands(),
        CleanupGuard(root, bare_dir),
    )
    for block in stdout.strip().split("\n\n"):
        wt_path, branch_ref = _parse_worktree_block(block)
        if not wt_path or not branch_ref or wt_path in (main_worktree, bare_dir):
            continue
        if re.search(r"^locked", block, re.MULTILINE):
            print(f"⚠️  Skipping locked worktree: {format_rel(wt_path, root)}")
            continue
        worktree_sweep.sweep(wt_path, branch_ref.replace("refs/heads/", ""))

    if not dry_run:
        clean_workspace.run_cmd(["git", "worktree", "prune"], cwd=main_worktree)

    return worktree_sweep.removed_worktrees, worktree_sweep.deleted_branches


def _registered_worktrees(bare_dir: Path) -> set[Path]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "--git-dir", str(bare_dir), "worktree", "list", "--porcelain"])
    if code != 0 or not stdout:
        return set()
    return {Path(line.replace("worktree ", "").strip()) for line in stdout.splitlines() if line.startswith("worktree ")}


def _is_orphaned_dir(item: Path, bare_dir: Path, registered: set[Path], process_commands: list[str]) -> bool:
    if not item.is_dir() or item.name in (".git", "main") or item in registered:
        return False
    slugs = _worktree_slugs(item)
    if _is_live_runner(bare_dir, item, slugs, commands=process_commands):
        return False
    if _has_active_or_parked_checkpoint(item):
        return False
    if (item / ".git").exists():
        return False
    s_code, _, s_err = clean_workspace.run_cmd(["git", "status"], cwd=item)
    return "must be run in a work tree" in s_err or s_code != 0


def _authored_file(item: Path) -> Path | None:
    for directory, names, files in os.walk(item):
        names[:] = [name for name in names if name not in REGENERATED_DIRECTORIES and not name.endswith(".egg-info")]
        links = [name for name in names if (Path(directory) / name).is_symlink()]
        for name in [*files, *links]:
            if name not in REGENERATED_FILES and not name.endswith(REGENERATED_SUFFIXES):
                return (Path(directory) / name).relative_to(item)
    return None


def _orphan_keep_reason(root: Path, gh_repo: str, item: Path) -> str | None:
    slugs = _worktree_slugs(item)
    pulls = clean_workspace.pulls_of_slugs(gh_repo, slugs)
    if pulls is None:
        return "its pull requests cannot be read"
    if any(pull["state"] not in FINISHED_PR_STATES for pull in pulls):
        return "it has an open pull request"
    cards = clean_workspace.cards_of_flow(root, gh_repo, slugs, pulls)
    authored = _authored_file(item)
    return clean_workspace.open_card(cards) or (f"it holds {authored}" if authored else None)


def clean_orphaned_dirs(bare_dir: Path, apps_dir: Path, dry_run: bool, root: Path) -> list[str]:
    purged: list[str] = []
    if not apps_dir.exists():
        return purged

    guard = CleanupGuard(root, bare_dir)
    registered = _registered_worktrees(bare_dir)
    process_commands = clean_workspace._list_process_commands()
    for item in apps_dir.iterdir():
        if not _is_orphaned_dir(item, bare_dir, registered, process_commands):
            continue
        rel_item = format_rel(item, root)
        kept = _orphan_keep_reason(root, f"{DEFAULT_OWNER}/{apps_dir.name}", item)
        if kept is not None:
            print(f"  • Kept {rel_item}: {kept}")
            continue
        if dry_run:
            purged.append(f"[dry-run] {rel_item}")
            continue
        try:
            save_records(item, guard.workspace / BACKUP_DIRECTORY, guard.baseline_dir, backup_stamp())
        except BackupFailed as error:
            print(BACKUP_FAILED.format(name=rel_item, error=error))
            continue
        guard.require_no_live_flow()
        shutil.rmtree(item, ignore_errors=True)
        purged.append(rel_item)

    return purged
