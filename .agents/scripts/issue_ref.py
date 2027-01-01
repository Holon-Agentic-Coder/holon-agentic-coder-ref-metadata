from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from harness_shell import run_cmd

GITHUB_OWNER = "Holon-Agentic-Coder"
ISSUE_REF_RE = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)#(\d+)$")
INTENT_ISSUE_PREFIX_RE = re.compile(r"^intent-([a-z][a-z0-9-]*?)-(\d+)-")
CLOSED_ISSUE_STATES = frozenset({"closed"})

IssueFetcher = Callable[[str], str | None]


def split_issue_ref(ref: str) -> tuple[str, int]:
    match = ISSUE_REF_RE.match(str(ref).strip())
    if match is None:
        raise ValueError(f"issue reference must look like <repo>#<number>, got {ref!r}")
    return match.group(1), int(match.group(2))


def is_issue_ref(ref: object) -> bool:
    return isinstance(ref, str) and ISSUE_REF_RE.match(ref.strip()) is not None


def issue_key(ref: str) -> str:
    repo, number = split_issue_ref(ref)
    return f"{repo}-{number}"


def issue_ref_from_intent_name(name: str) -> str | None:
    match = INTENT_ISSUE_PREFIX_RE.match(name)
    return f"{match.group(1)}#{match.group(2)}" if match else None


def repo_from_worktree(worktree: Path | str | None) -> str | None:
    parts = Path(worktree).parts if worktree is not None else ()
    return next((parts[idx + 1] for idx in range(len(parts) - 2, -1, -1) if parts[idx] == "apps"), None)


def resolve_issue_ref(
    issue: object, intent_path: Path | str | None = None, worktree: Path | str | None = None
) -> str | None:
    raw = str(issue).strip() if issue else ""
    from_intent = issue_ref_from_intent_name(Path(intent_path).name) if intent_path is not None else None
    if not raw:
        return from_intent
    if raw.isdigit():
        repo = from_intent.split("#", 1)[0] if from_intent else repo_from_worktree(worktree)
        return f"{repo}#{raw}" if repo else raw
    return raw


def _gh_issue_field(ref: str, field: str, cwd: Path | None, jq: str | None = None) -> str | None:
    try:
        repo, number = split_issue_ref(ref)
    except ValueError:
        return None
    code, out, _ = run_cmd(
        [
            "gh",
            "issue",
            "view",
            str(number),
            "--repo",
            f"{GITHUB_OWNER}/{repo}",
            "--json",
            field,
            "--jq",
            jq or f".{field}",
        ],
        cwd,
    )
    return out if code == 0 else None


def gh_issue_body(ref: str) -> str | None:
    return _gh_issue_field(ref, "body", None)


def gh_issue_comments(ref: str) -> list[str] | None:
    raw = _gh_issue_field(ref, "comments", None, jq="[.comments[].body]")
    if raw is None:
        return None
    try:
        bodies = json.loads(raw)
    except ValueError:
        return None
    return [str(body) for body in bodies] if isinstance(bodies, list) else None


def gh_issue_labels(ref: str) -> tuple[str, ...]:
    raw = _gh_issue_field(ref, "labels", None, jq=".labels[].name")
    return tuple(line.strip().lower() for line in raw.splitlines() if line.strip()) if raw else ()


def gh_issue_state(ref: str) -> str | None:
    state = _gh_issue_field(ref, "state", None)
    return state.lower() if state else None
