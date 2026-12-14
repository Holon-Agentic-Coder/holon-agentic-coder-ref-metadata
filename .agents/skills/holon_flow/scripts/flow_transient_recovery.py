from __future__ import annotations

import json
import re
import subprocess
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from flow_failure import is_code_halt
from flow_outage import is_transient_network_message
from gh_retry import gh_error_tail, run_gh_with_retry

DEFAULT_TRANSIENT_RETRY_CAP = 2
DEFAULT_RERUN_TIMEOUT_SECONDS = 900.0
DEFAULT_RERUN_POLL_SECONDS = 30.0
_STAGE_ENTER_RE = re.compile(r"Entering stage:\s*(\w+)", re.IGNORECASE)
_RUN_URL_RE = re.compile(r"https?://[^/\s]+/[^/\s]+/[^/\s]+/actions/runs/(\d+)")
_RUN_CMD_RE = re.compile(r"\bgh\s+run\s+(?:view|rerun|watch)\s+(\d+)")
_RUN_ID_RE = re.compile(r"\brun[_ ]?id\s*[=:]\s*(\d+)", re.IGNORECASE)
_GHA_CACHE_NOT_FOUND_RE = re.compile(
    r"ERROR:\s*not_found\b|(?:failed\s+to\s+export\s+cache|cache\s+export|gha\s+cache)[^\n]{0,120}(?:\bnot_found\b|\b404\b)",
    re.IGNORECASE,
)
_CAPACITY_CANCEL_TEXT_RE = re.compile(
    r"(?:cancel(?:l?ed|ing)[^\n]{0,160}(?:0\s+steps?|zero\s+steps?|capacity|lost\s+communication"
    r"|runner\s+did\s+not\s+respond|before\s+any\s+step))"
    r"|(?:(?:0\s+steps?|zero\s+steps?|capacity)[^\n]{0,160}cancel(?:l?ed|ing))",
    re.IGNORECASE,
)
_CONNECTION_ERROR_RE = re.compile(
    r"\bConnection\s+error\.|RemoteDisconnected|ConnectionResetError|ConnectionAbortedError|BrokenPipeError"
    r"|ChunkedEncodingError|httpx\.ConnectError|requests\.exceptions\.ConnectionError|network\s+disconnect",
    re.IGNORECASE,
)
_NON_TRANSIENT_RE = re.compile(
    r"Stage\s+3\s+refused|touch\s+set\s+overlaps|scope\s+violation|outside\s+declared\s+scope"
    r"|forbidden\s+flag|prettier\s+check\s+failed|CHANGES_REQUESTED|review\s+verdict:\s*reject"
    r"|FAILED\s+tests/|\bAssertionError\b|\bSyntaxError:|\bImportError:|\bModuleNotFoundError:"
    r"|\bpytest\b[^\n]{0,80}\bfailed\b|\bty\s+check\b[^\n]{0,80}\bfailed\b|\bruff\b[^\n]{0,80}\bfailed\b",
    re.IGNORECASE,
)
_FAILED_CONCLUSIONS = frozenset({"failure", "cancelled", "timed_out", "startup_failure"})

