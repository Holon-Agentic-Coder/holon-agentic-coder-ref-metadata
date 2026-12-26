from __future__ import annotations

import contextlib
import fcntl
import json
import os
import subprocess
import uuid
from collections.abc import Callable, Generator
from pathlib import Path
from typing import Any

import batch_ledger
import combined_check
import flow_recovery
import pr_readiness
from launch_readiness_holders import github_repo
from pr_readiness_evaluate import ReadinessReport, evaluate_pr
from pr_readiness_report import superseded_message

Fetcher = Callable[[str, int], dict[str, Any]]
OpenPrsFn = Callable[[str], list[dict[str, Any]]]
CombineFn = Callable[..., combined_check.CombinedResult]
CiStateFn = Callable[[str, str], str | None]


def _other_ready_reports(repo: str, own_number: int, list_open_prs: OpenPrsFn) -> list[ReadinessReport]:
    reports: list[ReadinessReport] = []
    for data in sorted(list_open_prs(repo), key=lambda item: int(item.get("number") or 0)):
        if data.get("isDraft"):
            continue
        number = int(data.get("number") or 0)
        if number == own_number or number <= 0:
            continue
        report = evaluate_pr(data, repo=repo)
        if report.ready:
            reports.append(report)
    return reports


def _refresh_superseded(reports: list[ReadinessReport], fetcher: Fetcher, resolved_repo: str) -> str | None:
    items: list[dict[str, Any]] = []
    for report in reports:
        with contextlib.suppress(subprocess.CalledProcessError, OSError, ValueError):
            items.append(fetcher(resolved_repo, report.pr_number))
    return superseded_message(items)


def _batch_status(batch_ready: bool, verdict: str | None) -> str:
    if verdict == batch_ledger.SUPERSEDED:
        return "superseded"
    if verdict == batch_ledger.ENVIRONMENT:
        return "environment"
    return "ready" if batch_ready else "not_ready"


def _resolve_batch_verdict(
    batch_ready: bool,
    line: str,
    result: combined_check.CombinedResult | None,
    check_superseded: Callable[[], str | None],
) -> tuple[bool, str, str | None]:
    if (post_superseded := check_superseded()) or (result is not None and result.superseded):
        return False, post_superseded or line, batch_ledger.SUPERSEDED
    if result is not None and result.environment_cause:
        return False, line, batch_ledger.ENVIRONMENT
    if result is not None and result.tests_not_run:
        return False, line, batch_ledger.NOT_RUN
    return batch_ready, line, None


def _active_batch_path(ledger: Path | None, repo: str) -> Path:
    if ledger is not None:
        base = ledger.parent / ".batch-readiness-active"
    else:
        state_dir = Path(os.environ.get("HOLON_FLOW_STATE_DIR") or (batch_ledger.ROOT / ".subagent"))
        base = state_dir / "batch-readiness"
    return base / f"{repo.replace('/', '__')}.json"


