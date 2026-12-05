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
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "scripts"))

import harness_root_guard  # noqa: E402
import sync_main  # noqa: E402

REPO_MAP: dict[str, str] = {
    "holon-coherence": "Holon-Agentic-Coder/holon-coherence",
    "holon-agentic-coder": "Holon-Agentic-Coder/holon-agentic-coder",
    "holon-agentic-coder-ref-metadata": "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
}
DEFAULT_ARCHIVE_RETENTION_DAYS = 30
DEFAULT_TODO_RECENT_HOURS = 24.0
RUN_LOCK_PREFIX = "holon-flow-run-"
_SLUG_INVALID_RE = re.compile(r"[^A-Za-z0-9_-]+")
_PATH_NAME_CHARS = r"\w.+@~\-"
PERMANENT_SUBAGENT_FILES = frozenset({".gitkeep", "coordination.json", "events.jsonl"})
# why: local-llm-eval keeps its review artifacts here too; it is a separate project this cleanup leaves alone.
FOREIGN_SUBAGENT_PREFIXES = ("local-llm-eval_",)
FINISHED_PR_STATES = ("MERGED", "CLOSED")
SUBAGENT_PR_FILE = re.compile(r"^([a-zA-Z0-9-]+)_pr(\d+)_")
SUBAGENT_ARCHIVE_DIR = re.compile(r"^[a-zA-Z0-9-]+_pr\d+_archive$")
FLOW_STATE_FILE = re.compile(r"^flow_(.+)_state\.json$")
PR_URL = re.compile(r"github\.com/[^/]+/([^/]+)/pull/(\d+)")
CLOSED_BEAN_STATUSES = ("completed", "scrapped")
ATTEMPT_LOG = re.compile(r"\.log\.attempt\d+$")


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
    return filename in PERMANENT_SUBAGENT_FILES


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


@dataclass(frozen=True)
class SubagentScope:
    only_prs: frozenset[tuple[str, str]] | None = None
    only_slugs: frozenset[str] | None = None
    keep_prs: frozenset[tuple[str, str]] = frozenset()
    keep_slugs: frozenset[str] = frozenset()

    @property
    def targeted(self) -> bool:
        return self.only_prs is not None or self.only_slugs is not None


def _subagent_dirs(root: Path) -> list[Path]:
    return [
        root / ".subagent",
        root / "apps" / "holon-agentic-coder" / "main" / ".subagent",
        root / "apps" / "holon-coherence" / "main" / ".subagent",
    ]


def _mtime(path: Path) -> float:
    try:
        return path.stat().st_mtime
    except OSError:
        return time.time()


def _flow_state_pr(path: Path) -> tuple[str, str] | None:
    data = _read_checkpoint_json(path)
    if not data:
        return None
    match = PR_URL.search(str(data.get("pr_url") or ""))
    return (match.group(1), match.group(2)) if match else None


def _flow_state_is_parked(path: Path) -> bool:
    data = _read_checkpoint_json(path) or {}
    return data.get("status") in ("parked", "blocked", "running") or bool(data.get("parked_stage"))


def _is_referenced(name: str, protection: "TodoProtection") -> bool:
    if any(name in text for text in protection.referencing_texts):
        return True
    return any(name in command for command in protection.commands if "clean_workspace.py" not in command)


