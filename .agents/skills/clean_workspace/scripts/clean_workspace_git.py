import shutil
from dataclasses import dataclass, field
from pathlib import Path

import clean_workspace
from clean_workspace_common import FINISHED_PR_STATES, format_rel
from clean_workspace_flows import _has_active_or_parked_checkpoint, _is_live_runner, _worktree_slugs


def get_merged_intent_trees(gh_repo: str, repo_worktree: Path) -> set[str]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "branch", "-r", "--list", "origin/I-*"], cwd=repo_worktree)
    if code != 0 or not stdout:
        return set()

    branches = [line.strip().replace("origin/", "") for line in stdout.splitlines() if line.strip()]
    prefixes: set[str] = set()
    for b in branches:
        parts = b.split("/")
        if parts:
            prefixes.add(parts[0])

    merged_prefixes: set[str] = set()
    for prefix in prefixes:
        cmd = [
            "gh",
            "pr",
            "list",
            "--repo",
            gh_repo,
            "--state",
            "all",
            "--search",
            f"{prefix} in:head",
            "--json",
            "state",
            "--jq",
            ".[].state",
        ]
        p_code, p_out, _ = clean_workspace.run_cmd(cmd)
        if p_code == 0 and p_out:
            states = p_out.splitlines()
            if any(s in ("MERGED", "CLOSED") for s in states):
                merged_prefixes.add(prefix)

    return merged_prefixes


def _remote_branches(repo_worktree: Path, list_args: list[str]) -> list[str]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "branch", "-r", *list_args], cwd=repo_worktree)
    if code != 0 or not stdout:
        return []
    names = [line.strip().replace("origin/", "") for line in stdout.splitlines()]
    return [name for name in names if name and not name.startswith("HEAD") and name != "main"]


def _delete_remote_branch(repo_worktree: Path, branch: str, dry_run: bool, deleted: list[str]) -> None:
    if dry_run:
        deleted.append(f"[dry-run] origin/{branch}")
        return
    d_code, _, _ = clean_workspace.run_cmd(
        ["git", "push", "origin", "--delete", branch],
        cwd=repo_worktree,
    )
    if d_code == 0:
        deleted.append(f"origin/{branch}")


def clean_remotes(repo_worktree: Path, gh_repo: str, dry_run: bool) -> list[str]:
    deleted: list[str] = []
    merged_intents = get_merged_intent_trees(gh_repo, repo_worktree)
    for intent in merged_intents:
        for branch in _remote_branches(repo_worktree, ["--list", f"origin/{intent}*"]):
            _delete_remote_branch(repo_worktree, branch, dry_run, deleted)

    for branch in _remote_branches(repo_worktree, []):
        if any(branch.startswith(mi) for mi in merged_intents):
            continue
        if clean_workspace.get_pr_status(gh_repo, branch) in FINISHED_PR_STATES:
            _delete_remote_branch(repo_worktree, branch, dry_run, deleted)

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
    root: Path | None
    process_commands: list[str]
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

        pr_state = clean_workspace.get_pr_status(self.gh_repo, branch_name)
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

    def remove(self, wt_path: Path, rel_wt: str, branch_name: str) -> None:
        r_code, _, _ = clean_workspace.run_cmd(
            ["git", "worktree", "remove", "--force", str(wt_path)], cwd=self.main_worktree
        )
        if wt_path.exists():
            shutil.rmtree(wt_path, ignore_errors=True)

        if r_code == 0 or not wt_path.exists():
            self.removed_worktrees.append(rel_wt)

        b_code, _, _ = clean_workspace.run_cmd(["git", "branch", "-D", branch_name], cwd=self.main_worktree)
        if b_code == 0:
            self.deleted_branches.append(branch_name)


def clean_worktrees(
    bare_dir: Path,
    main_worktree: Path,
    gh_repo: str,
    dry_run: bool,
    root: Path | None = None,
) -> tuple[list[str], list[str]]:
    code, stdout, _ = clean_workspace.run_cmd(["git", "--git-dir", str(bare_dir), "worktree", "list", "--porcelain"])
    if code != 0 or not stdout:
        return [], []

    worktree_sweep = _WorktreeSweep(
        bare_dir, main_worktree, gh_repo, dry_run, root, clean_workspace._list_process_commands()
    )
    for block in stdout.strip().split("\n\n"):
        wt_path, branch_ref = _parse_worktree_block(block)
        if not wt_path or not branch_ref or wt_path in (main_worktree, bare_dir):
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


def clean_orphaned_dirs(bare_dir: Path, apps_dir: Path, dry_run: bool, root: Path | None = None) -> list[str]:
    purged: list[str] = []
    if not apps_dir.exists():
        return purged

    registered = _registered_worktrees(bare_dir)
    process_commands = clean_workspace._list_process_commands()
    for item in apps_dir.iterdir():
        if not _is_orphaned_dir(item, bare_dir, registered, process_commands):
            continue
        rel_item = format_rel(item, root)
        if dry_run:
            purged.append(f"[dry-run] {rel_item}")
        else:
            shutil.rmtree(item, ignore_errors=True)
            purged.append(rel_item)

    return purged
