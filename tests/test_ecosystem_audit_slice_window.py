from __future__ import annotations

import json
import subprocess
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from ecosystem_audit_aspects import slice_economics_notes  # noqa: E402
from flow_log_signals import ci_waits, stage4_ci_wait, window_start  # noqa: E402
from gh_pr_timeline import PrTimeline, pr_timeline, timeline_metrics  # noqa: E402
from measure_slice_economics import measure_slice_economics  # noqa: E402

REPO_URL = "https://github.com/Org/holon-agentic-coder"
SINCE = datetime(2026, 12, 10, 7, 6, 0, tzinfo=UTC)


def _node(number: int, slug: str, enqueued: str, merged: str, reviews: int = 1) -> dict[str, Any]:
    return {
        "number": number,
        "headRefName": f"I-1-{slug}/P-2/E-3/_",
        "state": "MERGED",
        "mergedAt": merged,
        "reviews": {"nodes": [{"body": "## Ensemble Consensus Review"}] * reviews},
        "timelineItems": {
            "nodes": [
                {"__typename": "ReadyForReviewEvent", "createdAt": enqueued.replace(":00Z", ":00Z")},
                {"__typename": "AddedToMergeQueueEvent", "createdAt": enqueued},
            ]
        },
    }


RECORDED_NODES = [
    _node(780, "in-window-slow", "2026-12-10T10:00:00Z", "2026-12-10T10:34:12Z"),
    _node(776, "in-window-slower", "2026-12-10T08:00:00Z", "2026-12-10T09:50:12Z"),
    _node(701, "before-rulesets-a", "2026-12-09T10:00:00Z", "2026-12-09T10:00:18Z"),
    _node(700, "before-rulesets-b", "2026-12-09T09:00:00Z", "2026-12-09T09:00:18Z"),
    _node(699, "before-rulesets-c", "2026-12-09T08:00:00Z", "2026-12-09T08:00:18Z"),
]
SLUGS = {"in-window-slow", "in-window-slower", "before-rulesets-a", "before-rulesets-b", "before-rulesets-c"}


def _timelines(nodes: list[dict[str, Any]]) -> list[PrTimeline]:
    return [timeline for node in nodes if (timeline := pr_timeline(node)) is not None]


def test_the_window_queue_median_counts_only_prs_merged_through_the_queue_since_the_previous_snapshot() -> None:
    metrics = timeline_metrics(_timelines(RECORDED_NODES), SLUGS, SINCE)
    assert metrics["window_queued_prs"] == 2
    assert metrics["slice_merge_queue_wait_median"] == 72.2
    assert metrics["slice_merge_queue_wait_longest"] == 110.2
    assert metrics["slice_merge_queue_wait_median_all"] == 0.3
    assert metrics["slice_merge_queue_wait_median"] != metrics["slice_merge_queue_wait_median_all"]
    assert metrics["slice_ready_to_queue_median"] == metrics["slice_ready_to_queue_median_all"] == 0.0
    assert metrics["window_merged_slugs"] == ["in-window-slow", "in-window-slower"]


def _git_target(tmp_path: Path, reports: list[str]) -> Path:
    repo = tmp_path / "target"
    ledger = repo / "holon-knowledge" / "ledger"
    ledger.mkdir(parents=True)
    rows = [
        {
            "action_origin": "calibration",
            "calibration_report_path": report,
            "predicted_metrics": {"ev": 10.0},
            "actual_metrics": {"ev": 10.0, "files_changed": 4},
        }
        for report in reports
    ]
    (ledger / "executions.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", f"{REPO_URL}.git"], check=True)
    return repo


def _flow_log(harness: Path, slug: str, body: list[str]) -> None:
    lines = [
        "[2026-12-10T08:00:00Z] ===== LAUNCH run_holon_flow.py pid=101 run_holon_flow.py todo/intent.json =====",
        "[2026-12-10T08:00:01Z] INFO: Resolved target repository: holon-agentic-coder (/apps/holon-agentic-coder/main)",
        "[2026-12-10T08:00:05Z] INFO: step start: stage:review",
        *body,
        "[2026-12-10T09:59:00Z] INFO: step end: holon-run:claude-agent:claude-opus-5-5 (exit 0, 7135.0 s, wall 7135 s)",
        f"[2026-12-10T10:00:00Z] ✅ Calibration report included in PR diff: plans/{slug}_calibration.md",
    ]
    (harness / "todo").mkdir(parents=True, exist_ok=True)
    (harness / "todo" / f"flow-{slug}.log").write_text("\n".join(lines) + "\n")


CI_LINES = [
    "[2026-12-09T23:00:00Z] [Review Loop] CI wait settled after 9000s: 12 passed, 0 failed, 0 other.",
    "[2026-12-10T08:30:00Z] [Review Loop] CI wait settled after 1597.38s: 12 passed, 0 failed, 0 other; "
    "slowest check 'make (macos-latest)' queued 1635s, ran 44s.",
    "[2026-12-10T09:00:00Z] [Review Loop] CI wait settled after 130.0s: 18 passed, 0 failed, 0 other; "
    "slowest check 'Analyze (python)' queued 3s, ran 130s.",
    "[2026-12-10T09:10:00Z] [Review Loop] CI wait settled after 72.62s: 12 passed, 0 failed, 0 other.",
]
REVIEW_LINES = [
    f"[Review Loop] Starting review iteration {n}/4 for target 'I-1-in-window-slow/P-2/E-3/_'." for n in (1, 2, 3)
]


