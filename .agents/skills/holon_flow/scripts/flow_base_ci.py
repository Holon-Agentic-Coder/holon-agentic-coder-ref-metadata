#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / ".agents" / "scripts"))

import main_ci_check  # noqa: E402
import new_bean  # noqa: E402

DEFAULT_BASE_BRANCH = "main"
BRANCH_REF_PREFIXES = ("refs/heads/", "refs/remotes/origin/", "origin/")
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


def flow_base_branch(intent_data: dict) -> str:
    name = str(intent_data.get("target_branch") or "").strip()
    for prefix in BRANCH_REF_PREFIXES:
        if name.startswith(prefix):
            name = name.removeprefix(prefix)
            break
    return name or DEFAULT_BASE_BRANCH


def open_critical_bean(beans_dir: Path, bean_id: str) -> bool:
    matches = sorted(beans_dir.glob(f"{new_bean.PREFIX}-{bean_id}--*.md"))
    if len(matches) != 1:
        return False
    text = matches[0].read_text(encoding="utf-8")
    return bool(OPEN_STATUS.search(text) and CRITICAL_PRIORITY.search(text))


def base_red_refusal(
    repo: str,
    repairs_bean: str | None,
    base: str = DEFAULT_BASE_BRANCH,
    api: main_ci_check.Api = main_ci_check.gh_api,
    beans_dir: Path = ROOT / ".beans",
    timeout: float = DEFAULT_TIMEOUT_SECONDS,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
) -> str | None:
    try:
        head = api(f"repos/{repo}/commits/{quote(base, safe='/')}")["sha"]
        ci = main_ci_check.settled_ci(api, repo, head, timeout, sleep=sleep, clock=clock)
    except (subprocess.CalledProcessError, OSError, KeyError, ValueError) as error:
        return f"Refusing to start: could not read {repo} {base} CI ({error}); a flow never starts on unknown CI."
    short = ci.sha[:8]
    if ci.state == main_ci_check.GREEN:
        return None
    if ci.state == main_ci_check.PENDING:
        return (
            f"Refusing to start: {repo} {base} `{short}` CI still pending after {int(timeout)} s; "
            "re-run once it settles."
        )
    if repairs_bean is not None:
        if open_critical_bean(beans_dir, repairs_bean):
            return None
        return (
            f"Refusing to start: --repairs-base {repairs_bean} does not name an open critical bean; "
            f"{repo} {base} `{short}` is red ({', '.join(ci.failing)})."
        )
    return (
        f"Refusing to start: {repo} {base} `{short}` is red, failing {', '.join(ci.failing)}. "
        "HOLD LAUNCHES and resumes until it is green; only the repair flow starts, with --repairs-base <bean> "
        "naming the open critical bean for the red base."
    )


def base_ci_refusal(worktree: Path, base: str, repairs_bean: str | None) -> str | None:
    repo = github_repo(worktree)
    if repo is None:
        return None
    return base_red_refusal(repo, repairs_bean, base)
