#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".agents" / "scripts"))

import main_ci_check  # noqa: E402
import new_bean  # noqa: E402

BASE_BRANCH = "main"
DEFAULT_TIMEOUT_SECONDS = 600
GITHUB_ORIGIN = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
OPEN_STATUS = re.compile(r"^status:\s*(todo|draft|in-progress)\s*$", re.MULTILINE)
CRITICAL_PRIORITY = re.compile(r"^priority:\s*critical\s*$", re.MULTILINE)


def github_repo(worktree: Path) -> str | None:
    done = subprocess.run(
        ["git", "-C", str(worktree), "remote", "get-url", "origin"], capture_output=True, text=True, check=False
    )
    match = GITHUB_ORIGIN.search(done.stdout.strip()) if done.returncode == 0 else None
    return match.group(1) if match else None


def open_critical_bean(beans_dir: Path, bean_id: str) -> bool:
    matches = sorted(beans_dir.glob(f"{new_bean.PREFIX}-{bean_id}--*.md"))
    if len(matches) != 1:
        return False
    text = matches[0].read_text(encoding="utf-8")
    return bool(OPEN_STATUS.search(text) and CRITICAL_PRIORITY.search(text))


def main_red_refusal(
    repo: str,
    fix_bean: str | None,
    api: main_ci_check.Api = main_ci_check.gh_api,
    beans_dir: Path = ROOT / ".beans",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> str | None:
    try:
        head = api(f"repos/{repo}/commits/{BASE_BRANCH}")["sha"]
        ci = main_ci_check.settled_ci(api, repo, head, timeout, sleep=sleep, clock=clock)
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError) as error:
        return (
            f"Refusing to start: could not read {repo} {BASE_BRANCH} CI ({error}); a flow never starts on unknown CI."
        )
    short = ci.sha[:8]
    if ci.state == main_ci_check.GREEN:
        return None
    if ci.state == main_ci_check.PENDING:
        return (
            f"Refusing to start: {repo} {BASE_BRANCH} `{short}` CI still pending after {int(timeout)} s; "
            "re-run once it settles."
        )
    if fix_bean is not None:
        if open_critical_bean(beans_dir, fix_bean):
            return None
        return (
            f"Refusing to start: --main-red-fix {fix_bean} does not name an open critical bean; "
            f"{repo} {BASE_BRANCH} `{short}` is red ({', '.join(ci.failing)})."
        )
    return (
        f"Refusing to start: {repo} {BASE_BRANCH} `{short}` is red, failing {', '.join(ci.failing)}. "
        "HOLD LAUNCHES and resumes until it is green; only the fix flow starts, with --main-red-fix <bean> naming "
        "the open critical main-red bean."
    )


def main_ci_refusal(worktree: Path, fix_bean: str | None) -> str | None:
    repo = github_repo(worktree)
    if repo is None:
        return None
    return main_red_refusal(repo, fix_bean)
