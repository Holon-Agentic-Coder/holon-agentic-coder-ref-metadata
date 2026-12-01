#!/usr/bin/env python3
"""Workspace cleanup utility for the Holon Agentic Coder ecosystem.

Audits, prunes, and safely deletes merged worktrees, local/remote branches,
orphaned directories, .subagent review files, and transient files in todo/.
"""

import argparse
import contextlib
import errno
import fcntl
import json
import os
import re
import shutil
import subprocess
import time
from collections.abc import Callable
from pathlib import Path

REPO_MAP: dict[str, str] = {
    "holon-coherence": "Holon-Agentic-Coder/holon-coherence",
    "holon-agentic-coder": "Holon-Agentic-Coder/holon-agentic-coder",
    "holon-agentic-coder-ref-metadata": "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
}
DEFAULT_ARCHIVE_RETENTION_DAYS = 30
RUN_LOCK_PREFIX = "holon-flow-run-"
_SLUG_INVALID_RE = re.compile(r"[^A-Za-z0-9_-]+")
_PATH_NAME_CHARS = r"\w.+@~\-"


def format_rel(path: Path, root: Path | None) -> str:
    """Format path relative to root to adhere to Rule 4."""
    if root is not None:
        try:
            return str(path.relative_to(root))
        except ValueError:
            return str(path)  # outside the root: show it as given
    return str(path)


def run_cmd(cmd: list[str], cwd: Path | None = None, check: bool = False) -> tuple[int, str, str]:
    """Run a command and return (exit_code, stdout, stderr)."""
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            check=check,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except Exception as e:
        return 1, "", str(e)


def is_git_clean(worktree: Path) -> bool:
    """Check if a git worktree has uncommitted or untracked changes."""
    code, stdout, _ = run_cmd(["git", "status", "--porcelain"], cwd=worktree)
    return code == 0 and len(stdout.strip()) == 0


def get_pr_status(gh_repo: str, branch: str) -> str | None:
    """Query GitHub PR state for a branch via gh CLI."""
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
    """Query GitHub PR state for a PR number via gh CLI."""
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


def is_permanent_subagent_file(filename: str) -> bool:
    """Check if a file in .subagent/ is a permanent state file."""
    if filename == ".gitkeep":
        return True
    if filename == "coordination.json" or filename.endswith("_coordination.json"):
        return True
    if filename.endswith("_state.json"):
        return True
    if filename.endswith("_loop_history.md"):
        return True
    if filename.endswith("_posted_review.md"):
        return True
    return "_consensus_review_" in filename


def get_merged_intent_trees(gh_repo: str, repo_worktree: Path) -> set[str]:
    """Find intent prefixes (I-*) whose PRs are MERGED or CLOSED."""
    code, stdout, _ = run_cmd(["git", "branch", "-r", "--list", "origin/I-*"], cwd=repo_worktree)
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
        p_code, p_out, _ = run_cmd(cmd)
        if p_code == 0 and p_out:
            states = p_out.splitlines()
            if any(s in ("MERGED", "CLOSED") for s in states):
                merged_prefixes.add(prefix)

    return merged_prefixes


