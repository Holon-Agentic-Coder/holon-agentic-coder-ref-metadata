import json
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import flow_failure  # noqa: E402
import run_holon_flow  # noqa: E402

EARLIER_REVIEWER_QUOTA = """[Review Loop] Starting review iteration 1/25
Reviewer agent command failed with code 1 (stop reason: quota).
You've hit your monthly spend limit. Switch to another model to continue.
Quota step-down: claude-agent / claude-fable-5-2 is out of quota; continuing on claude-opus-5-5.
"""

RESOLVER_HALT_SUMMARY = """Stage 4 failed: Autonomous review halted: resolver failed: Resolver pre-push test failed

Pipeline halted due to failure in stage 'review'.

================== Holon Flow Summary ==================
  target worktree: /w/flow-demo
  intent: ok (0.3 min / 10 min)
  review: failed (77.1 min / 120 min)
    -> Error: Autonomous review halted: resolver failed: Resolver pre-push test failed (exit code 1); failed: t.py::x
FAILED t.py::x
=========== 1 failed, 10 passed in 3.0s ============
  calibrate: not run
========================================================

Reaped 0 process(es) and 1 container(s) for flow run abc
"""

QUOTA_SUMMARY = """================== Holon Flow Summary ==================
  review: failed
    -> Error: Autonomous review failed: the reviewer ensemble did not complete (quota)
QUOTA_EXHAUSTED for model gemini-4-neon
  calibrate: not run
========================================================
"""


Calls = list[list[str] | str]


def stub_run(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, responses: Iterator[tuple[int, str]], calls: Calls
) -> None:
    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append(cmd)
        return next(responses)

    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)


def intent_in(tmp_path: Path) -> Path:
    (tmp_path / "a.py").write_text("")
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    return intent


def test_the_failure_text_is_the_summary_error_of_the_exiting_run() -> None:
    failure = flow_failure.exit_failure_text(EARLIER_REVIEWER_QUOTA + RESOLVER_HALT_SUMMARY)
    assert failure.startswith("    -> Error: Autonomous review halted")
    assert "monthly spend limit" not in failure
    assert "calibrate: not run" in failure


def test_output_without_a_summary_falls_back_to_its_tail() -> None:
    output = "\n".join(f"line {n}" for n in range(500)) + "\nhit your session limit"
    failure = flow_failure.exit_failure_text(output)
    assert "hit your session limit" in failure
    assert "line 0\n" not in failure


def test_earlier_quota_lines_of_the_run_are_not_its_exit_failure() -> None:
    output = EARLIER_REVIEWER_QUOTA + RESOLVER_HALT_SUMMARY
    assert run_holon_flow.is_quota_error(output) is False
    assert run_holon_flow.is_provider_wide_quota_error(output) is False
    assert flow_failure.is_code_halt(output) is True


def test_a_quota_failure_in_the_summary_is_still_a_quota_error() -> None:
    assert run_holon_flow.is_quota_error(QUOTA_SUMMARY) is True
    assert flow_failure.is_code_halt(QUOTA_SUMMARY) is False


def test_a_resolver_pre_push_halt_is_a_code_halt_and_never_steps_down(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: Calls = []
    output = EARLIER_REVIEWER_QUOTA + RESOLVER_HALT_SUMMARY
    stub_run(monkeypatch, tmp_path, iter([(1, output), (0, "")]), calls)
    outcome: dict = {}
    code = run_holon_flow.run_flow(intent_in(tmp_path), tmp_path, "claude-agent", "claude-fable-5-2", outcome=outcome)
    streams = capsys.readouterr()
    captured = streams.out + streams.err
    assert code == 1
    assert len(calls) == 1
    assert outcome["halt_kind"] == "code"
    assert "code halt" in captured
    assert "Detected model credit" not in captured


def test_a_resolver_halt_after_reviewer_quota_lines_is_not_retried_even_with_a_named_reset(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: Calls = []
    output = "You've hit your session limit · resets 10am (UTC)\n" + RESOLVER_HALT_SUMMARY
    stub_run(monkeypatch, tmp_path, iter([(1, output), (0, "")]), calls)

    def fake_wait(*args: object) -> None:
        calls.append("waited")

    monkeypatch.setattr(run_holon_flow, "wait_for_limit_reset", fake_wait)
    code = run_holon_flow.run_flow(intent_in(tmp_path), tmp_path, "claude-agent", "claude-fable-5-2")
    assert code == 1
    assert len(calls) == 1


def test_a_quota_exit_still_steps_down(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Calls = []
    stub_run(monkeypatch, tmp_path, iter([(1, QUOTA_SUMMARY), (0, "")]), calls)
    code = run_holon_flow.run_flow(intent_in(tmp_path), tmp_path, "antigravity-agent", "gemini-4-neon")
    assert code == 0
    assert "gemini-4-argon" in calls[1]


def test_the_state_file_reports_a_code_halt(tmp_path: Path) -> None:
    outcome = {"output": RESOLVER_HALT_SUMMARY, "halt_kind": "code"}
    state = run_holon_flow.build_flow_state("demo", 1, outcome, None)
    assert state["halt_kind"] == "code"
    assert state["status"] == "failed"
    assert state["next_action"].startswith("code halt")
