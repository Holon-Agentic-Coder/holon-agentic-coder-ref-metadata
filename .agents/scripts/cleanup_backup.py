from __future__ import annotations

import filecmp
import shutil
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
from pathlib import Path

from harness_shell import git, git_checked

TRUNK_REF = "refs/remotes/origin/main"
OBSERVABILITY_RECORDS = ("turns.jsonl", "overhead.jsonl")


class BackupFailed(RuntimeError):
    pass


def backup_stamp() -> str:
    return datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")


def _free_path(path: Path) -> Path:
    candidates = (path.with_name(f"{path.stem}-{number}{path.suffix}") for number in range(2, 1000))
    return path if not path.exists() else next(place for place in candidates if not place.exists())


def bundle_refs(repo: Path | str, refs: Sequence[str], target: Path) -> Path | None:
    has_trunk = git(repo, "rev-parse", "--verify", "--quiet", TRUNK_REF).returncode == 0
    without_trunk = ["--not", TRUNK_REF] if has_trunk else []
    unmerged = [
        ref
        for ref in refs
        if git_checked(repo, "rev-list", "-n", "1", ref, *without_trunk, error=BackupFailed).stdout.strip()
    ]
    if not unmerged:
        return None
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
    except OSError as error:
        raise BackupFailed(f"{target.parent}: {error}") from error
    bundle = _free_path(target).resolve()
    git_checked(repo, "bundle", "create", str(bundle), *unmerged, *without_trunk, error=BackupFailed)
    git_checked(repo, "bundle", "verify", str(bundle), error=BackupFailed)
    return bundle


def origin_tips(repo: Path | str, branches: Sequence[str]) -> dict[str, str]:
    tips = {
        branch: git(repo, "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}").stdout.strip()
        for branch in branches
    }
    return {branch: tip for branch, tip in tips.items() if tip}


def delete_on_origin(repo: Path | str, tips_before_backup: Mapping[str, str]) -> bool:
    # why: a push or fetch after the backup moves the branch, and then origin refuses to delete the unsaved commit
    leases = [f"--force-with-lease=refs/heads/{branch}:{tip}" for branch, tip in tips_before_backup.items()]
    deletions = [f":refs/heads/{branch}" for branch in tips_before_backup]
    return bool(deletions) and git(repo, "push", *leases, "origin", *deletions).returncode == 0


def _copy(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    if source.is_dir() and not source.is_symlink():
        shutil.copytree(source, target, symlinks=True)
        return
    shutil.copy2(source, target, follow_symlinks=False)
    if not source.is_symlink() and not filecmp.cmp(source, target, shallow=False):
        raise BackupFailed(f"{target} differs from {source}")


def _holds_all_of(target: Path, source: Path) -> bool:
    return target.is_file() and target.read_bytes().startswith(source.read_bytes())


def _copy_record(source: Path, target: Path) -> None:
    if not source.is_file() or _holds_all_of(target, source):
        return
    grown = target.is_file() and _holds_all_of(source, target)
    _copy(source, target if grown else _free_path(target))


def save_records(place: Path, backup_dir: Path, baseline_dir: Path, stamp: str) -> None:
    slug = place.name.removeprefix("flow-")
    try:
        for name in OBSERVABILITY_RECORDS:
            _copy_record(place / ".holon" / "observability" / name, baseline_dir / f"{slug}.{name}")
        for checkpoint in sorted((place / ".holon" / "flow").glob("*.json")):
            _copy(checkpoint, backup_dir / f"{place.name}-{stamp}.flow" / checkpoint.name)
    except OSError as error:
        raise BackupFailed(f"records of {place}: {error}") from error


def _save_uncommitted(place: Path, backup_dir: Path, stamp: str) -> None:
    status = git_checked(place, "status", "--porcelain", "-z", "-uall", error=BackupFailed).stdout
    if not status:
        return
    backup_dir.mkdir(parents=True, exist_ok=True)
    patch = _free_path(backup_dir / f"{place.name}-{stamp}.patch").resolve()
    # why: git writes the patch itself, because decoding it here would change CRLF lines and fail on other encodings
    git_checked(place, "diff", "--binary", f"--output={patch}", "HEAD", error=BackupFailed)
    if git(place, "diff", "--cached", "--quiet").returncode != 0:
        staged = _free_path(backup_dir / f"{place.name}-{stamp}.staged.patch").resolve()
        git_checked(place, "diff", "--cached", "--binary", f"--output={staged}", "HEAD", error=BackupFailed)
    listing = git_checked(place, "ls-files", "-z", "--others", "--exclude-standard", error=BackupFailed).stdout
    for name in filter(None, listing.split("\0")):
        _copy(place / name, backup_dir / f"{place.name}-{stamp}.untracked" / name)


def save_worktree(place: Path, backup_dir: Path, baseline_dir: Path, stamp: str) -> None:
    if not place.exists():
        return
    save_records(place, backup_dir, baseline_dir, stamp)
    if git(place, "symbolic-ref", "-q", "HEAD").returncode != 0:
        bundle_refs(place, ["HEAD"], backup_dir / f"{place.name}-{stamp}.head.bundle")
    try:
        _save_uncommitted(place, backup_dir, stamp)
    except (OSError, UnicodeError) as error:
        raise BackupFailed(f"uncommitted files of {place}: {error}") from error
