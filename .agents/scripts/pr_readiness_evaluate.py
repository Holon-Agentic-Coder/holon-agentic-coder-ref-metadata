from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

DEFAULT_REPO = "Holon-Agentic-Coder/holon-agentic-coder"
PR_URL_RE = re.compile(r"https?://github\.com/([^/]+/[^/]+)/pull/(\d+)(?:[/?#].*)?$")
CALIBRATION_FILE_RE = re.compile(r"^plans/.+/P-[^/]+_calibration\.md$")
CONVENTIONAL_PREFIX_RE = re.compile(r"^[a-z]+(?:\([^)]+\))?!?:\s*", re.IGNORECASE)
SLOT_TOKEN_RE = re.compile(r"^(?:agy|claude|codex|pi|gemini|slot)(?:-\d+)?$", re.IGNORECASE)
CARD_TOKEN_RE = re.compile(r"^c\d+$", re.IGNORECASE)
SLOT_SLUG_SUBJECT_RE = re.compile(
    r"^(?:(?:agy|claude|codex|pi|gemini|slot)[-\s_]*)?(?:\d+[-\s_]+)?c?\d+$",
    re.IGNORECASE,
)
WORD_TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9'-]*")
ENSEMBLE_VERDICT_RE = re.compile(
    r"(?:\*\*Ensemble Consensus Verdict\*\*:\s*`?(APPROVED|CHANGES_REQUESTED)`?|"
    r"Ensemble Consensus Review\s+[\u2014-]+\s+(APPROVED|CHANGES_REQUESTED))"
)

FAIL_CONCLUSIONS = frozenset(
    {"FAILURE", "TIMED_OUT", "CANCELLED", "ACTION_REQUIRED", "STARTUP_FAILURE", "ERROR", "STALE"}
)
PASS_CONCLUSIONS = frozenset({"SUCCESS", "SKIPPED", "NEUTRAL"})
CLOSED_OR_MERGED_STATES = frozenset({"MERGED", "CLOSED"})


@dataclass(frozen=True)
class CheckRow:
    job: str
    state: str
    conclusion: str


@dataclass(frozen=True)
class ReadinessReport:
    repo: str
    pr_number: int
    url: str
    state: str
    base_ref: str
    head_ref: str
    head_sha: str
    mergeable: str
    merge_state_status: str
    review_verdict: str
    review_head_sha: str | None
    calibration_state: str
    calibration_files: tuple[str, ...]
    checks: tuple[CheckRow, ...]
    outstanding_gates: tuple[str, ...]
    reasons: tuple[str, ...]
    ready: bool
    is_draft: bool = False
    merged_at: str = ""
    closed_at: str = ""


def parse_pr_target(target: str, repo: str = DEFAULT_REPO) -> tuple[str, int]:
    stripped = target.strip()
    match = PR_URL_RE.match(stripped)
    if match:
        return match.group(1), int(match.group(2))
    if stripped.isdigit():
        return repo, int(stripped)
    raise ValueError(f"Expected PR number or GitHub pull request URL, got: {target!r}")


def _effective_review_verdict(reviews: list[dict[str, Any]]) -> tuple[str, str | None]:
    if not reviews:
        return "missing", None

    formal_by_author: dict[str, str] = {}
    ensemble_verdicts: list[tuple[str, str | None]] = []
    latest_commit: str | None = None

    for idx, review in enumerate(reviews):
        commit_oid = _review_commit_oid(review)
        if isinstance(commit_oid, str) and commit_oid:
            latest_commit = commit_oid

        state = str(review.get("state") or "").upper()
        if state in {"APPROVED", "CHANGES_REQUESTED"}:
            formal_by_author[_review_author(review, idx)] = state

        verdict = _ensemble_verdict(str(review.get("body") or ""))
        if verdict:
            ensemble_verdicts.append((verdict, commit_oid))

    if ensemble_verdicts:
        last_verdict, last_commit = ensemble_verdicts[-1]
        return last_verdict, last_commit or latest_commit

    return _formal_verdict(set(formal_by_author.values()), latest_commit)


def _review_commit_oid(review: dict[str, Any]) -> Any:
    commit_obj = review.get("commit") or {}
    return commit_obj.get("oid") if isinstance(commit_obj, dict) else None


