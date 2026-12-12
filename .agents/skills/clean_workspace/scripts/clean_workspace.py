#!/usr/bin/env python3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))
# why: run as a script this module is __main__; its sibling modules reach its patchable seams as clean_workspace
sys.modules.setdefault("clean_workspace", sys.modules[__name__])

import harness_root_guard  # noqa: E402
from clean_workspace_cli import (  # noqa: E402
    _build_parser,
    _clean_git_targets,
    _clean_subagent_artifacts,
    _clean_todo_scratchpad,
    _prune_run_locks,
)
from clean_workspace_common import (  # noqa: E402, F401
    ATTEMPT_LOG,
    CLOSED_BEAN_STATUSES,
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
from clean_workspace_flows import (  # noqa: E402, F401
    _expand_slugs,
    _has_active_or_parked_checkpoint,
    _has_held_run_lock,
    _names_slug_in_flow_command,
    _names_worktree_in_command,
    prune_stale_run_locks,
)
from clean_workspace_git import (  # noqa: E402, F401
    clean_orphaned_dirs,
    clean_remotes,
    clean_worktrees,
    get_merged_intent_trees,
)
from clean_workspace_subagent import (  # noqa: E402, F401
    SubagentScope,
    clean_subagent_files,
    is_permanent_subagent_file,
    prune_archived_subagent_bundles,
)
from clean_workspace_todo import (  # noqa: E402, F401
    TodoProtection,
    bean_status,
    clean_flow_todo_files,
    clean_todo_files,
)
from harness_shell import run_cmd  # noqa: E402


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
    args = _build_parser().parse_args()

    root = Path.cwd()
    refusal = harness_root_guard.real_workspace_refusal("clean_workspace", "working directory", root)
    if refusal:
        raise SystemExit(refusal)
    clean_all = not (args.git_only or args.subagent_only or args.todo_only)

    print("═════════════════════════════════════════════════════════════════════")
    print(f"🧹  Holon Ecosystem Workspace Cleanup {'[DRY RUN]' if args.dry_run else ''}")
    print("═════════════════════════════════════════════════════════════════════")

    if clean_all or args.git_only:
        _clean_git_targets(root, args.dry_run)

    if clean_all or args.subagent_only:
        _clean_subagent_artifacts(root, args)

    if clean_all or args.todo_only:
        _clean_todo_scratchpad(root, args)

    if clean_all or args.git_only:
        _prune_run_locks(root, args.dry_run)

    print("\n═════════════════════════════════════════════════════════════════════")
    print("✅  Workspace cleanup audit completed.")
    print("═════════════════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    main()
