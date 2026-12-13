from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from ast_metrics import IGNORED_DIRS

_PINNED_SHA_RE = re.compile(r"@[0-9a-fA-F]{40}(?:\s|$|#)")

_DOCKER_FROM_RE = re.compile(r"^\s*FROM(?:\s+--platform=\S+)?\s+(\S+)(?:\s+AS\s+(\S+))?", re.IGNORECASE)

_USES_RE = re.compile(r"^\s*(?:-\s*)?uses:\s*['\"]?([^'\"\s#]+)")

_MYPY_TOOL_RE = re.compile(r"\[tool\.mypy\b|(?<![\w.-])mypy(?![\w-])")

_PYRIGHT_TOOL_RE = re.compile(r"\[tool\.(?:based)?pyright\b|(?<![\w.-])(?:based)?pyright(?![\w-])")

_TY_TOOL_RE = re.compile(r"\[tool\.ty\b|(?<![\w.-])ty(?![\w-])")


def _scan_dockerfile(path: Path, relpath: str) -> list[dict[str, Any]]:
    unpinned: list[dict[str, Any]] = []
    aliases: set[str] = {"scratch"}
    for line_no, raw_line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        match = _DOCKER_FROM_RE.match(stripped)
        if not match:
            continue
        image = match.group(1)
        alias = match.group(2)
        if not image.startswith("$") and image.lower() not in aliases and "@sha256:" not in image:
            unpinned.append({"path": relpath, "line": line_no, "image": image})
        if alias:
            aliases.add(alias.lower())
    return unpinned


def _typecheckers_named_in(text: str) -> set[str]:
    found: set[str] = set()
    if _MYPY_TOOL_RE.search(text):
        found.add("mypy")
    if _PYRIGHT_TOOL_RE.search(text):
        found.add("pyright")
    if _TY_TOOL_RE.search(text):
        found.add("ty")
    return found


def _is_ignored_path(path: Path) -> bool:
    return any(part in IGNORED_DIRS for part in path.parts)


def _unpinned_actions_in(text: str, rel: str) -> list[dict[str, Any]]:
    unpinned: list[dict[str, Any]] = []
    for line_no, line in enumerate(text.splitlines(), start=1):
        match = _USES_RE.match(line)
        if not match:
            continue
        ref = match.group(1)
        if ref.startswith("./") or ref.startswith("docker://"):
            continue
        if not _PINNED_SHA_RE.search(ref):
            unpinned.append({"path": rel, "line": line_no, "uses": ref})
    return unpinned


def _unpinned_docker_from(repo_root: Path) -> list[dict[str, Any]]:
    unpinned_docker: list[dict[str, Any]] = []
    for df in sorted(repo_root.rglob("Dockerfile*")):
        if not df.is_file() or _is_ignored_path(df):
            continue
        unpinned_docker.extend(_scan_dockerfile(df, df.relative_to(repo_root).as_posix()))
    return unpinned_docker


def audit_tooling_and_supply_chain(repo_root: Path) -> dict[str, Any]:
    typecheckers: set[str] = set()
    pyproject_files = [p for p in sorted(repo_root.rglob("pyproject.toml")) if not _is_ignored_path(p)]
    for pyproject in pyproject_files:
        typecheckers |= _typecheckers_named_in(pyproject.read_text(encoding="utf-8", errors="replace"))

    workflow_dir = repo_root / ".github" / "workflows"
    workflow_files = sorted(workflow_dir.glob("*.y*ml")) if workflow_dir.is_dir() else []
    unpinned_actions: list[dict[str, Any]] = []
    for wf in workflow_files:
        text = wf.read_text(encoding="utf-8", errors="replace")
        typecheckers |= _typecheckers_named_in(text)
        unpinned_actions.extend(_unpinned_actions_in(text, wf.relative_to(repo_root).as_posix()))

    unpinned_docker = _unpinned_docker_from(repo_root)

    return {
        "static_typecheckers_configured": sorted(typecheckers),
        "workflow_file_count": len(workflow_files),
        "unpinned_github_actions_count": len(unpinned_actions),
        "unpinned_github_actions": unpinned_actions[:15],
        "unpinned_docker_from_count": len(unpinned_docker),
        "unpinned_docker_from": unpinned_docker[:15],
    }