def clean_subagent_files(
    root: Path,
    dry_run: bool,
    pr_status_fn: Callable[[str, str], str | None] | None = None,
    archive: bool = False,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    retention_days: int = DEFAULT_ARCHIVE_RETENTION_DAYS,
    scope: SubagentScope | None = None,
    kept: list[str] | None = None,
    commands: list[str] | None = None,
    now_ts: float | None = None,
) -> list[str]:
    pr_status_fn = pr_status_fn or get_pr_status_by_number
    scope = scope or SubagentScope()
    kept = kept if kept is not None else []
    now_ts = time.time() if now_ts is None else now_ts
    protection = _todo_protection(root, recent_hours, commands=commands)
    pr_cache: dict[tuple[str, str], str | None] = {}

    def pr_state(key: tuple[str, str]) -> str | None:
        if key not in pr_cache:
            pr_cache[key] = pr_status_fn(REPO_MAP.get(key[0], f"Holon-Agentic-Coder/{key[0]}"), key[1])
        return pr_cache[key]

    def finished_pr_verdict(key: tuple[str, str] | None) -> str | None:
        if key is None:
            return "no pull request recorded"
        if key in scope.keep_prs:
            return f"held: {key[0]}#{key[1]}"
        state = pr_state(key)
        return None if state in FINISHED_PR_STATES else f"{key[0]}#{key[1]} is {state or 'unknown'}"

    processed: list[str] = []
    for s_dir in _subagent_dirs(root):
        if not s_dir.is_dir():
            continue
        for f in sorted(s_dir.iterdir()):
            if not f.is_file() or is_permanent_subagent_file(f.name) or f.name.startswith(FOREIGN_SUBAGENT_PREFIXES):
                continue
            pr_match = SUBAGENT_PR_FILE.match(f.name)
            state_match = FLOW_STATE_FILE.match(f.name)
            if pr_match:
                key = (pr_match.group(1), pr_match.group(2))
                if scope.only_prs is not None and key not in scope.only_prs:
                    continue
            elif state_match:
                slug = state_match.group(1)
                if scope.only_slugs is not None and slug not in scope.only_slugs:
                    continue
                key = _flow_state_pr(f)
            elif scope.targeted:
                continue
            else:
                key = None
            rel_path = format_rel(f, root)
            reason = None
            if _mtime(f) > now_ts - recent_hours * 3600:
                reason = f"modified within {recent_hours:g}h"
            elif _is_referenced(f.name, protection):
                reason = "referenced by a live flow, lock or checkpoint"
            elif state_match and (
                slug in scope.keep_slugs or _expand_slugs({slug}) & protection.slugs or _flow_state_is_parked(f)
            ):
                reason = "held, live or parked flow"
            elif pr_match or state_match:
                reason = finished_pr_verdict(key)
            elif _mtime(f) > now_ts - retention_days * 86400:
                reason = f"stray file within the {retention_days}d retention window"
            if reason:
                kept.append(f"{rel_path} ({reason})")
                continue
            destination = None
            if archive and key is not None:
                destination = s_dir / f"{key[0]}_pr{key[1]}_archive" / f.name
            label = f"{rel_path} -> {format_rel(destination, root)}" if destination else rel_path
            if dry_run:
                processed.append(f"[dry-run] {label}")
                continue
            try:
                if destination:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(f), str(destination))
                else:
                    f.unlink()
                processed.append(label)
            except OSError as error:
                kept.append(f"{rel_path} (could not remove: {error})")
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
    for s_dir in _subagent_dirs(root):
        if not s_dir.is_dir():
            continue
        for item in sorted(s_dir.iterdir()):
            if not item.is_dir() or not SUBAGENT_ARCHIVE_DIR.match(item.name):
                continue
            if item.name.startswith(FOREIGN_SUBAGENT_PREFIXES):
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


@dataclass(frozen=True)
class TodoProtection:
    slugs: set[str]
    bean_ids: set[str]
    referencing_texts: list[str]
    commands: list[str]
    recent_after: float
    live_bean_ids: frozenset[str] = frozenset()


def _flow_commands(commands: list[str]) -> list[str]:
    flow_markers = ("run_holon_flow.py", "holon flow", "holon-flow", "watch_limits.py", "sandbox_executor")
    return [
        command
        for command in commands
        if "clean_workspace.py" not in command and any(marker in command for marker in flow_markers)
    ]


def _bean_ids_in_flow_commands(commands: list[str]) -> set[str]:
    bean_ids: set[str] = set()
    for command in _flow_commands(commands):
        bean_ids.update(re.findall(r"--bean[= ]+([0-9]{4})(?![0-9])", command))
        bean_ids.update(re.findall(r"intent-([0-9]{4})-", command))
    return bean_ids


