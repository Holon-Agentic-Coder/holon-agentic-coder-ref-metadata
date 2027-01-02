from __future__ import annotations

import inspect
import json
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

import combined_check
from pr_readiness_evaluate import ReadinessReport

PR_FIELDS = (
    "number,url,title,state,isDraft,baseRefName,headRefName,headRefOid,changedFiles,"
    "mergeable,mergeStateStatus,mergedAt,closedAt,reviews,files,statusCheckRollup"
)


def format_markdown(report: ReadinessReport) -> str:
    short_head = report.head_sha[:8] if report.head_sha else "unknown"
    if report.state == "MERGED":
        first_line = f"MERGED: PR #{report.pr_number} ({report.repo}) — head `{short_head}` — post-merge due"
    elif report.state == "CLOSED":
        first_line = f"CLOSED: PR #{report.pr_number} ({report.repo}) — head `{short_head}` — post-merge due"
    elif report.ready:
        first_line = (
            f"READY: PR #{report.pr_number} ({report.repo}) — head `{short_head}` "
            "(gates: consensus=ok, calibration=ok, pipeline=ok)"
        )
    else:
        reason_text = "; ".join(report.reasons)
        gate_text = ", ".join(report.outstanding_gates)
        first_line = f"not ready: {reason_text} (outstanding gates: {gate_text})"

    review_sha_note = f" on `{report.review_head_sha[:8]}`" if report.review_head_sha else ""
    cal_files_note = (
        f" ({', '.join(f'`{path}`' for path in report.calibration_files)})" if report.calibration_files else ""
    )
    gates_note = "none" if report.ready else ", ".join(report.outstanding_gates)
    head_sha = report.head_sha or "unknown"
    draft_note = ", draft" if report.is_draft else ""
    head_line = (
        f"- **Head SHA:** `{head_sha}` ({report.state}{draft_note}, "
        f"`{report.mergeable}` / `{report.merge_state_status}`)"
    )

    lines = [
        first_line,
        "",
        f"- **PR:** {report.url}",
        head_line,
        f"- **Review Verdict:** `{report.review_verdict}`{review_sha_note}",
        f"- **Stage 5 Calibration:** {report.calibration_state}{cal_files_note}",
        f"- **Outstanding Gates:** {gates_note}",
        "",
        "| Job | State | Conclusion |",
        "| --- | --- | --- |",
    ]
    if report.checks:
        for row in report.checks:
            lines.append(f"| `{row.job}` | `{row.state}` | `{row.conclusion}` |")
    else:
        lines.append("| `(none)` | `PENDING` | `PENDING` |")
    return "\n".join(lines)


def _files_may_be_truncated(data: Mapping[str, Any]) -> bool:
    files = data.get("files")
    if not isinstance(files, list):
        return False
    changed = data.get("changedFiles")
    if isinstance(changed, int):
        return changed > len(files)
    return len(files) >= 100


def _api_pr_files(repo: str, pr_number: int) -> list[dict[str, str]] | None:
    try:
        raw = subprocess.check_output(
            ["gh", "api", f"repos/{repo}/pulls/{pr_number}/files", "--paginate", "--slurp"],
            text=True,
        )
        payload = json.loads(raw or "[]")
    except (subprocess.CalledProcessError, OSError, ValueError):
        return None
    pages = payload if (isinstance(payload, list) and payload and isinstance(payload[0], list)) else [payload]
    return [
        {"path": str(item["filename"])}
        for page in pages
        if isinstance(page, list)
        for item in page
        if isinstance(item, dict) and item.get("filename")
    ]


