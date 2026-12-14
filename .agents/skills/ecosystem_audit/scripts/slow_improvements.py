from __future__ import annotations

import json
import re
from collections import defaultdict
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

from flow_attempts import Attempt, collect_attempts, pid_is_alive
from measure_slice_economics import calibrations_by_report, execution_rows, origin_repo

MAX_ATTEMPTS_BEFORE_FLAG = 2
LARGE_INCREMENT_RATIO = 0.5
LARGE_FLOW_MIN_FILES = 15

_INTENT_FILE_BEAN = re.compile(r"^intent-(\d{4})-(?P<slug>.+)\.json$")
_LOG_BEAN_FLAG = re.compile(r"--bean\s+(\d{4})\b")
_LOG_INTENT_BEAN = re.compile(r"todo/intent-(\d{4})-")
_BEAN_FILE_STATUS = re.compile(r"^status:\s*(\S+)", re.MULTILINE)
_CLOSED_STATUSES = frozenset({"completed", "scrapped"})

TRACKED_IMPROVEMENT_METRICS: tuple[tuple[str, str, float], ...] = (
    ("src.shallow_wrappers", "codebase.src.shallow_wrappers", 0.0),
    (
        "codebase.target_shallow_wrapper_ratchet.wrapper_count",
        "codebase.target_shallow_wrapper_ratchet.wrapper_count",
        0.0,
    ),
    ("src.files_over_350", "codebase.src.files_over_350", 0.0),
    ("src.max_cc", "codebase.src.max_cc", 15.0),
    ("src.bare_except", "codebase.src.bare_except", 0.0),
    ("src.broad_except", "codebase.src.broad_except", 0.0),
    ("src.silent_except_pass", "codebase.src.silent_except_pass", 0.0),
    ("src.docstrings_total", "codebase.src.docstrings_total", 0.0),
    ("src.other_prose_comments", "codebase.src.other_prose_comments", 0.0),
    ("architecture.import_cycle_count", "codebase.architecture.import_cycle_count", 0.0),
    ("tests.unittest_imports", "codebase.tests.unittest_imports", 0.0),
    ("budgets.over_budget_count", "codebase.budgets.over_budget_count", 0.0),
    ("budgets.orphaned_override_count", "codebase.budgets.orphaned_override_count", 0.0),
    ("budgets.stale_override_count", "codebase.budgets.stale_override_count", 0.0),
    ("agent_loop.knowledge.pending_fragment_files", "agent_loop.knowledge.pending_fragment_files", 0.0),
)


def _get_nested(payload: dict[str, Any], dotted_path: str) -> Any:
    current: Any = payload
    for part in dotted_path.split("."):
        if not isinstance(current, dict) or part not in current:
            return None
        current = current[part]
    return current


