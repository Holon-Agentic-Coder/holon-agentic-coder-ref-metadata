#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))
from main_ci_check_beans import (  # noqa: E402
    append_evidence,
    bean_notes,
    breaking_sha,
    capacity_cancelled_line,
    culprit_text,
    evidence_line,
    known_bean,
    log_bean,
    matching_bean,
    names_repo,
    open_beans,
    warn_unrecorded_batch,
)
from main_ci_check_model import (  # noqa: E402
    API_FALLBACK_ERRORS,
    BREAKING_MARKER,
    CHECK_RUN_PAGE_SIZE,
    CLOSED_STATUS,
    CRITICAL_PRIORITY,
    DEFAULT_TIMEOUT_SECONDS,
    FAIL_CONCLUSIONS,
    GREEN,
    MAX_CHECK_RUN_PAGES,
    NEXT_SECTION,
    PENDING,
    POLL_SECONDS,
    PRE_STEP_CAPACITY_CONCLUSIONS,
    RED,
    WORKFLOW_JOB_ID_PATTERN,
    WORKFLOW_RUN_ID_PATTERN,
    Api,
    CapacityCancel,
    CommitCi,
    MainCiVerdict,
    MergedPr,
)
from main_ci_check_runs import classify, commit_ci, gh_api, merged_prs, parent_sha, settled_ci, verify, verify_sweep  # noqa: E402

__all__ = [
    "API_FALLBACK_ERRORS",
    "Api",
    "BREAKING_MARKER",
    "CHECK_RUN_PAGE_SIZE",
    "CLOSED_STATUS",
    "CRITICAL_PRIORITY",
    "CapacityCancel",
    "CommitCi",
    "DEFAULT_TIMEOUT_SECONDS",
    "FAIL_CONCLUSIONS",
    "GREEN",
    "MAX_CHECK_RUN_PAGES",
    "MainCiVerdict",
    "MergedPr",
    "NEXT_SECTION",
    "PENDING",
    "POLL_SECONDS",
    "PRE_STEP_CAPACITY_CONCLUSIONS",
    "RED",
    "ROOT",
    "WORKFLOW_JOB_ID_PATTERN",
    "WORKFLOW_RUN_ID_PATTERN",
    "append_evidence",
    "bean_notes",
    "breaking_sha",
    "capacity_cancelled_line",
    "classify",
    "commit_ci",
    "culprit_text",
    "evidence_line",
    "gh_api",
    "known_bean",
    "log_bean",
    "main",
    "matching_bean",
    "merged_prs",
    "names_repo",
    "open_beans",
    "parent_sha",
    "settled_ci",
    "verify",
    "verify_sweep",
    "warn_unrecorded_batch",
]


ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None, api: Api = gh_api, repo_root: Path = ROOT, **waits: Any) -> int:
    parser = argparse.ArgumentParser(description="Verify main CI on the merged head of a post-merge sweep.")
    parser.add_argument("--repo", required=True, help="owner/name of the target repository.")
    parser.add_argument("--pr", type=int, action="append", required=True, help="Merged PR number (repeat for a sweep).")
    parser.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT_SECONDS, help="Seconds to wait per commit.")
    parser.add_argument("--known-bean", help="Bean id that already tracks this red main; evidence is appended there.")
    args = parser.parse_args(argv)
    if args.known_bean:
        known_bean(repo_root / ".beans", args.known_bean)
    sweep = merged_prs(api, args.repo, args.pr)
    verdict = verify_sweep(api, args.repo, sweep, args.timeout, **waits)
    short = verdict.head.sha[:8]
    if verdict.state == GREEN:
        print(f"MAIN GREEN: {args.repo} `{short}`")
        warn_unrecorded_batch(repo_root, args.repo, sweep)
        return 0
    if verdict.state == PENDING and verdict.head.capacity_cancelled:
        print(capacity_cancelled_line(args.repo, verdict.head))
        return 2
    if verdict.state == PENDING:
        print(
            f"main CI not confirmed: {args.repo} `{short}` still pending after {int(args.timeout)} s; re-run the check"
        )
        return 2
    bean = log_bean(repo_root, args.repo, verdict, args.pr, args.known_bean)
    culprit = (
        "origin/main was already red"
        if verdict.base_red or verdict.breaking is None
        else f"first red at PR #{verdict.breaking.number}"
    )
    print(f"MAIN RED: {args.repo} `{short}` failing {', '.join(verdict.head.failing)}; {culprit}; bean {bean.name}")
    print(f"HOLD LAUNCHES: {args.repo} until {bean.name} is fixed")
    warn_unrecorded_batch(repo_root, args.repo, sweep)
    return 1


if __name__ == "__main__":
    sys.exit(main())
