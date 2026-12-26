import json
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any, Never

import flow_base_ci
import flow_outage
import issue_ref
import main_ci_check
import pytest
import run_holon_flow

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"

CheckRuns = Sequence[Mapping[str, object]]
ApiReply = dict[str, object]

REPO = "Holon-Agentic-Coder/holon-agentic-coder"
REPAIR_ISSUE = "holon-agentic-coder-ref-metadata#727"
MISSING_ISSUE = "holon-agentic-coder-ref-metadata#999"
HEAD = "a" * 40
RED = [{"name": "Test - Integration", "status": "completed", "conclusion": "failure"}]
GREEN = [{"name": "Test - Integration", "status": "completed", "conclusion": "success"}]
PENDING = [{"name": "Test - Integration", "status": "in_progress", "conclusion": None}]


def fake_api(runs: CheckRuns, base: str = "main") -> Callable[[str], ApiReply]:
    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/{base}":
            return {"sha": HEAD}
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": runs}
        raise AssertionError(path)

    return api


@pytest.fixture(autouse=True)
def github_issues(monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[str, tuple[str, ...]]]:
    issues: dict[str, tuple[str, tuple[str, ...]]] = {}
    monkeypatch.setattr(issue_ref, "gh_issue_state", lambda ref: issues[ref][0] if ref in issues else None)
    monkeypatch.setattr(issue_ref, "gh_issue_labels", lambda ref: issues[ref][1] if ref in issues else ())
    return issues


def register_issue(
    issues: dict[str, tuple[str, tuple[str, ...]]],
    ref: str = REPAIR_ISSUE,
    state: str = "open",
    labels: tuple[str, ...] = ("priority:p0",),
) -> None:
    issues[ref] = (state, labels)


def both_limits(seconds: float) -> flow_base_ci.WaitLimits:
    return flow_base_ci.WaitLimits(seconds, seconds)


def refusal(
    runs: CheckRuns, tmp_path: Path, repairs_issue: str | None = None, base: str = "main", **kwargs: Any
) -> str | None:
    kwargs.setdefault("limits", both_limits(0))
    return flow_base_ci.base_red_refusal(
        REPO,
        repairs_issue,
        base,
        api=fake_api(runs, base),
        sleep=lambda s: None,
        **kwargs,
    )


def test_a_red_main_refuses_and_names_the_failing_jobs(tmp_path: Path) -> None:
    message = refusal(RED, tmp_path)
    assert message is not None
    assert "is red" in message
    assert "Test - Integration" in message
    assert HEAD[:8] in message
    assert "--repairs-base" in message


def test_a_green_main_passes(tmp_path: Path) -> None:
    assert refusal(GREEN, tmp_path) is None


def test_a_main_still_pending_at_the_deadline_refuses(tmp_path: Path) -> None:
    ticks = iter(range(0, 10_000, 600))
    message = refusal(PENDING, tmp_path, limits=both_limits(900), clock=lambda: next(ticks))
    assert message is not None
    assert "pending" in message


def test_a_main_that_settles_green_while_waiting_passes(tmp_path: Path) -> None:
    states = iter([PENDING, GREEN])

    def api(path: str) -> ApiReply:
        if path.endswith("/commits/main"):
            return {"sha": HEAD}
        return {"check_runs": next(states)}

    assert flow_base_ci.base_red_refusal(REPO, None, api=api, sleep=lambda s: None) is None


def test_the_repairs_base_flow_launches_on_a_red_base(
    tmp_path: Path, github_issues: dict[str, tuple[str, tuple[str, ...]]]
) -> None:
    register_issue(github_issues)
    assert refusal(RED, tmp_path, repairs_issue=REPAIR_ISSUE) is None


def test_a_red_parent_plan_branch_refuses_a_child_flow(tmp_path: Path) -> None:
    message = refusal(RED, tmp_path, base="P-parent/_")
    assert message is not None
    assert "P-parent/_" in message
    assert "is red" in message


def test_a_green_parent_plan_branch_passes_while_main_is_not_read(tmp_path: Path) -> None:
    assert refusal(GREEN, tmp_path, base="P-parent/_") is None


