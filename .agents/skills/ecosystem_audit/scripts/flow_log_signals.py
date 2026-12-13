from __future__ import annotations

import json
import re
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

REVIEW_ITERATION = re.compile(r"\[Review Loop\] Starting review iteration \d+")
CI_SETTLED = re.compile(r"^\[(?P<at>[0-9T:-]+Z)\] \[Review Loop\] CI wait settled after (?P<seconds>\d+(?:\.\d+)?)s")
SLOWEST_CHECK = re.compile(r"slowest check '(?P<check>[^']+)'")
MACOS_RUNNER = re.compile(r"macos", re.IGNORECASE)
DEFAULT_WINDOW = timedelta(hours=24)
SNAPSHOT_GLOB = "ecosystem-audit-report-*.json"
RUNNERS = ("macos", "other", "unattributed")


@dataclass(frozen=True)
class CiWait:
    slug: str
    at: datetime
    seconds: float
    slowest_check: str | None

    @property
    def runner(self) -> str:
        if self.slowest_check is None:
            return "unattributed"
        return "macos" if MACOS_RUNNER.search(self.slowest_check) else "other"


def parse_utc(value: object) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def flow_log_text(harness_root: Path, slug: str) -> str | None:
    log = harness_root / "todo" / f"flow-{slug}.log"
    return log.read_text(encoding="utf-8", errors="replace") if log.is_file() else None


def review_iterations(text: str) -> int:
    return len(REVIEW_ITERATION.findall(text))


def ci_waits(slug: str, text: str) -> list[CiWait]:
    waits = []
    for line in text.splitlines():
        settled = CI_SETTLED.match(line)
        at = parse_utc(settled.group("at")) if settled else None
        if settled and at is not None:
            slowest = SLOWEST_CHECK.search(line)
            waits.append(CiWait(slug, at, float(settled.group("seconds")), slowest.group("check") if slowest else None))
    return waits


def review_iteration_counts(harness_root: Path, slugs: Iterable[str]) -> dict[str, int]:
    counts = {slug: review_iterations(text) for slug in slugs if (text := flow_log_text(harness_root, slug))}
    return {slug: count for slug, count in counts.items() if count}


def stage4_ci_wait(harness_root: Path, slugs: Iterable[str], since: datetime | None) -> dict[str, Any]:
    waits = [
        wait
        for slug in sorted(set(slugs))
        if (text := flow_log_text(harness_root, slug))
        for wait in ci_waits(slug, text)
        if since is None or wait.at >= since
    ]
    hours = {runner: sum(w.seconds for w in waits if w.runner == runner) / 3600 for runner in RUNNERS}
    total = sum(hours.values())
    attributed = hours["macos"] + hours["other"]
    return {
        "stage4_ci_waits": len(waits),
        "stage4_ci_wait_slot_hours": round(total, 2) if waits else None,
        **{f"stage4_ci_wait_{runner}_slot_hours": round(hours[runner], 2) if waits else None for runner in RUNNERS},
        "stage4_ci_wait_macos_share": round(hours["macos"] / attributed, 3) if attributed else None,
        "stage4_ci_waits_slowest_on_macos": sum(wait.runner == "macos" for wait in waits),
    }


def stage4_gaps(ci_wait: dict[str, Any]) -> dict[str, str]:
    gaps = {}
    if ci_wait["stage4_ci_wait_slot_hours"] is None:
        gaps["stage4_ci_wait_slot_hours"] = (
            "NOT_MEASURED: no '[Review Loop] CI wait settled after' line in this repository's flow logs in the window"
        )
    if ci_wait["stage4_ci_wait_macos_share"] is None:
        gaps["stage4_ci_wait_macos_share"] = "NOT_MEASURED: no CI wait line in the window names its slowest check"
    return gaps


def _snapshot_time(path: Path) -> datetime | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return parse_utc(payload.get("generated_at")) if isinstance(payload, dict) else None


def window_start(snapshot_dir: Path | None, now: datetime) -> tuple[datetime, str]:
    snapshots = sorted(snapshot_dir.glob(SNAPSHOT_GLOB)) if snapshot_dir and snapshot_dir.is_dir() else []
    times = [at for path in snapshots if (at := _snapshot_time(path)) is not None and at < now]
    if times:
        latest = max(times)
        return latest, f"since the previous snapshot ({latest.strftime('%Y-%m-%dT%H:%M:%SZ')})"
    return now - DEFAULT_WINDOW, "the last 24 h (no previous snapshot in the snapshot directory)"


def _check_slot_utilisation_module() -> Any:
    scripts_dir = str(Path(__file__).resolve().parents[3] / "scripts")
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import check_slot_utilisation

    return check_slot_utilisation


def slot_utilisation_metrics(
    harness_root: Path | None, since: datetime | None, now: datetime | None = None
) -> dict[str, Any]:
    if harness_root is None:
        return {"status": "NOT_MEASURED", "reason": "no harness root supplied"}
    logs_dir = harness_root / "todo"
    if not logs_dir.is_dir():
        return {"status": "NOT_MEASURED", "reason": f"{logs_dir} not found"}
    end = now or datetime.now(UTC)
    start = since or (end - DEFAULT_WINDOW)
    metrics = _check_slot_utilisation_module().measure_idle_slot_hours(logs_dir, start, end)
    return {
        "status": "MEASURED",
        "window_start": start.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "window_end": end.strftime("%Y-%m-%dT%H:%M:%SZ"),
        **metrics.as_dict(),
    }
