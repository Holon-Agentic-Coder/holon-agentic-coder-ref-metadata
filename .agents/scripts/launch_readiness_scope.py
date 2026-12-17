from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path

from harness_shell import git_stdout
from launch_readiness_paths import GLOB_CHARACTERS, intent_files

BASE_REF = "origin/main"


def _on_base(repo_dir: Path, path: str) -> bool:
    return git_stdout(repo_dir, "cat-file", "-t", f"{BASE_REF}:{path}") is not None


def missing_scope_paths(intent: Mapping[str, object], repo_dir: Path) -> list[str]:
    missing = []
    for path in sorted(intent_files(dict(intent))):
        if GLOB_CHARACTERS & set(path) or _on_base(repo_dir, path.rstrip("/")):
            continue
        parent = Path(path.rstrip("/")).parent.as_posix()
        if parent != "." and not _on_base(repo_dir, parent):
            missing.append(path)
    return missing


def scope_path_refusal(intent: Mapping[str, object] | None, repo_dir: Path | None) -> str | None:
    if intent is None or repo_dir is None or git_stdout(repo_dir, "rev-parse", "--verify", BASE_REF) is None:
        return None
    missing = missing_scope_paths(intent, repo_dir)
    if not missing:
        return None
    return (
        f"Refused (scope-path): these scope paths are neither on {BASE_REF} nor a new file under a directory "
        f"that exists there; use the exact repo-root-relative path: {', '.join(missing)}"
    )