@pytest.mark.parametrize(
    ("intent", "base"),
    [
        ({}, "main"),
        ({"target_branch": ""}, "main"),
        ({"target_branch": "P-parent/_"}, "P-parent/_"),
        ({"target_branch": "origin/P-parent/_"}, "P-parent/_"),
        ({"target_branch": "refs/heads/release"}, "release"),
    ],
)
def test_the_flow_base_is_the_intent_target_branch_else_main(intent: dict[str, str], base: str) -> None:
    assert flow_base_ci.flow_base_branch(intent) == base


@pytest.mark.parametrize(("state", "labels"), [("closed", ("priority:p0",)), ("open", ("priority:p1",)), ("open", ())])
def test_the_exemption_needs_an_open_critical_issue(
    tmp_path: Path, github_issues: dict[str, tuple[str, tuple[str, ...]]], state: str, labels: tuple[str, ...]
) -> None:
    register_issue(github_issues, state=state, labels=labels)
    message = refusal(RED, tmp_path, repairs_issue=REPAIR_ISSUE)
    assert message is not None
    assert REPAIR_ISSUE in message
    assert "open critical" in message


def test_the_exemption_needs_an_existing_issue(tmp_path: Path) -> None:
    message = refusal(RED, tmp_path, repairs_issue=MISSING_ISSUE)
    assert message is not None
    assert MISSING_ISSUE in message


def test_an_unreadable_base_ci_fails_closed(tmp_path: Path) -> None:
    def api(path: str) -> Never:
        raise subprocess.CalledProcessError(1, ["gh", "api", path])

    message = flow_base_ci.base_red_refusal(REPO, None, api=api)
    assert message is not None
    assert "could not read" in message


@pytest.mark.parametrize(
    "url",
    [
        "git@github.com:Holon-Agentic-Coder/holon-agentic-coder.git",
        "https://github.com/Holon-Agentic-Coder/holon-agentic-coder.git",
        "https://github.com/Holon-Agentic-Coder/holon-agentic-coder",
        "ssh://git@github.com/Holon-Agentic-Coder/holon-agentic-coder.git",
    ],
)
def test_the_github_repository_is_read_from_origin(tmp_path: Path, url: str) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    subprocess.run(["git", "-C", str(tmp_path), "remote", "add", "origin", url], check=True)
    assert flow_base_ci.github_repo(tmp_path) == REPO


def test_a_worktree_without_a_github_origin_has_no_repository(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    assert flow_base_ci.github_repo(tmp_path) is None


def red_gate(worktree: Path, base: str, issue: str | None, **_limits: object) -> str:
    return f"{base} is red ({issue})"


def red_base_run(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    gate: Callable[..., str | None] = red_gate,
    intent: Mapping[str, object] | None = None,
    **kwargs: Any,
) -> tuple[int, list[str]]:
    launched: list[str] = []

    def fake_worktree(*args: object, **kwargs: object) -> Path:
        launched.append("worktree")
        return tmp_path

    def fake_engine(*args: object, **kwargs: object) -> tuple[int, str]:
        launched.append("run")
        return 0, ""

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent or {"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", gate)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", fake_worktree)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)
    return run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "claude-opus-5-5", **kwargs), launched


def write_checkpoint(tmp_path: Path, **fields: object) -> Path:
    path = tmp_path / "checkpoint-demo.json"
    path.write_text(json.dumps(fields))
    return path


