#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import io
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import time
from collections.abc import Callable, Generator, Sequence
from datetime import datetime
from pathlib import Path
from typing import IO, Any

import independent_check
from flow_base_ci import (
    base_ci_refusal,
    flow_base_branch,
    starting_base_sha_for_worktree,
    within_one_limit,
)
from flow_batch_readiness import record_batch_readiness
from flow_control import (
    active_runner_refusal,
    attach_flow_log,
    format_flow_list,
    list_supervised_flows,
    stop_supervised_flow,
)
from flow_docker import (
    active_docker_stage,
    docker_stage_context,
    is_docker_daemon_error,
    resolve_flow_stage,
    wait_for_docker_daemon,
)
from flow_env import AuthRouteMissing, build_flow_env
from flow_failure import CODE_HALT_MESSAGE, exit_failure_text, is_code_halt
from flow_fallback import resolve_model_arg
from flow_fallback import resolve_next_model as fallback_next_model
from flow_gates import budget_change_refusal, forbidden_flag_refusal, foreground_run_refusal, non_default_runner_refusal
from flow_holon_check import holon_launch_check, qualified_issue
from flow_issue_only import discovered_slug, issue_number, launch_clock, provisional_slug
from flow_outage import (
    OUTAGE_RETRY_EXIT_CODE,
    PREFLIGHT_PROBE_CACHE_SECONDS,
    flow_passed_preflight,
    is_outage_give_up,
    parse_overlapping_files,
    retry_preflight_check,
)
from flow_process import DETACHED_ENV, detach_flow_process, execution_hooks
from flow_process import execute_flow_process as _run_engine_process
from flow_quota import (
    LIMIT_WAIT_EXCEEDED_EXIT_CODE,
    is_account_wide_quota,
    limit_wait_exceeded_message,
    limit_wait_max_seconds,
    parse_quota_reset,
    parse_relative_quota_reset,
    quota_probe_refusal,
    record_quota_marker,
)
from flow_recovery import (
    clear_run_record,
    reap_orphaned_containers,
    record_active_run_id,
    resumable_checkpoint_for_launch,
    save_interrupted_checkpoint,
)
from flow_registry import (
    FlowClaimError,
    claim_flow,
    clear_released_slot,
    is_timing_measurement_intent,
    mark_slot_released,
    registry_admission_refusal,
    release_flow_claim,
    update_flow_claim_phase,
)
from flow_repair_mark import checkpoint_allows_repair, unproven_repair_refusal
from flow_resume_hint import stop_hint_lines
from flow_runs import record_flow_run
from flow_state import find_live_branch_pr, write_running_state
from flow_target import target_description, target_mismatch_refusal
from flow_targeted_tests import TARGETED_TEST_ARGUMENTS, full_suite_constraint_refusal, targeted_test_flags
from flow_transient_recovery import DEFAULT_TRANSIENT_RETRY_CAP, attempt_transient_recovery
from flow_worktree import clean_slug as sanitize_slug
from flow_worktree import refresh_stale_flow_worktree
from gh_retry import gh_error_tail, run_gh_with_retry
from harness_shell import utc_stamp, without_guard
from host_power import host_kept_awake
from host_sleep import FlowHeartbeat, battery_power_warning, dead_run_message, mark_dead_run_interrupted
from intent_coverage import coverage_refusal, full_suite_refusal
from launch_readiness import (
    assumption_schema_refusal,
    compatibility_refusal,
    launch_admission_refusal,
    launch_refusal,
    maintainer_only_acceptance_refusal,
    prototype_path,
    prototype_text,
    reserved_path_refusal,
)
from launch_readiness_checks import launch_advisories
from launch_readiness_criteria import criteria_warnings
from launch_readiness_hygiene import (
    budget_headroom_refusal,
    harness_reference_refusal,
    slug_length_refusal,
    unverified_ratchet_refusal,
)
from launch_readiness_resume import (
    intent_branch_scope_refusal,
    plan_branch_pick_refusal,
    prettier_check_refusal,
)
from resume_amendment import dropped_fields_refusal, narrowing_amendment_refusal
from resume_catch_up import catch_up_refusal
from resume_plan import read_flow_checkpoint
from resume_preflight import resume_preflight_refusal
from resume_retire import PlanRetireFailed, retire_plan_branches
from runner_image import stale_runner_image_refusal
from slot_keeper_queue import configured_cap

COLOR_BOLD = "\033[1m"
COLOR_GREEN = "\033[1;32m"
COLOR_RED = "\033[1;31m"
COLOR_YELLOW = "\033[1;33m"
COLOR_CYAN = "\033[1;36m"
COLOR_RESET = "\033[0m"

DEFAULT_TARGET_WORKTREE = Path("apps/holon-agentic-coder/main")

OVERLAP_POLL_SECONDS = 60
OVERLAP_REFUSAL = "Stage 3 refused: the touch set overlaps"

QUOTA_ERROR_PATTERNS = [
    "hit your session limit",
    "session limit reached",
    "insufficient_quota",
    "resource_exhausted",
    "quota exceeded",
    "quota exhausted",
    "quota_exhausted",
    "usage limit reached",
    "hit your usage limit",
    "hit your limit",
    "rate_limit_exceeded",
    "too many requests",
    "http 429",
    "status 429",
    "credit balance is too low",
    "monthly spend limit",
    "spend limit",
]

PROVIDER_WIDE_QUOTA_PATTERNS = [
    "org's monthly spend limit",
    "organization spending limit",
    "credit balance is too low",
    "provider cooldown active for",
    "account-wide",
]


def _full_suite_opted_in() -> bool:
    return os.environ.get("HOLON_LAUNCH_FULL_SUITE", "").strip().lower() in {"1", "true", "yes", "on"}


def enable_line_buffering() -> None:
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            with contextlib.suppress(ValueError, OSError):
                stream.reconfigure(line_buffering=True)


def log_info(msg: str) -> None:
    print(f"{COLOR_BOLD}INFO:{COLOR_RESET} {msg}")


def log_success(msg: str) -> None:
    print(f"{COLOR_GREEN}✅ {msg}{COLOR_RESET}")


def log_warn(msg: str) -> None:
    print(f"{COLOR_YELLOW}⚠️  {msg}{COLOR_RESET}")


def log_error(msg: str) -> None:
    print(f"{COLOR_RED}❌ {msg}{COLOR_RESET}", file=sys.stderr)


def log_stage(msg: str) -> None:
    print(f"\n{COLOR_CYAN}{COLOR_BOLD}=== {msg} ==={COLOR_RESET}\n")


LOG_DIR = Path(__file__).resolve().parents[4] / "todo"
LOG_DIR_ENV = "HOLON_FLOW_LOG_DIR"
ANSI_ESCAPE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
STAMPED_LINE = re.compile(r"^\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\]")
ENGINE_STAGE_EVENT = re.compile(r"(Entering|Exited) stage: (\w+)(?: \(status=([\w-]+)\))?")


def stamp_log_line(line: str) -> str:
    clean = ANSI_ESCAPE.sub("", line).rstrip("\r")
    if not clean.strip() or STAMPED_LINE.match(clean):
        return clean
    return f"[{utc_stamp()}] {clean}"


class TimestampedLogTee:
    def __init__(self, stream: IO[str], log_handle: IO[str], echo: bool) -> None:
        self._stream = stream
        self._log = log_handle
        self._echo = echo
        self._pending = ""

    def write(self, text: str) -> int:
        if self._echo:
            try:
                self._stream.write(text)
            except (BrokenPipeError, OSError):
                self._echo = False
        *lines, self._pending = (self._pending + text).split("\n")
        for line in lines:
            self._log.write(stamp_log_line(line) + "\n")
        if lines:
            self._log.flush()
        return len(text)

    def flush(self) -> None:
        if self._echo:
            try:
                self._stream.flush()
            except (BrokenPipeError, OSError):
                self._echo = False
        self._log.flush()

    def drain(self) -> None:
        if self._pending:
            self._log.write(stamp_log_line(self._pending) + "\n")
            self._pending = ""
        self.flush()

    def __getattr__(self, name: str) -> Any:
        return getattr(self._stream, name)


def same_file(stream: IO[str], path: Path) -> bool:
    try:
        opened, named = os.fstat(stream.fileno()), os.stat(path)
    except (AttributeError, OSError, ValueError):
        return False
    return (opened.st_dev, opened.st_ino) == (named.st_dev, named.st_ino)


TEE_DETECT_SECONDS = 1.0


def other_writer_pids(path: Path) -> set[int]:
    if Path("/proc/self/fd").is_dir():
        return proc_writer_pids(path)
    lsof = shutil.which("lsof")
    if lsof is None:
        return set()
    listing = subprocess.run([lsof, "-n", "-P", "-F", "pa", "--", str(path)], capture_output=True, text=True)
    writers, pid = set(), None
    for field in listing.stdout.splitlines():
        if field.startswith("p"):
            pid = int(field[1:])
        elif field.startswith("a") and field[1:] in ("w", "u") and pid is not None:
            writers.add(pid)
    return writers - {os.getpid()}


def proc_writer_pids(path: Path, proc: Path = Path("/proc")) -> set[int]:
    target, writers = str(path.resolve()), set()
    for process in (entry for entry in proc.iterdir() if entry.name.isdigit()):
        with contextlib.suppress(OSError):
            for fd in os.listdir(process / "fd"):
                if fd_writes_to(process, fd, target):
                    writers.add(int(process.name))
    return writers - {os.getpid()}


def fd_writes_to(process: Path, fd: str, target: str) -> bool:
    try:
        if os.readlink(process / "fd" / fd) != target:
            return False
        info = (process / "fdinfo" / fd).read_text()
        flags = next(line.split()[1] for line in info.splitlines() if line.startswith("flags:"))
        return bool(int(flags, 8) & (os.O_WRONLY | os.O_RDWR))
    except (OSError, ValueError, StopIteration, IndexError):
        return False


def is_pipe(stream: IO[str]) -> bool:
    try:
        return stat.S_ISFIFO(os.fstat(stream.fileno()).st_mode)
    except (AttributeError, OSError, ValueError):
        return False


def piped_into(stream: IO[str], path: Path, wait_seconds: float = TEE_DETECT_SECONDS) -> bool:
    if not is_pipe(stream):
        return False
    deadline = time.monotonic() + wait_seconds
    while True:
        if other_writer_pids(path):
            return True
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)


def reaches_log(stream: IO[str], path: Path) -> bool:
    return same_file(stream, path) or piped_into(stream, path)


def stream_identity(stream: IO[str]) -> int | tuple[int, int]:
    try:
        opened = os.fstat(stream.fileno())
    except (AttributeError, OSError, ValueError):
        return id(stream)
    return (opened.st_dev, opened.st_ino)


