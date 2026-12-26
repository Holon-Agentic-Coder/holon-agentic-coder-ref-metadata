from pathlib import Path

import flow_base_ci
import pytest
from test_flow_base_ci import (
    GREEN,
    HEAD,
    NEWER,
    PENDING,
    RED_RUN,
    REPO,
    ApiReply,
    CheckRuns,
    moving_base_wait,
    red_base_run,
    run_resume,
    write_checkpoint,
)


@pytest.mark.parametrize(("value", "seconds"), [("", 3600), ("90", 90), ("0", 0), ("-5", 3600), ("soon", 3600)])
def test_the_red_limit_reads_the_variable_as_the_engine_does(value: str, seconds: float) -> None:
    assert flow_base_ci.red_wait_seconds({flow_base_ci.RED_WAIT_ENV: value}) == seconds


def test_a_red_and_a_pending_base_are_waited_for_up_to_their_own_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(flow_base_ci.BASE_CI_PENDING_ENV, "600")
    monkeypatch.delenv(flow_base_ci.RED_WAIT_ENV, raising=False)
    limits = flow_base_ci.wait_limits()
    message, lines, waited = moving_base_wait([(HEAD, RED_RUN)], limits=limits)
    assert message is not None
    assert "is red after 3600 s of waiting, failing Test - Integration (run 31)" in message
    assert "Test - Integration (run 31)" in lines[0]
    assert waited == 3600
    message, _, waited = moving_base_wait([(HEAD, PENDING)], limits=limits)
    assert message is not None
    assert "still pending after 600 s" in message
    assert waited == 600


def test_a_red_limit_of_zero_refuses_at_once() -> None:
    message, lines, waited = moving_base_wait([(HEAD, RED_RUN)], limits=flow_base_ci.WaitLimits(1200, 0))
    assert message is not None
    assert "Test - Integration (run 31)" in message
    assert (lines, waited) == ([], 0)


@pytest.mark.parametrize(
    ("polls", "limits", "expected"),
    [
        ([(HEAD, RED_RUN)] * 30 + [(NEWER, PENDING)], (600, 1800), 1800),
        ([(HEAD, PENDING)] * 10 + [(HEAD, RED_RUN)], (600, 1800), 1800),
        ([(HEAD, PENDING)] * 50 + [(HEAD, RED_RUN)], (1800, 600), 1800),
        ([(HEAD, PENDING)] * 10 + [(HEAD, RED_RUN)], (1800, 600), 900),
    ],
)
def test_a_base_that_changes_between_pending_and_red_never_adds_both_waits(
    polls: list[tuple[str, CheckRuns]], limits: tuple[float, float], expected: float
) -> None:
    message, _, waited = moving_base_wait(polls, limits=flow_base_ci.WaitLimits(*limits))
    assert message is not None
    assert waited == expected


@pytest.mark.parametrize("holder", ["top", "context"])
def test_a_repair_flow_allowed_at_its_launch_resumes_on_a_red_base(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, holder: str
) -> None:
    marked = {"intent_data": {"repairs_base": True}}
    fields = marked if holder == "top" else {"context": marked}
    saved = write_checkpoint(tmp_path, current_stage="review", **fields)
    code, launched = run_resume(tmp_path, monkeypatch, checkpoint=saved)
    assert code == 0
    assert launched == ["worktree", "run"]


def test_a_repair_mark_only_in_the_intent_is_refused_without_a_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[flow_base_ci.WaitLimits] = []

    def gate(*_arguments: object, limits: flow_base_ci.WaitLimits, **_kwargs: object) -> str:
        seen.append(limits)
        return "red"

    intent = {"slug": "demo", "goal": "g", "scope": ["a.py"], "repairs_base": True}
    code, launched = red_base_run(tmp_path, monkeypatch, gate=gate, intent=intent)
    assert (code, launched) == (2, [])
    assert [limits.red for limits in seen] == [0]


def test_a_resume_from_review_on_a_red_base_starts_by_itself_when_it_is_green(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    states = iter([RED_RUN, RED_RUN, GREEN])
    naps: list[float] = []

    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path.endswith("check-runs?per_page=100"):
            return {"check_runs": next(states)}
        if path.endswith("/actions/runs/31"):
            return {"event": "push"}
        return {"runner_name": "ubuntu", "steps": [{"name": "pytest"}]}

    def gate(_worktree: Path, base: str, issue: str | None, limits: flow_base_ci.WaitLimits) -> str | None:
        return flow_base_ci.base_red_refusal(REPO, issue, base, api=api, sleep=naps.append, limits=limits)

    code, launched = run_resume(tmp_path, monkeypatch, gate=gate, from_stage="review")
    assert code == 0
    assert launched == ["worktree", "run"]
    assert len(naps) == 2


def test_a_read_that_needs_many_slow_calls_ends_with_the_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    failing = [
        {
            **RED_RUN[0],
            "name": f"job {number}",
            "html_url": f"https://github.com/{REPO}/actions/runs/{number}/job/{number}",
        }
        for number in range(1, 60)
    ]

    def api(path: str) -> ApiReply:
        nonlocal now
        now += flow_base_ci.API_CALL_SECONDS
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path.endswith("check-runs?per_page=100"):
            return {"check_runs": failing}
        return {"event": "push", "runner_name": "ubuntu", "steps": [{"name": "pytest"}]}

    monkeypatch.setattr(flow_base_ci.time, "monotonic", lambda: now)
    limits = flow_base_ci.WaitLimits(300, 300)
    message = flow_base_ci.base_red_refusal(REPO, None, api=api, limits=limits, clock=lambda: now, log=[].append)
    assert message is not None
    assert now <= 300 + 2 * flow_base_ci.API_CALL_SECONDS