def clean_remotes(repo_worktree: Path, gh_repo: str, dry_run: bool) -> list[str]:
    """Audit and delete merged remote branches."""
    deleted: list[str] = []
    # 1. Check intent hierarchies
    merged_intents = get_merged_intent_trees(gh_repo, repo_worktree)
    for intent in merged_intents:
        code, stdout, _ = run_cmd(
            ["git", "branch", "-r", "--list", f"origin/{intent}*"],
            cwd=repo_worktree,
        )
        if code == 0 and stdout:
            for line in stdout.splitlines():
                b = line.strip().replace("origin/", "")
                if b and not b.startswith("HEAD") and b != "main":
                    if dry_run:
                        deleted.append(f"[dry-run] origin/{b}")
                    else:
                        d_code, _, _ = run_cmd(
                            ["git", "push", "origin", "--delete", b],
                            cwd=repo_worktree,
                        )
                        if d_code == 0:
                            deleted.append(f"origin/{b}")

    # 2. Check standard non-base branches
    code, stdout, _ = run_cmd(["git", "branch", "-r"], cwd=repo_worktree)
    if code == 0 and stdout:
        for line in stdout.splitlines():
            b = line.strip().replace("origin/", "")
            if not b or b.startswith("HEAD") or b == "main" or any(b.startswith(mi) for mi in merged_intents):
                continue
            pr_state = get_pr_status(gh_repo, b)
            if pr_state in ("MERGED", "CLOSED"):
                if dry_run:
                    deleted.append(f"[dry-run] origin/{b}")
                else:
                    d_code, _, _ = run_cmd(
                        ["git", "push", "origin", "--delete", b],
                        cwd=repo_worktree,
                    )
                    if d_code == 0:
                        deleted.append(f"origin/{b}")

    if not dry_run and deleted:
        run_cmd(["git", "fetch", "origin", "--prune"], cwd=repo_worktree)

    return deleted


def _sanitize_slug(slug: str) -> str:
    return _SLUG_INVALID_RE.sub("-", slug.strip()).strip("-") or "task"


def _truncate_slug(slug: str, limit: int = 32) -> str:
    if len(slug) <= limit:
        return slug
    head = slug[: limit + 1]
    cut = head[:limit] if "-" not in head[1:] else head[: head.rindex("-")]
    return cut[:limit].rstrip("-") or slug[:limit]


def _list_process_commands() -> list[str]:
    code, stdout, _ = run_cmd(["ps", "-A", "-o", "args="])
    if code != 0 or not stdout:
        return []
    return [line.strip() for line in stdout.splitlines() if line.strip()]


def _names_worktree_in_command(command: str, wt_path: Path) -> bool:
    if "clean_workspace.py" in command:
        return False
    candidates = {str(wt_path).rstrip("/"), os.path.abspath(wt_path).rstrip("/"), str(wt_path.resolve()).rstrip("/")}
    return any(
        re.search(rf"(?<![{_PATH_NAME_CHARS}/]){re.escape(path)}(?![{_PATH_NAME_CHARS}])", command)
        for path in candidates
        if path
    )


def _names_slug_in_flow_command(command: str, slug: str) -> bool:
    if not slug or "clean_workspace.py" in command:
        return False
    flow_markers = ("run_holon_flow.py", "holon flow", "holon-flow", "watch_limits.py", "sandbox_executor")
    if not any(marker in command for marker in flow_markers):
        return False
    for token in (slug, f"flow-{slug}", f"intent-{slug}", f"checkpoint-{slug}"):
        if re.search(rf"(?<![A-Za-z0-9_-]){re.escape(token)}(?![A-Za-z0-9_-])", command):
            return True
    return False


def _is_run_lock_held(lock_path: Path) -> bool:
    if not lock_path.is_file():
        return False
    try:
        fd = os.open(lock_path, os.O_RDONLY)
    except OSError:
        return False
    try:
        fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
    except OSError as exc:
        if exc.errno in (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES):
            return True
        return True
    else:
        with contextlib.suppress(OSError):
            fcntl.flock(fd, fcntl.LOCK_UN)
        return False
    finally:
        os.close(fd)