def run_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, **kwargs: Any) -> tuple[int, list[str]]:
    monkeypatch.setattr(run_holon_flow, "resume_preflight_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "plan_branch_pick_refusal", lambda *a: (None, None))
    monkeypatch.setattr(run_holon_flow, "intent_branch_scope_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    return red_base_run(tmp_path, monkeypatch, **kwargs)


@pytest.mark.parametrize("conclusion", ["red", "pending"])
@pytest.mark.parametrize(
    ("from_stage", "checkpoint"),
    [
        (None, None),
        ("intent", None),
        ("plan", None),
        ("execute", None),
        (None, {"current_stage": "plan", "completed_stages": ["intent"]}),
        (None, {"current_stage": "execute", "completed_stages": ["intent", "plan"]}),
        ("plan", {"current_stage": "review", "completed_stages": ["intent", "plan", "execute"]}),
    ],
)
def test_a_launch_or_resume_up_to_stage_3_reaches_the_engine_without_reading_base_ci(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    conclusion: str,
    from_stage: str | None,
    checkpoint: dict[str, object] | None,
) -> None:
    def refusing_gate(worktree: Path, base: str, issue: str | None) -> str:
        return f"{base} is {conclusion}"

    saved = None if checkpoint is None else write_checkpoint(tmp_path, **checkpoint)
    code, launched = run_resume(tmp_path, monkeypatch, gate=refusing_gate, from_stage=from_stage, checkpoint=saved)
    assert code == 0
    assert launched == ["worktree", "run"]
    assert "the engine requires a green base before Stage 3" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("from_stage", "checkpoint"),
    [
        ("review", None),
        ("calibrate", None),
        (None, {"current_stage": "review", "completed_stages": ["intent", "plan", "execute"]}),
        (None, {"current_stage": "calibrate", "completed_stages": []}),
    ],
)
def test_a_resume_the_engine_does_not_gate_is_still_refused_on_a_red_base(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, from_stage: str | None, checkpoint: dict[str, object] | None
) -> None:
    saved = None if checkpoint is None else write_checkpoint(tmp_path, **checkpoint)
    code, launched = run_resume(tmp_path, monkeypatch, from_stage=from_stage, checkpoint=saved)
    assert code == 2
    assert launched == []


@pytest.mark.parametrize(
    "kwargs",
    [
        {"repairs_base": REPAIR_ISSUE},
        {"intent": {"slug": "demo", "goal": "g", "scope": ["a.py"], "repairs_base": True}},
    ],
)
def test_run_flow_refuses_an_unauthorised_repair_exemption_before_any_work(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, kwargs: dict[str, Any]
) -> None:
    code, launched = red_base_run(tmp_path, monkeypatch, **kwargs)
    assert code == 2
    assert launched == []


def test_run_flow_launches_when_the_base_ci_gate_passes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    code, launched = red_base_run(tmp_path, monkeypatch, gate=lambda *a, **k: None)
    assert launched == ["worktree", "run"]


@pytest.mark.parametrize(
    ("intent", "base"),
    [
        ({"slug": "demo", "goal": "g"}, "main"),
        ({"slug": "demo", "goal": "g", "target_branch": "P-parent/_"}, "P-parent/_"),
    ],
)
def test_run_flow_checks_ci_on_the_intent_base_branch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, intent: dict[str, str], base: str
) -> None:
    seen: list[tuple[str, str | None]] = []

    def gate(worktree: Path, checked: str, issue: str | None, **_limits: object) -> str:
        seen.append((checked, issue))
        return "red"

    code, launched = red_base_run(tmp_path, monkeypatch, gate=gate, intent=intent, repairs_base=REPAIR_ISSUE)
    assert code == 2
    assert seen == [(base, REPAIR_ISSUE)]


@pytest.mark.parametrize("flag", ["--repairs-base", "--main-red-fix"])
def test_the_command_line_forwards_repairs_base_and_its_deprecated_alias(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, flag: str
) -> None:
    seen: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        seen.update(kwargs)
        return 2

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    argv = ["run_holon_flow.py", str(intent), flag, REPAIR_ISSUE, "--dry-run"]
    monkeypatch.setattr(sys, "argv", argv)
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert seen["repairs_base"] == REPAIR_ISSUE
    assert "main_red_fix" not in seen


