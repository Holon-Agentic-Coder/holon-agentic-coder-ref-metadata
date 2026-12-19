from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from ecosystem_audit_aspects import slice_economics_notes
from flow_runs import record_flow_run
from gh_pr_timeline import PrTimeline, fetch_pr_timelines, pr_timeline, timeline_metrics
from measure_slice_economics import FlowRecord, entropy_risk_correlation, measure_slice_economics, size_band

REPO_URL = "https://github.com/Org/holon-agentic-coder"


def _target(tmp_path: Path, calibrations: list[dict[str, object]]) -> Path:
    repo = tmp_path / "target"
    ledger = repo / "holon-knowledge" / "ledger"
    ledger.mkdir(parents=True)
    (ledger / "executions.jsonl").write_text("".join(json.dumps(row) + "\n" for row in calibrations))
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "remote", "add", "origin", f"{REPO_URL}.git"], check=True)
    return repo


def _calibration(report: str, files: int, predicted: float, actual: float) -> dict[str, object]:
    return {
        "action_origin": "calibration",
        "calibration_report_path": report,
        "predicted_metrics": {"ev": predicted},
        "actual_metrics": {"ev": actual, "files_changed": files},
    }


def _steps(start: str, end: str, *names: str) -> list[dict[str, str]]:
    return [{"step": name, "start": start, "end": end} for name in ("preflight", *names)]


def _harness(tmp_path: Path, states: list[dict[str, object]]) -> Path:
    state_dir = tmp_path / "harness" / ".subagent"
    state_dir.mkdir(parents=True)
    for state in states:
        (state_dir / f"flow_{state['slug']}_state.json").write_text(json.dumps(state))
    return state_dir.parent


ALL_STAGES = ["intent", "plan", "execute", "review", "calibrate"]


def _measured(tmp_path: Path) -> dict[str, Any]:
    repo = _target(
        tmp_path,
        [_calibration("plans/a_calibration.md", 8, 30.0, 28.0), _calibration("plans/b_calibration.md", 40, 50.0, 55.0)],
    )
    harness = _harness(
        tmp_path,
        [
            {
                "slug": "small-clean",
                "status": "completed",
                "exit_code": 0,
                "pr_url": f"{REPO_URL}/pull/1",
                "completed_stages": ALL_STAGES,
                "calibration_files": ["plans/a_calibration.md"],
                "steps": _steps("2026-12-10T00:00:00Z", "2026-12-10T02:00:00Z", "stage:intent", "stage:review"),
            },
            {
                "slug": "large-resumed",
                "status": "completed",
                "exit_code": 0,
                "pr_url": f"{REPO_URL}/pull/2",
                "completed_stages": ALL_STAGES,
                "calibration_files": ["plans/b_calibration.md"],
                "steps": _steps("2026-12-10T00:00:00Z", "2026-12-10T04:00:00Z", "stage:review"),
            },
            {
                "slug": "halted",
                "status": "failed",
                "exit_code": 1,
                "halt_kind": "code",
                "pr_url": f"{REPO_URL}/pull/3",
                "predicted_ev": 40.0,
                "completed_stages": ["intent"],
                "steps": _steps("2026-12-10T00:00:00Z", "2026-12-10T01:00:00Z", "stage:intent"),
            },
            {
                "slug": "other-repo",
                "status": "completed",
                "pr_url": "https://github.com/Org/holon-coherence/pull/9",
                "steps": _steps("2026-12-10T00:00:00Z", "2026-12-10T09:00:00Z"),
            },
        ],
    )
    return measure_slice_economics(repo, repo / ".git", harness, no_gh, no_live_pid)


def no_gh(_repo: str) -> list[PrTimeline] | None:
    return None


def no_live_pid(_pid: int) -> bool:
    return False


def test_ev_per_slot_hour_counts_merged_ev_over_every_slot_hour_of_the_repository(tmp_path: Path) -> None:
    economics = _measured(tmp_path)
    assert economics["status"] == "MEASURED"
    assert (economics["flows"], economics["merged_flows"]) == (3, 2)
    assert economics["risk_adjusted_ev_per_slot_hour"] == round(83 / 7, 3)
    assert economics["bands"]["small"]["ev_per_slot_hour"] == 14.0
    assert economics["bands"]["medium"] == {
        "flows": 0,
        "merged": 0,
        "attempts": 0,
        "slot_hours": 0,
        "ev_per_slot_hour": None,
        "halt_rate": None,
        "wrapper_halt_rate": None,
        "ledger_halt_rate": None,
        "calibration_error_median": None,
    }
    assert economics["bands"]["large"]["ev_per_slot_hour"] == 13.75
    assert economics["unbanded_flows"] == 1


