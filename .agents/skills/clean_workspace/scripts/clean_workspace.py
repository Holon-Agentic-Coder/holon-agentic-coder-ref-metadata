#!/usr/bin/env python3
from pathlib import Path

import clean_workspace_cli
import harness_root_guard
from clean_workspace_common import (
    ATTEMPT_LOG,
    CLOSED_ISSUE_STATE,
    DEFAULT_ARCHIVE_RETENTION_DAYS,
    DEFAULT_TODO_RECENT_HOURS,
    FINISHED_PR_STATES,
    FLOW_STATE_FILE,
    FOREIGN_SUBAGENT_PREFIXES,
    PERMANENT_SUBAGENT_FILES,
    PR_URL,
    REPO_MAP,
    RUN_LOCK_PREFIX,
    SUBAGENT_ARCHIVE_DIR,
    SUBAGENT_PR_FILE,
    format_rel,
)
from clean_workspace_flows import (
    _expand_slugs,
    _has_active_or_parked_checkpoint,
    _has_held_run_lock,
    _names_slug_in_flow_command,
    _names_worktree_in_command,
    prune_stale_run_locks,
)
from clean_workspace_git import (
    clean_orphaned_dirs,
    clean_remotes,
    clean_worktrees,
    get_merged_intent_trees,
)
from clean_workspace_subagent import (
    SubagentScope,
    clean_subagent_files,
    is_permanent_subagent_file,
    prune_archived_subagent_bundles,
)
from clean_workspace_todo import (
    TodoProtection,
    clean_flow_todo_files,
    clean_todo_files,
    issue_state_for_number,
)
from harness_shell import run_cmd

__all__ = [
    "ATTEMPT_LOG",
    "CLOSED_ISSUE_STATE",
    "DEFAULT_ARCHIVE_RETENTION_DAYS",
    "DEFAULT_TODO_RECENT_HOURS",
    "FINISHED_PR_STATES",
    "FLOW_STATE_FILE",
    "FOREIGN_SUBAGENT_PREFIXES",
    "PERMANENT_SUBAGENT_FILES",
    "PR_URL",
    "REPO_MAP",
    "RUN_LOCK_PREFIX",
    "SUBAGENT_ARCHIVE_DIR",
    "SUBAGENT_PR_FILE",
    "SubagentScope",
    "TodoProtection",
    "_expand_slugs",
    "_has_active_or_parked_checkpoint",
    "_has_held_run_lock",
    "_names_slug_in_flow_command",
    "_names_worktree_in_command",
    "clean_flow_todo_files",
    "clean_orphaned_dirs",
    "clean_remotes",
    "clean_subagent_files",
    "clean_todo_files",
    "clean_worktrees",
    "format_rel",
    "get_merged_intent_trees",
    "is_permanent_subagent_file",
    "issue_state_for_number",
    "prune_archived_subagent_bundles",
    "prune_stale_run_locks",
]


def is_git_clean(worktree: Path) -> bool:
    code, stdout, _ = run_cmd(["git", "status", "--porcelain"], cwd=worktree)
    return code == 0 and len(stdout.strip()) == 0


def get_pr_status(gh_repo: str, branch: str) -> str | None:
    cmd = [
        "gh",
        "pr",
        "list",
        "--repo",
        gh_repo,
        "--head",
        branch,
        "--state",
        "all",
        "--json",
        "state",
        "--jq",
        ".[0].state",
    ]
    code, stdout, _ = run_cmd(cmd)
    if code == 0 and stdout:
        return stdout.strip()
    return None


def get_pr_status_by_number(gh_repo: str, pr_num: str) -> str | None:
    cmd = [
        "gh",
        "pr",
        "view",
        pr_num,
        "--repo",
        gh_repo,
        "--json",
        "state",
        "--jq",
        ".state",
    ]
    code, stdout, _ = run_cmd(cmd)
    if code == 0 and stdout:
        return stdout.strip()
    return None


def _list_process_commands() -> list[str]:
    code, stdout, _ = run_cmd(["ps", "-A", "-o", "args="])
    if code != 0 or not stdout:
        return []
    return [line.strip() for line in stdout.splitlines() if line.strip()]


def main() -> None:
    args = clean_workspace_cli._build_parser().parse_args()

    root = Path.cwd()
    refusal = harness_root_guard.real_workspace_refusal("clean_workspace", "working directory", root)
    if refusal:
        raise SystemExit(refusal)
    clean_all = not (args.git_only or args.subagent_only or args.todo_only)

    print("═════════════════════════════════════════════════════════════════════")
    print(f"🧹  Holon Ecosystem Workspace Cleanup {'[DRY RUN]' if args.dry_run else ''}")
    print("═════════════════════════════════════════════════════════════════════")

    if clean_all or args.git_only:
        clean_workspace_cli._clean_git_targets(root, args.dry_run)

    if clean_all or args.subagent_only:
        clean_workspace_cli._clean_subagent_artifacts(root, args)

    if clean_all or args.todo_only:
        clean_workspace_cli._clean_todo_scratchpad(root, args)

    if clean_all or args.git_only:
        clean_workspace_cli._prune_run_locks(root, args.dry_run)

    print("\n═════════════════════════════════════════════════════════════════════")
    print("✅  Workspace cleanup audit completed.")
    print("═════════════════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    main()
