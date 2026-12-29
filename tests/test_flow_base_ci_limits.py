from pathlib import Path

import flow_base_ci
import pytest
from test_flow_base_ci import (
    GREEN,
    HEAD,
    NEWER,
    PENDING,
    RED,
    RED_RUN,
    REPO,
    ApiReply,
    CheckRuns,
    fake_api,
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


@pytest.mark.parametrize("from_stage", [None, "review"])
def test_a_repair_mark_only_in_the_intent_is_refused_whatever_the_base_is(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], from_stage: str | None
) -> None:
    read: list[str] = []
    intent = {"slug": "demo", "goal": "g", "scope": ["a.py"], "repairs_base": True}
    green = lambda *_a, **_k: read.append("ci")  # noqa: E731
    code, launched = red_base_run(tmp_path, monkeypatch, gate=green, intent=intent, from_stage=from_stage)
    assert (code, launched, read) == (2, [], [])
    assert "--repairs-base <issue>" in capsys.readouterr().err


@pytest.mark.parametrize("runs", [GREEN, RED])
def test_the_repair_flag_needs_an_open_critical_issue_on_any_base(
    monkeypatch: pytest.MonkeyPatch, runs: CheckRuns
) -> None:
    allowed = False
    monkeypatch.setattr(flow_base_ci, "open_critical_issue", lambda _issue: allowed)

    def message() -> str | None:
        return flow_base_ci.base_red_refusal(REPO, "repo#7", api=fake_api(runs), sleep=lambda _s: None)

    assert "repo#7 does not name an open critical issue" in (message() or "")
    allowed = True
    assert message() is None


def test_github_is_read_for_the_whole_red_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    answer = fake_api(RED)

    def nap(seconds: float) -> None:
        nonlocal now
        now += seconds

    def api(path: str) -> ApiReply:
        return fake_api(GREEN)(path) if now >= 1800 else answer(path)

    monkeypatch.setattr(flow_base_ci.time, "monotonic", lambda: now)
    limits = flow_base_ci.WaitLimits(60, 3600)
    assert flow_base_ci.base_red_refusal(REPO, None, api=api, limits=limits, clock=lambda: now, sleep=nap) is None
    assert 1800 <= now < 3600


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