def _read_json(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _normalize_bean_id(raw: Any) -> str | None:
    if isinstance(raw, int) and not isinstance(raw, bool):
        return f"{raw:04d}"
    if isinstance(raw, str):
        stripped = raw.strip()
        if stripped.isdigit():
            return stripped.zfill(4)
    return None


def _bean_from_log(log_path: Path) -> str | None:
    try:
        text = log_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    for line in text.splitlines():
        if "===== LAUNCH" not in line and "===== RESUME" not in line:
            continue
        match = _LOG_BEAN_FLAG.search(line) or _LOG_INTENT_BEAN.search(line)
        if match:
            return match.group(1)
    return None


def _todo_slug_beans(todo_dir: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    if not todo_dir.is_dir():
        return mapping
    for intent_path in sorted(todo_dir.glob("intent-*.json")):
        data = _read_json(intent_path)
        matched = _INTENT_FILE_BEAN.match(intent_path.name)
        bean = _normalize_bean_id(data.get("bean")) if data else None
        bean = bean or (matched.group(1) if matched else None)
        slug = str(data.get("slug") or "") if data else ""
        slug = slug or (matched.group("slug") if matched else "")
        if bean and slug:
            mapping[slug] = bean
    for log_path in sorted(todo_dir.glob("flow-*.log")):
        slug = log_path.name.removeprefix("flow-").removesuffix(".log")
        if slug not in mapping and (bean := _bean_from_log(log_path)):
            mapping[slug] = bean
    return mapping


def _state_slug_beans(state_dir: Path) -> dict[str, str]:
    mapping: dict[str, str] = {}
    if not state_dir.is_dir():
        return mapping
    for state_path in sorted(state_dir.glob("flow_*_state.json")):
        data = _read_json(state_path)
        if not data:
            continue
        slug = str(data.get("slug") or "")
        bean = _normalize_bean_id(data.get("bean"))
        if slug and bean:
            mapping[slug] = bean
    return mapping


def slug_bean_map(harness_root: Path) -> dict[str, str]:
    mapping = _state_slug_beans(harness_root / ".subagent")
    mapping.update(_todo_slug_beans(harness_root / "todo"))
    return mapping


def _closed_beans(harness_root: Path) -> set[str]:
    beans_dir = harness_root / ".beans"
    if not beans_dir.is_dir():
        return set()
    closed: set[str] = set()
    for path in beans_dir.glob("*-*--*.md"):
        matched = re.search(r"-(\d{4})--", path.name)
        if not matched:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        status_match = _BEAN_FILE_STATUS.search(text)
        if status_match and status_match.group(1) in _CLOSED_STATUSES:
            closed.add(matched.group(1))
    return closed


def _belongs_to_repo(attempts: list[Attempt], repo: str | None) -> bool:
    name = repo.split("/")[-1] if repo else None
    return name is not None and any(
        attempt.repo == name or f"/{repo}/pull/" in (attempt.pr_url or "") for attempt in attempts
    )


def _calibrated_files_changed(calibration: dict[str, Any] | None) -> int | None:
    if not calibration:
        return None
    files = (calibration.get("actual_metrics") or {}).get("files_changed")
    return int(files) if isinstance(files, int | float) and not isinstance(files, bool) else None


def _group_bean_attempts(
    worktree: Path,
    git_dir: Path,
    harness_root: Path,
    pid_alive: Callable[[int], bool],
) -> dict[str, list[tuple[str, list[Attempt], dict[str, Any] | None]]]:
    calibrations = calibrations_by_report(execution_rows(worktree))
    repo = origin_repo(git_dir)
    bean_for_slug = slug_bean_map(harness_root)
    closed = _closed_beans(harness_root)
    grouped: dict[str, list[tuple[str, list[Attempt], dict[str, Any] | None]]] = defaultdict(list)
    for slug, attempts in collect_attempts(harness_root, pid_alive).items():
        bean = bean_for_slug.get(slug)
        if not bean or bean in closed:
            continue
        reports = [path for attempt in attempts for path in attempt.calibration_files if path in calibrations]
        calibration = calibrations[reports[-1]] if reports else None
        if calibration is not None or _belongs_to_repo(attempts, repo):
            grouped[bean].append((slug, attempts, calibration))
    return grouped


def _bean_flag_entry(
    bean: str, entries: list[tuple[str, list[Attempt], dict[str, Any] | None]]
) -> dict[str, Any] | None:
    all_attempts = [attempt for _, atts, _ in entries for attempt in atts]
    attempt_count = len(all_attempts)
    if attempt_count <= MAX_ATTEMPTS_BEFORE_FLAG:
        return None
    merged_entries = [cal for _, _, cal in entries if cal is not None]
    large_count = sum(
        (files := _calibrated_files_changed(cal)) is not None and files >= LARGE_FLOW_MIN_FILES
        for cal in merged_entries
    )
    if merged_entries and large_count > 0:
        return None
    hours = round(sum(att.slot_hours or 0.0 for att in all_attempts), 2)
    return {
        "kind": "bean",
        "bean": bean,
        "attempts": attempt_count,
        "cuts": len(entries),
        "merged_flows": len(merged_entries),
        "large_increments": large_count,
        "slot_hours": hours,
        "slugs": [slug for slug, _, _ in entries],
        "reason": (
            f"bean {bean} has {attempt_count} attempts across {len(entries)} cut(s) "
            f"with {len(merged_entries)} merged and {large_count} large increments ({hours}h slot time)"
        ),
    }


def flag_slow_beans(
    worktree: Path,
    git_dir: Path,
    harness_root: Path | None,
    pid_alive: Callable[[int], bool] = pid_is_alive,
) -> list[dict[str, Any]]:
    if harness_root is None or not (harness_root / ".subagent").is_dir():
        return []
    grouped = _group_bean_attempts(worktree, git_dir, harness_root, pid_alive)
    flagged = [_bean_flag_entry(bean, entries) for bean, entries in sorted(grouped.items())]
    return [entry for entry in flagged if entry is not None]


def evaluate_metric_series(metric: str, target: float, series: list[tuple[str, float]]) -> dict[str, Any] | None:
    if not series:
        return None
    current_val = series[-1][1]
    if current_val <= target:
        return None
    large = 0
    small = 0
    for idx in range(1, len(series)):
        prev_val = series[idx - 1][1]
        next_val = series[idx][1]
        if next_val >= prev_val:
            continue
        gap = prev_val - target
        drop = prev_val - next_val
        if gap > 0 and (drop / gap) >= LARGE_INCREMENT_RATIO:
            large += 1
        else:
            small += 1
    attempts = large + small
    if attempts <= MAX_ATTEMPTS_BEFORE_FLAG or small < 2:
        return None
    first_val = series[0][1]
    return {
        "kind": "metric",
        "metric": metric,
        "attempts": attempts,
        "large_increments": large,
        "small_increments": small,
        "first": first_val,
        "current": current_val,
        "target": target,
        "reason": (
            f"{metric} took {attempts} improvement attempts ({first_val:g} -> {current_val:g}, "
            f"target {target:g}) with {small} small and {large} large increments"
        ),
    }


def load_snapshots(report_dirs: Path | Iterable[Path], current: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    directories = [report_dirs] if isinstance(report_dirs, Path) else list(dict.fromkeys(report_dirs))
    by_time: dict[str, dict[str, Any]] = {}
    for directory in directories:
        for path in sorted(directory.glob("ecosystem-audit-report-*.json")):
            payload = _read_json(path)
            if payload and isinstance(payload.get("generated_at"), str):
                by_time[payload["generated_at"]] = payload
    if current is not None and isinstance(current.get("generated_at"), str):
        by_time[current["generated_at"]] = current
    return [by_time[stamp] for stamp in sorted(by_time)]


def flag_slow_metrics(snapshots: list[dict[str, Any]], repo_name: str) -> list[dict[str, Any]]:
    repo_snaps: list[tuple[str, dict[str, Any]]] = []
    for snap in snapshots:
        stamp = snap.get("generated_at")
        if not isinstance(stamp, str):
            continue
        repo = next((r for r in snap.get("repos", []) if isinstance(r, dict) and r.get("name") == repo_name), None)
        if repo is not None:
            repo_snaps.append((stamp, repo))
    if not repo_snaps:
        return []
    flagged: list[dict[str, Any]] = []
    for label, dotted, target in TRACKED_IMPROVEMENT_METRICS:
        series: list[tuple[str, float]] = []
        for stamp, repo in repo_snaps:
            val = _get_nested(repo, dotted)
            if isinstance(val, int | float) and not isinstance(val, bool):
                series.append((stamp, float(val)))
        found = evaluate_metric_series(label, target, series)
        if found is not None:
            flagged.append(found)
    return flagged


def build_slow_improvement_flags(
    flagged_beans: list[dict[str, Any]],
    flagged_metrics: list[dict[str, Any]],
    *,
    measured: bool,
    reason: str | None = None,
) -> dict[str, Any]:
    if not measured:
        return {
            "status": "NOT_MEASURED",
            "reason": reason or "NOT_MEASURED: requires harness flow state or audit snapshot history",
            "flagged_count": 0,
            "flagged_beans": [],
            "flagged_metrics": [],
            "flags": [],
        }
    flags = [*flagged_beans, *flagged_metrics]
    return {
        "status": "MEASURED",
        "flagged_count": len(flags),
        "flagged_beans": flagged_beans,
        "flagged_metrics": flagged_metrics,
        "flags": flags,
    }