def _read_checkpoint_json(cp_path: Path) -> dict | None:
    try:
        data = json.loads(cp_path.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return None
    return data if isinstance(data, dict) else None


def _checkpoint_admission_blocked(data: dict) -> bool:
    ctx = data.get("context")
    candidates = (data.get("admission"), ctx.get("admission") if isinstance(ctx, dict) else None)
    return any(
        isinstance(adm, dict) and (adm.get("status") == "blocked" or adm.get("state") == "blocked")
        for adm in candidates
    )


def _checkpoint_is_completed(data: dict) -> bool:
    if _checkpoint_admission_blocked(data):
        return False
    if data.get("current_stage") == "completed" or data.get("status") == "completed":
        return True
    completed_stages = data.get("completed_stages")
    return isinstance(completed_stages, list) and "calibrate" in completed_stages


def _has_active_or_parked_checkpoint(wt_path: Path, pr_state: str | None = None) -> bool:
    flow_dir = wt_path / ".holon" / "flow"
    if not flow_dir.is_dir():
        return False
    checkpoints = sorted(flow_dir.glob("checkpoint-*.json"))
    if not checkpoints:
        return False
    for cp in checkpoints:
        data = _read_checkpoint_json(cp)
        if data is None:
            return True
        if _checkpoint_admission_blocked(data):
            return True
        if not _checkpoint_is_completed(data) and pr_state not in ("MERGED", "CLOSED"):
            return True
    return False


def _expand_slugs(raw: set[str]) -> set[str]:
    expanded: set[str] = set()
    for slug in raw:
        if slug:
            expanded.add(slug)
            expanded.add(_sanitize_slug(slug))
            expanded.add(_truncate_slug(slug))
            expanded.add(_sanitize_slug(_truncate_slug(slug)))
    return expanded


def _worktree_slugs(wt_path: Path, branch_name: str | None = None) -> set[str]:
    raw: set[str] = set()
    if wt_path.name.startswith("flow-"):
        raw.add(wt_path.name.removeprefix("flow-"))
    else:
        raw.add(wt_path.name)
    flow_dir = wt_path / ".holon" / "flow"
    if flow_dir.is_dir():
        for cp in sorted(flow_dir.glob("checkpoint-*.json")):
            raw.add(cp.stem.removeprefix("checkpoint-"))
            data = _read_checkpoint_json(cp)
            if data and isinstance(data.get("intent_slug"), str) and data["intent_slug"].strip():
                raw.add(data["intent_slug"].strip())
    if branch_name:
        if branch_name.startswith("flow-"):
            raw.add(branch_name.removeprefix("flow-"))
        else:
            match = re.match(r"^I-[0-9]+-([^/]+)", branch_name)
            if match:
                raw.add(match.group(1))
    return _expand_slugs(raw)


def _has_held_run_lock(bare_dir: Path, wt_path: Path, slugs: set[str]) -> bool:
    if not bare_dir.is_dir():
        return False
    checked: set[Path] = set()
    for slug in slugs:
        lock_path = bare_dir / f"{RUN_LOCK_PREFIX}{slug}.lock"
        checked.add(lock_path)
        if _is_run_lock_held(lock_path):
            return True
    abs_wt = os.path.abspath(wt_path)
    resolved_wt = str(wt_path.resolve())
    for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
        if lock_path in checked or not _is_run_lock_held(lock_path):
            continue
        try:
            data = json.loads(lock_path.read_text(encoding="utf-8"))
        except (OSError, ValueError, TypeError):
            continue
        if not isinstance(data, dict):
            continue
        lock_wt = data.get("worktree")
        lock_slug = data.get("slug")
        if isinstance(lock_wt, str) and (
            os.path.abspath(lock_wt) in (abs_wt, resolved_wt) or str(Path(lock_wt).resolve()) == resolved_wt
        ):
            return True
        if isinstance(lock_slug, str) and (lock_slug in slugs or _sanitize_slug(lock_slug) in slugs):
            return True
    return False


def _is_live_runner(
    bare_dir: Path,
    wt_path: Path,
    slugs: set[str] | None = None,
    commands: list[str] | None = None,
) -> bool:
    candidate_slugs = slugs if slugs is not None else _worktree_slugs(wt_path)
    if _has_held_run_lock(bare_dir, wt_path, candidate_slugs):
        return True
    process_commands = _list_process_commands() if commands is None else commands
    for command in process_commands:
        if _names_worktree_in_command(command, wt_path):
            return True
        if any(_names_slug_in_flow_command(command, slug) for slug in candidate_slugs):
            return True
    return False


def clean_worktrees(
    bare_dir: Path,
    main_worktree: Path,
    gh_repo: str,
    dry_run: bool,
    root: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Unmount merged worktrees and delete their branches."""
    removed_worktrees: list[str] = []
    deleted_branches: list[str] = []

    code, stdout, _ = run_cmd(["git", "--git-dir", str(bare_dir), "worktree", "list", "--porcelain"])
    if code != 0 or not stdout:
        return removed_worktrees, deleted_branches

    process_commands = _list_process_commands()
    worktree_blocks = stdout.strip().split("\n\n")
    for block in worktree_blocks:
        lines = block.splitlines()
        wt_path: Path | None = None
        branch_ref: str | None = None
        for line in lines:
            if line.startswith("worktree "):
                wt_path = Path(line.replace("worktree ", "").strip())
            elif line.startswith("branch "):
                branch_ref = line.replace("branch ", "").strip()

        if not wt_path or not branch_ref:
            continue

        if wt_path in (main_worktree, bare_dir):
            continue

        branch_name = branch_ref.replace("refs/heads/", "")
        rel_wt = format_rel(wt_path, root)
        slugs = _worktree_slugs(wt_path, branch_name)

        if _is_live_runner(bare_dir, wt_path, slugs, commands=process_commands):
            print(f"⚠️  Skipping live flow worktree: {rel_wt}")
            continue

        if not is_git_clean(wt_path):
            print(f"⚠️  Skipping dirty worktree with uncommitted changes: {rel_wt}")
            continue

        pr_state = get_pr_status(gh_repo, branch_name)
        if _has_active_or_parked_checkpoint(wt_path, pr_state=pr_state):
            print(f"⚠️  Skipping worktree with active/parked checkpoint: {rel_wt}")
            continue

        is_safe = False
        if pr_state in ("MERGED", "CLOSED"):
            is_safe = True
        else:
            a_code, a_out, _ = run_cmd(["git", "log", "origin/main..HEAD", "--oneline"], cwd=wt_path)
            if a_code == 0 and not a_out.strip():
                is_safe = True

        if is_safe:
            if dry_run:
                removed_worktrees.append(f"[dry-run] {rel_wt}")
                deleted_branches.append(f"[dry-run] {branch_name}")
            else:
                r_code, _, _ = run_cmd(["git", "worktree", "remove", "--force", str(wt_path)], cwd=main_worktree)
                if wt_path.exists():
                    shutil.rmtree(wt_path, ignore_errors=True)

                if r_code == 0 or not wt_path.exists():
                    removed_worktrees.append(rel_wt)

                b_code, _, _ = run_cmd(["git", "branch", "-D", branch_name], cwd=main_worktree)
                if b_code == 0:
                    deleted_branches.append(branch_name)

    if not dry_run:
        run_cmd(["git", "worktree", "prune"], cwd=main_worktree)

    return removed_worktrees, deleted_branches


def clean_orphaned_dirs(bare_dir: Path, apps_dir: Path, dry_run: bool, root: Path | None = None) -> list[str]:
    """Diff filesystem against worktree registry to find and purge orphans."""
    purged: list[str] = []
    if not apps_dir.exists():
        return purged

    code, stdout, _ = run_cmd(["git", "--git-dir", str(bare_dir), "worktree", "list", "--porcelain"])
    registered: set[Path] = set()
    if code == 0 and stdout:
        for line in stdout.splitlines():
            if line.startswith("worktree "):
                registered.add(Path(line.replace("worktree ", "").strip()))

    process_commands = _list_process_commands()
    for item in apps_dir.iterdir():
        if not item.is_dir() or item.name == ".git" or item.name == "main" or item in registered:
            continue

        slugs = _worktree_slugs(item)
        if _is_live_runner(bare_dir, item, slugs, commands=process_commands):
            continue

        if _has_active_or_parked_checkpoint(item):
            continue

        git_probe = item / ".git"
        if git_probe.exists():
            continue

        s_code, _, s_err = run_cmd(["git", "status"], cwd=item)
        if "must be run in a work tree" in s_err or s_code != 0:
            rel_item = format_rel(item, root)
            if dry_run:
                purged.append(f"[dry-run] {rel_item}")
            else:
                shutil.rmtree(item, ignore_errors=True)
                purged.append(rel_item)

    return purged


def clean_subagent_files(
    root: Path,
    dry_run: bool,
    pr_status_fn: Callable[[str, str], str | None] | None = None,
    archive: bool = False,
) -> list[str]:
    """Prune or archive stale PR review and intermediate files in .subagent/.

    When archive=True (Bean 0108), completed intermediate artifacts for closed/merged
    PRs are relocated into `.subagent/<repo>_pr<N>_archive/<filename>` instead of
    being unlinked immediately. Permanent audit receipts (`_state.json`,
    `_coordination.json`, `_loop_history.md`, `_posted_review.md`, `_consensus_review_*`)
    always remain intact in `.subagent/`.
    """
    if pr_status_fn is None:
        pr_status_fn = get_pr_status_by_number

    processed: list[str] = []
    subagent_dirs = [
        root / ".subagent",
        root / "apps" / "holon-agentic-coder" / "main" / ".subagent",
        root / "apps" / "holon-coherence" / "main" / ".subagent",
    ]
    pr_cache: dict[tuple[str, str], str | None] = {}

    for s_dir in subagent_dirs:
        if not s_dir.exists() or not s_dir.is_dir():
            continue
        for f in sorted(s_dir.iterdir()):
            if not f.is_file():
                continue
            if is_permanent_subagent_file(f.name):
                continue

            # Extract repo and PR number
            m = re.search(r"^([a-zA-Z0-9-]+)_pr(\d+)_", f.name)
            if m:
                repo_key = m.group(1)
                pr_num = m.group(2)
                gh_repo = REPO_MAP.get(repo_key, f"Holon-Agentic-Coder/{repo_key}")
                cache_key = (gh_repo, pr_num)
                if cache_key not in pr_cache:
                    pr_cache[cache_key] = pr_status_fn(gh_repo, pr_num)
                pr_state = pr_cache[cache_key]

                # Protect active or unknown PR files
                if pr_state not in ("MERGED", "CLOSED"):
                    continue
            else:
                # If file is not associated with a PR, preserve it to protect active session state
                continue

            rel_path = format_rel(f, root)
            if archive:
                archive_dir = s_dir / f"{repo_key}_pr{pr_num}_archive"
                dest_file = archive_dir / f.name
                rel_dest = format_rel(dest_file, root)
                if dry_run:
                    processed.append(f"[dry-run] {rel_path} -> {rel_dest}")
                else:
                    try:
                        archive_dir.mkdir(parents=True, exist_ok=True)
                        shutil.move(str(f), str(dest_file))
                        processed.append(f"{rel_path} -> {rel_dest}")
                    except OSError:
                        # Ignore filesystem errors if file cannot be archived or moved
                        pass
            else:
                if dry_run:
                    processed.append(f"[dry-run] {rel_path}")
                else:
                    try:
                        f.unlink()
                        processed.append(rel_path)
                    except OSError:
                        # Ignore filesystem errors if file was already deleted or cannot be unlinked
                        pass
    return processed


def prune_archived_subagent_bundles(
    root: Path,
    dry_run: bool,
    retention_days: int = DEFAULT_ARCHIVE_RETENTION_DAYS,
    now_ts: float | None = None,
) -> list[str]:
    """Prune archived intermediate files in `.subagent/<repo>_pr<N>_archive/` older than `retention_days` (Bean 0108).

    Permanent audit files in `.subagent/` are never touched.
    """
    if now_ts is None:
        now_ts = time.time()
    cutoff_ts = now_ts - (retention_days * 86400)

    pruned: list[str] = []
    subagent_dirs = [
        root / ".subagent",
        root / "apps" / "holon-agentic-coder" / "main" / ".subagent",
        root / "apps" / "holon-coherence" / "main" / ".subagent",
    ]

    for s_dir in subagent_dirs:
        if not s_dir.exists() or not s_dir.is_dir():
            continue
        for item in sorted(s_dir.iterdir()):
            if not item.is_dir() or not re.match(r"^[a-zA-Z0-9-]+_pr\d+_archive$", item.name):
                continue

            for archived_file in sorted(item.iterdir()):
                if not archived_file.is_file():
                    continue
                if is_permanent_subagent_file(archived_file.name):
                    continue
                try:
                    mtime = archived_file.stat().st_mtime
                except OSError:
                    continue

                if mtime < cutoff_ts:
                    rel_file = format_rel(archived_file, root)
                    if dry_run:
                        pruned.append(f"[dry-run] {rel_file}")
                    else:
                        try:
                            archived_file.unlink()
                            pruned.append(rel_file)
                        except OSError:
                            # Ignore filesystem errors if archived file cannot be deleted
                            pass

            # Remove empty archive directory if all expired files were pruned
            if not dry_run:
                try:
                    if not any(item.iterdir()):
                        item.rmdir()
                except OSError:
                    # Ignore filesystem errors if directory cannot be removed
                    pass

    return pruned


def _protected_todo_slugs_and_commands(root: Path) -> tuple[set[str], list[str]]:
    commands = _list_process_commands()
    raw_slugs: set[str] = set()
    if _has_active_or_parked_checkpoint(root):
        raw_slugs.update(_worktree_slugs(root))
    apps_root = root / "apps"
    if apps_root.is_dir():
        for repo_dir in sorted(apps_root.iterdir()):
            if not repo_dir.is_dir():
                continue
            bare_dir = repo_dir / ".git"
            if bare_dir.is_dir():
                for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
                    if not _is_run_lock_held(lock_path):
                        continue
                    raw_slugs.add(lock_path.stem.removeprefix(RUN_LOCK_PREFIX))
                    data = _read_checkpoint_json(lock_path)
                    if data and isinstance(data.get("slug"), str) and data["slug"].strip():
                        raw_slugs.add(data["slug"].strip())
            for wt_dir in sorted(repo_dir.iterdir()):
                if not wt_dir.is_dir() or wt_dir.name in (".git", "main"):
                    continue
                slugs = _worktree_slugs(wt_dir)
                if _has_active_or_parked_checkpoint(wt_dir) or _is_live_runner(
                    bare_dir, wt_dir, slugs, commands=commands
                ):
                    raw_slugs.update(slugs)
    return _expand_slugs(raw_slugs), commands


def _intent_candidate_slugs(intent_path: Path) -> set[str]:
    raw: set[str] = set()
    stem = intent_path.stem
    after_intent = stem.removeprefix("intent-")
    if after_intent:
        raw.add(after_intent)
        if after_intent.startswith("modified-"):
            raw.add(after_intent.removeprefix("modified-"))
        without_bean = re.sub(r"^\d+-", "", after_intent)
        if without_bean:
            raw.add(without_bean)
    data = _read_checkpoint_json(intent_path)
    if data and isinstance(data.get("slug"), str) and data["slug"].strip():
        raw.add(data["slug"].strip())
    return _expand_slugs(raw)


def _is_protected_intent_file(intent_path: Path, protected_slugs: set[str], commands: list[str]) -> bool:
    candidates = _intent_candidate_slugs(intent_path)
    if candidates & protected_slugs:
        return True
    for command in commands:
        if "clean_workspace.py" in command:
            continue
        if intent_path.name in command:
            return True
        if any(_names_slug_in_flow_command(command, slug) for slug in candidates):
            return True
    return False


def clean_todo_files(root: Path, dry_run: bool) -> tuple[list[str], list[str]]:
    """Clean transient scratch files in todo/ while preserving persistent documents."""
    todo_dir = root / "todo"
    purged: list[str] = []
    preserved: list[str] = []

    if not todo_dir.exists() or not todo_dir.is_dir():
        return purged, preserved

    protected_slugs, commands = _protected_todo_slugs_and_commands(root)
    for item in todo_dir.iterdir():
        if item.name == ".gitkeep" or item.name.startswith("bean-triage-"):
            preserved.append(item.name)
            continue

        if (
            item.is_file()
            and item.name.startswith("intent-")
            and _is_protected_intent_file(item, protected_slugs, commands)
        ):
            preserved.append(item.name)
            continue

        if item.is_file() and (item.name.startswith("intent-") or item.suffix in (".tmp", ".log", ".bak")):
            if dry_run:
                purged.append(f"[dry-run] {item.name}")
            else:
                try:
                    item.unlink()
                    purged.append(item.name)
                except OSError:
                    pass
        else:
            preserved.append(item.name)

    return purged, preserved


def main() -> None:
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
    args = parser.parse_args()

    root = Path.cwd()
    clean_all = not (args.git_only or args.subagent_only or args.todo_only)

    print("═════════════════════════════════════════════════════════════════════")
    print(f"🧹  Holon Ecosystem Workspace Cleanup {'[DRY RUN]' if args.dry_run else ''}")
    print("═════════════════════════════════════════════════════════════════════")

    managed_repos = [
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

    # 1. Git cleanups
    if clean_all or args.git_only:
        print("\n▶ Synchronising and cleaning Git targets...")
        # Root metadata repo
        run_cmd(["git", "fetch", "origin", "--prune"], cwd=root)

        for name, bare, main_wt, apps_dir, gh_repo in managed_repos:
            if not bare.exists() or not main_wt.exists():
                continue
            print(f"\n─── Auditing {name} ───")
            run_cmd(["git", "fetch", "origin", "--prune"], cwd=main_wt)

            # Clean remotes
            del_remotes = clean_remotes(main_wt, gh_repo, args.dry_run)
            if del_remotes:
                print(f"  • Deleted remote branches: {', '.join(del_remotes)}")

            # Clean worktrees
            rm_wt, del_br = clean_worktrees(bare, main_wt, gh_repo, args.dry_run, root=root)
            if rm_wt:
                print(f"  • Unmounted worktrees: {', '.join(rm_wt)}")
            if del_br:
                print(f"  • Deleted local branches: {', '.join(del_br)}")

            # Clean orphans
            purged_orphans = clean_orphaned_dirs(bare, apps_dir, args.dry_run, root=root)
            if purged_orphans:
                print(f"  • Purged orphaned directories: {', '.join(purged_orphans)}")

            # Fast forward main
            if not args.dry_run:
                ff_code, _, _ = run_cmd(["git", "pull", "--ff-only", "origin", "main"], cwd=main_wt)
                if ff_code == 0:
                    print("  • Fast-forwarded main to origin/main")

    # 2. Subagent cleanups
    if clean_all or args.subagent_only:
        print("\n▶ Auditing .subagent review artifacts...")
        purged_subagent = clean_subagent_files(root, args.dry_run, archive=args.archive)
        if purged_subagent:
            action_label = "Archived" if args.archive else "Cleaned"
            print(f"  • {action_label} {len(purged_subagent)} file(s): {', '.join(purged_subagent)}")
        else:
            print("  • .subagent directories are already clean.")

        pruned_archives = prune_archived_subagent_bundles(root, args.dry_run, retention_days=args.retention_days)
        if pruned_archives:
            print(
                f"  • Pruned {len(pruned_archives)} expired archived file(s) "
                f"(>{args.retention_days}d): {', '.join(pruned_archives)}"
            )

    # 3. Todo cleanups
    if clean_all or args.todo_only:
        print("\n▶ Auditing todo/ scratchpad...")
        purged_todo, preserved_todo = clean_todo_files(root, args.dry_run)
        if purged_todo:
            print(f"  • Cleaned {len(purged_todo)} transient file(s): {', '.join(purged_todo)}")
        else:
            print("  • Zero transient scratch files in todo/.")
        print(f"  • Preserved persistent files: {', '.join(preserved_todo)}")

    print("\n═════════════════════════════════════════════════════════════════════")
    print("✅  Workspace cleanup audit completed.")
    print("═════════════════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    main()