def _read_text_or_empty(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _checkpoint_texts(wt_path: Path) -> list[str]:
    flow_dir = wt_path / ".holon" / "flow"
    if not flow_dir.is_dir():
        return []
    return [_read_text_or_empty(cp) for cp in sorted(flow_dir.glob("checkpoint-*.json"))]


def _todo_protection(root: Path, recent_hours: float, commands: list[str] | None = None) -> TodoProtection:
    commands = _list_process_commands() if commands is None else commands
    raw_slugs: set[str] = set()
    referencing_texts: list[str] = []
    if _has_active_or_parked_checkpoint(root):
        raw_slugs.update(_worktree_slugs(root))
        referencing_texts.extend(_checkpoint_texts(root))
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
                    referencing_texts.append(_read_text_or_empty(lock_path))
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
                    referencing_texts.extend(_checkpoint_texts(wt_dir))
    slugs = _expand_slugs(raw_slugs)
    bean_ids = _bean_ids_in_flow_commands(commands)
    todo_dir = root / "todo"
    if todo_dir.is_dir():
        for intent_path in todo_dir.glob("intent-[0-9][0-9][0-9][0-9]-*"):
            if _todo_candidate_slugs(intent_path) & slugs:
                bean_ids.add(intent_path.name.removeprefix("intent-")[:4])
    return TodoProtection(
        slugs=slugs,
        bean_ids=bean_ids | _open_bean_ids(root),
        live_bean_ids=frozenset(bean_ids),
        referencing_texts=referencing_texts,
        commands=commands,
        recent_after=time.time() - recent_hours * 3600,
    )


def bean_status(root: Path, bean_id: str) -> str | None:
    for bean_path in sorted((root / ".beans").glob(f"*-{bean_id}--*.md")):
        match = re.search(r"^status:\s*(\S+)", _read_text_or_empty(bean_path), re.MULTILINE)
        if match:
            return match.group(1).strip("'\"")
    return None


def _open_bean_ids(root: Path) -> set[str]:
    open_ids: set[str] = set()
    beans_dir = root / ".beans"
    if not beans_dir.is_dir():
        return open_ids
    for bean_path in beans_dir.glob("*-[0-9][0-9][0-9][0-9]--*.md"):
        match = re.search(r"-([0-9]{4})--", bean_path.name)
        status = re.search(r"^status:\s*(\S+)", _read_text_or_empty(bean_path), re.MULTILINE)
        if match and (not status or status.group(1).strip("'\"") not in CLOSED_BEAN_STATUSES):
            open_ids.add(match.group(1))
    return open_ids


def _todo_candidate_slugs(todo_path: Path) -> set[str]:
    raw: set[str] = set()
    stem = re.sub(r"\.log(\.attempt\d+)?$", "", todo_path.name)
    stem = stem.removesuffix(todo_path.suffix) if stem == todo_path.name else stem
    for prefix in ("intent-", "flow-"):
        stem = stem.removeprefix(prefix)
    if stem:
        raw.add(stem)
        if stem.startswith("modified-"):
            raw.add(stem.removeprefix("modified-"))
        without_bean = re.sub(r"^\d+-", "", stem)
        if without_bean:
            raw.add(without_bean)
    if todo_path.suffix == ".json":
        data = _read_checkpoint_json(todo_path)
        if data and isinstance(data.get("slug"), str) and data["slug"].strip():
            raw.add(data["slug"].strip())
    return _expand_slugs(raw)


def _is_recently_modified(todo_path: Path, recent_after: float) -> bool:
    try:
        return todo_path.stat().st_mtime > recent_after
    except OSError:
        return True


def _is_protected_todo_file(todo_path: Path, protection: TodoProtection) -> bool:
    if _is_recently_modified(todo_path, protection.recent_after):
        return True
    if any(todo_path.name in text for text in protection.referencing_texts):
        return True
    if set(re.findall(r"(?<![0-9])[0-9]{4}(?![0-9])", todo_path.name)) & protection.bean_ids:
        return True
    candidates = _todo_candidate_slugs(todo_path)
    if candidates & protection.slugs:
        return True
    for command in protection.commands:
        if "clean_workspace.py" in command:
            continue
        if re.search(rf"(?<![\w.-]){re.escape(todo_path.name)}(?![\w.-])", command):
            return True
        if any(_names_slug_in_flow_command(command, slug) for slug in candidates):
            return True
    return False


def _is_transient_todo_file(item: Path) -> bool:
    if not item.is_file():
        return False
    if item.name.startswith("intent-") or ATTEMPT_LOG.search(item.name):
        return True
    return item.suffix in (".tmp", ".log", ".bak")


def clean_todo_files(
    root: Path, dry_run: bool, recent_hours: float = DEFAULT_TODO_RECENT_HOURS, commands: list[str] | None = None
) -> tuple[list[str], list[str]]:
    todo_dir = root / "todo"
    purged: list[str] = []
    preserved: list[str] = []

    if not todo_dir.exists() or not todo_dir.is_dir():
        return purged, preserved

    protection = _todo_protection(root, recent_hours, commands=commands)
    for item in sorted(todo_dir.iterdir()):
        if item.name == ".gitkeep" or item.name.startswith("bean-triage-"):
            preserved.append(item.name)
            continue

        if not _is_transient_todo_file(item) or _is_protected_todo_file(item, protection):
            preserved.append(item.name)
            continue

        if dry_run:
            purged.append(f"[dry-run] {item.name}")
        else:
            try:
                item.unlink()
                purged.append(item.name)
            except OSError:
                pass

    return purged, preserved


def _flow_todo_candidates(todo_dir: Path, slugs: set[str]) -> tuple[list[Path], set[str]]:
    expanded = _expand_slugs(slugs)
    flow_files: list[Path] = []
    bean_ids: set[str] = set()
    for item in sorted(todo_dir.iterdir()):
        if not item.is_file():
            continue
        is_log = item.name.startswith("flow-") and (item.suffix == ".log" or ATTEMPT_LOG.search(item.name))
        is_intent = re.match(r"^intent-([0-9]{4})-", item.name) and item.suffix == ".json"
        if (is_log or is_intent) and _todo_candidate_slugs(item) & expanded:
            flow_files.append(item)
            if is_intent:
                bean_ids.add(item.name[len("intent-") : len("intent-") + 4])
    return flow_files, bean_ids


def clean_flow_todo_files(
    root: Path,
    slugs: set[str],
    dry_run: bool,
    recent_hours: float = DEFAULT_TODO_RECENT_HOURS,
    commands: list[str] | None = None,
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    todo_dir = root / "todo"
    if not slugs or not todo_dir.is_dir():
        return removed, kept
    protection = _todo_protection(root, recent_hours, commands=commands)
    for slug in sorted(slugs):
        slug_removed, slug_kept = _clean_one_flow_todo(root, todo_dir, slug, dry_run, recent_hours, protection)
        removed += slug_removed
        kept += slug_kept
    return removed, kept


def _clean_one_flow_todo(
    root: Path, todo_dir: Path, slug: str, dry_run: bool, recent_hours: float, protection: TodoProtection
) -> tuple[list[str], list[str]]:
    removed: list[str] = []
    kept: list[str] = []
    flow_files, bean_ids = _flow_todo_candidates(todo_dir, {slug})
    live_bean = bean_ids & protection.live_bean_ids
    coverage = [
        item
        for bean_id in sorted(bean_ids)
        for item in sorted(todo_dir.glob(f"intent-coverage-{bean_id}*.json"))
        if re.match(rf"^intent-coverage-{bean_id}(?![0-9])", item.name)
    ]
    for item in flow_files + coverage:
        bean_match = re.match(r"^intent-(?:coverage-)?([0-9]{4})", item.name)
        status = bean_status(root, bean_match.group(1)) if bean_match else None
        if bean_match and status not in CLOSED_BEAN_STATUSES:
            kept.append(f"{item.name} (bean {bean_match.group(1)} is {status or 'missing'})")
        elif _is_recently_modified(item, protection.recent_after):
            kept.append(f"{item.name} (modified within {recent_hours:g}h)")
        elif live_bean or _is_protected_todo_file(item, protection):
            kept.append(f"{item.name} (referenced by a live or parked flow or held lock)")
        elif dry_run:
            removed.append(f"[dry-run] {item.name}")
        else:
            try:
                item.unlink()
                removed.append(item.name)
            except OSError as error:
                kept.append(f"{item.name} (could not remove: {error})")
    return removed, kept


def _run_lock_slugs(lock_path: Path) -> set[str]:
    raw = {lock_path.stem.removeprefix(RUN_LOCK_PREFIX)}
    data = _read_checkpoint_json(lock_path)
    if data and isinstance(data.get("slug"), str) and data["slug"].strip():
        raw.add(data["slug"].strip())
    return _expand_slugs(raw)


def _unlink_if_unheld(lock_path: Path, dry_run: bool) -> bool:
    try:
        fd = os.open(lock_path, os.O_RDWR)
    except OSError:
        return False
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            return False
        try:
            if os.stat(lock_path).st_ino != os.fstat(fd).st_ino:
                return False
            if not dry_run:
                # why: unlinking while we hold the flock lets a runner that opened the old inode detect the swap
                os.unlink(lock_path)
            return True
        except OSError:
            return False
        finally:
            with contextlib.suppress(OSError):
                fcntl.flock(fd, fcntl.LOCK_UN)
    finally:
        os.close(fd)


def prune_stale_run_locks(root: Path, dry_run: bool) -> tuple[list[str], list[str]]:
    pruned: list[str] = []
    kept: list[str] = []
    apps_root = root / "apps"
    if not apps_root.is_dir():
        return pruned, kept
    commands = _list_process_commands()
    for repo_dir in sorted(apps_root.iterdir()):
        bare_dir = repo_dir / ".git"
        if not bare_dir.is_dir():
            continue
        for lock_path in sorted(bare_dir.glob(f"{RUN_LOCK_PREFIX}*.lock")):
            label = format_rel(lock_path, root)
            slugs = _run_lock_slugs(lock_path)
            named_by_runner = any(_names_slug_in_flow_command(command, slug) for command in commands for slug in slugs)
            if named_by_runner or not _unlink_if_unheld(lock_path, dry_run):
                kept.append(label)
                continue
            pruned.append(f"[dry-run] {label}" if dry_run else label)
    return pruned, kept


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
    args = parser.parse_args()

    root = Path.cwd()
    refusal = harness_root_guard.real_workspace_refusal("clean_workspace", "working directory", root)
    if refusal:
        raise SystemExit(refusal)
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
                try:
                    sync_main.sync_main_worktree(main_wt)
                    print("  • Fast-forwarded main to origin/main")
                except sync_main.SyncError as error:
                    print(f"  • main not fast-forwarded: {error}")

    # 2. Subagent cleanups
    if clean_all or args.subagent_only:
        print("\n▶ Auditing .subagent review artifacts...")
        kept_subagent: list[str] = []
        scope = SubagentScope(
            keep_prs=frozenset(tuple(ref.split("#", 1)) for ref in args.keep_pr if "#" in ref),
            keep_slugs=frozenset(args.keep_slug),
        )
        purged_subagent = clean_subagent_files(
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

        pruned_archives = prune_archived_subagent_bundles(root, args.dry_run, retention_days=args.retention_days)
        if pruned_archives:
            print(
                f"  • Pruned {len(pruned_archives)} expired archived file(s) "
                f"(>{args.retention_days}d): {', '.join(pruned_archives)}"
            )

    # 3. Todo cleanups
    if clean_all or args.todo_only:
        print("\n▶ Auditing todo/ scratchpad...")
        purged_todo, preserved_todo = clean_todo_files(root, args.dry_run, recent_hours=args.todo_recent_hours)
        if purged_todo:
            print(f"  • Cleaned {len(purged_todo)} transient file(s): {', '.join(purged_todo)}")
        else:
            print("  • Zero transient scratch files in todo/.")
        print(f"  • Preserved persistent files: {', '.join(preserved_todo)}")

    if clean_all or args.git_only:
        print("\n▶ Pruning stale flow run locks...")
        pruned_locks, kept_locks = prune_stale_run_locks(root, args.dry_run)
        print(f"  • Pruned {len(pruned_locks)} stale run lock(s); kept {len(kept_locks)} held or named by a runner.")

    print("\n═════════════════════════════════════════════════════════════════════")
    print("✅  Workspace cleanup audit completed.")
    print("═════════════════════════════════════════════════════════════════════\n")


if __name__ == "__main__":
    main()