def _harness(tmp_path: Path) -> Path:
    harness = tmp_path / "harness"
    (harness / ".subagent").mkdir(parents=True)
    _flow_log(harness, "in-window-slow", [*REVIEW_LINES, *CI_LINES])
    return harness


def test_review_iterations_come_from_the_flow_log_not_the_one_posted_consensus_review(tmp_path: Path) -> None:
    repo = _git_target(tmp_path, ["plans/in-window-slow_calibration.md"])
    harness = _harness(tmp_path)
    economics = measure_slice_economics(
        repo, repo / ".git", harness, lambda _repo: _timelines(RECORDED_NODES), lambda _pid: False, SINCE
    )
    loop = economics["pr_timeline"]
    assert loop["consensus_reviews_posted_median"] == 1.0
    assert loop["slice_review_iterations_median"] == loop["slice_review_iterations_window_median"] == 3.0
    assert loop["window_since"] == "2026-12-10T07:06:00Z"
    assert "slice_review_iterations_median" not in economics["not_measured"]


def test_stage4_ci_wait_sums_the_window_and_splits_the_slowest_check_runner(tmp_path: Path) -> None:
    repo = _git_target(tmp_path, ["plans/in-window-slow_calibration.md"])
    harness = _harness(tmp_path)
    economics = measure_slice_economics(repo, repo / ".git", harness, lambda _repo: None, lambda _pid: False, SINCE)
    ci_wait = economics["stage4_ci_wait"]
    assert ci_wait["stage4_ci_waits"] == 3
    assert ci_wait["stage4_ci_wait_slot_hours"] == round((1597.38 + 130.0 + 72.62) / 3600, 2)
    assert ci_wait["stage4_ci_wait_macos_slot_hours"] == round(1597.38 / 3600, 2)
    assert ci_wait["stage4_ci_wait_other_slot_hours"] == round(130.0 / 3600, 2)
    assert ci_wait["stage4_ci_wait_unattributed_slot_hours"] == round(72.62 / 3600, 2)
    assert ci_wait["stage4_ci_wait_macos_share"] == round(1597.38 / 1727.38, 3)
    assert "stage4_ci_wait_slot_hours" not in economics["not_measured"]
    _, note = slice_economics_notes({"slice_economics": economics})
    assert "s4_ci_wait_h(window)=0.5 (macOS 0.44" in note
    assert "review_iters(logs)=3.0" in note and "queue_min(window)=NOT_MEASURED" in note


def test_missing_ci_wait_lines_and_review_iterations_are_not_measured(tmp_path: Path) -> None:
    repo = _git_target(tmp_path, ["plans/quiet_calibration.md"])
    harness = tmp_path / "harness"
    (harness / ".subagent").mkdir(parents=True)
    _flow_log(harness, "quiet", [])
    economics = measure_slice_economics(repo, repo / ".git", harness, lambda _repo: None, lambda _pid: False, SINCE)
    gaps = economics["not_measured"]
    assert economics["stage4_ci_wait"]["stage4_ci_wait_slot_hours"] is None
    assert gaps["stage4_ci_wait_slot_hours"].startswith("NOT_MEASURED: no '[Review Loop] CI wait settled after'")
    assert gaps["stage4_ci_wait_macos_share"].startswith("NOT_MEASURED")
    assert gaps["slice_review_iterations_median"].startswith("NOT_MEASURED: no merged flow's log")
    assert gaps["slice_merge_queue_wait_median"].startswith("NOT_MEASURED: the gh PR timeline could not be read")


def test_ci_wait_lines_without_a_slowest_check_are_unattributed() -> None:
    waits = ci_waits("s", "\n".join(CI_LINES))
    assert [wait.runner for wait in waits] == ["unattributed", "macos", "other", "unattributed"]
    summary = stage4_ci_wait(Path("/nonexistent"), [], None)
    assert summary["stage4_ci_waits"] == 0 and summary["stage4_ci_wait_macos_share"] is None


def test_the_window_starts_at_the_previous_snapshot_or_the_last_24_hours(tmp_path: Path) -> None:
    now = datetime(2026, 12, 10, 12, 6, 21, tzinfo=UTC)
    assert window_start(tmp_path, now) == (now - timedelta(hours=24), window_start(None, now)[1])
    for stamp in ("2026-12-10T07:06:00Z", "2026-12-09T21:53:21Z", "2026-12-10T12:06:21Z"):
        name = f"ecosystem-audit-report-{stamp.replace(':', '-')}.json"
        (tmp_path / name).write_text(json.dumps({"generated_at": stamp}))
    (tmp_path / "ecosystem-audit-report-broken.json").write_text("{")
    since, source = window_start(tmp_path, now)
    assert since == SINCE
    assert source == "since the previous snapshot (2026-12-10T07:06:00Z)"