def test_the_deprecated_alias_is_hidden_from_help(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", "--help"])
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    help_text = capsys.readouterr().out
    assert "--repairs-base" in help_text
    assert "--main-red-fix" not in help_text


def test_run_flow_sets_repairs_base_boolean_without_issue_when_flag_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    cmds: list[list[str]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        cmds.append(cmd)
        return 0, ""

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)

    code = run_holon_flow.run_flow(
        intent_path, tmp_path, "antigravity-agent", "gemini-4-neon", repairs_base=REPAIR_ISSUE
    )
    assert code == 0
    passed_intent = Path(cmds[0][2])
    payload = json.loads(passed_intent.read_text())
    assert payload["repairs_base"] is True
    assert REPAIR_ISSUE not in passed_intent.read_text()


def test_run_flow_does_not_inject_repairs_base_without_flag(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmds: list[list[str]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        cmds.append(cmd)
        return 0, ""

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)

    code = run_holon_flow.run_flow(intent_path, tmp_path, "antigravity-agent", "gemini-4-neon")
    assert code == 0
    assert Path(cmds[0][2]) == intent_path
    assert "repairs_base" not in json.loads(intent_path.read_text())


def test_pending_timeout_defaults_to_1200_and_honours_env() -> None:
    assert flow_base_ci.DEFAULT_TIMEOUT_SECONDS == 1200
    assert flow_base_ci.pending_timeout_seconds({}) == 1200
    assert flow_base_ci.pending_timeout_seconds({"HOLON_BASE_CI_PENDING_SECONDS": "1500"}) == 1500
    assert flow_base_ci.pending_timeout_seconds({"HOLON_BASE_CI_PENDING_SECONDS": "0"}) == 1200
    assert flow_base_ci.pending_timeout_seconds({"HOLON_BASE_CI_PENDING_SECONDS": "bad"}) == 1200


def test_resume_grace_allows_pending_main_when_starting_base_is_green_but_refuses_red(tmp_path: Path) -> None:
    start_sha = "b" * 40
    ticks = iter(range(0, 10_000, 700))

    def pending_api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": PENDING}
        if path == f"repos/{REPO}/commits/{start_sha}/check-runs?per_page=100":
            return {"check_runs": GREEN}
        raise AssertionError(path)

    assert (
        flow_base_ci.base_red_refusal(
            REPO,
            None,
            "main",
            api=pending_api,
            limits=both_limits(1200),
            sleep=lambda s: None,
            clock=lambda: next(ticks),
            starting_base_sha=start_sha,
        )
        is None
    )

    fresh_ticks = iter(range(0, 10_000, 700))
    fresh_refusal = flow_base_ci.base_red_refusal(
        REPO,
        None,
        "main",
        api=pending_api,
        limits=both_limits(1200),
        sleep=lambda s: None,
        clock=lambda: next(fresh_ticks),
        starting_base_sha=None,
    )
    assert fresh_refusal is not None
    assert "still pending after 1200 s" in fresh_refusal

    red_refusal = flow_base_ci.base_red_refusal(
        REPO,
        None,
        "main",
        api=fake_api(RED, "main"),
        limits=both_limits(0),
        sleep=lambda s: None,
        starting_base_sha=start_sha,
    )
    assert red_refusal is not None
    assert "is red" in red_refusal


def test_the_skill_quotes_the_pending_wait_of_the_code_and_names_its_override() -> None:
    skill = " ".join((SCRIPTS.parent / "SKILL.md").read_text(encoding="utf-8").split())
    quoted = re.findall(r"a base still pending after (\d+) s \(override: `([A-Z_]+)`\)", skill)
    assert quoted == [(str(flow_base_ci.DEFAULT_TIMEOUT_SECONDS), flow_base_ci.BASE_CI_PENDING_ENV)]
    red = re.findall(r"A base still red after (\d+) s \(override: `([A-Z_]+)`", skill)
    assert red == [(str(flow_base_ci.DEFAULT_RED_WAIT_SECONDS), flow_base_ci.RED_WAIT_ENV)]


JOB_URL = f"https://github.com/{REPO}/actions/runs/11/job/22"


def capacity_api(
    conclusion: str | None, steps: list[dict[str, str]], status: str = "completed"
) -> Callable[[str], ApiReply]:
    run = {"id": 22, "name": "Test - Unit (macos)", "status": status, "conclusion": conclusion, "html_url": JOB_URL}

    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": [run]}
        if path == f"repos/{REPO}/actions/runs/11":
            return {"event": "push"}
        if path == f"repos/{REPO}/actions/jobs/22":
            return {"runner_name": "", "steps": steps}
        raise AssertionError(path)

    return api


def capacity_refusal(api: Callable[[str], ApiReply], tmp_path: Path) -> str | None:
    return flow_base_ci.base_red_refusal(REPO, None, api=api, limits=both_limits(0), sleep=lambda s: None)


def test_a_job_only_queued_for_a_runner_does_not_refuse(tmp_path: Path) -> None:
    api = capacity_api(None, [], status="queued")
    assert capacity_refusal(api, tmp_path) is None


@pytest.mark.parametrize("conclusion", ["cancelled", "failure"])
def test_a_job_that_ended_with_no_steps_run_is_runner_capacity(tmp_path: Path, conclusion: str) -> None:
    assert capacity_refusal(capacity_api(conclusion, []), tmp_path) is None


@pytest.mark.parametrize("conclusion", ["cancelled", "failure"])
def test_a_job_with_a_failing_step_still_refuses(tmp_path: Path, conclusion: str) -> None:
    steps = [{"name": "pytest", "status": "completed", "conclusion": "failure"}]
    message = capacity_refusal(capacity_api(conclusion, steps), tmp_path)
    assert message is not None
    assert "is red" in message
    assert "Test - Unit (macos)" in message


def test_a_queued_job_beside_a_failing_one_still_refuses(tmp_path: Path) -> None:
    runs: CheckRuns = [*RED, {"name": "Test - Unit (macos)", "status": "queued", "conclusion": None}]
    message = refusal(runs, tmp_path)
    assert message is not None
    assert "is red" in message


QUEUE_RUN_URL = f"https://github.com/{REPO}/actions/runs/31/job/41"
PUSH_RUN_URL = f"https://github.com/{REPO}/actions/runs/32/job/42"


def event_runs(queue: str | None, queue_conclusion: str | None) -> list[dict[str, object]]:
    push = {"id": 42, "name": "unit (macos)", "status": "in_progress", "conclusion": None, "html_url": PUSH_RUN_URL}
    if queue is None:
        return [push]
    leg = {"id": 41, "name": "unit (macos)", "status": queue, "conclusion": queue_conclusion, "html_url": QUEUE_RUN_URL}
    return [leg, push]


def event_api(runs: CheckRuns) -> Callable[[str], ApiReply]:
    events = {f"repos/{REPO}/actions/runs/31": "merge_group", f"repos/{REPO}/actions/runs/32": "push"}

    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": runs}
        if path in events:
            return {"event": events[path]}
        if path.startswith(f"repos/{REPO}/actions/jobs/"):
            return {"runner_name": "macos-runner", "steps": [{"name": "pytest", "conclusion": "failure"}]}
        raise AssertionError(path)

    return api


def event_refusal(runs: CheckRuns, tmp_path: Path, naps: list[float]) -> str | None:
    ticks = iter(range(0, 10_000, 700))
    return flow_base_ci.base_red_refusal(
        REPO,
        None,
        api=event_api(runs),
        limits=both_limits(1200),
        sleep=naps.append,
        clock=lambda: next(ticks),
    )


def test_a_green_merge_queue_run_passes_at_once_while_the_push_rerun_is_pending(tmp_path: Path) -> None:
    naps: list[float] = []
    assert event_refusal(event_runs("completed", "success"), tmp_path, naps) is None
    assert naps == []


def test_a_red_merge_queue_run_refuses_while_the_push_rerun_is_pending(tmp_path: Path) -> None:
    message = event_refusal(event_runs("completed", "failure"), tmp_path, [])
    assert message is not None
    assert "is red" in message
    assert "unit (macos)" in message


@pytest.mark.parametrize(("queue", "queue_conclusion"), [(None, None), ("in_progress", None)])
def test_a_pending_push_run_without_a_green_merge_queue_run_still_refuses_at_the_deadline(
    tmp_path: Path, queue: str | None, queue_conclusion: str | None
) -> None:
    naps: list[float] = []
    message = event_refusal(event_runs(queue, queue_conclusion), tmp_path, naps)
    assert message is not None
    assert "still pending after 1200 s" in message
    assert naps != []


def test_a_resume_passes_when_its_starting_base_has_a_green_merge_queue_run(tmp_path: Path) -> None:
    start_sha = "b" * 40
    ticks = iter(range(0, 10_000, 700))
    queue_api = event_api(event_runs("completed", "success"))

    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/{HEAD}/check-runs?per_page=100":
            return {"check_runs": PENDING}
        return queue_api(path.replace(start_sha, HEAD))

    refused = flow_base_ci.base_red_refusal(
        REPO,
        None,
        api=api,
        limits=both_limits(1200),
        sleep=lambda s: None,
        clock=lambda: next(ticks),
        starting_base_sha=start_sha,
    )
    assert refused is None


NEWER = "c" * 40
RED_RUN = [{**RED[0], "html_url": f"https://github.com/{REPO}/actions/runs/31/job/41"}]
QUEUED = [{"name": "Test - Integration", "status": "queued", "conclusion": None}]


def moving_base_wait(
    polls: Sequence[tuple[str, CheckRuns] | OSError],
    repairs_issue: str | None = None,
    timeout: float = 1200,
    limits: flow_base_ci.WaitLimits | None = None,
) -> tuple[str | None, list[str], float]:
    now = 0.0
    lines: list[str] = []

    def current() -> tuple[str, CheckRuns] | OSError:
        return polls[min(int(now // main_ci_check.POLL_SECONDS), len(polls) - 1)]

    def api(path: str) -> ApiReply:
        poll = current()
        if isinstance(poll, OSError):
            raise poll
        sha, runs = poll
        if path == f"repos/{REPO}/commits/main":
            return {"sha": sha}
        if path == f"repos/{REPO}/commits/{sha}/check-runs?per_page=100":
            return {"check_runs": runs}
        if path == f"repos/{REPO}/actions/runs/31":
            return {"event": "push"}
        if path == f"repos/{REPO}/actions/jobs/41":
            return {"runner_name": "ubuntu", "steps": [{"name": "pytest"}]}
        raise AssertionError(path)

    def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    message = flow_base_ci.base_red_refusal(
        REPO,
        repairs_issue,
        api=api,
        limits=limits or both_limits(timeout),
        sleep=sleep,
        clock=lambda: now,
        log=lines.append,
    )
    return message, lines, now


@pytest.mark.parametrize("green_sha", [HEAD, NEWER])
def test_a_red_base_is_waited_for_until_it_or_a_newer_head_is_green(green_sha: str) -> None:
    message, lines, waited = moving_base_wait([(HEAD, RED_RUN)] * 4 + [(green_sha, GREEN)])
    assert message is None
    assert waited == 120
    assert len(lines) == 1
    assert "Test - Integration (run 31)" in lines[0]
    assert HEAD[:8] in lines[0]


def test_a_base_that_stays_red_is_logged_every_few_minutes_and_refused_at_the_limit() -> None:
    message, lines, waited = moving_base_wait([(HEAD, RED_RUN)], timeout=900)
    assert message is not None
    assert "is red after 900 s of waiting, failing Test - Integration (run 31)" in message
    assert waited == 900
    assert len(lines) == 900 // flow_base_ci.WAIT_LOG_SECONDS


def test_a_newer_head_with_only_queued_jobs_does_not_prove_the_red_base_repaired() -> None:
    message, _, waited = moving_base_wait([(HEAD, RED_RUN), (NEWER, QUEUED), (NEWER, QUEUED), (NEWER, GREEN)])
    assert message is None
    assert waited == 90


def test_a_failed_read_during_the_wait_is_tried_again() -> None:
    message, lines, _ = moving_base_wait([(HEAD, RED_RUN), OSError("bad gateway"), (HEAD, GREEN)])
    assert message is None
    assert "bad gateway" in lines[1]


def test_a_repair_flow_never_waits_for_the_red_base(
    github_issues: dict[str, tuple[str, tuple[str, ...]]],
) -> None:
    refused, _, waited = moving_base_wait([(HEAD, RED_RUN)], repairs_issue=REPAIR_ISSUE)
    assert refused is not None
    assert waited == 0
    register_issue(github_issues)
    assert moving_base_wait([(HEAD, RED_RUN)], repairs_issue=REPAIR_ISSUE)[::2] == (None, 0)


def test_an_earlier_head_that_turns_green_counts_while_the_base_keeps_moving() -> None:
    states = {HEAD: PENDING, NEWER: PENDING}
    now = 0.0

    def api(path: str) -> ApiReply:
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD if now < 60 else NEWER}
        sha = path.split("/")[4]
        return {"check_runs": GREEN if sha == HEAD and now >= 90 else states[sha]}

    def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    assert flow_base_ci.base_red_refusal(REPO, None, api=api, sleep=sleep, clock=lambda: now, log=[].append) is None
    assert now == 90


def test_an_earlier_green_head_does_not_excuse_a_newer_red_one() -> None:
    polls = [(HEAD, PENDING), (HEAD, GREEN)]
    assert moving_base_wait(polls)[0] is None
    message, _, _ = moving_base_wait([(HEAD, PENDING), (NEWER, RED_RUN)], timeout=300)
    assert message is not None
    assert "is red" in message


def test_a_read_that_fails_at_the_limit_refuses_with_the_last_known_state_so_no_retry_waits_again() -> None:
    message, _, waited = moving_base_wait([(HEAD, RED_RUN), OSError("no such host")], timeout=300)
    assert message is not None
    assert "is red after 300 s" in message
    assert waited == 300


def test_a_hanging_github_call_ends_as_a_failed_read(monkeypatch: pytest.MonkeyPatch) -> None:
    def hang(cmd: list[str], **kwargs: Any) -> Never:
        raise subprocess.TimeoutExpired(cmd, kwargs["timeout"])

    monkeypatch.setattr(subprocess, "check_output", hang)
    message = flow_base_ci.base_red_refusal(REPO, None)
    assert message is not None
    assert "could not read" in message and "timed out after 30 s" in message


def test_slow_github_calls_do_not_stretch_the_wait_much_past_its_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    calls: list[float] = []

    def api(path: str) -> ApiReply:
        nonlocal now
        now += flow_base_ci.API_CALL_SECONDS
        calls.append(now)
        if path == f"repos/{REPO}/commits/main":
            return {"sha": HEAD}
        if path.endswith("check-runs?per_page=100"):
            return {"check_runs": PENDING}
        return {}

    def sleep(seconds: float) -> None:
        nonlocal now
        now += seconds

    monkeypatch.setattr(flow_base_ci.time, "monotonic", lambda: now)
    message = flow_base_ci.base_red_refusal(
        REPO, None, api=api, limits=both_limits(300), sleep=sleep, clock=lambda: now, log=[].append
    )
    assert message is not None
    assert now <= 300 + 3 * flow_base_ci.API_CALL_SECONDS


def test_a_first_read_of_many_slow_calls_is_cut_off(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0

    def api(_path: str) -> ApiReply:
        nonlocal now
        now += 30
        return {}

    monkeypatch.setattr(flow_base_ci.time, "monotonic", lambda: now)
    limited = flow_base_ci._api_within(300, api)
    with pytest.raises(TimeoutError):
        for number in range(100):
            limited(f"jobs/{number}")
    assert now <= 300 + 2 * flow_base_ci.API_CALL_SECONDS


def test_retries_after_a_network_failure_share_one_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 0.0
    seen: list[flow_base_ci.WaitLimits] = []

    def check(limits: flow_base_ci.WaitLimits) -> str:
        nonlocal now
        seen.append(limits)
        now += 1000 if len(seen) == 1 else limits.longest
        return "could not read main CI (no such host)"

    def pause(seconds: float) -> None:
        nonlocal now
        now += seconds

    monkeypatch.setenv(flow_base_ci.BASE_CI_PENDING_ENV, "2700")
    monkeypatch.delenv(flow_base_ci.RED_WAIT_ENV, raising=False)
    monkeypatch.setattr(flow_base_ci.time, "monotonic", lambda: now)
    _, outage = flow_outage.retry_preflight_check(
        flow_base_ci.within_one_limit(check), label="base", warn=[].append, sleep=pause
    )
    assert outage
    assert [(limits.pending, limits.red) for limits in seen] == [(2700, 3600), (1670, 2570), (0, 0), (0, 0)]
    assert now == 3780
    assert now <= flow_base_ci.longest_step_seconds() == 4050
