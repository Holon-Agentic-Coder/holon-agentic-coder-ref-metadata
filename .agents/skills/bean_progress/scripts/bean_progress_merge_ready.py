from __future__ import annotations

import json
import subprocess
from collections.abc import Callable
from typing import Any

from bean_progress_models import APPROVAL_MARKER, BOOKKEEPING_PREFIXES, CALIBRATION_RE, PR_FILES_LIMIT

PASSING_CONCLUSIONS = frozenset({"SUCCESS", "NEUTRAL", "SKIPPED"})


PENDING_STATES = frozenset({"", "PENDING", "EXPECTED"})


def _check_run_outcome(item: dict[str, Any]) -> str:
    if str(item.get("status") or "").upper() != "COMPLETED":
        return "pending"
    conclusion = str(item.get("conclusion") or "").upper()
    return "passed" if conclusion in PASSING_CONCLUSIONS else "failed"


def _check_outcome(item: dict[str, Any]) -> str:
    if "status" in item or "conclusion" in item:
        return _check_run_outcome(item)
    state = str(item.get("state") or "").upper()
    if state == "SUCCESS":
        return "passed"
    return "pending" if state in PENDING_STATES else "failed"


def summarize_checks(rollup: Any) -> str:
    if not isinstance(rollup, list) or not rollup:
        return "no checks"

    counts = {"passed": 0, "failed": 0, "pending": 0}
    for item in rollup:
        if isinstance(item, dict):
            counts[_check_outcome(item)] += 1
    passed, failed, pending = counts["passed"], counts["failed"], counts["pending"]

    total = passed + failed + pending
    if total == 0:
        return "no checks"
    if failed == 0 and pending == 0:
        return f"{passed}/{total} pass"

    parts = [f"{passed}/{total} pass"]
    if failed:
        parts.append(f"{failed} fail")
    if pending:
        parts.append(f"{pending} running")
    return ", ".join(parts)


def _all_checks_succeeded(rollup: Any) -> bool:
    if not isinstance(rollup, list) or not rollup:
        return False
    for item in rollup:
        if not isinstance(item, dict):
            return False
        verdict = item.get("conclusion") if "conclusion" in item or "status" in item else item.get("state")
        if str(verdict or "").upper() != "SUCCESS":
            return False
    return True


def _approval_entries(entries: Any) -> list[dict[str, Any]]:
    return [e for e in entries or [] if isinstance(e, dict) and APPROVAL_MARKER in str(e.get("body") or "")]


def _review_approvals(item: dict[str, Any]) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    for review in _approval_entries(item.get("reviews")):
        oid = str((review.get("commit") or {}).get("oid") or "")
        if oid:
            found.append((str(review.get("submittedAt") or ""), oid))
    return found


def _comment_approvals(item: dict[str, Any]) -> list[tuple[str, str]]:
    commits = sorted(
        (c for c in item.get("commits") or [] if isinstance(c, dict)),
        key=lambda c: str(c.get("committedDate") or ""),
    )
    found: list[tuple[str, str]] = []
    for comment in _approval_entries(item.get("comments")):
        posted = str(comment.get("createdAt") or "")
        before = [str(c.get("oid") or "") for c in commits if str(c.get("committedDate") or "") <= posted]
        if before and before[-1]:
            found.append((posted, before[-1]))
    return found


def _approval_oids(item: dict[str, Any]) -> list[str]:
    # why: a review carries its commit; a comment does not, so it counts for the newest commit made before it was posted
    found = _review_approvals(item) + _comment_approvals(item)
    return [oid for _, oid in sorted(found, reverse=True)]


def _compare_files(github_repo: str, base: str, head: str) -> list[str] | None:
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{github_repo}/compare/{base}...{head}", "--jq", "[.files[].filename]"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        names = json.loads(proc.stdout) if proc.returncode == 0 and proc.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return [str(n) for n in names] if isinstance(names, list) else None


def _tree_entries(github_repo: str, ref: str) -> dict[str, dict[str, str]] | None:
    try:
        proc = subprocess.run(
            ["gh", "api", f"repos/{github_repo}/git/trees/{ref}"],
            capture_output=True,
            text=True,
            timeout=20,
        )
        tree = json.loads(proc.stdout).get("tree") if proc.returncode == 0 and proc.stdout.strip() else None
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        return None
    if not isinstance(tree, list):
        return None
    return {str(e["path"]): {"sha": str(e["sha"]), "type": str(e["type"])} for e in tree if isinstance(e, dict)}


def _calibration_added(github_repo: str, base: str, head: str) -> bool:
    # why: the PR file list is capped by GitHub, so compare the plans trees of base and head instead
    head_plans = _tree_entries(github_repo, f"{head}:plans") or {}
    base_plans = _tree_entries(github_repo, f"{base}:plans") or {}
    for name, entry in head_plans.items():
        if entry["type"] != "tree" or base_plans.get(name, {}).get("sha") == entry["sha"]:
            continue
        head_files = _tree_entries(github_repo, f"{head}:plans/{name}") or {}
        base_files = _tree_entries(github_repo, f"{base}:plans/{name}") or {}
        for fname, fentry in head_files.items():
            if CALIBRATION_RE.search(f"plans/{name}/{fname}") and base_files.get(fname, {}).get("sha") != fentry["sha"]:
                return True
    return False


def _is_open_clean_pr(item: dict[str, Any]) -> bool:
    if str(item.get("state") or "OPEN").upper() != "OPEN" or item.get("isDraft"):
        return False
    return item.get("mergeable") == "MERGEABLE" and item.get("mergeStateStatus") == "CLEAN"


def _has_calibration(item: dict[str, Any], head: str, calibration_added: Callable[[str, str], bool]) -> bool:
    paths = [str(f.get("path") or "") for f in item.get("files") or [] if isinstance(f, dict)]
    if any(CALIBRATION_RE.search(p) for p in paths):
        return True
    truncated = len(paths) >= PR_FILES_LIMIT
    return truncated and calibration_added(str(item.get("baseRefOid") or ""), head)


def _approved_for_head(
    item: dict[str, Any], head: str, changed_between: Callable[[str, str], list[str] | None]
) -> bool:
    for oid in _approval_oids(item):
        if oid == head:
            return True
        later = changed_between(oid, head)
        if later is not None and all(p.startswith(BOOKKEEPING_PREFIXES) for p in later):
            return True
    return False


def is_merge_ready(
    item: dict[str, Any],
    changed_between: Callable[[str, str], list[str] | None],
    calibration_added: Callable[[str, str], bool] = lambda base, head: False,
) -> bool:
    if not _is_open_clean_pr(item) or not _all_checks_succeeded(item.get("statusCheckRollup")):
        return False
    head = str(item.get("headRefOid") or "")
    if not _has_calibration(item, head, calibration_added):
        return False
    return _approved_for_head(item, head, changed_between)