def test_entropy_and_risk_are_reported_as_separate_quantities(tmp_path: Path) -> None:
    economics = _measured(tmp_path)
    assert economics["entropy"]["calibration_error_median"] == 3.5
    assert economics["entropy"]["calibration_error_variance"] == 2.25
    assert economics["risk"] == {
        "halt_rate": 0.333,
        "wrapper_halt_rate": 0.333,
        "ledger_halt_rate": 0.0,
        "resume_rate": 0.333,
        "recut_rate": None,
    }
    assert economics["entropy_risk_correlation"] is None
    assert economics["not_measured"]["entropy_risk_correlation"].startswith("NOT_MEASURED")
    assert "gh PR timeline could not be read" in economics["not_measured"]["slice_merge_queue_wait_median"]


def test_without_harness_flow_state_every_slice_signal_is_not_measured(tmp_path: Path) -> None:
    repo = _target(tmp_path, [])
    economics = measure_slice_economics(repo, repo / ".git", None)
    assert economics["status"] == "NOT_MEASURED"
    assert economics["not_measured"]["risk_adjusted_ev_per_slot_hour"].startswith("NOT_MEASURED")
    assert slice_economics_notes({"slice_economics": economics}) == (
        "size_cal_err=NOT_MEASURED",
        "ev_per_slot_h=NOT_MEASURED, halt=NOT_MEASURED, resume=NOT_MEASURED",
    )


def test_aspect_notes_quote_the_band_figures(tmp_path: Path) -> None:
    calibration, loop = slice_economics_notes({"slice_economics": _measured(tmp_path)})
    assert calibration == "size_cal_err(s/m/l)=2.0/NOT_MEASURED/5.0, entropy_risk_corr=NOT_MEASURED"
    assert loop == (
        "ev_per_slot_h=11.857 (s/m/l=14.0/NOT_MEASURED/13.75; normalised 0.286) over 3 attempts, "
        "halt=0.333 (s/m/l=0.0/NOT_MEASURED/0.0), resume=0.333, recut=NOT_MEASURED, "
        "review_iters(logs)=NOT_MEASURED (window NOT_MEASURED; consensus_posted NOT_MEASURED), "
        "queue_min(window)=NOT_MEASURED (n=NOT_MEASURED, longest NOT_MEASURED; all NOT_MEASURED), "
        "ready_to_queue_min(window)=NOT_MEASURED (all NOT_MEASURED), s4_ci_wait_h(window)=NOT_MEASURED"
    )


@pytest.mark.parametrize(
    ("files", "band"), [(None, None), (14, "small"), (15, "medium"), (30, "medium"), (31, "large")]
)
def test_size_bands_split_at_fifteen_and_thirty_files(files: int | None, band: str | None) -> None:
    assert size_band(files) == band


def test_correlation_pairs_calibration_error_with_halt_and_resume_events() -> None:
    def flow(error: float, halted: bool, resumed: bool) -> FlowRecord:
        return FlowRecord("f", True, halted, resumed, 10, 0.0, error, 1.0)

    assert entropy_risk_correlation([flow(1.0, False, False), flow(5.0, True, True), flow(9.0, True, False)]) == 0.5
    assert entropy_risk_correlation([flow(1.0, False, False), flow(5.0, False, False), flow(9.0, False, False)]) is None


def _flow_log(harness: Path, slug: str, lines: list[str]) -> None:
    logs = harness / "todo"
    logs.mkdir(exist_ok=True)
    (logs / f"flow-{slug}.log").write_text("\n".join(lines) + "\n")


