#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from urllib.parse import quote

import issue_ref
import main_ci_check

ROOT = Path(__file__).resolve().parents[4]

DEFAULT_BASE_BRANCH = "main"
BRANCH_REF_PREFIXES = ("refs/heads/", "refs/remotes/origin/", "origin/")
DEFAULT_TIMEOUT_SECONDS = 1200
BASE_CI_PENDING_ENV = "HOLON_BASE_CI_PENDING_SECONDS"
GITHUB_ORIGIN = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
CRITICAL_PRIORITY_LABELS = frozenset({"priority:p0", "critical"})


def github_repo(worktree: Path) -> str | None:
    done = subprocess.run(
        ["git", "-C", str(worktree), "remote", "get-url", "origin"], capture_output=True, text=True, check=False
    )
    match = GITHUB_ORIGIN.search(done.stdout.strip()) if done.returncode == 0 else None
    return match.group(1) if match else None


def _strip_branch_prefixes(raw: str) -> str:
    name = raw.strip()
    for prefix in BRANCH_REF_PREFIXES:
        if name.startswith(prefix):
            name = name.removeprefix(prefix)
            break
    return name or DEFAULT_BASE_BRANCH


def flow_base_branch(intent_data: dict) -> str:
    return _strip_branch_prefixes(str(intent_data.get("target_branch") or ""))


def pending_timeout_seconds(env: Mapping[str, str] | None = None) -> float:
    raw = ((os.environ if env is None else env).get(BASE_CI_PENDING_ENV) or "").strip()
    try:
        value = float(raw)
    except ValueError:
        return float(DEFAULT_TIMEOUT_SECONDS)
    return value if value > 0 else float(DEFAULT_TIMEOUT_SECONDS)


def starting_base_sha_for_worktree(worktree: Path, base: str, slug: str = "") -> str | None:
    clean_base = _strip_branch_prefixes(base)
    candidates = [worktree]
    if worktree.name == "main" and slug:
        clean_slug = re.sub(r"[^a-zA-Z0-9_\-]+", "-", slug.strip()).strip("-") or "flow"
        sibling = worktree.parent / f"flow-{clean_slug}"
        if sibling.is_dir():
            candidates = [sibling]
    for candidate in candidates:
        if not candidate.exists():
            continue
        try:
            done = subprocess.run(
                ["git", "-C", str(candidate), "merge-base", "HEAD", f"refs/remotes/origin/{clean_base}"],
                capture_output=True,
                text=True,
                check=False,
            )
        except OSError:
            continue
        sha = done.stdout.strip() if done.returncode == 0 else ""
        if sha:
            return sha
    return None


def declares_repairs_base(intent_data: Mapping[str, object], checkpoint: Path | None) -> bool:
    if intent_data.get("repairs_base") is True:
        return True
    if checkpoint is None:
        return False
    try:
        recorded = json.loads(checkpoint.read_text(encoding="utf-8"))["intent_data"]["repairs_base"]
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return recorded is True


def open_critical_issue(issue: str) -> bool:
    if issue_ref.gh_issue_state(issue) != "open":
        return False
    return bool(CRITICAL_PRIORITY_LABELS & set(issue_ref.gh_issue_labels(issue)))


def base_red_refusal(
    repo: str,
    repairs_issue: str | None,
    base: str = DEFAULT_BASE_BRANCH,
    api: main_ci_check.Api = main_ci_check.gh_api,
    timeout: float | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    starting_base_sha: str | None = None,
) -> str | None:
    effective_timeout = pending_timeout_seconds() if timeout is None else timeout
    try:
        head = api(f"repos/{repo}/commits/{quote(base, safe='/')}")["sha"]
        ci = main_ci_check.settled_ci(
            api,
            repo,
            head,
            effective_timeout,
            sleep=sleep,
            clock=clock,
            settle_on_capacity_cancel=True,
            settle_on_queued_only=True,
            settle_on_merge_queue_green=True,
        )
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError) as error:
        return f"Refusing to start: could not read {repo} {base} CI ({error}); a flow never starts on unknown CI."
    short = ci.sha[:8]
    if ci.state == main_ci_check.GREEN:
        return None
    if ci.state == main_ci_check.PENDING:
        if ci.queued_only or ci.merge_queue_green:
            return None
        if starting_base_sha and starting_base_sha != ci.sha:
            with contextlib.suppress(subprocess.CalledProcessError, OSError, KeyError, ValueError):
                starting_ci = main_ci_check.commit_ci(api, repo, starting_base_sha)
                if starting_ci.state == main_ci_check.GREEN or starting_ci.merge_queue_green:
                    return None
        return (
            f"Refusing to start: {repo} {base} `{short}` CI still pending after {int(effective_timeout)} s; "
            "re-run once it settles."
        )
    if repairs_issue is not None:
        if open_critical_issue(repairs_issue):
            return None
        return (
            f"Refusing to start: --repairs-base {repairs_issue} does not name an open critical issue; "
            f"{repo} {base} `{short}` is red ({', '.join(ci.failing)})."
        )
    return (
        f"Refusing to start: {repo} {base} `{short}` is red, failing {', '.join(ci.failing)}. "
        "HOLD LAUNCHES and resumes until it is green; only the repair flow starts, with --repairs-base <issue> "
        "naming the open critical issue for the red base."
    )


def base_ci_refusal(
    worktree: Path,
    base: str,
    repairs_issue: str | None,
    *,
    starting_base_sha: str | None = None,
    timeout: float | None = None,
) -> str | None:
    repo = github_repo(worktree)
    if repo is None:
        return None
    return base_red_refusal(
        repo,
        repairs_issue,
        base,
        timeout=timeout,
        starting_base_sha=starting_base_sha,
    )