@contextlib.contextmanager
def _batch_registry_lock(active_path: Path) -> Generator[None]:
    active_path.parent.mkdir(parents=True, exist_ok=True)
    with active_path.with_suffix(".lock").open("a+", encoding="utf-8") as lock_file:
        fcntl.flock(lock_file.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(lock_file.fileno(), fcntl.LOCK_UN)


def _read_live_batches(active_path: Path) -> list[dict[str, Any]]:
    if not active_path.is_file():
        return []
    try:
        raw = json.loads(active_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(raw, list):
        return []
    live: list[dict[str, Any]] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        pid = entry.get("pid")
        if isinstance(pid, int) and not isinstance(pid, bool) and pid > 1 and not flow_recovery.is_pid_dead(pid):
            live.append(entry)
    return live


def _write_live_batches(active_path: Path, entries: list[dict[str, Any]]) -> None:
    if not entries:
        with contextlib.suppress(OSError):
            active_path.unlink()
        return
    tmp = active_path.with_suffix(f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
    tmp.replace(active_path)


def _covering_batch(
    entries: list[dict[str, Any]],
    heads: dict[str, str],
    *,
    strict_superset: bool = False,
    exclude_token: str | None = None,
) -> dict[str, Any] | None:
    for entry in entries:
        if exclude_token and entry.get("token") == exclude_token:
            continue
        prs = entry.get("prs")
        if not isinstance(prs, dict):
            continue
        if all(prs.get(num) == sha for num, sha in heads.items()) and (not strict_superset or len(prs) > len(heads)):
            return entry
    return None


def _claim_or_coalesce_batch(active_path: Path, heads: dict[str, str], token: str) -> dict[str, Any] | None:
    with _batch_registry_lock(active_path):
        live = _read_live_batches(active_path)
        existing = _covering_batch(live, heads, strict_superset=False, exclude_token=token)
        if existing is not None:
            return existing
        live.append({"token": token, "pid": os.getpid(), "prs": heads})
        _write_live_batches(active_path, live)
        return None


def _release_active_batch(active_path: Path, token: str) -> None:
    with _batch_registry_lock(active_path):
        live = [entry for entry in _read_live_batches(active_path) if entry.get("token") != token]
        _write_live_batches(active_path, live)


def _superseded_by_active_batch(active_path: Path, heads: dict[str, str], token: str) -> str | None:
    if not active_path.is_file():
        return None
    with _batch_registry_lock(active_path):
        live = _read_live_batches(active_path)
        newer = _covering_batch(live, heads, strict_superset=True, exclude_token=token)
    if newer is None:
        return None
    covered = " ".join(f"#{n}" for n in sorted((newer.get("prs") or {}), key=int))
    return f"batch superseded: active check (pid={newer.get('pid')}) covers {covered}"


def _run_batch_and_record(
    resolved_repo: str,
    reports: list[ReadinessReport],
    target_worktree: Path,
    fetcher: Fetcher,
    combine: CombineFn,
    ci_state: CiStateFn,
    ledger: Path | None,
    log: Callable[[str], None],
    *,
    active_path: Path,
    batch_heads: dict[str, str],
    token: str,
) -> dict[str, Any]:
    started_at = batch_ledger.stamp.current_stamp()

    def check_superseded() -> str | None:
        return _refresh_superseded(reports, fetcher, resolved_repo) or _superseded_by_active_batch(
            active_path, batch_heads, token
        )

    result: combined_check.CombinedResult | None = None
    try:
        batch_ready, line, result = pr_readiness.check_batch(
            reports,
            target_worktree,
            list(combined_check.DEFAULT_SUITES),
            combine,
            ci_state,
            is_superseded=check_superseded,
        )
    except combined_check.CombinedCheckError as error:
        batch_ready, line, result = False, f"batch not ready: combined check could not run: {error}", None
    batch_ready, line, verdict = _resolve_batch_verdict(batch_ready, line, result, check_superseded)
    ended_at = batch_ledger.stamp.current_stamp()
    resolved_ledger = ledger or batch_ledger.LEDGER
    heads = [(report.pr_number, report.head_sha) for report in reports]
    row = batch_ledger.batch_row(
        resolved_repo,
        heads,
        result.base_sha if result else None,
        batch_ready,
        line,
        result.flaky if result else (),
        verdict=verdict,
        started_at=started_at,
        ended_at=ended_at,
        failed_tests=result.failed_tests if result else (),
        first_error=result.first_error if result else "",
        environment=result.environment_cause if result else None,
    )
    batch_ledger.append(row, resolved_ledger)
    log(f"Batch verdict recorded in {resolved_ledger}: {line}")
    return {
        "status": _batch_status(batch_ready, verdict),
        "repo": resolved_repo,
        "ready_prs": [report.pr_number for report in reports],
        "verdict_line": line,
        "ledger": str(resolved_ledger),
    }


def record_batch_readiness(
    target_worktree: Path,
    pr_number: int,
    *,
    repo: str | None = None,
    fetcher: Fetcher = pr_readiness.fetch_pr_data,
    list_open_prs: OpenPrsFn = pr_readiness.fetch_open_prs,
    combine: CombineFn = combined_check.run,
    ci_state: CiStateFn = combined_check.main_ci_state,
    ledger: Path | None = None,
    log: Callable[[str], None] = print,
) -> dict[str, Any]:
    resolved_repo = repo or github_repo(target_worktree)
    if resolved_repo is None:
        log("Batch readiness skipped: could not resolve target GitHub repository.")
        return {"status": "skipped", "reason": "no repo", "ready_prs": [], "verdict_line": None}
    try:
        own_data = fetcher(resolved_repo, pr_number)
        other_ready = _other_ready_reports(resolved_repo, pr_number, list_open_prs)
    except (subprocess.CalledProcessError, OSError, ValueError) as error:
        log(f"Batch readiness skipped: could not read open PRs for {resolved_repo} ({error}).")
        return {"status": "skipped", "reason": f"gh error: {error}", "ready_prs": [], "verdict_line": None}
    own_report = evaluate_pr(own_data, repo=resolved_repo)
    if not own_report.ready:
        reason = "; ".join(own_report.reasons) or "not ready"
        log(f"Batch readiness skipped: PR #{pr_number} is not ready ({reason}).")
        return {"status": "skipped", "reason": reason, "ready_prs": [], "verdict_line": None}
    if not other_ready:
        log(f"Batch readiness skipped: no other ready open PR in {resolved_repo} beside PR #{pr_number}.")
        return {"status": "skipped", "reason": "no other ready PR", "ready_prs": [pr_number], "verdict_line": None}
    reports = sorted([own_report, *other_ready], key=lambda report: report.pr_number)
    heads = {str(report.pr_number): report.head_sha for report in reports}
    active_path = _active_batch_path(ledger, resolved_repo)
    token = uuid.uuid4().hex
    if existing := _claim_or_coalesce_batch(active_path, heads, token):
        log(f"Batch readiness coalesced: active check (pid={existing.get('pid')}) already covers PR(s) {list(heads)}.")
        return {
            "status": "coalesced",
            "repo": resolved_repo,
            "ready_prs": [report.pr_number for report in reports],
            "verdict_line": None,
        }
    try:
        return _run_batch_and_record(
            resolved_repo,
            reports,
            target_worktree,
            fetcher,
            combine,
            ci_state,
            ledger,
            log,
            active_path=active_path,
            batch_heads=heads,
            token=token,
        )
    finally:
        _release_active_batch(active_path, token)