RETRIED_LOG = [
    "[2026-12-10T00:00:00Z] ===== LAUNCH run_holon_flow.py pid=101 run_holon_flow.py todo/intent.json =====",
    "[2026-12-10T00:00:01Z] INFO: Resolved target repository: holon-agentic-coder (/apps/holon-agentic-coder/main)",
    "[2026-12-10T00:00:05Z] INFO: step start: stage:intent",
    "[2026-12-10T00:59:00Z] Pipeline halted due to failure in stage 'review'.",
    "[2026-12-10T01:00:00Z] INFO: step end: holon-run:claude-agent:claude-opus-5-5 (exit 1, 3595.0 s, wall 3595.0 s)",
    "[2026-12-10T02:00:00Z] ===== RESUME run_holon_flow.py pid=202 run_holon_flow.py todo/intent.json =====",
    "[2026-12-10T02:00:05Z] INFO: step start: stage:review",
    "[2026-12-10T03:59:00Z] INFO: step end: holon-run:claude-agent:claude-opus-5-5 (exit 0, 7135.0 s, wall 7135.0 s)",
    "[2026-12-10T04:00:00Z] ✅ Calibration report included in PR diff: plans/r_calibration.md",
]


def test_two_attempts_of_one_slug_count_in_the_halt_rate_and_the_slot_hours(tmp_path: Path) -> None:
    repo = _target(tmp_path, [_calibration("plans/r_calibration.md", 5, 40.0, 42.0)])
    harness = _harness(tmp_path, [])
    _flow_log(harness, "retried", RETRIED_LOG)
    economics = measure_slice_economics(repo, repo / ".git", harness, no_gh, no_live_pid)
    assert (economics["flows"], economics["merged_flows"], economics["attempts"]) == (1, 1, 2)
    assert economics["risk"]["halt_rate"] == economics["risk"]["wrapper_halt_rate"] == 1.0
    assert economics["risk"]["resume_rate"] == 1.0
    assert economics["bands"]["small"]["slot_hours"] == 3.0
    assert economics["risk_adjusted_ev_per_slot_hour"] == 14.0
    assert "latest wrapper run" not in economics["slot_hours_scope"]


def test_run_ledger_rows_replace_the_log_attempt_of_the_same_pid_and_a_killed_attempt_halts(tmp_path: Path) -> None:
    repo = _target(tmp_path, [])
    harness = _harness(tmp_path, [])
    killed = [
        "[2026-12-10T00:00:00Z] ===== LAUNCH run_holon_flow.py pid=303 x =====",
        "[2026-12-10T00:00:01Z] INFO: Creating flow worktree /h/apps/holon-agentic-coder/flow-killed from origin/main",
        "[2026-12-10T00:00:05Z] INFO: step start: stage:intent",
        "[2026-12-10T00:30:00Z] INFO: step start: stage:plan",
    ]
    running = [line.replace("303", "404").replace("flow-killed", "flow-running") for line in killed]
    _flow_log(harness, "killed", killed)
    _flow_log(harness, "running", running)
    _flow_log(harness, "parked", RETRIED_LOG[:3])
    row: dict[str, object] = {
        "slug": "parked",
        "pid": 101,
        "start": "2026-12-10T00:00:00Z",
        "end": "2026-12-10T00:15:00Z",
    }
    row |= {"exit_code": 1, "halt_kind": "parked", "reached_stage": True, "resume_of": None}
    (harness / ".subagent" / "flow_runs.jsonl").write_text(json.dumps(row) + "\n")
    economics = measure_slice_economics(repo, repo / ".git", harness, no_gh, lambda pid: pid == 404)
    assert economics["flows"] == 3
    assert economics["risk"]["wrapper_halt_rate"] == round(2 / 3, 3)
    assert economics["unbanded_flows"] == 3


def test_a_halt_summary_in_the_target_ledger_counts_even_when_the_wrapper_run_exited_clean(tmp_path: Path) -> None:
    halted_then_approved: list[dict[str, object]] = [
        {"entry_type": "summary", "status": "failed", "execution_branch": "I-1-retried/P-2/E-3/_", "execution_id": "R"},
        {
            "entry_type": "summary",
            "status": "approved",
            "execution_branch": "I-1-retried/P-2/E-3/_",
            "execution_id": "R",
        },
        _calibration("plans/r_calibration.md", 20, 40.0, 42.0),
    ]
    repo = _target(tmp_path, halted_then_approved)
    harness = _harness(tmp_path, [])
    _flow_log(harness, "retried", RETRIED_LOG[5:])
    economics = measure_slice_economics(repo, repo / ".git", harness, no_gh, no_live_pid)
    assert economics["risk"]["wrapper_halt_rate"] == 0.0
    assert economics["risk"]["ledger_halt_rate"] == economics["risk"]["halt_rate"] == 1.0
    assert economics["bands"]["medium"]["halt_rate"] == 1.0