def _git_pr_files(repo: str, data: Mapping[str, Any], target_dir: Path | None = None) -> list[dict[str, str]] | None:
    checkout = target_dir or combined_check.default_target_dir(repo)
    if not checkout.is_dir():
        return None
    base_ref = str(data.get("baseRefName") or "main")
    head_sha = str(data.get("headRefOid") or "")
    if not head_sha:
        return None
    has_head = subprocess.run(
        ["git", "-C", str(checkout), "cat-file", "-e", f"{head_sha}^{{commit}}"],
        capture_output=True,
        text=True,
        check=False,
    )
    fetch_refs = [f"+refs/heads/{base_ref}:refs/remotes/origin/{base_ref}"]
    if has_head.returncode != 0:
        fetch_refs.append(head_sha)
    subprocess.run(
        ["git", "-C", str(checkout), "fetch", "--no-write-fetch-head", "origin", *fetch_refs],
        capture_output=True,
        text=True,
        check=False,
    )
    for base_spec in (f"origin/{base_ref}", base_ref):
        diff = subprocess.run(
            ["git", "-C", str(checkout), "diff", "--name-only", f"{base_spec}...{head_sha}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if diff.returncode == 0:
            return [{"path": line} for line in diff.stdout.splitlines() if line]
    return None


def hydrate_pr_files(repo: str, data: dict[str, Any], target_dir: Path | None = None) -> dict[str, Any]:
    if not _files_may_be_truncated(data):
        return data
    pr_number = int(data.get("number") or 0)
    changed = data.get("changedFiles")
    api_files = _api_pr_files(repo, pr_number) if pr_number > 0 else None
    if api_files is not None and (not isinstance(changed, int) or len(api_files) >= changed):
        data["files"] = api_files
        data["_files_truncated"] = False
        return data
    git_files = _git_pr_files(repo, data, target_dir=target_dir)
    if git_files is not None:
        data["files"] = git_files
        data["_files_truncated"] = False
        return data
    if api_files is not None:
        data["files"] = api_files
        data["_files_truncated"] = isinstance(changed, int) and len(api_files) < changed
    else:
        data["_files_truncated"] = True
    return data


def fetch_pr_data(repo: str, pr_number: int) -> dict[str, Any]:
    raw = subprocess.check_output(
        ["gh", "pr", "view", str(pr_number), "--repo", repo, "--json", PR_FIELDS],
        text=True,
    )
    return hydrate_pr_files(repo, dict(json.loads(raw)))


def fetch_open_prs(repo: str) -> list[dict[str, Any]]:
    raw = subprocess.check_output(
        ["gh", "pr", "list", "--repo", repo, "--state", "open", "--limit", "100", "--json", PR_FIELDS],
        text=True,
    )
    items = list(json.loads(raw or "[]"))
    return [item if item.get("isDraft") else hydrate_pr_files(repo, dict(item)) for item in items]


def superseded_message(pr_items: Sequence[Mapping[str, Any]]) -> str | None:
    parts: list[str] = []
    for item in pr_items:
        state = str(item.get("state") or "").upper()
        number = item.get("number")
        if state == "MERGED":
            ts = item.get("mergedAt")
            parts.append(f"#{number} merged at {ts}" if ts else f"#{number} merged")
        elif state == "CLOSED":
            ts = item.get("closedAt")
            parts.append(f"#{number} closed at {ts}" if ts else f"#{number} closed")
    return f"batch superseded: {', '.join(parts)}" if parts else None


def report_superseded_message(reports: Sequence[ReadinessReport]) -> str | None:
    parts: list[str] = []
    for report in reports:
        if report.state == "MERGED":
            ts = f" at {report.merged_at}" if report.merged_at else ""
            parts.append(f"#{report.pr_number} merged{ts}")
        elif report.state == "CLOSED":
            ts = f" at {report.closed_at}" if report.closed_at else ""
            parts.append(f"#{report.pr_number} closed{ts}")
    return f"batch superseded: {', '.join(parts)}" if parts else None


def _red_details(result: combined_check.CombinedResult) -> str:
    parts: list[str] = []
    if result.failed_tests:
        shown = ", ".join(result.failed_tests[:5])
        extra = f" (+{len(result.failed_tests) - 5} more)" if len(result.failed_tests) > 5 else ""
        parts.append(f"failed: {shown}{extra}")
    if result.first_error:
        parts.append(f"error: {result.first_error}")
    return f" ({'; '.join(parts)})" if parts else ""


def _not_run_line(merged_onto: str, result: combined_check.CombinedResult, alone: bool) -> str:
    head, decides = (
        ("not-run", "; its own green CI and the clean merge with main decide")
        if alone
        else ("batch not ready", ", CI on the pull request decides")
    )
    return f"{head}: {merged_onto}: merge clean, combined tests not run: {result.tests_not_run}{decides}"


def format_batch_line(reports: list[ReadinessReport], result: combined_check.CombinedResult | None) -> str:
    numbers = " ".join(f"#{report.pr_number}" for report in reports)
    not_ready = [f"#{report.pr_number}" for report in reports if not report.ready]
    if result is None:
        return f"batch not ready: {numbers}: no PR passed its own gates, combined check not run"
    if result.superseded:
        return result.reason
    base = result.base_sha[:8]
    merged = " ".join(f"#{number}" for number in result.merged)
    details = _red_details(result)
    if result.environment_cause:
        line = f"batch environment: origin/main `{base}` + {merged}: {result.reason}{details}"
        return f"{line}\n\n```\n{result.output_tail}\n```" if result.output_tail else line
    if result.tests_not_run:
        return _not_run_line(f"origin/main `{base}` + {merged}", result, len(reports) == 1 and not not_ready)
    if not result.green:
        line = f"batch not ready: combined check red on origin/main `{base}` + {merged}: {result.reason}{details}"
        return f"{line}\n\n```\n{result.output_tail}\n```" if result.output_tail else line
    flaky = f"; flaky (passed on rerun): {', '.join(result.flaky)}" if result.flaky else ""
    if not_ready:
        return (
            f"batch not ready: {', '.join(not_ready)} not ready; combined check green for {merged} on `{base}`{flaky}"
        )
    return f"BATCH READY: {numbers} combined green on origin/main `{base}`{flaky}"


def _invoke_combine(
    combine: Callable[..., combined_check.CombinedResult],
    target_dir: Path,
    candidates: list[combined_check.Candidate],
    commands: dict[str, str],
    is_superseded: Callable[[], str | None] | None,
) -> combined_check.CombinedResult:
    if is_superseded is not None and "is_superseded" in inspect.signature(combine).parameters:
        return combine(target_dir, candidates, commands, is_superseded=is_superseded)
    return combine(target_dir, candidates, commands)


def check_batch(
    reports: list[ReadinessReport],
    target_dir: Path,
    suites: list[str],
    combine: Callable[..., combined_check.CombinedResult] = combined_check.run,
    ci_state: Callable[[str, str], str | None] = combined_check.main_ci_state,
    is_superseded: Callable[[], str | None] | None = None,
) -> tuple[bool, str, combined_check.CombinedResult | None]:
    repos = {report.repo for report in reports}
    if len(repos) != 1:
        raise combined_check.CombinedCheckError(f"a batch covers one target repository, got {sorted(repos)}")
    repo = repos.pop()
    commands = combined_check.suite_commands(repo, suites)
    candidates = [
        combined_check.Candidate(report.pr_number, report.head_ref, report.head_sha)
        for report in reports
        if report.ready
    ]
    result = (
        combined_check.cross_check_base_red(
            _invoke_combine(combine, target_dir, candidates, commands, is_superseded), repo, ci_state
        )
        if candidates
        else None
    )
    line = format_batch_line(reports, result)
    return line.startswith("BATCH READY:"), line, result


def _origin_main_sha(target_dir: Path) -> str:
    if not target_dir.is_dir():
        return ""
    fetch = subprocess.run(
        [
            "git",
            "-C",
            str(target_dir),
            "fetch",
            "--no-write-fetch-head",
            "origin",
            "+refs/heads/main:refs/remotes/origin/main",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if fetch.returncode != 0:
        return ""
    rev = subprocess.run(
        ["git", "-C", str(target_dir), "rev-parse", "origin/main"],
        capture_output=True,
        text=True,
        check=False,
    )
    return rev.stdout.strip() if rev.returncode == 0 else ""


def _format_blocked_sweep(result: dict[str, Any], base: str, ready_list: str, omitted_list: str) -> str:
    held_summary = " ".join(f"#{item['number']}" for item in result["held"])
    unallowed_omitted = bool(omitted_list) and not result.get("allow_partial_sweep")
    reason_parts = []
    if held_summary:
        reason_parts.append(f"{held_summary} excluded")
    if unallowed_omitted:
        reason_parts.append(f"omitted ready open PR(s) {omitted_list}")
    summary_text = "; ".join(reason_parts) or "sweep check failed"
    lines = [
        f"SWEEP BLOCKED: {summary_text} on origin/main `{base}`",
        f"Safe BATCH READY subset (merge only these): {ready_list or '(none)'}",
    ]
    for item in result["held"]:
        lines.append(f"Held / excluded: #{item['number']} ({item['reason']})")
    if unallowed_omitted:
        lines.append(
            f"Omitted ready open PR(s): {omitted_list} (include via --all-ready or pass --allow-partial-sweep)"
        )
    return "\n".join(lines)


def _format_sweep_report(result: dict[str, Any]) -> str:
    base = str(result.get("base_sha") or "unknown")[:8]
    ready_list = " ".join(f"#{n}" for n in result["ready_prs"])
    omitted_list = " ".join(f"#{int(n)}" for n in result.get("omitted_ready_prs", ()))
    if not result["ok"]:
        return _format_blocked_sweep(result, base, ready_list, omitted_list)
    certified = f"certified BATCH READY on origin/main `{base}`"
    if result.get("own_ci"):
        certified = f"not-run on origin/main `{base}`: its own green CI and the clean merge with main decide"
    lines = [
        f"SWEEP VERIFIED: {ready_list} {certified}",
        f"Merge list: {ready_list}",
    ]
    if omitted_list:
        lines.append(f"WARN: omitted ready open PR(s) {omitted_list} (--allow-partial-sweep)")
    return "\n".join(lines)
