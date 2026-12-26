#!/usr/bin/env python3
from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import time
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import quote

import flow_outage
import issue_ref
import main_ci_check
from harness_shell import utc_stamp

ROOT = Path(__file__).resolve().parents[4]

DEFAULT_BASE_BRANCH = "main"
BRANCH_REF_PREFIXES = ("refs/heads/", "refs/remotes/origin/", "origin/")
DEFAULT_TIMEOUT_SECONDS = 1200
BASE_CI_PENDING_ENV = "HOLON_BASE_CI_PENDING_SECONDS"
DEFAULT_RED_WAIT_SECONDS = 3600
RED_WAIT_ENV = "HOLON_BASE_CI_RED_WAIT_SECONDS"
WAIT_LOG_SECONDS = 180
SUPERSEDED_HEADS = 3
API_CALL_SECONDS = 30
NETWORK_RETRY_SECONDS = sum(flow_outage.PREFLIGHT_NETWORK_RETRY_DELAYS) + 2 * API_CALL_SECONDS * (
    len(flow_outage.PREFLIGHT_NETWORK_RETRY_DELAYS) + 1
)
CI_READ_ERRORS = (subprocess.CalledProcessError, subprocess.TimeoutExpired, OSError, KeyError, ValueError)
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


def red_wait_seconds(env: Mapping[str, str] | None = None) -> float:
    raw = ((os.environ if env is None else env).get(RED_WAIT_ENV) or "").strip()
    try:
        value = int(raw)
    except ValueError:
        return float(DEFAULT_RED_WAIT_SECONDS)
    return float(value if value >= 0 else DEFAULT_RED_WAIT_SECONDS)


@dataclass(frozen=True)
class WaitLimits:
    pending: float
    red: float

    @property
    def longest(self) -> float:
        return max(self.pending, self.red)

    def after(self, elapsed: float) -> WaitLimits:
        return WaitLimits(max(0.0, self.pending - elapsed), max(0.0, self.red - elapsed))


def wait_limits() -> WaitLimits:
    return WaitLimits(pending_timeout_seconds(), red_wait_seconds())


