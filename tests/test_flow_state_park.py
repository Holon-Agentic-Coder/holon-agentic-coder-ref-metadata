import json
import sys
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import run_holon_flow as rhf  # noqa: E402

PLAN_LINE = "Stage 2 completed: planner agent produced 'plans/I-1/P-2.md' on 'I-1/P-2/_' (EV=38.42)."
CALIBRATION_LINE = "Predicted EV: 53.71 | Actual EV: 69.81 (ΔEV: +16.10)"
REFUSAL = (
    "Stage 3 refused: the touch set overlaps pull request #577 (branch I-9/P-9/E-9/_) on a.py; "
    "pull request #571 (branch I-8/P-8/E-8/_) on b.py; local flow on branch I-7/P-7/_ "
    "(worktree /w/flow-x) on c.py; finish or merge that flow first, or rerun with --allow-overlap."
)


def _worktree_with_stages(tmp_path: Path, slug: str, stages: list[str]) -> Path:
    checkpoint = tmp_path / ".holon" / "flow" / f"checkpoint-{slug}.json"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_text(json.dumps({"completed_stages": stages}))
    return tmp_path


def test_a_flow_stopped_after_the_plan_records_no_calibration_ev(tmp_path: Path) -> None:
    worktree = _worktree_with_stages(tmp_path, "demo", ["intent", "plan"])
    state = rhf.build_flow_state("demo", 1, {"output": PLAN_LINE}, worktree)
    assert state["calibration_ev"] is None
    assert state["predicted_ev"] == 38.42


def test_a_calibrated_flow_records_the_actual_ev(tmp_path: Path) -> None:
    stages = ["intent", "plan", "execute", "review", "calibrate"]
    worktree = _worktree_with_stages(tmp_path, "demo", stages)
    state = rhf.build_flow_state("demo", 0, {"output": f"{PLAN_LINE}\n{CALIBRATION_LINE}\n"}, worktree)
    assert state["calibration_ev"] == 69.81
    assert state["predicted_ev"] == 53.71


def test_actual_ev_text_without_a_completed_calibrate_stage_is_ignored(tmp_path: Path) -> None:
    worktree = _worktree_with_stages(tmp_path, "demo", ["intent", "plan", "execute", "review"])
    state = rhf.build_flow_state("demo", 1, {"output": CALIBRATION_LINE}, worktree)
    assert state["calibration_ev"] is None


def test_an_overlap_refusal_parks_the_flow_and_names_its_blockers(tmp_path: Path) -> None:
    worktree = _worktree_with_stages(tmp_path, "demo", ["intent", "plan"])
    outcome = {"output": f"{PLAN_LINE}\n{REFUSAL}\n", "intent": "intent.json"}
    state = rhf.build_flow_state("demo", 1, outcome, worktree)
    assert state["status"] == "parked"
    assert state["blocking_prs"] == [571, 577]
    assert state["blocking_flows"] == ["I-7/P-7/_"]
    assert state["next_action"].startswith("park:")
    assert "PR #571" in state["next_action"] and "PR #577" in state["next_action"]
    assert "local flow I-7/P-7/_" in state["next_action"]
    assert f"--checkpoint {worktree / '.holon/flow/checkpoint-demo.json'}" in state["next_action"]
    assert "holon flow intent.json" in state["next_action"]


def test_a_failure_without_an_overlap_refusal_still_reads_failed(tmp_path: Path) -> None:
    state = rhf.build_flow_state("demo", 1, {"output": "boom"}, None)
    assert state["status"] == "failed"
    assert state["blocking_prs"] == [] and state["blocking_flows"] == []
    assert state["next_action"] == "diagnose the flow failure and resume from the checkpoint"


def _parked_quota_worktree(tmp_path: Path, slug: str, **fields: str) -> Path:
    checkpoint = tmp_path / ".holon" / "flow" / f"checkpoint-{slug}.json"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_text(json.dumps({"completed_stages": ["intent"], "current_stage": "plan", **fields}))
    return tmp_path


def test_a_quota_parked_checkpoint_records_parked_quota_and_the_resume_command(tmp_path: Path) -> None:
    worktree = _parked_quota_worktree(
        tmp_path,
        "demo",
        status="parked_quota",
        stage="plan",
        reset_at="2026-12-04T09:30:00Z",
        resume_after="2026-12-04T09:31:00Z",
    )
    state = rhf.build_flow_state("demo", 1, {"output": "quota exhausted", "intent": "intent.json"}, worktree)
    assert state["status"] == "parked_quota"
    assert state["resume_after"] == "2026-12-04T09:31:00Z"
    assert state["reset_at"] == "2026-12-04T09:30:00Z"
    assert state["parked_stage"] == "plan"
    assert state["completed_stages"] == ["intent"]
    assert state["next_action"].startswith("resume at 2026-12-04T09:31:00Z:")
    checkpoint = worktree / ".holon/flow/checkpoint-demo.json"
    assert state["next_action"].endswith(f"holon flow intent.json --checkpoint {checkpoint}")


def test_quota_park_wins_over_an_overlap_refusal_in_the_same_output(tmp_path: Path) -> None:
    worktree = _parked_quota_worktree(
        tmp_path, "demo", status="parked_quota", stage="execute", resume_after="2026-12-04T09:31:00Z"
    )
    state = rhf.build_flow_state("demo", 1, {"output": REFUSAL}, worktree)
    assert state["status"] == "parked_quota"
    assert state["blocking_prs"] == []


def test_a_checkpoint_without_quota_fields_keeps_the_failed_state(tmp_path: Path) -> None:
    worktree = _parked_quota_worktree(tmp_path, "demo")
    state = rhf.build_flow_state("demo", 1, {"output": "boom"}, worktree)
    assert state["status"] == "failed"
    assert state["resume_after"] is None
    assert state["next_action"] == "diagnose the flow failure and resume from the checkpoint"


def test_a_successful_resume_ignores_stale_quota_fields(tmp_path: Path) -> None:
    worktree = _parked_quota_worktree(
        tmp_path, "demo", status="parked_quota", stage="plan", resume_after="2026-12-04T09:31:00Z"
    )
    state = rhf.build_flow_state("demo", 0, {"output": ""}, worktree)
    assert state["status"] == "completed"
    assert state["resume_after"] is None


def test_an_unreadable_checkpoint_is_tolerated(tmp_path: Path) -> None:
    checkpoint = tmp_path / ".holon" / "flow" / "checkpoint-demo.json"
    checkpoint.parent.mkdir(parents=True)
    checkpoint.write_text("[not json")
    state = rhf.build_flow_state("demo", 1, {"output": ""}, tmp_path)
    assert state["status"] == "failed"
    assert state["completed_stages"] == []