GhCommandRunner = Callable[[list[str], Path], subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class TransientRecoveryResult:
    should_retry: bool
    reason: str | None
    from_stage: str | None
    run_id: str | None
    message: str


def _default_gh_runner(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return run_gh_with_retry(args, cwd)


def has_non_transient_failure(output: str) -> bool:
    if is_code_halt(output) or _NON_TRANSIENT_RE.search(output):
        return True
    entered = [match.group(1).lower() for match in _STAGE_ENTER_RE.finditer(output)]
    has_review = "[Review Loop]" in output or "Stage 4" in output or bool(_RUN_URL_RE.search(output))
    return bool(entered and entered[-1] not in ("review", "calibrate") and not has_review)


def detect_transient_signature(text: str, jobs: list[dict[str, Any]] | None = None) -> str | None:
    if not text and not jobs:
        return None
    if _GHA_CACHE_NOT_FOUND_RE.search(text):
        return "gha_cache_not_found"
    if _CAPACITY_CANCEL_TEXT_RE.search(text) or (
        jobs and any(str(j.get("conclusion") or "").lower() == "cancelled" and not (j.get("steps") or []) for j in jobs)
    ):
        return "capacity_cancelled_zero_step"
    if _CONNECTION_ERROR_RE.search(text) or is_transient_network_message(text):
        return "connection_error"
    return None


def extract_run_id(output: str) -> str | None:
    for pattern in (_RUN_URL_RE, _RUN_CMD_RE, _RUN_ID_RE):
        if matches := pattern.findall(output):
            return str(matches[-1])
    return None


def _current_branch(worktree: Path | None) -> str | None:
    if worktree is None or not (worktree / ".git").exists():
        return None
    try:
        res = subprocess.run(
            ["git", "-C", str(worktree), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True,
            text=True,
            check=False,
            timeout=15,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    branch = res.stdout.strip()
    return branch if res.returncode == 0 and branch and branch != "HEAD" else None


def _gh_json_payload(args: list[str], worktree: Path, gh_runner: GhCommandRunner) -> Any:
    res = gh_runner(args, worktree)
    if res.returncode != 0 or not res.stdout.strip():
        return None
    try:
        return json.loads(res.stdout)
    except ValueError:
        return None


def _find_failed_run_id(output: str, worktree: Path | None, gh_runner: GhCommandRunner) -> str | None:
    if extracted := extract_run_id(output):
        return extracted
    if worktree is None or not worktree.is_dir():
        return None
    args = ["run", "list", "--json", "databaseId,status,conclusion", "--limit", "10"]
    if branch := _current_branch(worktree):
        args.extend(["--branch", branch])
    runs = _gh_json_payload(args, worktree, gh_runner)
    if not isinstance(runs, list):
        return None
    for run in runs:
        if (
            isinstance(run, dict)
            and str(run.get("conclusion") or "").lower() in _FAILED_CONCLUSIONS
            and run.get("databaseId") is not None
        ):
            return str(run["databaseId"])
    return None


def _inspect_run_for_transient(run_id: str, worktree: Path, gh_runner: GhCommandRunner) -> tuple[str | None, bool]:
    payload = _gh_json_payload(["run", "view", run_id, "--json", "conclusion,jobs"], worktree, gh_runner)
    raw_jobs = payload.get("jobs") if isinstance(payload, dict) else None
    jobs = [j for j in raw_jobs if isinstance(j, dict)] if isinstance(raw_jobs, list) else []
    if sig := detect_transient_signature("", jobs=jobs):
        return sig, False
    log_res = gh_runner(["run", "view", run_id, "--log-failed"], worktree)
    if log_res.returncode != 0:
        return None, False
    log_text = f"{log_res.stdout}\n{log_res.stderr}"
    if has_non_transient_failure(log_text):
        return None, True
    return detect_transient_signature(log_text, jobs=jobs), False


def _rerun_and_wait(
    run_id: str,
    worktree: Path,
    gh_runner: GhCommandRunner,
    wait_timeout: float,
    poll_interval: float,
    sleep: Callable[[float], None],
    info: Callable[[str], None],
) -> tuple[bool, str]:
    rerun_res = gh_runner(["run", "rerun", run_id, "--failed"], worktree)
    if rerun_res.returncode != 0:
        return False, f"gh run rerun {run_id} --failed failed ({gh_error_tail(rerun_res)})"
    info(f"Triggered gh run rerun {run_id} --failed; waiting up to {wait_timeout:g} s for completion.")
    waited = 0.0
    while True:
        data = _gh_json_payload(["run", "view", run_id, "--json", "status,conclusion"], worktree, gh_runner)
        if isinstance(data, dict) and str(data.get("status") or "").lower() == "completed":
            conclusion = str(data.get("conclusion") or "unknown").lower()
            return conclusion in ("success", "neutral", "skipped"), f"rerun of CI run {run_id} ended ({conclusion})"
        if waited >= wait_timeout:
            return False, f"timed out waiting {wait_timeout:g} s for CI run {run_id} rerun"
        step = min(poll_interval, wait_timeout - waited)
        sleep(step)
        waited += step


def _resolve_signature_and_run(
    output: str, worktree: Path | None, runner: GhCommandRunner
) -> tuple[str | None, str | None, bool]:
    signature = detect_transient_signature(output)
    should_lookup = bool(signature) or "[Review Loop]" in output or "Stage 4" in output
    run_id = _find_failed_run_id(output, worktree, runner) if should_lookup else extract_run_id(output)
    if signature is None and run_id is not None and worktree is not None:
        signature, blocked = _inspect_run_for_transient(run_id, worktree, runner)
        return signature, run_id, blocked
    return signature, run_id, False


def _maybe_rerun_ci(
    signature: str,
    run_id: str | None,
    worktree: Path | None,
    runner: GhCommandRunner,
    wait_timeout: float,
    poll_interval: float,
    pause: Callable[[float], None],
    log_info: Callable[[str], None],
) -> tuple[bool, bool, str]:
    if run_id is None or worktree is None:
        return False, True, ""
    if signature == "connection_error":
        # why: a resolver Connection error. alongside a failed CI run (PR #806) also needs transient CI jobs rerun
        ci_sig, blocked = _inspect_run_for_transient(run_id, worktree, runner)
        if blocked:
            return True, False, "non-transient CI log failure; failing closed."
        if ci_sig is None:
            return False, True, ""
    ok, detail = _rerun_and_wait(run_id, worktree, runner, wait_timeout, poll_interval, pause, log_info)
    return True, ok, detail


def attempt_transient_recovery(
    output: str,
    *,
    worktree: Path | None,
    retries_used: int,
    retry_cap: int = DEFAULT_TRANSIENT_RETRY_CAP,
    gh_runner: GhCommandRunner | None = None,
    wait_timeout: float = DEFAULT_RERUN_TIMEOUT_SECONDS,
    poll_interval: float = DEFAULT_RERUN_POLL_SECONDS,
    sleep: Callable[[float], None] | None = None,
    warn: Callable[[str], None] | None = None,
    info: Callable[[str], None] | None = None,
) -> TransientRecoveryResult:
    if has_non_transient_failure(output):
        return TransientRecoveryResult(False, None, None, None, "non-transient failure; refusing auto-recovery.")
    runner, log_warn = gh_runner or _default_gh_runner, warn or (lambda _msg: None)
    signature, run_id, blocked = _resolve_signature_and_run(output, worktree, runner)
    if blocked:
        return TransientRecoveryResult(False, None, None, run_id, "non-transient CI log failure; failing closed.")
    if signature is None:
        return TransientRecoveryResult(False, None, None, run_id, "no transient CI/runner signature matched.")
    if retries_used >= retry_cap:
        msg = f"Transient failure '{signature}' detected, but retry cap ({retry_cap}) is exhausted."
        log_warn(msg)
        return TransientRecoveryResult(False, signature, None, run_id, msg)
    ran_ci, ok, detail = _maybe_rerun_ci(
        signature, run_id, worktree, runner, wait_timeout, poll_interval, sleep or time.sleep, info or (lambda _m: None)
    )
    if not ok:
        log_warn(f"Transient CI recovery failed: {detail}")
        return TransientRecoveryResult(False, signature, None, run_id, detail)
    suffix = f"{signature}; {detail}" if ran_ci else signature
    return TransientRecoveryResult(
        True, signature, "review", run_id, f"Recovered transient failure ({suffix}); resuming --from-stage review."
    )