def _pr_node(number: int, slug: str, state: str, merged_at: str | None, **events: str) -> dict[str, Any]:
    reviews = [{"body": "## ✅ Ensemble Consensus Review — APPROVED (3/3)"}, {"body": "Ensemble Consensus Review"}]
    timeline = [{"__typename": kind, "createdAt": at} for kind, at in events.items()]
    return {
        "number": number,
        "headRefName": f"I-17968-{slug}/P-1/E-2/_",
        "state": state,
        "mergedAt": merged_at,
        "reviews": {"nodes": [*reviews, {"body": "looks fine"}]},
        "timelineItems": {"nodes": timeline},
    }


TIMELINE_NODES = [
    _pr_node(
        7,
        "retried-v2",
        "MERGED",
        "2026-12-10T05:30:00Z",
        ReadyForReviewEvent="2026-12-10T04:00:00Z",
        AddedToMergeQueueEvent="2026-12-10T05:00:00Z",
    ),
    _pr_node(6, "retried", "CLOSED", None),
    {"number": 5, "headRefName": "dependabot/pip/x", "state": "MERGED"},
]


def test_the_gh_timeline_gives_review_iterations_queue_wait_ready_wait_and_recuts() -> None:
    timelines = [timeline for node in TIMELINE_NODES if (timeline := pr_timeline(node)) is not None]
    assert [timeline.number for timeline in timelines] == [7, 6]
    metrics = timeline_metrics(timelines, {"retried-v2"})
    assert metrics["consensus_reviews_posted_median"] == 2.0
    assert metrics["slice_merge_queue_wait_median"] == metrics["slice_merge_queue_wait_median_all"] == 30.0
    assert metrics["slice_ready_to_queue_median"] == 60.0
    assert (metrics["slice_recut_rate"], metrics["recut_slugs"]) == (1.0, ["retried-v2"])


