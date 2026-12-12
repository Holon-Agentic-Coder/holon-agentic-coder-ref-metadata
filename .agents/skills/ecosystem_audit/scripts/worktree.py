from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class RepoTarget:
    name: str
    input_path: Path
    git_dir: Path
    ref: str
    commit_sha: str


def _git_output(args: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "--no-optional-locks", *args],
        cwd=str(cwd) if cwd is not None else None,
        capture_output=True,
        text=True,
        check=False,
    )


def discover_repos(root: Path) -> list[Path]:
    apps_dir = root / "apps"
    if apps_dir.is_dir():
        found: list[Path] = []
        for child in sorted(apps_dir.iterdir()):
            if not child.is_dir():
                continue
            if (child / ".git").exists() or (child / "main" / ".git").exists():
                found.append(child)
        return found
    if (root / ".git").exists():
        return [root]
    return []


def _resolve_gitfile(gitfile: Path) -> Path:
    text = gitfile.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if line.startswith("gitdir:"):
            raw = line.split(":", 1)[1].strip()
            gitdir = Path(raw)
            if not gitdir.is_absolute():
                gitdir = (gitfile.parent / gitdir).resolve()
            commondir_file = gitdir / "commondir"
            if commondir_file.is_file():
                rel_common = commondir_file.read_text(encoding="utf-8").strip()
                return (gitdir / rel_common).resolve()
            return gitdir.resolve()
    raise ValueError(f"Malformed .git file without gitdir pointer: {gitfile}")


def resolve_git_dir(path: Path) -> Path:
    resolved = path.resolve()
    dot_git = resolved / ".git"
    if dot_git.is_dir():
        return dot_git.resolve()
    if dot_git.is_file():
        return _resolve_gitfile(dot_git)
    main_dir = resolved / "main"
    if (main_dir / ".git").exists():
        return resolve_git_dir(main_dir)
    probe = _git_output(["rev-parse", "--git-common-dir"], cwd=resolved)
    if probe.returncode == 0 and probe.stdout.strip():
        candidate = Path(probe.stdout.strip())
        if not candidate.is_absolute():
            candidate = resolved / candidate
        return candidate.resolve()
    raise ValueError(f"Not a git repository or bare worktree root: {path}")


def resolve_ref(git_dir: Path, requested_ref: str | None) -> tuple[str, str]:
    candidates = [requested_ref] if requested_ref else ["origin/main", "main", "HEAD"]
    for candidate in candidates:
        res = _git_output(["--git-dir", str(git_dir), "rev-parse", "--verify", f"{candidate}^{{commit}}"])
        if res.returncode == 0 and res.stdout.strip():
            return candidate, res.stdout.strip()
    target = requested_ref or ", ".join(candidates)
    raise ValueError(f"Could not resolve commit for ref ({target}) in {git_dir}")


def build_repo_target(path: Path, requested_ref: str | None = None) -> RepoTarget:
    resolved = path.resolve()
    name = resolved.parent.name if resolved.name == "main" and resolved.parent.name else resolved.name
    git_dir = resolve_git_dir(resolved)
    ref, commit_sha = resolve_ref(git_dir, requested_ref)
    return RepoTarget(name=name, input_path=resolved, git_dir=git_dir, ref=ref, commit_sha=commit_sha)


@contextmanager
def temporary_worktree(git_dir: Path, commit_sha: str, prefix: str = "ecosystem-audit-") -> Generator[Path]:
    tmp_dir = Path(tempfile.mkdtemp(prefix=prefix))
    added = False
    try:
        res = _git_output(["--git-dir", str(git_dir), "worktree", "add", "--detach", str(tmp_dir), commit_sha])
        if res.returncode != 0:
            detail = (res.stderr or res.stdout).strip()
            raise RuntimeError(f"Failed to create detached worktree for {commit_sha}: {detail}")
        added = True
        yield tmp_dir
    finally:
        if added:
            _git_output(["--git-dir", str(git_dir), "worktree", "remove", "--force", str(tmp_dir)])
        shutil.rmtree(tmp_dir, ignore_errors=True)
        _git_output(["--git-dir", str(git_dir), "worktree", "prune"])