def echo_flags(streams: tuple, path: Path) -> list[bool]:
    reached: dict = {}
    for stream in streams:
        key = stream_identity(stream)
        if key not in reached:
            reached[key] = reaches_log(stream, path)
    return [not reached[stream_identity(stream)] for stream in streams]


class FlowLog:
    def __init__(self, path: Path, handle: IO[str], tees: list[TimestampedLogTee], originals: tuple) -> None:
        self.path = path
        self._handle = handle
        self._tees = tees
        self._originals = originals

    def close(self) -> None:
        for tee in self._tees:
            with contextlib.suppress(OSError, ValueError):
                tee.drain()
        if sys.stdout is self._tees[0]:
            sys.stdout = self._originals[0]
        if sys.stderr is self._tees[1]:
            sys.stderr = self._originals[1]
        with contextlib.suppress(OSError, ValueError):
            self._handle.close()


def flow_log_slug(intent_path: Path) -> str | None:
    try:
        slug = json.loads(intent_path.read_text(encoding="utf-8")).get("slug")
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(slug, str) or not slug.strip():
        return None
    return truncate_slug(slug, 32) if len(slug) > 32 else slug


def open_flow_log(slug: str, argv: list[str], resuming: bool, log_dir: Path | None = None) -> FlowLog:
    log_dir = log_dir or Path(os.environ.get(LOG_DIR_ENV) or LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    path = log_dir / f"flow-{slug}.log"
    handle = path.open("a", encoding="utf-8")
    kind = "RESUME" if resuming else "LAUNCH"
    handle.write(f"[{utc_stamp()}] ===== {kind} run_holon_flow.py pid={os.getpid()} {shlex.join(argv)} =====\n")
    handle.flush()
    originals = (sys.stdout, sys.stderr)
    # why: a driver that redirects or pipes `| tee -a` into this same file would write every line a second time.
    echoes = echo_flags(originals, path)
    tees = [TimestampedLogTee(stream, handle, echo) for stream, echo in zip(originals, echoes, strict=True)]
    sys.stdout, sys.stderr = tees
    return FlowLog(path, handle, tees, originals)


HOST_SUSPEND_DRIFT_SECONDS = 30


class StepLog:
    def __init__(
        self, monotonic_clock: Callable[[], float] = time.monotonic, wall_clock: Callable[[], float] = time.time
    ) -> None:
        self.steps: list[dict] = []
        self._open: dict[str, tuple[float, float, dict]] = {}
        self._monotonic_clock = monotonic_clock
        self._wall_clock = wall_clock

    def start(self, name: str) -> None:
        if name in self._open:
            self.end(name, "superseded")
        record = {
            "step": name,
            "start": utc_stamp(),
            "end": None,
            "elapsed_seconds": None,
            "wall_seconds": None,
            "status": "running",
        }
        self.steps.append(record)
        self._open[name] = (self._monotonic_clock(), self._wall_clock(), record)
        log_info(f"step start: {name}")

    def end(self, name: str, status: str = "ok") -> None:
        if name not in self._open:
            return
        monotonic_started, wall_started, record = self._open.pop(name)
        monotonic_seconds = self._monotonic_clock() - monotonic_started
        wall_seconds = self._wall_clock() - wall_started
        record.update(
            end=utc_stamp(),
            elapsed_seconds=round(monotonic_seconds, 1),
            wall_seconds=round(wall_seconds, 1),
            status=status,
        )
        log_info(f"step end: {name} ({status}, {record['elapsed_seconds']} s, wall {record['wall_seconds']} s)")
        # why: the monotonic clock stops while the host sleeps, so wall time running ahead of it means a suspend.
        suspended_seconds = wall_seconds - monotonic_seconds
        if suspended_seconds > HOST_SUSPEND_DRIFT_SECONDS:
            log_warn(f"WARN: host suspended ~{round(suspended_seconds)} s during {name}")

    def end_matching(self, prefix: str, status: str) -> None:
        for name in [name for name in self._open if name.startswith(prefix)]:
            self.end(name, status)

    def close_open(self, status: str) -> None:
        self.end_matching("", status)

    @contextlib.contextmanager
    def step(self, name: str) -> Generator[None]:
        self.start(name)
        try:
            yield
        except BaseException:  # why: an interrupted step is still recorded as failed before the interrupt propagates
            self.end(name, "failed")
            raise
        self.end(name)


def engine_stage_tracker(
    steps: StepLog, on_stage_exit: Callable[[str, str], None] | None = None
) -> Callable[[str], None]:
    def on_line(line: str) -> None:
        event = ENGINE_STAGE_EVENT.search(line)
        if event is None:
            return
        stage = event.group(2).lower()
        name = f"stage:{stage}"
        if event.group(1) == "Entering":
            steps.start(name)
        else:
            status = event.group(3) or "ok"
            steps.end(name, status)
            if on_stage_exit is not None:
                on_stage_exit(stage, status)

    return on_line


QUOTA_SCAN_TAIL_LINES = 200


def _tail_contains_any(text: str, patterns: list[str]) -> bool:
    tail = "\n".join(exit_failure_text(text).splitlines()[-QUOTA_SCAN_TAIL_LINES:]).lower()
    return any(pattern in tail for pattern in patterns)


# why: only the exiting run's failure is scanned; prose and stepped-past quota lines misfired (PR #257)
def is_quota_error(text: str) -> bool:
    return _tail_contains_any(text, QUOTA_ERROR_PATTERNS)


def is_provider_wide_quota_error(text: str) -> bool:
    return _tail_contains_any(text, PROVIDER_WIDE_QUOTA_PATTERNS)


def resolve_next_model(agent: str, current_model: str) -> tuple[str, str] | None:
    return fallback_next_model(agent, current_model, warn=log_warn)


def run_prerequisites_check(target_worktree: Path, stage: str | None = None) -> None:
    log_info("Validating system prerequisites...")

    holon_bin = shutil.which("holon")
    if not holon_bin:
        log_error(
            "The 'holon' CLI was not found in PATH (~/.local/bin/holon).\n"
            "Run 'python3 .agents/skills/install_holon/scripts/install_holon.py' to install."
        )
        sys.exit(1)
    log_success(f"Found holon CLI at: {holon_bin}")

    resolved_stage = stage if stage is not None else active_docker_stage()
    try:
        ready, docker_err = wait_for_docker_daemon(stage=resolved_stage, log=log_info, warn=log_warn)
        if not ready:
            log_error(docker_err or "Docker daemon is not running. Please start Docker.")
            sys.exit(1)
        log_success("Docker daemon is running.")
    except FileNotFoundError:
        log_error("Docker executable not found in PATH.")
        sys.exit(1)

    if not target_worktree.exists():
        log_error(f"Target worktree does not exist: {target_worktree}")
        sys.exit(1)

    git_dir = target_worktree / ".git"
    if not git_dir.exists():
        log_error(f"Target worktree is not a valid git repository: {target_worktree}")
        sys.exit(1)

    log_success(f"Target worktree verified: {target_worktree}")


def truncate_slug(slug: str, limit: int = 32) -> str:
    if len(slug) <= limit:
        return slug
    head = slug[: limit + 1]
    cut = head[:limit] if "-" not in head[1:] else head[: head.rindex("-")]
    return cut[:limit].rstrip("-") or slug[:limit]


def directory_scope_entries(scope: object, base: Path | None = None) -> list[str]:
    if not isinstance(scope, list):
        return []
    found = []
    for entry in scope:
        if not isinstance(entry, str):
            continue
        if entry.endswith("/") or (base is not None and (base / entry).is_dir()):
            found.append(entry)
    return found


def parse_intent_file(intent_path: Path) -> dict[str, Any]:
    if not intent_path.exists():
        log_error(f"Intent file not found: {intent_path}")
        sys.exit(1)

    try:
        with open(intent_path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception as exc:  # noqa: BLE001  # why: any unreadable intent file ends the run with one clear error
        log_error(f"Failed to parse intent JSON '{intent_path}': {exc}")
        sys.exit(1)

    required_fields = ["slug", "goal"]
    missing = [f for f in required_fields if f not in data]
    if missing:
        log_error(f"Intent file missing required fields: {', '.join(missing)}")
        sys.exit(1)

    return data


def find_flow_pr(target_worktree: Path, slug: str) -> dict | None:
    res = subprocess.run(
        ["gh", "pr", "list", "--state", "open", "--json", "number,headRefName,title,url"],
        cwd=target_worktree,
        env=without_guard(),
        capture_output=True,
        text=True,
        check=True,
    )
    prs = json.loads(res.stdout)
    return next((pr for pr in prs if slug in pr["headRefName"] or slug in pr["title"].lower()), None)


CHECKS_TIMEOUT_SECONDS = 45 * 60
CHECKS_POLL_SECONDS = 30
STATE_DIR = Path(__file__).resolve().parents[4] / ".subagent"
_DEFAULT_STATE_DIR = STATE_DIR
STATE_DIR_ENV = "HOLON_FLOW_STATE_DIR"


def _effective_state_dir() -> Path:
    if STATE_DIR != _DEFAULT_STATE_DIR:
        return STATE_DIR
    override = os.environ.get(STATE_DIR_ENV)
    return Path(override) if override else STATE_DIR


def _gh_json(args: list[str], cwd: Path, sleep: Callable[[float], None] | None = None) -> Any:
    res = run_gh_with_retry(args, cwd, sleep=sleep, warn=log_warn)
    try:
        return json.loads(res.stdout) if res.stdout.strip() else None
    except ValueError:
        return None


def find_flow_pr_any_state(
    target_worktree: Path, slug: str, sleep: Callable[[float], None] | None = None
) -> dict | None:
    res = run_gh_with_retry(
        ["pr", "list", "--state", "all", "--json", "number,headRefName,title,url,state", "--limit", "100"],
        target_worktree,
        check=True,
        sleep=sleep,
        warn=log_warn,
    )
    matches = [pr for pr in json.loads(res.stdout) if slug in pr["headRefName"] or slug in pr["title"].lower()]
    matches.sort(key=lambda pr: (pr.get("state") != "OPEN", -pr["number"]))
    return matches[0] if matches else None


def wait_for_pending_checks(
    pr_number: int,
    target_worktree: Path,
    timeout: float = CHECKS_TIMEOUT_SECONDS,
    poll: float = CHECKS_POLL_SECONDS,
    sleep: Callable[[float], None] | None = None,
) -> tuple[list[dict], bool]:
    import time

    sleep = sleep or time.sleep
    waited = 0.0
    while True:
        checks = _gh_json(["pr", "checks", str(pr_number), "--json", "name,state,bucket"], target_worktree, sleep) or []
        pending = [c for c in checks if c.get("bucket") == "pending"]
        if not pending:
            return checks, False
        if waited >= timeout:
            return checks, True
        log_info(f"PR #{pr_number}: {len(pending)} check(s) still pending ({', '.join(c['name'] for c in pending)}).")
        sleep(poll)
        waited += poll


def _pr_repo_slug(url: object) -> str:
    match = re.match(r"^https?://[^/]+/([^/]+/[^/]+)/pull/\d+", str(url or ""))
    return match.group(1) if match else "{owner}/{repo}"


def _parse_api_pr_files(raw: str) -> list[str] | None:
    try:
        payload = json.loads(raw or "[]")
    except ValueError:
        return None
    if not isinstance(payload, list):
        return None
    pages = payload if (payload and isinstance(payload[0], list)) else [payload]
    return [
        str(item["filename"])
        for page in pages
        if isinstance(page, list)
        for item in page
        if isinstance(item, dict) and item.get("filename")
    ]


def _git_diff_pr_files(target_worktree: Path, base_ref: str, head_sha: str) -> list[str] | None:
    if not (target_worktree / ".git").exists() or not head_sha:
        return None
    has_head = subprocess.run(
        ["git", "-C", str(target_worktree), "cat-file", "-e", f"{head_sha}^{{commit}}"],
        env=without_guard(),
        capture_output=True,
        text=True,
        check=False,
    )
    fetch_refs = [f"+refs/heads/{base_ref}:refs/remotes/origin/{base_ref}"]
    if has_head.returncode != 0:
        fetch_refs.append(head_sha)
    subprocess.run(
        ["git", "-C", str(target_worktree), "fetch", "--no-write-fetch-head", "origin", *fetch_refs],
        env=without_guard(),
        capture_output=True,
        text=True,
        check=False,
    )
    for base_spec in (f"origin/{base_ref}", base_ref):
        diff = subprocess.run(
            ["git", "-C", str(target_worktree), "diff", "--name-only", f"{base_spec}...{head_sha}"],
            env=without_guard(),
            capture_output=True,
            text=True,
            check=False,
        )
        if diff.returncode == 0:
            return [line for line in diff.stdout.splitlines() if line]
    return None


def _fetch_pr_changed_paths(
    target_worktree: Path,
    pr_number: int,
    pr: dict[str, Any],
    info: dict[str, Any] | None,
    sleep: Callable[[float], None] | None,
) -> tuple[list[str] | None, str]:
    repo = _pr_repo_slug(pr.get("url"))
    api_res = run_gh_with_retry(
        ["api", f"repos/{repo}/pulls/{pr_number}/files", "--paginate", "--slurp"],
        target_worktree,
        sleep=sleep,
        warn=log_warn,
    )
    changed = info.get("changedFiles") if isinstance(info, dict) else None
    api_files = _parse_api_pr_files(api_res.stdout) if api_res.returncode == 0 else None
    if api_files is not None and (not isinstance(changed, int) or len(api_files) >= changed):
        return api_files, ""
    base_ref = str((info or {}).get("baseRefName") or "main")
    head_sha = str((info or {}).get("headRefOid") or pr.get("headRefName") or "")
    git_files = _git_diff_pr_files(target_worktree, base_ref, head_sha)
    if git_files is not None:
        return git_files, ""
    detail = gh_error_tail(api_res) if api_res.returncode != 0 else "PR file list truncated"
    return None, detail


def verify_pr_and_calibration(
    target_worktree: Path,
    slug: str,
    dry_run: bool = False,
    checks_timeout: float = CHECKS_TIMEOUT_SECONDS,
    checks_poll: float = CHECKS_POLL_SECONDS,
    sleep: Callable[[float], None] | None = None,
) -> dict:
    result: dict = {
        "ok": True,
        "problems": [],
        "pr": None,
        "calibration": [],
        "mergeable": None,
        "merge_state": None,
        "checks": [],
    }
    if dry_run:
        log_info("[DRY-RUN] Skipping post-flow PR verification.")
        return result

    def problem(message: str) -> None:
        log_error(message)
        result["ok"] = False
        result["problems"].append(message)

    log_stage("Verifying Pull Request & Calibration Integrity")

    try:
        pr = find_flow_pr_any_state(target_worktree, slug, sleep)
    except Exception as exc:  # noqa: BLE001  # why: an unverifiable flow is not a finished flow
        problem(f"Could not query GitHub PRs: {exc}")
        return result
    if pr is None:
        problem(f"No pull request found matching slug '{slug}'.")
        return result
    result["pr"] = pr

    pr_number = pr["number"]
    log_success(f"Found flow PR #{pr_number}: {pr['url']} ({pr['headRefName']}, {pr.get('state', 'OPEN')})")
    if pr.get("state") == "MERGED":
        result["merge_state"] = "MERGED"
        log_success(f"PR #{pr_number} is already merged; nothing more to verify.")
        return result
    if pr.get("state") == "CLOSED":
        result["merge_state"] = "CLOSED"
        problem(f"PR #{pr_number} is closed without merging.")
        return result

    info = _gh_json(
        ["pr", "view", str(pr_number), "--json", "mergeable,mergeStateStatus,baseRefName,headRefOid,changedFiles"],
        target_worktree,
        sleep,
    )
    changed_paths, diff_detail = _fetch_pr_changed_paths(target_worktree, pr_number, pr, info, sleep)
    if changed_paths is None:
        problem(f"Could not read the diff of PR #{pr_number} ({diff_detail}); the calibration report is unverified.")
    else:
        result["calibration"] = [f for f in changed_paths if "_calibration.md" in f]
        if result["calibration"]:
            log_success(f"Calibration report included in PR diff: {', '.join(result['calibration'])}")
        else:
            problem(
                f"PR #{pr_number} diff does not contain a '_calibration.md' report. "
                "Ensure Stage 5 calibration was committed and pushed to the PR branch."
            )

    if info is not None:
        result["mergeable"], result["merge_state"] = info.get("mergeable"), info.get("mergeStateStatus")
        log_info(f"PR #{pr_number} Mergeable: {result['mergeable']}, State: {result['merge_state']}")
        if result["mergeable"] == "CONFLICTING" or result["merge_state"] == "DIRTY":
            problem(
                f"PR #{pr_number} has merge conflicts against the target branch (CONFLICTING/DIRTY). "
                "Fetch origin/main, keep main's ledger rows in main's order and append only the branch's new rows, "
                "commit, and push."
            )
    else:
        problem(f"Could not read the mergeability of PR #{pr_number}.")

    checks, still_pending = wait_for_pending_checks(pr_number, target_worktree, checks_timeout, checks_poll, sleep)
    result["checks"] = checks
    if still_pending:
        problem(f"PR #{pr_number} still has pending checks after waiting {int(checks_timeout)} s.")
    return result


def execute_flow_process(
    cmd: list[str],
    dry_run: bool = False,
    env: dict[str, str] | None = None,
    on_line: Callable[[str], None] | None = None,
) -> tuple[int, str]:
    return _run_engine_process(cmd, dry_run=dry_run, env=without_guard(env), on_line=on_line, popen=subprocess.Popen)


def resolve_flow_worktree(target_worktree: Path, slug: str, dry_run: bool = False) -> Path:
    target_worktree = target_worktree.resolve()
    if target_worktree.name != "main":
        main_worktree = target_worktree.parent / "main"
        if target_worktree.exists() or not target_worktree.name.startswith("flow-") or not main_worktree.exists():
            return target_worktree
        target_worktree, slug = main_worktree, target_worktree.name.removeprefix("flow-")
    clean_slug = sanitize_slug(slug)
    flow_worktree = target_worktree.parent / f"flow-{clean_slug}"
    if flow_worktree.exists():
        log_info(f"Reusing flow worktree {flow_worktree} (the 'main' worktree stays untouched).")
        return flow_worktree
    log_info(f"Creating flow worktree {flow_worktree} from origin/main (the 'main' worktree stays untouched).")
    if dry_run:
        return flow_worktree
    for cmd in (
        ["git", "-C", str(target_worktree), "fetch", "origin", "main"],
        [
            "git",
            "-C",
            str(target_worktree),
            "worktree",
            "add",
            "--no-track",
            "-b",
            f"flow-{clean_slug}",
            str(flow_worktree),
            "origin/main",
        ],
    ):
        result = subprocess.run(cmd, env=without_guard(), capture_output=True, text=True, check=False)
        if result.returncode != 0:
            log_error(f"{' '.join(cmd)} failed: {(result.stderr or result.stdout).strip()}")
            sys.exit(1)
    return flow_worktree


def parse_relative_limit_reset(output: str) -> datetime | None:
    return parse_relative_quota_reset(output)


def parse_limit_reset(output: str) -> datetime | None:
    return parse_quota_reset(output)


def wait_for_limit_reset(reset: datetime, slug: str) -> None:
    import time
    from datetime import timedelta

    resume_at = reset + timedelta(minutes=1)
    log_warn(f"Usage limit hit; the flow will resume itself at {resume_at.strftime('%H:%M %Z') or resume_at}.")
    while True:
        remaining = (resume_at - datetime.now(resume_at.tzinfo)).total_seconds()
        if remaining <= 0:
            return
        time.sleep(min(remaining, 60))


def is_overlap_refusal(output: str) -> bool:
    return OVERLAP_REFUSAL in output


def admission_refusal_message(output: str) -> str:
    if is_overlap_refusal(output):
        return (
            "Stage 3 admission refused for a touch-set overlap; not retrying. Wait for the overlapping flow to "
            "merge, or rerun with --allow-overlap if the maintainer accepts the overlap."
        )
    return (
        "Stage 3 admission refused, and not for a touch-set overlap; not retrying. Waiting for another flow will "
        "not clear it: fix the cause the engine names in its refusal line, then resume from the checkpoint."
    )


def parse_overlapping_prs(output: str) -> list[int]:
    refusals = [line for line in output.splitlines() if OVERLAP_REFUSAL in line]
    if not refusals:
        return []
    return sorted({int(number) for number in re.findall(r"pull request #(\d+)", refusals[-1])})


def pr_state(number: int, repo_dir: Path) -> str | None:
    try:
        result = subprocess.run(
            ["gh", "pr", "view", str(number), "--json", "state", "--jq", ".state"],
            cwd=repo_dir,
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    state = result.stdout.strip().upper()
    return state if result.returncode == 0 and state else None


def wait_for_overlapping_prs(numbers: list[int], repo_dir: Path, poll_seconds: int = OVERLAP_POLL_SECONDS) -> None:
    import time

    pending = set(numbers)
    log_warn(
        "Waiting for overlapping pull request(s) "
        + ", ".join(f"#{n}" for n in sorted(pending))
        + f" to merge or close; polling every {poll_seconds} s."
    )
    while pending:
        for number in sorted(pending):
            state = pr_state(number, repo_dir)
            if state is None:
                log_warn(f"Could not read the state of pull request #{number}; will poll again.")
            elif state != "OPEN":
                log_info(f"Overlapping pull request #{number} is {state.lower()}.")
                pending.discard(number)
            else:
                log_info(f"Overlapping pull request #{number} is still open.")
        if pending:
            time.sleep(poll_seconds)


def _catch_up_exit_code(
    steps: Any,
    outcome: dict[str, Any],
    target_worktree: Path,
    slug: str,
    checkpoint: Path | None,
    from_stage: str | None,
    retired: Sequence[str],
) -> int | None:
    with steps.step("preflight:flow-branch"):
        refusal, outage = retry_preflight_check(
            lambda: catch_up_refusal(target_worktree, slug, checkpoint, from_stage, retired, log=log_info),
            label="preflight:flow-branch",
            warn=log_warn,
        )
    if refusal is None:
        return None
    log_error(refusal)
    if outage:
        outcome["outage_give_up"] = True
        return OUTAGE_RETRY_EXIT_CODE
    return 2


def _is_post_execution_resume(from_stage: str | None, checkpoint: Path | None) -> bool:
    if from_stage in ("review", "calibrate"):
        return True
    if checkpoint is None or not checkpoint.is_file():
        return False
    with contextlib.suppress(OSError, ValueError):
        data = json.loads(checkpoint.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data.get("current_stage") in ("review", "calibrate") or "execute" in data.get("completed_stages", [])
    return False


# why: above the complexity limit until its port into holon-agentic-coder lands
def run_flow(
    intent_path: Path | None,
    target_worktree: Path,
    agent: str,
    model: str,
    from_stage: str | None = None,
    checkpoint: Path | None = None,
    allow_overlap: bool = False,
    skip_preflight: bool = False,
    skip_review: bool = False,
    auto_fallback: bool = True,
    dry_run: bool = False,
    wait_on_overlap: bool = True,
    overlap_poll_seconds: int = OVERLAP_POLL_SECONDS,
    outcome: dict | None = None,
    issue: str | None = None,
    supersedes: tuple[int, ...] = (),
    repairs_base: str | None = None,
    confirm_adopt_plan: bool = False,
    retire_plans: tuple[str, ...] = (),
    accept_resume_failures: tuple[str, ...] = (),
    foreground: bool = False,
    detach: bool = False,
    exclusive_host_slot: bool = False,
    transient_retry_cap: int = DEFAULT_TRANSIENT_RETRY_CAP,
    amend_intent: bool = False,
    max_concurrent_flows: int | None = None,
    max_review_iterations: int | None = None,
) -> int:
    outcome = outcome if outcome is not None else {}
    issue_only = intent_path is None
    outcome.setdefault("intent", None if issue_only else str(intent_path))
    steps = outcome.setdefault("step_log", StepLog())
    steps.start("preflight")
    launched_at = launch_clock()
    issue_text = issue or ""
    if issue_only and issue is None:
        log_error("An issue-only launch needs --issue <repo>#<number> when no intent file is given.")
        return 2
    if issue_only and repairs_base is not None:
        log_error("--repairs-base needs the intent file; pass the intent path.")
        return 2
    if issue_only and (checkpoint is not None or from_stage is not None):
        log_error("A resume needs the intent file (slug and amendments); pass the intent path with --checkpoint.")
        return 2
    fg_refusal = foreground_run_refusal(foreground=foreground, detach=detach, dry_run=dry_run)
    if fg_refusal:
        log_error(fg_refusal)
        return 2
    if amend_intent and checkpoint is None:
        log_error("--amend-intent only applies to a resume: pass --checkpoint with the flow's checkpoint file.")
        return 2
    flag_refusal = forbidden_flag_refusal(
        {"skip_review": skip_review, "skip_preflight": skip_preflight, "allow_overlap": allow_overlap}
    )
    if flag_refusal:
        log_error(flag_refusal)
        return 2
    intent_data: dict[str, Any] = (
        {"slug": provisional_slug(issue_text)} if intent_path is None else parse_intent_file(intent_path)
    )
    slug: str = intent_data["slug"]
    if not dry_run:
        with steps.step("preflight:active-runner"):
            active_err = active_runner_refusal(target_worktree, slug, state_dir=_effective_state_dir())
        if active_err:
            log_error(active_err)
            return 2
    directories = [] if issue_only else directory_scope_entries(intent_data.get("scope"), target_worktree)
    if directories:
        log_error(
            "Intent scope must list files, never directories (a directory becomes broad touch-set globs that block "
            f"every concurrent flow at Stage 3 admission): {', '.join(directories)}"
        )
        return 2
    log_info(target_description(target_worktree))
    mismatch = None if issue_only else target_mismatch_refusal(intent_data.get("scope"), target_worktree)
    if mismatch:
        log_error(mismatch)
        return 2
    effective_intent_path = intent_path
    modified = False

    if (
        not issue_only
        and checkpoint is None
        and from_stage is None
        and (auto_chk := resumable_checkpoint_for_launch(target_worktree, slug))
    ):
        checkpoint = auto_chk
        log_info(f"Resuming existing flow from checkpoint: {checkpoint}")

    budget_refusal = budget_change_refusal(intent_data)
    if budget_refusal:
        log_error(budget_refusal)
        return 2

    repair_refusal = unproven_repair_refusal(intent_data, checkpoint, repairs_base)
    if repair_refusal:
        log_error(repair_refusal)
        return 2

    resuming = checkpoint is not None or from_stage is not None
    constraint_refusal = full_suite_constraint_refusal(intent_data)
    if constraint_refusal and resuming:
        log_warn(f"Resuming an intent without the test constraint. {constraint_refusal}")
    elif constraint_refusal:
        if issue_only:
            log_error("An issue-only launch builds an intent without it; write an intent file and pass its path.")
        log_error(constraint_refusal)
        return 2
    if resuming:
        log_info("Resuming from a checkpoint; the issue intent-coverage check is skipped.")
        if not dry_run and (
            stopped := _catch_up_exit_code(steps, outcome, target_worktree, slug, checkpoint, from_stage, retire_plans)
        ):
            return stopped
        with steps.step("preflight:resume"):
            resume_err = resume_preflight_refusal(
                target_worktree,
                slug,
                intent_data,
                checkpoint,
                from_stage,
                accept_resume_failures,
                state_dir=None if dry_run else _effective_state_dir(),
                retired=retire_plans,
                log=log_info,
            )
            if amend_intent and not resume_err:
                recorded = read_flow_checkpoint(checkpoint)
                resume_err = dropped_fields_refusal(recorded, intent_data) or narrowing_amendment_refusal(
                    recorded, intent_data
                )
        if resume_err:
            log_error(resume_err)
            return 2
    elif issue_only:
        log_info(
            "Issue-only launch: the wrapper's intent coverage, hygiene and scope checks are skipped (no intent "
            "file); Stage 1 builds the intent from the issue and refuses open blocked-by links and overlaps."
        )
    elif issue is None:
        log_warn(
            "No --issue given: the intent is NOT checked against an issue's acceptance items. Pass "
            "--issue <repo>#<number> on every launch; it will become mandatory."
        )
    else:
        delegated = holon_launch_check(intent_path, target_worktree, issue, slug, agent, model)
        if delegated.ran:
            log_info("Issue coverage: delegated to 'holon launch-check --issue'.")
            coverage = delegated.refusal
        else:
            log_warn(f"Issue coverage: holon check unavailable ({delegated.reason}); using the wrapper's own check.")
            coverage = (
                coverage_refusal(intent_data, issue)
                or (full_suite_refusal(intent_data, issue) if _full_suite_opted_in() else None)
                or maintainer_only_acceptance_refusal(intent_data, issue)
            )
        if coverage:
            log_error(coverage)
            return 2

    if issue_only:
        log_info("Issue-only launch: intent hygiene, assumption, compatibility and reserved-path checks are skipped.")
    elif not resuming:
        with steps.step("preflight:hygiene"):
            hygiene_err = (
                slug_length_refusal(intent_data)
                or harness_reference_refusal(intent_data)
                or budget_headroom_refusal(intent_data, target_worktree)
                or unverified_ratchet_refusal(intent_data)
            )
        if hygiene_err:
            log_error(hygiene_err)
            return 2
        with steps.step("preflight:assumption-schema"):
            assumption_err = assumption_schema_refusal(intent_data)
        if assumption_err:
            log_error(assumption_err)
            return 2
        with steps.step("preflight:compatibility"):
            compat_err = compatibility_refusal(intent_data, prototype_text(prototype_path(slug)))
        if compat_err:
            log_error(compat_err)
            return 2
        with steps.step("preflight:reserved-paths"):
            reserved = reserved_path_refusal(target_worktree, intent_data)
        if reserved:
            log_error(reserved)
            return 2
        for advisory in launch_advisories(intent_data, target_worktree, issue) + criteria_warnings(intent_data):
            log_warn(advisory)
    elif from_stage == "plan":
        notice, pick_err = plan_branch_pick_refusal(target_worktree, slug, from_stage, confirm_adopt_plan, retire_plans)
        if notice:
            log_info(notice)
        if pick_err:
            log_error(pick_err)
            return 2
        scope_err = intent_branch_scope_refusal(target_worktree, intent_data, from_stage)
        if scope_err:
            log_error(scope_err)
            return 2

    timing_exclusive = is_timing_measurement_intent(intent_data, exclusive_flag=exclusive_host_slot)
    if not dry_run:
        with steps.step("preflight:launch-cap"):
            cap = configured_cap(max_concurrent_flows)
            cap_err = launch_admission_refusal(intent_path, cap=cap) or registry_admission_refusal(
                _effective_state_dir(), slug, cap=cap, timing_exclusive=timing_exclusive
            )
        if cap_err:
            log_error(cap_err)
            return 2

    if not (dry_run or skip_preflight):
        with steps.step("preflight:runner-policy"):
            runner_err = non_default_runner_refusal(agent, model=model)
        if runner_err:
            log_error(runner_err)
            return 2
        with steps.step("preflight:quota"):
            quota_err = quota_probe_refusal(agent, model, from_stage=from_stage)
        if quota_err:
            log_error(quota_err)
            return 2

    base_branch = flow_base_branch(intent_data)
    if not resuming and not issue_only:
        with steps.step("preflight:worktree-refresh"):
            refresh_stale_flow_worktree(target_worktree, slug, base_branch=base_branch, dry_run=dry_run, log=log_info)

    if issue_only:
        log_info("Issue-only launch: the wrapper overlap preflight is skipped; the engine checks overlap at Stage 1.")
    if not (issue_only or dry_run or allow_overlap or _is_post_execution_resume(from_stage, checkpoint)):
        with steps.step("preflight:overlap"):
            overlap, overlap_outage = retry_preflight_check(
                lambda: launch_refusal(target_worktree, intent_data, supersedes),
                label="preflight:overlap",
                warn=log_warn,
            )
        if overlap_outage:
            outcome["outage_give_up"] = True
            log_error(
                f"[{utc_stamp()}] Connectivity outage persisted during preflight:overlap ({overlap}); "
                f"exiting with code {OUTAGE_RETRY_EXIT_CODE} to relaunch from checkpoint later."
            )
            return OUTAGE_RETRY_EXIT_CODE
        if overlap:
            log_error(overlap)
            return 2

    launcher_checks_base_ci = repairs_base is not None or (
        _is_post_execution_resume(from_stage, None if from_stage else checkpoint)
        and not checkpoint_allows_repair(checkpoint)
    )
    if not (dry_run or launcher_checks_base_ci):
        log_info("Base CI: launch preflight does not wait; the engine requires a green base before Stage 3.")
    elif not dry_run:
        starting_base = starting_base_sha_for_worktree(target_worktree, base_branch, slug) if resuming else None
        with steps.step("preflight:base-ci"):
            red_base, base_ci_outage = retry_preflight_check(
                within_one_limit(
                    lambda **limit: (
                        base_ci_refusal(
                            target_worktree, base_branch, repairs_base, starting_base_sha=starting_base, **limit
                        )
                        if starting_base
                        else base_ci_refusal(target_worktree, base_branch, repairs_base, **limit)
                    )
                ),
                label="preflight:base-ci",
                warn=log_warn,
            )
        if base_ci_outage:
            outcome["outage_give_up"] = True
            log_error(
                f"[{utc_stamp()}] Connectivity outage persisted during preflight:base-ci ({red_base}); "
                f"exiting with code {OUTAGE_RETRY_EXIT_CODE} to relaunch from checkpoint later."
            )
            return OUTAGE_RETRY_EXIT_CODE
        if red_base:
            log_error(red_base)
            return 2
        if resuming and (
            stopped := _catch_up_exit_code(steps, outcome, target_worktree, slug, checkpoint, from_stage, retire_plans)
        ):
            return stopped

    if not (dry_run or skip_preflight):
        with steps.step("preflight:runner-image"):
            stale_image = stale_runner_image_refusal(agent, log=log_info)
        if stale_image:
            log_error(stale_image)
            return 2

    if repairs_base is not None and intent_data.get("repairs_base") is not True:
        intent_data["repairs_base"] = True
        modified = True

    if modified and intent_path is not None:
        temp_intent_path = intent_path.parent / f"intent-modified-{slug}.json"
        with open(temp_intent_path, "w", encoding="utf-8") as f:
            json.dump(intent_data, f, indent=2)
        effective_intent_path = temp_intent_path

    if not issue_only:
        with steps.step("preflight:worktree"):
            target_worktree = resolve_flow_worktree(target_worktree, slug, dry_run=dry_run)
    if not dry_run:
        if not outcome.get("dead_run_logged"):
            if dead_msg := dead_run_message(_effective_state_dir(), slug):
                log_warn(dead_msg)
                outcome["dead_run_logged"] = True
            mark_dead_run_interrupted(target_worktree, slug)
        reaped = reap_orphaned_containers(target_worktree, slug, state_dir=_effective_state_dir())
        if reaped:
            log_info(f"Reaped {len(reaped)} orphaned container(s) for flow '{slug}': {', '.join(reaped)}")
    with (
        steps.step("preflight:prerequisites"),
        docker_stage_context(resolve_flow_stage(target_worktree, slug, from_stage, checkpoint)),
    ):
        run_prerequisites_check(target_worktree)

    current_agent = agent
    current_model = model
    current_from_stage = from_stage
    current_checkpoint = checkpoint
    current_allow_overlap = allow_overlap
    plans_to_retire = retire_plans if from_stage == "plan" and not dry_run else ()

    state_path: Path | None = None
    claimed = False
    if not dry_run:
        try:
            claim_flow(
                _effective_state_dir(),
                slug,
                issue=issue,
                worktree=target_worktree,
                intent_path=intent_path,
                log_path=outcome.get("log_path"),
                phase="running",
                timing_exclusive=timing_exclusive,
            )
            claimed = True
        except FlowClaimError as exc:
            log_error(str(exc))
            return 2
        with contextlib.suppress(Exception):
            state_path = write_running_state(
                slug, outcome, target_worktree, current_agent, current_model, resuming, _effective_state_dir()
            )
    with contextlib.ExitStack() as hb_stack:
        if claimed:
            hb_stack.callback(release_flow_claim, _effective_state_dir(), slug)
        if state_path is not None and not dry_run:
            hb_stack.enter_context(FlowHeartbeat(state_path, slug, outcome, target_worktree, log_warn))
        last_preflight_ok_at: float | None = None
        overlap_retry = False
        transient_retries_used = 0
        while True:
            cmd = ["holon", "flow"]
            cmd.extend(["--issue", qualified_issue(issue_text)] if issue_only else [str(effective_intent_path)])
            cmd.extend(["--target-worktree", str(target_worktree)])
            cmd.extend(["--agent", current_agent])
            cmd.extend(["--model", current_model])

            if current_from_stage:
                cmd.extend(["--from-stage", current_from_stage])
            if current_checkpoint:
                cmd.extend(["--checkpoint", str(current_checkpoint)])
            if amend_intent and current_checkpoint:
                cmd.append("--amend-intent")
            cmd.extend(targeted_test_flags(log_info))
            cmd.extend(["--max-concurrent-flows", str(configured_cap(max_concurrent_flows))])
            if max_review_iterations is not None:
                cmd.extend(["--max-review-iterations", str(max_review_iterations)])
            if current_allow_overlap:
                cmd.append("--allow-overlap")
            for number in supersedes:
                cmd += ["--supersedes", str(number)]
            skip_child_preflight = skip_preflight or (
                overlap_retry
                and last_preflight_ok_at is not None
                and (time.monotonic() - last_preflight_ok_at) < PREFLIGHT_PROBE_CACHE_SECONDS
            )
            overlap_retry = False
            if skip_child_preflight:
                cmd.append("--skip-preflight")

            log_stage(f"Launching Holon Flow: {slug} (Agent: {current_agent}, Model: {current_model})")

            try:
                with steps.step("preflight:auth-env"):
                    flow_env = None if dry_run else build_flow_env(current_agent)
            except AuthRouteMissing as exc:
                log_error(str(exc))
                return 1
            if plans_to_retire:
                try:
                    with steps.step("preflight:retire-plan"):
                        for note in retire_plan_branches(target_worktree, slug, plans_to_retire):
                            log_info(note)
                except PlanRetireFailed as exc:
                    log_error(f"Refused (retire-plan): the plan branch was not retired: {exc}")
                    return 2
                plans_to_retire = ()
            steps.end("preflight")

            def check_stage_prettier(
                stage: str, status: str, agent_name: str = current_agent, model_name: str = current_model
            ) -> None:
                if not dry_run and stage in ("execute", "review"):
                    with contextlib.suppress(Exception):
                        write_running_state(
                            slug, outcome, target_worktree, agent_name, model_name, resuming, _effective_state_dir()
                        )
                if not dry_run and status == "success" and stage in ("plan", "execute"):
                    prettier_err = prettier_check_refusal(target_worktree)
                    if prettier_err:
                        log_error(prettier_err)
                        outcome.setdefault("prettier_errors", []).append(prettier_err)

            def on_signal_shutdown(
                signum: int, _output: str, agent_name: str = current_agent, model_name: str = current_model
            ) -> None:
                completed = [
                    str(step["step"]).removeprefix("stage:")
                    for step in steps.steps
                    if str(step.get("step", "")).startswith("stage:") and step.get("status") == "success"
                ]
                active = next(
                    (
                        str(step["step"]).removeprefix("stage:")
                        for step in reversed(steps.steps)
                        if str(step.get("step", "")).startswith("stage:") and step.get("status") == "running"
                    ),
                    None,
                )
                save_interrupted_checkpoint(
                    target_worktree, slug, intent_data, agent_name, model_name, completed, active
                )
                reap_orphaned_containers(target_worktree, slug, state_dir=_effective_state_dir())
                outcome["halt_kind"] = "signal"
                outcome["signal_interrupted"] = True

            def poll_run_id(child_pid: int) -> bool:
                return bool(record_active_run_id(target_worktree, slug, child_pid, state_dir=_effective_state_dir()))

            log_path_obj = Path(outcome["log_path"]) if outcome.get("log_path") else None
            engine_log = log_path_obj.with_suffix(".engine.log") if log_path_obj is not None else None
            run_step = f"holon-run:{current_agent}:{current_model}"
            steps.start(run_step)
            with execution_hooks(
                engine_log=engine_log,
                on_poll=None if dry_run else poll_run_id,
                on_signal_shutdown=on_signal_shutdown,
            ):
                state_mark = independent_check.engine_state_mark(target_worktree, slug)
                returncode, output = execute_flow_process(
                    cmd, dry_run=dry_run, env=flow_env, on_line=engine_stage_tracker(steps, check_stage_prettier)
                )
            steps.end_matching("stage:", "interrupted")
            steps.end(run_step, f"exit {returncode}")
            outcome.update(slug=slug, output=output, agent=current_agent, model=current_model, worktree=target_worktree)
            if flow_passed_preflight(output, returncode):
                last_preflight_ok_at = time.monotonic()

            if outcome.get("signal_interrupted"):
                log_error(f"Holon flow '{slug}' interrupted by signal (exit {returncode}); checkpoint saved.")
                return returncode

            returncode = _wrapper_exit_code(returncode, output, target_worktree, slug, outcome, state_mark)
            if returncode == 0:
                if not dry_run:
                    clear_run_record(target_worktree, slug, state_dir=_effective_state_dir())
                waits = f" It {independent_check.WAITS}." if outcome.get("independent_check") else ""
                log_success(f"Holon flow for '{slug}' completed successfully!{waits}")
                verify_slug = slug
                if issue_only and not dry_run:
                    verify_slug = discovered_slug(target_worktree, issue_text, launched_at) or ""
                    if not verify_slug:
                        log_error(
                            f"The flow exited 0 but no checkpoint for issue #{issue_number(issue_text)} was found, "
                            "so its PR and calibration cannot be verified; check the flow worktree by hand."
                        )
                        return 1
                    outcome.update(slug=verify_slug, slug_discovered=True)
                with steps.step("verify"):
                    verification = verify_pr_and_calibration(target_worktree, verify_slug, dry_run=dry_run)
                outcome["verification"] = verification
                if verification.get("merge_state") == "MERGED":
                    outcome.pop("independent_check", None)
                if not verification["ok"]:
                    log_error(
                        "The flow exited 0 but its deliverables are incomplete: " + "; ".join(verification["problems"])
                    )
                    return 1
                hb_stack.close()
                pr = verification.get("pr") or {}
                if not dry_run and pr.get("number") and verification.get("merge_state") != "MERGED":
                    state_dir = _effective_state_dir()
                    mark_slot_released(state_dir, slug, intent_path=intent_path)
                    try:
                        with steps.step("verify:batch-readiness"):
                            batch = record_batch_readiness(target_worktree, int(pr["number"]), log=log_info)
                    finally:
                        clear_released_slot(state_dir, slug)
                    outcome["batch_readiness"] = batch
                    if batch.get("status") == "not_ready" and batch.get("verdict_line"):
                        log_warn(str(batch["verdict_line"]))
                return 0

            log_error(f"Holon flow exited with non-zero code {returncode}.")

            # why: --allow-overlap moves the plan tip and discards partial work; overriding admission is caller's call
            # why: a touch-set overlap clears once overlapping PRs merge/close, so wait it out rather than override
            if "or rerun with --allow-overlap" in output and not current_allow_overlap:
                refusal = next((line.strip() for line in output.splitlines() if "Stage 3 refused" in line), "")
                numbers = parse_overlapping_prs(output)
                files = parse_overlapping_files(output, OVERLAP_REFUSAL)
                pr_desc = ", ".join(f"#{n}" for n in numbers) if numbers else "local-flow"
                file_desc = ", ".join(files) if files else "unspecified"
                if wait_on_overlap and is_overlap_refusal(output) and not dry_run:
                    if refusal:
                        print(refusal)
                    log_info(f"Stage 3 overlap refusal recorded: blockers=[{pr_desc}], files=[{file_desc}]")
                    with steps.step("overlap-wait"):
                        update_flow_claim_phase(_effective_state_dir(), slug, "waiting")
                        try:
                            if numbers:
                                wait_for_overlapping_prs(numbers, target_worktree, overlap_poll_seconds)
                            else:
                                log_warn(
                                    f"The overlap is a local flow with no pull request; re-checking admission in "
                                    f"{overlap_poll_seconds} s."
                                )
                                time.sleep(overlap_poll_seconds)
                        finally:
                            update_flow_claim_phase(_effective_state_dir(), slug, "running")
                    chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
                    if chk_path.exists():
                        current_checkpoint = chk_path
                        current_from_stage = None
                    else:
                        current_from_stage = "execute"
                    overlap_retry = True
                    if numbers:
                        log_info("Overlap cleared; resuming Stage 3 (admission is checked again).")
                    else:
                        log_info("Re-checking local-flow Stage 3 admission...")
                    continue
                log_error(admission_refusal_message(output))
                if refusal:
                    print(refusal)
                if is_overlap_refusal(output):
                    log_info(f"Stage 3 overlap refusal recorded: blockers=[{pr_desc}], files=[{file_desc}]")
                return returncode

            if is_code_halt(output):
                log_error(CODE_HALT_MESSAGE)
                outcome["halt_kind"] = "code"
            elif auto_fallback and is_quota_error(output):
                log_warn("Detected model credit, quota, or session limit exhaustion.")
                failure_text = exit_failure_text(output)
                # why: maintainer rule 2026-11-11: a named reset within the wait bound is waited out on the same model
                reset = parse_limit_reset(failure_text)
                if reset is not None:
                    exceeded = limit_wait_exceeded_message(
                        current_agent, current_model, reset, limit_wait_max_seconds()
                    )
                    if exceeded is not None:
                        account_wide = is_provider_wide_quota_error(output) or is_account_wide_quota(failure_text)
                        record_quota_marker(
                            current_agent,
                            current_model,
                            reset_at=reset,
                            account_wide=account_wide,
                            excerpt=failure_text,
                        )
                        log_error(exceeded)
                        return LIMIT_WAIT_EXCEEDED_EXIT_CODE
                    chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
                    if chk_path.exists():
                        current_checkpoint = chk_path
                        current_from_stage = None
                    with steps.step("limit-wait"):
                        update_flow_claim_phase(_effective_state_dir(), slug, "waiting")
                        try:
                            wait_for_limit_reset(reset, slug)
                        finally:
                            update_flow_claim_phase(_effective_state_dir(), slug, "running")
                    log_info("Usage limit window reset; resuming the flow from its checkpoint.")
                    continue
                if is_provider_wide_quota_error(output):
                    record_quota_marker(
                        current_agent, current_model, reset_at=None, account_wide=True, excerpt=failure_text
                    )
                    log_warn(
                        "Provider-wide quota exhaustion detected; stopping without stepping down "
                        "to sibling models on the same provider."
                    )
                    return returncode
                record_quota_marker(
                    current_agent, current_model, reset_at=None, account_wide=False, excerpt=failure_text
                )
                fallback = resolve_next_model(current_agent, current_model)
                if fallback:
                    next_agent, next_model = fallback
                    log_info(
                        f"Applying AGENTS.md fallback ladder: stepping down to "
                        f"Agent='{next_agent}', Model='{next_model}'."
                    )

                    chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
                    if chk_path.exists():
                        current_checkpoint = chk_path
                        current_from_stage = None
                        log_info(f"Resuming from checkpoint: {current_checkpoint}")
                    else:
                        log_info("No checkpoint found; continuing with intent specification.")

                    current_agent = next_agent
                    current_model = next_model
                    continue

            if not dry_run and is_docker_daemon_error(output):
                docker_stage = resolve_flow_stage(target_worktree, slug, current_from_stage, current_checkpoint)
                with steps.step("docker-wait"):
                    update_flow_claim_phase(_effective_state_dir(), slug, "waiting")
                    try:
                        ready, docker_err = wait_for_docker_daemon(stage=docker_stage, log=log_info, warn=log_warn)
                    finally:
                        update_flow_claim_phase(_effective_state_dir(), slug, "running")
                if ready:
                    chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
                    if chk_path.exists():
                        current_checkpoint = chk_path
                        current_from_stage = None
                    else:
                        current_from_stage = docker_stage
                    log_info(f"Docker daemon recovered; resuming flow from stage '{docker_stage}'.")
                    continue
                log_error(docker_err or f"Docker daemon is not running before stage '{docker_stage}'.")
                return returncode

            if is_outage_give_up(output):
                outcome["outage_give_up"] = True
                chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
                resume_hint = f"--checkpoint {chk_path}" if chk_path.exists() else "from checkpoint"
                log_error(
                    f"[{utc_stamp()}] Pre-flight connectivity outage wait gave up; exiting with code "
                    f"{OUTAGE_RETRY_EXIT_CODE} so the flow can relaunch {resume_hint} later."
                )
                return OUTAGE_RETRY_EXIT_CODE

            if not dry_run and outcome.get("halt_kind") != "code":
                with steps.step("transient-recovery"):
                    recovery = attempt_transient_recovery(
                        output,
                        worktree=target_worktree,
                        retries_used=transient_retries_used,
                        retry_cap=transient_retry_cap,
                        warn=log_warn,
                        info=log_info,
                    )
                if recovery.should_retry and recovery.from_stage:
                    transient_retries_used += 1
                    outcome.setdefault("transient_recoveries", []).append(recovery.reason)
                    current_from_stage = recovery.from_stage
                    current_checkpoint = None
                    overlap_retry = True
                    log_warn(recovery.message)
                    continue

            if quota_park := quota_park_of(read_checkpoint(target_worktree, slug)):
                reset_raw = quota_park.get("reset_at")
                reset_dt = (
                    datetime.fromisoformat(reset_raw.replace("Z", "+00:00")) if isinstance(reset_raw, str) else None
                )
                record_quota_marker(
                    current_agent,
                    current_model,
                    reset_at=reset_dt,
                    account_wide=is_provider_wide_quota_error(output) or is_account_wide_quota(output),
                    excerpt=exit_failure_text(output),
                )
            chk_path = target_worktree / f".holon/flow/checkpoint-{slug}.json"
            hint_title, hint_command = stop_hint_lines(
                read_checkpoint(target_worktree, slug),
                intent_path,
                target_worktree,
                current_agent,
                current_model,
                chk_path,
                chk_path.exists(),
            )
            log_warn(hint_title)
            print(hint_command)
            return returncode


def _wrapper_exit_code(
    returncode: int, output: str, worktree: Path, slug: str, outcome: dict, state_mark: int | None
) -> int:
    outcome.pop("independent_check", None)
    if returncode != independent_check.ENGINE_EXIT_CODE:
        return returncode
    if independent_check.engine_waits(returncode, output, worktree, slug, state_mark):
        outcome["independent_check"] = True
        return 0
    log_error(f"The engine exited {returncode} without saying that the flow {independent_check.WAITS}; it failed.")
    return 1


def _calibration_done(target_worktree: Path, slug: str) -> bool:
    try:
        checkpoint = json.loads((target_worktree / f".holon/flow/checkpoint-{slug}.json").read_text())
        return "calibrate" in checkpoint.get("completed_stages", [])
    except (OSError, ValueError):
        return False


def _notify_outcome(intent_path: Path, exit_code: int, target_worktree: Path, waits: bool = False) -> None:
    _notify_calibrated(parse_intent_file(intent_path)["slug"], exit_code, target_worktree, waits)


def _notify_calibrated(slug: str, exit_code: int, target_worktree: Path, waits: bool = False) -> None:
    with contextlib.suppress(Exception):  # why: a notification must never break a flow
        from notify_ntfy import notify

        if exit_code == 0 and _calibration_done(target_worktree, slug):
            try:
                pr = find_flow_pr(target_worktree, slug)
            except Exception as error:  # noqa: BLE001  # why: the PR number is a nicety; still notify without it
                print(f"ntfy: PR lookup for {slug} failed: {error}", file=sys.stderr)
                pr = None
            ref = f"PR #{pr['number']}" if pr else "the PR"
            review = "Review and merge it when you are ready."
            waiting = f"It {independent_check.WAITS}; do not merge yet."
            notify(
                f"Holon flow calibrated: {ref} ({slug})" if pr else f"Holon flow calibrated: {slug}",
                f"Calibration is done and in {ref}. {waiting if waits else review}",
                tags="white_check_mark",
            )


ACTUAL_EV_PATTERN = re.compile(r"\b(?:Actual|Calibration) EV\s*:\s*(-?\d+(?:\.\d+)?)")
PREDICTED_EV_PATTERN = re.compile(r"(?:\bPredicted EV\s*:|\(EV=)\s*(-?\d+(?:\.\d+)?)")


def last_number(output: str, pattern: re.Pattern) -> float | None:
    matches = pattern.findall(output)
    return float(matches[-1]) if matches else None


def parse_overlapping_local_flows(output: str) -> list[str]:
    refusals = [line for line in output.splitlines() if OVERLAP_REFUSAL in line]
    if not refusals:
        return []
    return sorted(set(re.findall(r"local flow on branch (\S+)", refusals[-1])))


def park_action(slug: str, outcome: dict, worktree: Path | None, prs: list[int], flows: list[str]) -> str:
    blockers = [f"PR #{number}" for number in prs] + [f"local flow {branch}" for branch in flows]
    checkpoint = (
        worktree / f".holon/flow/checkpoint-{slug}.json" if worktree else Path(f".holon/flow/checkpoint-{slug}.json")
    )
    intent = outcome.get("intent") or "<intent.json>"
    return (
        f"park: Stage 3 overlap refusal; wait for {', '.join(blockers) or 'the overlapping flow'} to merge or finish, "
        f"then resume with: holon flow {intent} --checkpoint {checkpoint} {TARGETED_TEST_ARGUMENTS}"
    )


def read_checkpoint(worktree: Path | None, slug: str) -> dict:
    if worktree is None:
        return {}
    with contextlib.suppress(OSError, ValueError):
        data = json.loads((worktree / f".holon/flow/checkpoint-{slug}.json").read_text())
        return data if isinstance(data, dict) else {}
    return {}


def quota_park_of(checkpoint: dict) -> dict | None:
    if checkpoint.get("status") != "parked_quota" or not checkpoint.get("resume_after"):
        return None
    return {key: checkpoint.get(key) for key in ("resume_after", "reset_at", "stage")}


def quota_park_action(slug: str, outcome: dict, worktree: Path | None, park: dict) -> str:
    checkpoint = (
        worktree / f".holon/flow/checkpoint-{slug}.json" if worktree else Path(f".holon/flow/checkpoint-{slug}.json")
    )
    intent = outcome.get("intent") or "<intent.json>"
    return (
        f"resume at {park['resume_after']}: runner quota exhausted at stage {park.get('stage') or 'unknown'}; "
        f"resume with: holon flow {intent} --checkpoint {checkpoint} {TARGETED_TEST_ARGUMENTS}"
    )


def outage_park_action(slug: str, outcome: dict, worktree: Path | None) -> str:
    checkpoint = (
        worktree / f".holon/flow/checkpoint-{slug}.json" if worktree else Path(f".holon/flow/checkpoint-{slug}.json")
    )
    intent = outcome.get("intent") or "<intent.json>"
    resume = f"holon flow {intent} --checkpoint {checkpoint} {TARGETED_TEST_ARGUMENTS}"
    return f"relaunch from checkpoint later after connectivity recovers: {resume}"


def flow_status(
    exit_code: int, quota_park: dict | None, parked: bool, outage: bool = False, waits: bool = False
) -> str:
    if exit_code == 0:
        return independent_check.STATUS if waits else "completed"
    if outage:
        return "parked_outage"
    if quota_park:
        return "parked_quota"
    return "parked" if parked else "failed"


def _last_consensus_line(output: str) -> str | None:
    return next((line.strip() for line in reversed(output.splitlines()) if re.search(r"consensus", line, re.I)), None)


def _quota_park_fields(quota_park: dict | None) -> dict:
    if not quota_park:
        return {"resume_after": None, "reset_at": None, "parked_stage": None}
    return {
        "resume_after": quota_park["resume_after"],
        "reset_at": quota_park["reset_at"],
        "parked_stage": quota_park["stage"],
    }


def _failed_flow_action(outcome: dict, problems: list) -> str:
    if problems:
        return "fix: " + "; ".join(problems)
    if outcome.get("halt_kind") == "code":
        return "code halt: fix the tests the Stage 4 resolver broke, then resume from the checkpoint"
    return "diagnose the flow failure and resume from the checkpoint"


def _flow_next_action(
    slug: str,
    exit_code: int,
    outcome: dict,
    worktree: Path | None,
    quota_park: dict | None,
    blockers: tuple[list, list] | None,
    outage: bool = False,
) -> str:
    verification = outcome.get("verification") or {}
    if outage:
        return outage_park_action(slug, outcome, worktree)
    if quota_park:
        return quota_park_action(slug, outcome, worktree, quota_park)
    if blockers is not None:
        return park_action(slug, outcome, worktree, *blockers)
    if exit_code == 0 and verification.get("merge_state") == "MERGED":
        return "run post-pr-merge"
    if exit_code == 0 and outcome.get("independent_check"):
        return independent_check.NEXT_ACTION
    batch = outcome.get("batch_readiness") or {}
    if exit_code == 0 and batch.get("status") == "not_ready" and batch.get("verdict_line"):
        return str(batch["verdict_line"])
    if exit_code == 0:
        return "maintainer merges the pull request"
    return _failed_flow_action(outcome, verification.get("problems", []))


def _flow_log_fields(outcome: dict) -> dict:
    return {
        "log_path": str(outcome["log_path"]) if outcome.get("log_path") else None,
        "steps": outcome["step_log"].steps if outcome.get("step_log") else [],
    }


def _flow_blocker_info(
    output: str, exit_code: int, quota_park: dict | None, outage: bool
) -> tuple[bool, list[int], list[str], tuple[list, list] | None]:
    parked = exit_code != 0 and not outage and quota_park is None and is_overlap_refusal(output)
    if not parked:
        return False, [], [], None
    prs = parse_overlapping_prs(output)
    flows = parse_overlapping_local_flows(output)
    return True, prs, flows, (prs, flows)


def build_flow_state(slug: str, exit_code: int, outcome: dict, worktree: Path | None) -> dict:
    output = outcome.get("output") or ""
    verification = outcome.get("verification") or {}
    pr = verification.get("pr") or outcome.get("live_pr") or {}
    checkpoint = read_checkpoint(worktree, slug)
    stages: list[str] = list(checkpoint.get("completed_stages", []))
    outage = exit_code == OUTAGE_RETRY_EXIT_CODE or bool(outcome.get("outage_give_up"))
    quota_park = quota_park_of(checkpoint) if exit_code != 0 and not outage else None
    parked, blocking_prs, blocking_flows, blockers = _flow_blocker_info(output, exit_code, quota_park, outage)
    batch = outcome.get("batch_readiness") or {}
    waits = bool(outcome.get("independent_check"))
    status = flow_status(exit_code, quota_park, parked, outage=outage, waits=waits)
    intent_val = outcome.get("intent")
    state = {
        "slug": slug,
        "status": status,
        "exit_code": exit_code,
        "pid": os.getpid(),
        "pr_number": pr.get("number"),
        "pr_url": pr.get("url"),
        "stage_reached": stages[-1] if stages else None,
        "completed_stages": stages,
        "consensus": _last_consensus_line(output),
        "calibration_ev": last_number(output, ACTUAL_EV_PATTERN) if "calibrate" in stages else None,
        "predicted_ev": last_number(output, PREDICTED_EV_PATTERN),
        "blocking_prs": blocking_prs,
        **_quota_park_fields(quota_park),
        "blocking_flows": blocking_flows,
        "calibration_files": verification.get("calibration", []),
        "mergeable": verification.get("mergeable"),
        "merge_state": verification.get("merge_state"),
        "batch_readiness_status": batch.get("status"),
        "batch_readiness_verdict": batch.get("verdict_line"),
        "batch_readiness_prs": batch.get("ready_prs", []),
        "agent": outcome.get("agent"),
        "model": outcome.get("model"),
        "worktree": str(worktree) if worktree else None,
        "intent_path": str(intent_val) if intent_val else None,
        "problems": verification.get("problems", []),
        "halt_kind": outcome.get("halt_kind"),
        "next_action": _flow_next_action(slug, exit_code, outcome, worktree, quota_park, blockers, outage=outage),
        **_flow_log_fields(outcome),
    }
    if status in {"parked", "parked_quota", "parked_outage"}:
        state["parked_at"] = utc_stamp()
    if outcome.get("battery_warning"):
        state["battery_warning"] = outcome["battery_warning"]
    return state


def write_flow_state(
    slug: str, exit_code: int, outcome: dict, worktree: Path | None, state_dir: Path | None = None
) -> Path:
    state_dir = state_dir or _effective_state_dir()
    state_dir.mkdir(parents=True, exist_ok=True)
    path = state_dir / f"flow_{slug}_state.json"
    path.write_text(json.dumps(build_flow_state(slug, exit_code, outcome, worktree), indent=2) + "\n")
    return path


def _handle_control_flags(args: argparse.Namespace) -> int | None:
    state_dir = _effective_state_dir()
    if getattr(args, "list_flows", False):
        entries = list_supervised_flows(state_dir, root=state_dir.parent)
        print(json.dumps(entries, indent=2) if getattr(args, "as_json", False) else format_flow_list(entries))
        return 0
    if attach_slug := getattr(args, "attach", None):
        return attach_flow_log(
            state_dir,
            attach_slug,
            root=state_dir.parent,
            follow=not getattr(args, "no_follow", False),
            tail_lines=getattr(args, "lines", 50),
        )
    if stop_slug := getattr(args, "stop", None):
        ok, msg = stop_supervised_flow(state_dir, stop_slug, wait_seconds=getattr(args, "wait", 15.0))
        print(msg, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    return None


def _at_least_one(raw: str) -> int:
    try:
        value = int(raw)
    except ValueError:
        raise argparse.ArgumentTypeError(f"invalid int value: {raw!r}") from None
    if value < 1:
        raise argparse.ArgumentTypeError("must be at least 1")
    return value


def _build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run and monitor the 5-stage Holon flow from a subagent or terminal.")
    parser.add_argument(
        "intent",
        nargs="?",
        type=Path,
        default=None,
        help="Path to intent JSON specification file.",
    )
    parser.add_argument("--list", dest="list_flows", action="store_true", help="List supervised flows and exit.")
    parser.add_argument("--attach", type=str, metavar="SLUG", help="Attach to the log of a supervised flow.")
    parser.add_argument("--stop", type=str, metavar="SLUG", help="Ask a supervised flow to stop cleanly.")
    parser.add_argument("--json", dest="as_json", action="store_true", help="Emit JSON output for --list.")
    parser.add_argument("--no-follow", action="store_true", help="Print log tail without following on --attach.")
    parser.add_argument("--lines", type=int, default=50, help="Lines of log tail to show on --attach.")
    parser.add_argument("--wait", type=float, default=15.0, help="Seconds to wait for shutdown on --stop.")
    parser.add_argument(
        "--target-worktree",
        type=Path,
        default=None,
        help=(
            f"Target repository worktree (default: {DEFAULT_TARGET_WORKTREE}; pass explicitly). Naming the 'main' "
            "worktree selects the repository and base branch only: the flow runs in a dedicated flow-<slug> worktree "
            "branched off origin/main, and the 'main' worktree itself is never touched."
        ),
    )
    parser.add_argument(
        "--agent",
        type=str,
        default="antigravity-agent",
        help="Agent runner binary/container (default: antigravity-agent).",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help=(
            "Model id or tier (top, middle, lowest) for the agent runner (default: top tier resolved via "
            "lowest_model.py, falling back to the AGENTS.md hard rule when the probe exits 1 for antigravity-agent)."
        ),
    )
    parser.add_argument(
        "--from-stage",
        type=str,
        choices=["intent", "plan", "execute", "review", "calibrate"],
        help="Resume pipeline from a specific stage.",
    )
    parser.add_argument(
        "--checkpoint",
        type=Path,
        help="Path to checkpoint JSON file to resume from.",
    )
    parser.add_argument(
        "--amend-intent",
        action="store_true",
        help="Resume with the engine allowed to amend the intent in place of a re-cut; needs --checkpoint.",
    )
    parser.add_argument(
        "--no-fallback",
        action="store_true",
        help="Disable automatic model fallback on quota exhaustion.",
    )
    parser.add_argument(
        "--allow-overlap",
        action="store_true",
        help="Admit Stage 3 even when the plan's touch set overlaps a flow in flight or is undeclared.",
    )
    parser.add_argument(
        "--supersedes",
        type=int,
        action="append",
        metavar="PR",
        help=(
            "Open flow pull request this re-cut replaces (repeatable); forwarded to holon flow so Stage 3 admission "
            "ignores that pull request's overlap. Needs a holon with --supersedes."
        ),
    )
    parser.add_argument(
        "--repairs-base",
        type=str,
        metavar="ISSUE",
        help=(
            "Open critical issue whose repair this flow is; the only way to launch or resume while the CI of the "
            "flow's base branch (the intent's target_branch, else main) is red."
        ),
    )
    # why: flows launched before the rename resume with the old flag, so it stays as a hidden alias.
    parser.add_argument("--main-red-fix", dest="repairs_base", type=str, help=argparse.SUPPRESS)
    parser.add_argument(
        "--issue",
        type=str,
        help="Issue <repo>#<number> whose acceptance items the intent must cover (never written into the intent).",
    )
    parser.add_argument("--skip-review", action="store_true", help="Always refused; never allowed.")
    parser.add_argument(
        "--skip-preflight", action="store_true", help="Refused unless the maintainer authorisation is present."
    )
    parser.add_argument(
        "--no-wait-on-overlap",
        action="store_true",
        help="Stop on a Stage 3 touch-set overlap refusal instead of waiting for the overlapping flows to finish.",
    )
    parser.add_argument(
        "--overlap-poll-seconds",
        type=int,
        default=OVERLAP_POLL_SECONDS,
        help=f"How often an overlap wait polls the overlapping pull requests (default: {OVERLAP_POLL_SECONDS}).",
    )
    parser.add_argument(
        "--confirm-adopt-plan",
        action="store_true",
        help="Confirm adopting the newest complete plan branch on --from-stage plan.",
    )
    parser.add_argument(
        "--retire-plan",
        action="append",
        default=[],
        help="Plan branch to back up and delete before resuming with --from-stage plan.",
    )
    parser.add_argument(
        "--accept-resume-failure",
        action="append",
        default=[],
        help="Resume preflight failure kind or path to accept and override on resume.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Simulate execution without running docker or mutating git state.",
    )
    parser.add_argument(
        "--foreground",
        action="store_true",
        help="Allow running in an interactive foreground terminal.",
    )
    parser.add_argument(
        "--detach",
        action="store_true",
        help="Detach the flow into a background session, print PID and log path, and exit.",
    )
    parser.add_argument(
        "--exclusive-host-slot",
        action="store_true",
        help="Require an exclusive host slot (no other live engines) for timing measurements.",
    )
    parser.add_argument(
        "--transient-retry-cap",
        type=int,
        default=DEFAULT_TRANSIENT_RETRY_CAP,
        help=f"Maximum transient Stage 4/CI auto-recoveries per run (default: {DEFAULT_TRANSIENT_RETRY_CAP}).",
    )
    parser.add_argument(
        "--max-concurrent-flows",
        type=int,
        default=None,
        help="Total slot cap for this launch; defaults to HOLON_FLOW_CAP, else the configured slot count.",
    )
    parser.add_argument(
        "--max-review-iterations",
        type=_at_least_one,
        default=None,
        help="Forwarded to holon flow only when set; raises the review cap on a resume.",
    )
    parser.add_argument(
        "--targeted-execute-tests",
        action="store_true",
        help="Accepted for compatibility; every launch and resume passes it to holon flow.",
    )
    parser.add_argument(
        "--targeted-review-tests",
        action="store_true",
        help="Accepted for compatibility; every launch and resume passes it to holon flow.",
    )
    return parser


def _open_main_flow_log(args: argparse.Namespace, log_slug: str | None, outcome: dict) -> FlowLog | None:
    if log_slug is None:
        return None
    try:
        flow_log = open_flow_log(log_slug, sys.argv, resuming=bool(args.checkpoint or args.from_stage))
        outcome["log_path"] = flow_log.path
        return flow_log
    except OSError as exc:
        log_warn(f"Could not open the flow log: {exc}")
        return None


def _launch_log_slug(args: argparse.Namespace) -> str | None:
    if args.intent is None:
        return provisional_slug(args.issue)
    return flow_log_slug(args.intent)


def _recorded_slug_and_worktree(args: argparse.Namespace, outcome: dict) -> tuple[str, Path]:
    if args.intent is not None:
        slug = parse_intent_file(args.intent)["slug"]
        return slug, resolve_flow_worktree(args.target_worktree, slug)
    slug = outcome.get("slug") or provisional_slug(args.issue)
    if outcome.get("slug_discovered"):
        return slug, resolve_flow_worktree(args.target_worktree, slug)
    return slug, args.target_worktree


def main() -> None:
    parser = _build_arg_parser()
    args = parser.parse_args()

    if (ctrl_rc := _handle_control_flags(args)) is not None:
        sys.exit(ctrl_rc)
    if args.intent is None and not args.issue:
        parser.error("an intent file or --issue <repo>#<number> is required")

    # why: redirected to a file, stdout is block-buffered and the log stays empty until exit
    enable_line_buffering()

    if fg_err := foreground_run_refusal(foreground=args.foreground, detach=args.detach, dry_run=args.dry_run):
        log_error(fg_err)
        sys.exit(2)

    target_omitted = args.target_worktree is None
    if target_omitted:
        args.target_worktree = DEFAULT_TARGET_WORKTREE

    resolved_model = resolve_model_arg(args.agent, args.model)
    if resolved_model is None:
        log_error(f"Could not resolve model for agent {args.agent!r}; pass --model explicitly.")
        sys.exit(2)
    args.model = resolved_model

    log_slug = None if args.dry_run else _launch_log_slug(args)
    if log_slug is not None and (
        active_err := active_runner_refusal(args.target_worktree, log_slug, _effective_state_dir())
    ):
        print(active_err, file=sys.stderr)
        sys.exit(2)
    if _maybe_detach(args, log_slug):
        sys.exit(0)

    outcome: dict = {"step_log": StepLog()}
    flow_log = _open_main_flow_log(args, log_slug, outcome)
    if target_omitted:
        log_warn(
            f"No --target-worktree given; defaulting to {DEFAULT_TARGET_WORKTREE}. Pass --target-worktree explicitly."
        )
    _log_host_preflight(args, outcome, log_slug)
    try:
        with contextlib.ExitStack() as held:
            if not args.dry_run:
                held.enter_context(host_kept_awake(log_info, log_warn))
            exit_code = run_flow_and_record(args, outcome)
    finally:
        outcome["step_log"].close_open("stopped")
        if flow_log is not None:
            flow_log.close()
    sys.exit(exit_code)


def _maybe_detach(args: argparse.Namespace, log_slug: str | None) -> bool:
    if not args.detach or args.dry_run or args.foreground or os.environ.get(DETACHED_ENV) == "1":
        return False
    slug_label = log_slug or args.intent.stem
    log_dir = Path(os.environ.get(LOG_DIR_ENV) or LOG_DIR)
    log_path = log_dir / f"flow-{slug_label}.log"
    pid = detach_flow_process(Path(__file__).resolve(), sys.argv[1:], log_path)
    print(f"Detached flow '{slug_label}' in background: pid={pid}, log={log_path}")
    return True


def _log_host_preflight(args: argparse.Namespace, outcome: dict, log_slug: str | None) -> None:
    if args.dry_run:
        return
    if battery_warn := battery_power_warning():
        outcome["battery_warning"] = battery_warn
        log_warn(battery_warn)
    if log_slug is not None and (dead_msg := dead_run_message(_effective_state_dir(), log_slug)):
        log_warn(dead_msg)
        outcome["dead_run_logged"] = True


def run_flow_and_record(args: argparse.Namespace, outcome: dict) -> int:
    exit_code = run_flow(
        intent_path=args.intent,
        target_worktree=args.target_worktree,
        agent=args.agent,
        model=args.model,
        from_stage=args.from_stage,
        checkpoint=args.checkpoint,
        allow_overlap=args.allow_overlap,
        skip_preflight=args.skip_preflight,
        skip_review=args.skip_review,
        auto_fallback=not args.no_fallback,
        dry_run=args.dry_run,
        wait_on_overlap=not args.no_wait_on_overlap,
        overlap_poll_seconds=args.overlap_poll_seconds,
        outcome=outcome,
        issue=args.issue,
        supersedes=tuple(args.supersedes or ()),
        repairs_base=args.repairs_base,
        confirm_adopt_plan=args.confirm_adopt_plan,
        retire_plans=tuple(args.retire_plan or ()),
        accept_resume_failures=tuple(args.accept_resume_failure or ()),
        foreground=bool(getattr(args, "foreground", False)),
        detach=bool(getattr(args, "detach", False)),
        exclusive_host_slot=bool(getattr(args, "exclusive_host_slot", False)),
        transient_retry_cap=int(getattr(args, "transient_retry_cap", DEFAULT_TRANSIENT_RETRY_CAP)),
        amend_intent=bool(getattr(args, "amend_intent", False)),
        max_concurrent_flows=getattr(args, "max_concurrent_flows", None),
        max_review_iterations=getattr(args, "max_review_iterations", None),
    )
    outcome["step_log"].close_open("stopped")
    outcome.setdefault("intent", None if args.intent is None else str(args.intent))
    if not args.dry_run:
        slug, flow_worktree = _recorded_slug_and_worktree(args, outcome)
        try:
            if exit_code != 0 and not outcome.get("verification") and not outcome.get("live_pr"):
                live_pr = find_live_branch_pr(flow_worktree, slug)
                if live_pr is not None:
                    outcome["live_pr"] = live_pr
            state_dir = _effective_state_dir()
            state_path = write_flow_state(outcome.get("slug", slug), exit_code, outcome, flow_worktree, state_dir)
            record_flow_run(state_dir, json.loads(state_path.read_text()), bool(args.checkpoint or args.from_stage))
        except Exception as exc:  # noqa: BLE001  # why: the state file must not change the exit code
            log_warn(f"Could not write the flow state file or its run row: {exc}")
        if args.intent is None:
            _notify_calibrated(slug, exit_code, flow_worktree, bool(outcome.get("independent_check")))
        else:
            _notify_outcome(args.intent, exit_code, flow_worktree, bool(outcome.get("independent_check")))
    return exit_code


if __name__ == "__main__":
    main()