def test_fetch_pages_through_gh_and_a_failed_gh_is_not_measured() -> None:
    calls: list[list[str]] = []

    def gh(args: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(args)
        page = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": TIMELINE_NODES}
        return subprocess.CompletedProcess(args, 0, json.dumps({"data": {"repository": {"pullRequests": page}}}), "")

    timelines = fetch_pr_timelines("Org/holon-agentic-coder", runner=gh)
    assert timelines is not None and [timeline.slug for timeline in timelines] == ["retried-v2", "retried"]
    assert calls[0][:2] == ["api", "graphql"] and "owner=Org" in calls[0]
    refused = fetch_pr_timelines("Org/x", runner=lambda args: subprocess.CompletedProcess(args, 1, "", "auth"))
    assert refused is None


def test_a_recut_flow_earns_no_ev_and_the_gh_figures_reach_the_summary(tmp_path: Path) -> None:
    repo = _target(tmp_path, [_calibration("plans/r_calibration.md", 5, 40.0, 42.0)])
    harness = _harness(tmp_path, [])
    _flow_log(harness, "retried-v2", RETRIED_LOG)
    timelines = [timeline for node in TIMELINE_NODES if (timeline := pr_timeline(node)) is not None]
    seen: list[str] = []

    def fetch(name: str) -> list[PrTimeline]:
        seen.append(name)
        return timelines

    economics = measure_slice_economics(repo, repo / ".git", harness, fetch, no_live_pid)
    assert seen == ["Org/holon-agentic-coder"]
    assert economics["risk"]["recut_rate"] == 1.0
    assert economics["risk_adjusted_ev_per_slot_hour"] == 0.0
    assert economics["pr_timeline"]["slice_merge_queue_wait_median"] == 30.0
    assert "consensus_reviews_posted_median" not in economics["not_measured"]
    assert "slice_review_iterations_median" in economics["not_measured"]


def test_normalised_ev_scales_each_repository_by_its_mean_absolute_merged_ev(tmp_path: Path) -> None:
    economics = _measured(tmp_path)
    assert economics["normalised_ev_per_slot_hour"] == round(83 / 41.5 / 7, 3)
    assert "never summed across repositories" in economics["ev_normalisation"]


def test_the_wrapper_appends_one_run_row_per_attempt_with_its_resume_link(tmp_path: Path) -> None:
    state_dir, log = tmp_path / ".subagent", tmp_path / "flow-demo.log"
    log.write_text(RETRIED_LOG[0] + "\n")
    state = {"slug": "demo", "exit_code": 1, "status": "failed", "halt_kind": "code", "log_path": str(log)}
    state["steps"] = _steps("2026-12-10T00:00:00Z", "2026-12-10T01:00:00Z", "stage:intent")
    first = record_flow_run(state_dir, state, resuming=False, pid=11)
    log.write_text(f"{RETRIED_LOG[0]}\n{RETRIED_LOG[5]}\n")
    second = record_flow_run(state_dir, {**state, "exit_code": 0, "status": "completed"}, resuming=True, pid=12)
    rows = [json.loads(line) for line in (state_dir / "flow_runs.jsonl").read_text().splitlines()]
    assert rows == [first, second]
    assert (first["attempt"], first["halt_kind"], first["resume_of"], first["reached_stage"]) == (1, "code", None, True)
    assert (second["attempt"], second["halt_kind"], second["resume_of"], second["pid"]) == (2, None, 1, 12)
    assert (first["start"], first["end"]) == ("2026-12-10T00:00:00Z", "2026-12-10T01:00:00Z")


def test_measure_agent_loop_and_aspect_12_report_idle_slot_hours(tmp_path: Path) -> None:
    from datetime import UTC, datetime

    from ecosystem_audit_aspects import build_aspect_summary
    from ecosystem_audit_report import render_markdown
    from measure_agent_loop import measure_agent_loop
    from measure_codebase import measure_codebase

    repo = _target(tmp_path, [])
    harness = _harness(tmp_path, [])
    _flow_log(
        harness,
        "alpha",
        [
            "[2026-12-10T00:00:00Z] ===== LAUNCH run_holon_flow.py pid=1 todo/a.json =====",
            "[2026-12-10T00:30:00Z] INFO: Released the host power assertion",
        ],
    )
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=False
    ).stdout
    if not sha.strip():
        (repo / "a.py").write_text("x = 1\n")
        subprocess.run(["git", "-C", str(repo), "add", "a.py"], check=True)
        subprocess.run(
            ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@x", "commit", "-q", "-m", "init"],
            check=True,
        )
        sha = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        ).stdout
    sha = sha.strip()
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)

    def offline(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, "", "offline")

    without_harness = measure_agent_loop(repo, repo / ".git", sha, harness_root=None, gh_runner=offline)
    assert without_harness["slot_utilisation"]["status"] == "NOT_MEASURED"
    assert "idle_slot_hours" in without_harness["not_measured"]

    measured = measure_agent_loop(
        repo,
        repo / ".git",
        sha,
        harness_root=harness,
        window_since=start,
        gh_runner=offline,
    )
    su = measured["slot_utilisation"]
    assert su["status"] == "MEASURED"
    assert su["slot_cap"] in (2, 3, 11)
    assert su["idle_slot_hours"] > 0
    assert "idle_slot_hours" not in measured["not_measured"]

    (harness / "todo" / "slot-keeper.log").write_text(
        "2026-12-10T00:15:00Z live=1 cap=2 launched=- held=-\n", encoding="utf-8"
    )
    local_measured = measure_agent_loop(
        repo,
        repo / ".git",
        sha,
        harness_root=harness,
        window_since=start,
        gh_runner=offline,
    )
    assert local_measured["slot_utilisation"]["slot_cap"] == 2
    hosted_measured = measure_agent_loop(
        repo,
        repo / ".git",
        sha,
        harness_root=harness,
        window_since=start,
        gh_runner=offline,
        slot_cap=8,
    )
    assert hosted_measured["slot_utilisation"]["slot_cap"] == 8

    repo_result: dict[str, Any] = {
        "name": "holon-target",
        "input_path": str(repo),
        "ref": "HEAD",
        "commit_sha": sha,
        "codebase": measure_codebase(repo),
        "agent_loop": measured,
    }
    aspects = build_aspect_summary(repo_result)
    repo_result["aspects"] = aspects
    assert "idle_slot_h=" in aspects[11]["signals"]
    assert "idle_slot_h=NOT_MEASURED" not in aspects[11]["signals"]

    markdown = render_markdown(
        {
            "generated_at": "2026-12-10T01:00:00Z",
            "target_score": 9.5,
            "repos": [repo_result],
        }
    )
    assert "| Idle slot-hours (window) |" in markdown
