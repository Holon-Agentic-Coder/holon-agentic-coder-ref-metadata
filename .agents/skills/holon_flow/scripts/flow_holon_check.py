from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import issue_ref
from intent_coverage_keys import comment_box_items, expand_prefix_keys
from intent_coverage_text import (
    HARNESS_ROOT,
    acceptance_items,
    coverage_path,
    issue_acceptance_markdown,
    issue_comment_bodies,
    read_json_dict,
)

HOLON_COMMAND = "holon"
BLOCKED_EXIT_CODE = 1
FULL_SUITE_OPT_IN_ENV = "HOLON_LAUNCH_FULL_SUITE"
FULL_SUITE_ERROR_MARKER = "full-suite"
BASE_CI_GATE_ERROR = "error: gate base_ci blocked:"
ERROR_LINE_PREFIX = "error:"
CHECK_TIMEOUT_SECONDS = 120

Runner = Callable[..., subprocess.CompletedProcess[str]]


@dataclass(frozen=True)
class HolonCheck:
    ran: bool
    refusal: str | None = None
    reason: str = ""
    expanded_keys: int = 0


def qualified_issue(issue: str) -> str:
    if "/" in issue or issue.startswith("#"):
        return issue
    return f"{issue_ref.GITHUB_OWNER}/{issue}"


def _full_suite_opted_in(environ: Mapping[str, str]) -> bool:
    return environ.get(FULL_SUITE_OPT_IN_ENV, "").strip() == "1"


def _blocking_lines(output: str, full_suite_required: bool) -> list[str]:
    lines = [line for line in output.splitlines() if line.strip()]
    errors = [line for line in lines if line.strip().startswith(ERROR_LINE_PREFIX)]
    # why: drafters never run the full suite, so holon's full-suite verdict only blocks when opted in
    # why: the engine requires a green base before Stage 3, so launch-check's base verdict never blocks a launch
    launch_errors = [line for line in errors if not line.strip().startswith(BASE_CI_GATE_ERROR)]
    kept = [line for line in launch_errors if full_suite_required or FULL_SUITE_ERROR_MARKER not in line]
    if not kept:
        return []
    return [line for line in lines if not line.strip().startswith(ERROR_LINE_PREFIX) or line in kept]


def _issue_items(issue: str) -> list[str] | None:
    markdown = issue_acceptance_markdown(issue)
    if markdown is None:
        return None
    return acceptance_items(markdown) + comment_box_items(issue_comment_bodies(issue))


def _expanded_record(record: Path, issue: str, scratch: Path) -> tuple[Path, int]:
    items = _issue_items(issue)
    if not items:
        return record, 0
    expanded, count = expand_prefix_keys(read_json_dict(record), items)
    if not count:
        return record, 0
    target = scratch / record.name
    target.write_text(json.dumps(expanded, indent=2) + "\n", encoding="utf-8")
    return target, count


def holon_launch_check(
    intent_path: Path,
    target_worktree: Path,
    issue: str,
    slug: str,
    agent: str,
    model: str,
    *,
    root: Path = HARNESS_ROOT,
    environ: Mapping[str, str] | None = None,
    which: Callable[[str], str | None] = shutil.which,
    runner: Runner = subprocess.run,
) -> HolonCheck:
    environ = os.environ if environ is None else environ
    if not which(HOLON_COMMAND):
        return HolonCheck(False, reason="the holon CLI is not on PATH")
    record = coverage_path(issue, root, slug)
    if not record.is_file():
        return HolonCheck(False, reason=f"no coverage record at {record.name}, which holon launch-check needs")
    try:
        help_run = runner(
            [HOLON_COMMAND, "launch-check", "--help"], capture_output=True, text=True, timeout=30, check=False
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return HolonCheck(False, reason=f"holon launch-check could not run ({exc})")
    if help_run.returncode != 0 or "--coverage" not in help_run.stdout:
        return HolonCheck(False, reason="this holon has no launch-check --issue/--coverage")
    with tempfile.TemporaryDirectory(prefix="holon-coverage-") as scratch:
        coverage, expanded = _expanded_record(record, issue, Path(scratch))
        if expanded:
            print(f"holon launch-check: expanded {expanded} prefix coverage key(s) to full text", file=sys.stderr)
        return _run_launch_check(intent_path, target_worktree, issue, agent, model, coverage, expanded, environ, runner)


def _run_launch_check(
    intent_path: Path,
    target_worktree: Path,
    issue: str,
    agent: str,
    model: str,
    record: Path,
    expanded: int,
    environ: Mapping[str, str],
    runner: Runner,
) -> HolonCheck:
    command = [
        HOLON_COMMAND,
        "launch-check",
        "--issue",
        qualified_issue(issue),
        "--coverage",
        str(record),
        "--target-worktree",
        str(target_worktree),
        "--agent",
        agent,
        "--model",
        model,
        str(intent_path),
    ]
    try:
        run = runner(command, capture_output=True, text=True, timeout=CHECK_TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return HolonCheck(False, reason=f"holon launch-check could not run ({exc})")
    if run.returncode == 0:
        return HolonCheck(True, expanded_keys=expanded)
    if run.returncode != BLOCKED_EXIT_CODE:
        return HolonCheck(False, reason=f"holon launch-check exited {run.returncode}")
    blocking = _blocking_lines(run.stdout + run.stderr, _full_suite_opted_in(environ))
    if not blocking:
        return HolonCheck(True, expanded_keys=expanded)
    return HolonCheck(True, refusal="\n".join(blocking), expanded_keys=expanded)