def _review_author(review: dict[str, Any], idx: int) -> str:
    author_obj = review.get("author") or {}
    if not isinstance(author_obj, dict):
        return f"reviewer-{idx}"
    return str(author_obj.get("login") or f"reviewer-{idx}")


def _ensemble_verdict(body: str) -> str | None:
    match = ENSEMBLE_VERDICT_RE.search(body)
    return (match.group(1) or match.group(2)) if match else None


def _formal_verdict(verdicts: set[str], latest_commit: str | None) -> tuple[str, str | None]:
    if "CHANGES_REQUESTED" in verdicts:
        return "CHANGES_REQUESTED", latest_commit
    if "APPROVED" in verdicts:
        return "APPROVED", latest_commit
    return "COMMENTED", latest_commit


def _normalize_checks(rollup: list[dict[str, Any]]) -> tuple[CheckRow, ...]:
    rows: list[CheckRow] = []
    for item in rollup:
        if "context" in item and "name" not in item:
            job = str(item.get("context") or "status")
            raw_state = str(item.get("state") or "PENDING").upper()
            state = "COMPLETED" if raw_state in PASS_CONCLUSIONS | FAIL_CONCLUSIONS else raw_state
            conclusion = raw_state if state == "COMPLETED" else "PENDING"
        else:
            job = str(item.get("name") or item.get("context") or "check")
            state = str(item.get("status") or "PENDING").upper()
            raw_conclusion = item.get("conclusion")
            conclusion = str(raw_conclusion).upper() if raw_conclusion else "PENDING"
        rows.append(CheckRow(job=job, state=state, conclusion=conclusion))
    return tuple(sorted(rows, key=lambda row: row.job.lower()))


def _pipeline_status(checks: tuple[CheckRow, ...]) -> tuple[bool, str]:
    if not checks:
        return False, "CI pending"
    failed = [row for row in checks if row.conclusion in FAIL_CONCLUSIONS]
    if failed:
        return False, f"CI failed ({len(failed)}/{len(checks)})"
    pending = [row for row in checks if row.state != "COMPLETED" or row.conclusion not in PASS_CONCLUSIONS]
    if pending:
        return False, f"CI pending ({len(pending)}/{len(checks)})"
    return True, f"passed ({len(checks)}/{len(checks)})"


def _calibration_status(
    files: list[dict[str, Any]],
    checkpoint: dict[str, Any] | None,
    *,
    files_truncated: bool = False,
) -> tuple[bool, str, tuple[str, ...]]:
    cal_files = tuple(
        sorted(
            str(f.get("path"))
            for f in files
            if isinstance(f, dict) and CALIBRATION_FILE_RE.match(str(f.get("path") or ""))
        )
    )
    if not cal_files:
        if files_truncated:
            return False, "PR file list truncated (>100 files); calibration report unverified", ()
        return False, "missing P-*_calibration.md on PR diff", ()
    if checkpoint is not None:
        stage_ok = checkpoint.get("current_stage") == "completed" or (
            checkpoint.get("status") == "completed" and "calibrate" in (checkpoint.get("completed_stages") or ())
        )
        if not stage_ok:
            return False, "calibrate stage not completed in checkpoint", cal_files
    return True, "calibrate=success", cal_files


def _is_descriptive_word(token: str) -> bool:
    return (
        not token.isdigit()
        and not CARD_TOKEN_RE.fullmatch(token)
        and not SLOT_TOKEN_RE.fullmatch(token)
        and not SLOT_SLUG_SUBJECT_RE.fullmatch(token)
    )


def _title_status(title: str) -> tuple[bool, str]:
    stripped = title.strip()
    if not stripped:
        return False, "empty title"
    subject = CONVENTIONAL_PREFIX_RE.sub("", stripped, count=1).strip()
    if not subject:
        return False, "empty subject"
    if SLOT_SLUG_SUBJECT_RE.fullmatch(subject):
        return False, f"slot-slug or bare-card title {subject!r}"
    words = [tok for tok in WORD_TOKEN_RE.findall(subject) if _is_descriptive_word(tok)]
    if len(words) < 3:
        return False, f"fewer than 3 descriptive words ({len(words)})"
    return True, "ok"


def _is_files_truncated(data: dict[str, Any], raw_files: list[dict[str, Any]]) -> bool:
    if data.get("_files_truncated"):
        return True
    changed_files = data.get("changedFiles")
    return isinstance(changed_files, int) and changed_files > len(raw_files)


