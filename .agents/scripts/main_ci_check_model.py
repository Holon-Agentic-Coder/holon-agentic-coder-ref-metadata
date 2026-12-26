from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

FAIL_CONCLUSIONS = frozenset({"failure", "timed_out", "cancelled", "action_required", "startup_failure", "stale"})
DEFAULT_TIMEOUT_SECONDS = 900
PRE_STEP_CAPACITY_CONCLUSIONS = frozenset({"cancelled", "failure"})
POLL_SECONDS = 30
GREEN, RED, PENDING = "green", "red", "pending"
CLOSED_STATUS = re.compile(r"^status:\s*(completed|scrapped)\s*$", re.MULTILINE)
CRITICAL_PRIORITY = re.compile(r"^priority:\s*critical\s*$", re.MULTILINE)
NEXT_SECTION = re.compile(r"\n## ")
BREAKING_MARKER = "Breaking commit:"
Api = Callable[[str], Any]
CHECK_RUN_PAGE_SIZE = 100
MAX_CHECK_RUN_PAGES = 50
WORKFLOW_RUN_ID_PATTERN = re.compile(r"/actions/runs/(\d+)")
WORKFLOW_JOB_ID_PATTERN = re.compile(r"/actions/runs/\d+/jobs?/(\d+)")
MERGE_GROUP_EVENT = "merge_group"
API_FALLBACK_ERRORS = (subprocess.CalledProcessError, OSError, KeyError, TypeError, ValueError)


@dataclass(frozen=True)
class MergedPr:
    number: int
    sha: str
    merged_at: str
    head: str = ""


@dataclass(frozen=True, order=True)
class CapacityCancel:
    job_name: str
    run_id: str
    job_id: str


@dataclass(frozen=True)
class CommitCi:
    sha: str
    state: str
    failing: tuple[str, ...]
    has_runs: bool = True
    capacity_cancelled: tuple[CapacityCancel, ...] = ()
    queued_only: bool = False
    merge_queue_green: bool = False
    failing_runs: tuple[str, ...] = ()


@dataclass(frozen=True)
class MainCiVerdict:
    state: str
    head: CommitCi
    breaking: MergedPr | None = None
    base_red: bool = False