def longest_step_seconds() -> float:
    return wait_limits().longest + NETWORK_RETRY_SECONDS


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
        data = json.loads(checkpoint.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    recorded = [holder.get("intent_data") for holder in (data, data.get("context")) if isinstance(holder, dict)]
    return any(isinstance(intent, dict) and intent.get("repairs_base") is True for intent in recorded)


def open_critical_issue(issue: str) -> bool:
    if issue_ref.gh_issue_state(issue) != "open":
        return False
    return bool(CRITICAL_PRIORITY_LABELS & set(issue_ref.gh_issue_labels(issue)))


def log_wait(message: str) -> None:
    print(f"[{utc_stamp()}] {message}", flush=True)


def gh_api_with_limit(path: str) -> Any:
    try:
        return json.loads(subprocess.check_output(["gh", "api", path], text=True, timeout=API_CALL_SECONDS))
    except subprocess.TimeoutExpired as error:
        raise TimeoutError(f"gh api {path} timed out after {API_CALL_SECONDS} s") from error


def _api_within(seconds: float, api: main_ci_check.Api) -> main_ci_check.Api:
    end = time.monotonic() + seconds + API_CALL_SECONDS

    def call(path: str) -> Any:
        if time.monotonic() > end:
            raise TimeoutError(f"the base CI wait timed out before gh api {path}")
        return api(path)

    return call


def within_one_limit(check: Callable[..., str | None], red_waits: bool = True) -> Callable[[], str | None]:
    limits = wait_limits() if red_waits else WaitLimits(pending_timeout_seconds(), 0.0)
    started: float | None = None

    def call() -> str | None:
        nonlocal started
        if started is None:
            started = time.monotonic()
            return check(limits=limits)
        # why: a retry after a network failure continues the same wait instead of starting a new full one
        return check(limits=limits.after(time.monotonic() - started))

    return call


def _base_head_ci(api: main_ci_check.Api, repo: str, base: str) -> main_ci_check.CommitCi:
    head = api(f"repos/{repo}/commits/{quote(base, safe='/')}")["sha"]
    return main_ci_check.commit_ci(api, repo, head)


def _wait_line(repo: str, base: str, ci: main_ci_check.CommitCi, left: float) -> str:
    cause = f"is red: {', '.join(ci.failing_runs)}" if ci.state == main_ci_check.RED else "CI is pending"
    return f"Base CI: {repo} {base} `{ci.sha[:8]}` {cause}; waiting up to {int(left)} s more for a green {base}."


@dataclass
class _WaitLog:
    log: Callable[[str], None]
    due: float = 0
    logged: tuple[str, str] = ("", "")

    def note(self, repo: str, base: str, ci: main_ci_check.CommitCi, now: float, deadline: float) -> None:
        if now >= self.due or self.logged != (ci.sha, ci.state):
            self.log(_wait_line(repo, base, ci, deadline - now))
            self.due, self.logged = now + WAIT_LOG_SECONDS, (ci.sha, ci.state)


@dataclass
class _Deadline:
    start: float
    limits: WaitLimits
    red_since: float | None = None

    def of(self, ci: main_ci_check.CommitCi, now: float) -> float:
        if ci.state == main_ci_check.RED and self.red_since is None:
            self.red_since = now
        if self.red_since is None:
            return self.start + self.limits.pending
        latest = self.start + self.limits.longest
        return min(self.red_since + self.limits.red, latest) if ci.state == main_ci_check.RED else latest


def _is_green(ci: main_ci_check.CommitCi) -> bool:
    return ci.state == main_ci_check.GREEN or ci.merge_queue_green


def _still_pending_heads(
    superseded: list[str], before: main_ci_check.CommitCi | None, newest: main_ci_check.CommitCi
) -> list[str]:
    if newest.state != main_ci_check.PENDING:
        return []
    if before is None or before.sha == newest.sha:
        return superseded
    # why: a base that moves faster than its CI would otherwise never be seen green
    return [*superseded, before.sha][-SUPERSEDED_HEADS:] if before.state == main_ci_check.PENDING else []


def _settled_base_ci(
    repo: str,
    base: str,
    api: main_ci_check.Api,
    limits: WaitLimits,
    sleep: Callable[[float], None],
    clock: Callable[[], float],
    log: Callable[[str], None],
) -> tuple[main_ci_check.CommitCi, float | None]:
    deadline = _Deadline(clock(), limits)
    waiting = _WaitLog(log)
    api = _api_within(limits.longest, api)
    ci: main_ci_check.CommitCi | None = None
    superseded: list[str] = []
    while True:
        try:
            newest = _base_head_ci(api, repo, base)
            superseded = _still_pending_heads(superseded, ci, newest)
            green = _is_green(newest) or any(_is_green(main_ci_check.commit_ci(api, repo, sha)) for sha in superseded)
        except CI_READ_ERRORS as error:
            if ci is None:
                raise
            now = clock()
            if now >= deadline.of(ci, now):
                return ci, deadline.of(ci, now) - deadline.start
            log(f"Base CI: could not read {repo} {base} CI ({error}); trying again.")
        else:
            ci, now = newest, clock()
            until = deadline.of(ci, now)
            # why: queued jobs on a newer commit do not show that a base seen red is repaired
            if green or (ci.queued_only and deadline.red_since is None):
                return ci, None
            if now >= until:
                return ci, until - deadline.start
            waiting.note(repo, base, ci, now, until)
        sleep(main_ci_check.POLL_SECONDS)


def base_red_refusal(
    repo: str,
    repairs_issue: str | None,
    base: str = DEFAULT_BASE_BRANCH,
    api: main_ci_check.Api = gh_api_with_limit,
    limits: WaitLimits | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.monotonic,
    starting_base_sha: str | None = None,
    log: Callable[[str], None] = log_wait,
) -> str | None:
    limits = limits or wait_limits()
    if repairs_issue is not None:
        limits = WaitLimits(limits.pending, 0.0)
    try:
        ci, waited = _settled_base_ci(repo, base, api, limits, sleep, clock, log)
    except CI_READ_ERRORS as error:
        return f"Refusing to start: could not read {repo} {base} CI ({error}); a flow never starts on unknown CI."
    if waited is None:
        return None
    short = ci.sha[:8]
    if ci.state == main_ci_check.PENDING:
        if starting_base_sha and starting_base_sha != ci.sha:
            with contextlib.suppress(*CI_READ_ERRORS):
                starting_ci = main_ci_check.commit_ci(_api_within(0, api), repo, starting_base_sha)
                if starting_ci.state == main_ci_check.GREEN or starting_ci.merge_queue_green:
                    return None
        return (
            f"Refusing to start: {repo} {base} `{short}` CI still pending after {int(waited)} s; "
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
        f"Refusing to start: {repo} {base} `{short}` is red after {int(waited)} s of waiting, failing "
        f"{', '.join(ci.failing_runs)}. "
        "HOLD LAUNCHES and resumes until it is green; only the repair flow starts, with --repairs-base <issue> "
        "naming the open critical issue for the red base."
    )


def base_ci_refusal(
    worktree: Path,
    base: str,
    repairs_issue: str | None,
    *,
    starting_base_sha: str | None = None,
    limits: WaitLimits | None = None,
) -> str | None:
    repo = github_repo(worktree)
    if repo is None:
        return None
    return base_red_refusal(
        repo,
        repairs_issue,
        base,
        limits=limits,
        starting_base_sha=starting_base_sha,
    )
