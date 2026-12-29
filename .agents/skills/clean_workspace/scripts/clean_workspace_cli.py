import argparse
from pathlib import Path

import clean_workspace
import sync_main
from clean_workspace_common import DEFAULT_ARCHIVE_RETENTION_DAYS, DEFAULT_TODO_RECENT_HOURS
from clean_workspace_subagent import SubagentScope
from cleanup_guard import CleanupDeferred, CleanupGuard

GIT_CLEANUP_COMMAND = "uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only"


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Clean up merged worktrees, branches, directories, .subagent, and todo."
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform an audit without making any destructive changes",
    )
    parser.add_argument(
        "--git-only",
        action="store_true",
        help="Clean only git branches, remotes, and worktrees",
    )
    parser.add_argument(
        "--subagent-only",
        action="store_true",
        help="Clean only .subagent review files",
    )
    parser.add_argument(
        "--todo-only",
        action="store_true",
        help="Clean only transient files in todo/",
    )
    parser.add_argument(
        "--archive",
        action="store_true",
        help="Archive completed .subagent intermediate files into <repo>_pr<N>_archive/ and prune expired archives",
    )
    parser.add_argument(
        "--retention-days",
        type=int,
        default=DEFAULT_ARCHIVE_RETENTION_DAYS,
        help="Retention period in days for archived .subagent intermediate bundles (default: 30)",
    )
    parser.add_argument(
        "--keep-pr",
        action="append",
        default=[],
        metavar="REPO#N",
        help="Keep .subagent/ artifacts of this pull request (e.g. holon-coherence#124); repeatable",
    )
    parser.add_argument(
        "--keep-slug",
        action="append",
        default=[],
        help="Keep .subagent/flow_<slug>_state.json of this flow; repeatable",
    )
    parser.add_argument(
        "--todo-recent-hours",
        type=float,
        default=DEFAULT_TODO_RECENT_HOURS,
        help="Keep todo/ files modified within this many hours (default: 24)",
    )
    return parser


def _managed_repos(root: Path) -> list[tuple[str, Path, Path, Path, str]]:
    return [
        (
            "holon-coherence",
            root / "apps" / "holon-coherence" / ".git",
            root / "apps" / "holon-coherence" / "main",
            root / "apps" / "holon-coherence",
            "Holon-Agentic-Coder/holon-coherence",
        ),
        (
            "holon-agentic-coder",
            root / "apps" / "holon-agentic-coder" / ".git",
            root / "apps" / "holon-agentic-coder" / "main",
            root / "apps" / "holon-agentic-coder",
            "Holon-Agentic-Coder/holon-agentic-coder",
        ),
    ]


def _print_joined(label: str, items: list[str]) -> None:
    if items:
        print(f"  • {label}: {', '.join(items)}")


def _audit_git_repo(bare: Path, main_wt: Path, apps_dir: Path, gh_repo: str, root: Path, dry_run: bool) -> None:
    code, _, error = clean_workspace.run_cmd(["git", "fetch", "origin", "--prune"], cwd=main_wt)
    if code != 0:
        # why: a bundle made from outdated tracking refs lacks the commits that only origin has
        print(f"FETCH FAILED: {gh_repo}: {error.strip()}; nothing is deleted, run it again")
        return

    rm_wt, del_br = clean_workspace.clean_worktrees(bare, main_wt, gh_repo, dry_run, root=root)
    _print_joined("Unmounted worktrees", rm_wt)
    _print_joined("Deleted local branches", del_br)

    _print_joined("Deleted remote branches", clean_workspace.clean_remotes(main_wt, gh_repo, dry_run, root))

    _print_joined(
        "Purged orphaned directories", clean_workspace.clean_orphaned_dirs(bare, apps_dir, dry_run, root=root)
    )

    if not dry_run:
        try:
            sync_main.sync_main_worktree(main_wt)
            print("  • Fast-forwarded main to origin/main")
        except sync_main.SyncError as error:
            print(f"  • main not fast-forwarded: {error}")


def _clean_git_targets(root: Path, dry_run: bool) -> bool:
    print("\n▶ Synchronising and cleaning Git targets...")
    deferred = False
    for name, bare, main_wt, apps_dir, gh_repo in _managed_repos(root):
        if not bare.exists() or not main_wt.exists():
            continue
        print(f"\n─── Auditing {name} ───")
        guard = CleanupGuard(root, bare)
        try:
            if not dry_run:
                guard.require_no_live_flow()
            _audit_git_repo(bare, main_wt, apps_dir, gh_repo, root, dry_run)
        except CleanupDeferred as reason:
            guard.defer(GIT_CLEANUP_COMMAND, reason)
            deferred = True
    if not deferred:
        clean_workspace.run_cmd(["git", "fetch", "origin", "--prune"], cwd=root)
    return deferred


def _clean_subagent_artifacts(root: Path, args: argparse.Namespace) -> None:
    print("\n▶ Auditing .subagent review artifacts...")
    kept_subagent: list[str] = []
    scope = SubagentScope(
        keep_prs=frozenset(tuple(ref.split("#", 1)) for ref in args.keep_pr if "#" in ref),
        keep_slugs=frozenset(args.keep_slug),
    )
    purged_subagent = clean_workspace.clean_subagent_files(
        root,
        args.dry_run,
        archive=args.archive,
        recent_hours=args.todo_recent_hours,
        retention_days=args.retention_days,
        scope=scope,
        kept=kept_subagent,
    )
    if purged_subagent:
        action_label = "Archived or removed" if args.archive else "Cleaned"
        print(f"  • {action_label} {len(purged_subagent)} file(s): {', '.join(purged_subagent)}")
    else:
        print("  • .subagent directories are already clean.")
    if kept_subagent:
        print(f"  • Kept {len(kept_subagent)} file(s): {', '.join(kept_subagent)}")

    pruned_archives = clean_workspace.prune_archived_subagent_bundles(
        root, args.dry_run, retention_days=args.retention_days
    )
    if pruned_archives:
        print(
            f"  • Pruned {len(pruned_archives)} expired archived file(s) "
            f"(>{args.retention_days}d): {', '.join(pruned_archives)}"
        )


def _clean_todo_scratchpad(root: Path, args: argparse.Namespace) -> None:
    print("\n▶ Auditing todo/ scratchpad...")
    purged_todo, preserved_todo = clean_workspace.clean_todo_files(
        root, args.dry_run, recent_hours=args.todo_recent_hours
    )
    if purged_todo:
        print(f"  • Cleaned {len(purged_todo)} transient file(s): {', '.join(purged_todo)}")
    else:
        print("  • Zero transient scratch files in todo/.")
    print(f"  • Preserved persistent files: {', '.join(preserved_todo)}")


def _prune_run_locks(root: Path, dry_run: bool) -> None:
    print("\n▶ Pruning stale flow run locks...")
    pruned_locks, kept_locks = clean_workspace.prune_stale_run_locks(root, dry_run)
    print(f"  • Pruned {len(pruned_locks)} stale run lock(s); kept {len(kept_locks)} held or named by a runner.")