def evaluate_pr(
    data: dict[str, Any],
    repo: str = DEFAULT_REPO,
    checkpoint: dict[str, Any] | None = None,
) -> ReadinessReport:
    reviews = list(data.get("reviews") or [])
    review_verdict, review_head_sha = _effective_review_verdict(reviews)
    raw_files = list(data.get("files") or [])
    files_truncated = _is_files_truncated(data, raw_files)
    cal_ok, cal_state, cal_files = _calibration_status(raw_files, checkpoint, files_truncated=files_truncated)
    checks = _normalize_checks(list(data.get("statusCheckRollup") or []))
    pipeline_ok, pipeline_note = _pipeline_status(checks)

    state = str(data.get("state") or "UNKNOWN").upper()
    is_draft = bool(data.get("isDraft"))
    mergeable = str(data.get("mergeable") or "UNKNOWN").upper()
    merge_state_status = str(data.get("mergeStateStatus") or "UNKNOWN").upper()
    title_ok, title_reason = _title_status(str(data.get("title") or ""))
    outstanding, reasons = _outstanding_gates(
        review_verdict,
        cal_ok,
        pipeline_ok,
        pipeline_note,
        state,
        is_draft,
        mergeable,
        merge_state_status,
        cal_state,
        title_ok,
        title_reason,
    )

    head_sha = str(data.get("headRefOid") or "")
    return ReadinessReport(
        repo=repo,
        pr_number=int(data.get("number") or 0),
        url=str(data.get("url") or f"https://github.com/{repo}/pull/{data.get('number')}"),
        state=state,
        base_ref=str(data.get("baseRefName") or ""),
        head_ref=str(data.get("headRefName") or ""),
        head_sha=head_sha,
        mergeable=mergeable,
        merge_state_status=merge_state_status,
        review_verdict=review_verdict,
        review_head_sha=review_head_sha,
        calibration_state=cal_state,
        calibration_files=cal_files,
        checks=checks,
        outstanding_gates=tuple(outstanding),
        reasons=tuple(reasons),
        ready=not outstanding,
        is_draft=is_draft,
        merged_at=str(data.get("mergedAt") or ""),
        closed_at=str(data.get("closedAt") or ""),
    )


def _state_and_mergeability_gates(
    state: str, is_draft: bool, mergeable: str, merge_state_status: str
) -> tuple[list[str], list[str]]:
    if state in CLOSED_OR_MERGED_STATES:
        return ["state"], [f"PR is {state} (post-merge due)"]
    outstanding: list[str] = []
    reasons: list[str] = []
    if state != "OPEN":
        outstanding.append("state")
        reasons.append(f"PR state is {state} — retry later" if state == "UNKNOWN" else f"PR state is {state}")
    if is_draft:
        outstanding.append("draft")
        reasons.append("PR is draft")
    if mergeable != "MERGEABLE" or merge_state_status != "CLEAN":
        outstanding.append("mergeability")
        if mergeable == "UNKNOWN" or merge_state_status == "UNKNOWN":
            reasons.append(f"mergeability {mergeable}/{merge_state_status} — retry later")
        else:
            reasons.append(f"not cleanly mergeable ({mergeable}/{merge_state_status})")
    return outstanding, reasons


def _outstanding_gates(
    review_verdict: str,
    cal_ok: bool,
    pipeline_ok: bool,
    pipeline_note: str,
    state: str = "OPEN",
    is_draft: bool = False,
    mergeable: str = "MERGEABLE",
    merge_state_status: str = "CLEAN",
    cal_state: str = "",
    title_ok: bool = True,
    title_reason: str = "",
) -> tuple[list[str], list[str]]:
    outstanding, reasons = _state_and_mergeability_gates(state, is_draft, mergeable, merge_state_status)

    if not title_ok:
        outstanding.append("title")
        reasons.append(f"PR title is not intention-revealing ({title_reason})")

    if review_verdict != "APPROVED":
        outstanding.append("consensus")
        if review_verdict == "CHANGES_REQUESTED":
            reasons.append("consensus changes requested")
        else:
            reasons.append("consensus review missing")

    if not cal_ok:
        outstanding.append("calibration")
        reasons.append(cal_state if "truncated" in cal_state else "Stage 5 calibration missing")

    if not pipeline_ok:
        outstanding.append("pipeline")
        reasons.append(pipeline_note)
    return outstanding, reasons
