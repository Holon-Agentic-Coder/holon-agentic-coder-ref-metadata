import json
from datetime import UTC, datetime
from pathlib import Path

import check_slot_utilisation
import pytest
from github_issue_fakes import fake_issue_states


@pytest.fixture(autouse=True)
def issue_states(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    states: dict[str, str] = {}
    fake_issue_states(monkeypatch, states)
    return states


def _ref(number: str) -> str:
    return f"holon-agentic-coder#{int(number)}"


def _write_issue(states: dict[str, str], number: str, state: str = "open") -> None:
    states[_ref(number)] = state


def _write_intent(root: Path, name: str, scope: list[str]) -> str:
    todo = root / "todo"
    todo.mkdir(parents=True, exist_ok=True)
    path = todo / f"intent-{name}.json"
    path.write_text(json.dumps({"slug": name, "scope": scope}))
    return f"todo/intent-{name}.json"


def _flow_cmd(intent_path: str) -> str:
    script = ".agents/skills/holon_flow/scripts/run_holon_flow.py"
    return f"uv run python {script} {intent_path} --issue holon-agentic-coder#900"


def test_flagged_when_fewer_than_8_live_no_drafter_and_fewer_than_3_waiting(
    tmp_path: Path, issue_states: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _write_issue(issue_states, "0901")
    waiting = _write_intent(tmp_path, "holon-agentic-coder-901-one", ["src/a.py"])
    live_intent = _write_intent(tmp_path, "holon-agentic-coder-900-live", ["src/live.py"])
    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: [_flow_cmd(live_intent)])

    rc = check_slot_utilisation.main(["--root", str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)

    assert rc == 1
    assert payload["flagged"] is True
    assert payload["live_count"] == 1
    assert payload["drafter_running"] is False
    assert payload["waiting_drafted"] == [waiting]
    assert "under-utilised: 1/11 live flows, no drafter running" in payload["reasons"][0]


def test_clean_when_drafter_running_or_3_waiting_or_at_cap(
    tmp_path: Path, issue_states: dict[str, str], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    for idx in range(3):
        issue = f"090{idx + 1}"
        _write_issue(issue_states, issue)
        _write_intent(tmp_path, f"holon-agentic-coder-{int(issue)}-draft", [f"src/{issue}.py"])
    monkeypatch.setattr(
        check_slot_utilisation,
        "list_process_lines",
        lambda: [_flow_cmd("todo/intent-holon-agentic-coder-900-live.json")],
    )

    rc = check_slot_utilisation.main(["--root", str(tmp_path)])
    out = capsys.readouterr().out
    assert rc == 0
    assert "[CLEAN] live=1/11 drafter_running=False waiting_drafted=3" in out

    (tmp_path / "todo" / "intent-holon-agentic-coder-903-draft.json").unlink()
    monkeypatch.setattr(
        check_slot_utilisation,
        "list_process_lines",
        lambda: [_flow_cmd("todo/intent-holon-agentic-coder-900-live.json"), "python draft_intent.py"],
    )
    assert check_slot_utilisation.main(["--root", str(tmp_path)]) == 0

    full = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(11)]
    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: full)
    assert check_slot_utilisation.main(["--root", str(tmp_path)]) == 0


def test_over_cap_is_flagged(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    nine = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(12)]
    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: nine)
    rc = check_slot_utilisation.main(["--root", str(tmp_path)])
    err = capsys.readouterr().err
    assert rc == 1
    assert "over-cap: 12/11 live flows running (CF-0187)" in err


def test_launch_cap_refuses_twelfth_and_admits_eleventh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    eight = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(11)]
    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: eight)
    rc_refused = check_slot_utilisation.main(
        ["--root", str(tmp_path), "--check-launch-cap", "todo/intent-0999-new.json"]
    )
    refused_err = capsys.readouterr().err
    assert rc_refused == 1
    assert "Refusing launch: 11/11 live flows already running" in refused_err
    assert "flow #12" in refused_err

    seven = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(10)]
    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: seven)
    rc_admitted = check_slot_utilisation.main(
        ["--root", str(tmp_path), "--check-launch-cap", "todo/intent-0999-new.json"]
    )
    admitted_out = capsys.readouterr().out
    assert rc_admitted == 0
    assert "Admitted launch: 10/11 live flows running (next slot 11/11)" in admitted_out


def test_queued_intents_record_hold_reasons_and_ignore_closed_issues(
    tmp_path: Path, issue_states: dict[str, str]
) -> None:
    _write_issue(issue_states, "0901")
    _write_issue(issue_states, "0902")
    _write_issue(issue_states, "0903", "closed")
    i2 = _write_intent(tmp_path, "holon-agentic-coder-902-blocked", ["src/b.py"])
    i3 = _write_intent(tmp_path, "holon-agentic-coder-903-done", ["src/c.py"])
    queue = tmp_path / "todo" / "slot-queue.json"
    queue.write_text(
        json.dumps(
            [
                {"issue": _ref("0902"), "intent_path": i2, "blocked_by": [_ref("0901")]},
                {"issue": _ref("0903"), "intent_path": i3},
            ]
        )
    )
    waiting, held = check_slot_utilisation.collect_waiting_intents(tmp_path, set(), queue_path=queue)
    assert waiting == (i2,)
    assert held == {i2: f"blocked_by:{_ref('0901')}"}


def test_measure_idle_slot_hours_from_flow_logs(tmp_path: Path) -> None:
    logs = tmp_path / "todo"
    logs.mkdir()
    (logs / "flow-alpha.log").write_text(
        "[2026-12-10T00:00:00Z] ===== LAUNCH run_holon_flow.py todo/a.json =====\n"
        "[2026-12-10T00:30:00Z] INFO: Released the host power assertion\n"
    )
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    end = datetime(2026, 12, 10, 1, 0, tzinfo=UTC)
    metrics = check_slot_utilisation.measure_idle_slot_hours(logs, start, end, cap=8)
    assert metrics.window_hours == 1.0
    assert metrics.total_slot_hours == 8.0
    assert metrics.busy_slot_hours == round(31 / 60.0, 2)
    assert metrics.idle_slot_hours == round((8 * 60 - 31) / 60.0, 2)
    assert metrics.all_empty_minutes == 29
    assert metrics.under_cap_minutes == 60
    assert metrics.over_cap_minutes == 0


def test_launch_admission_wired_into_launch_readiness_and_run_flow(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import launch_readiness
    import run_holon_flow

    eight = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(11)]
    seven = [_flow_cmd(f"todo/intent-09{i}-live.json") for i in range(10)]

    assert launch_readiness.launch_admission_refusal("todo/intent-0999-new.json", process_lines=eight) is not None
    assert launch_readiness.launch_admission_refusal("todo/intent-0999-new.json", process_lines=seven) is None

    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: eight)
    assert launch_readiness.main(["--repo", "owner/target", "--check-launch-cap"]) == 1
    assert "Refusing launch: 11/11 live flows already running" in capsys.readouterr().out

    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: seven)
    assert launch_readiness.main(["--repo", "owner/target", "--check-launch-cap"]) == 0
    capsys.readouterr()

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}))
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    executed: list[list[str]] = []

    monkeypatch.setattr(run_holon_flow, "launch_admission_refusal", launch_readiness.launch_admission_refusal)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    def fake_exec(cmd: list[str], **k: object) -> tuple[int, str]:
        executed.append(cmd)
        return (0, "")

    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_exec)

    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: eight)
    assert run_holon_flow.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5") == 2
    assert executed == []
    assert "Refusing launch: 11/11 live flows already running" in capsys.readouterr().err

    monkeypatch.setattr(check_slot_utilisation, "list_process_lines", lambda: seven)
    assert run_holon_flow.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5") == 0
    assert len(executed) == 1


def test_resolve_runtime_cap_local_vs_hosted_and_overrides(tmp_path: Path) -> None:
    import slot_keeper_queue

    logs = tmp_path / "todo"
    logs.mkdir()
    assert slot_keeper_queue.resolve_runtime_cap(environ={}, platform="linux") == 11
    assert slot_keeper_queue.resolve_runtime_cap(environ={}, platform="darwin") == 3
    assert slot_keeper_queue.resolve_runtime_cap(environ={"HOLON_RUNTIME": "pi-agent"}, platform="linux") == 3
    assert slot_keeper_queue.resolve_runtime_cap(environ={"PI_PROVIDER": "vmlx"}, platform="linux") == 3

    (logs / "slot-keeper.log").write_text("2026-12-13T12:00:00Z live=2 cap=2 launched=- held=-\n", encoding="utf-8")
    assert slot_keeper_queue.resolve_runtime_cap(logs_dir=logs, environ={}, platform="linux") == 2
    assert slot_keeper_queue.resolve_runtime_cap(logs_dir=logs, environ={"HOLON_FLOW_CAP": "6"}, platform="linux") == 6
    assert (
        slot_keeper_queue.resolve_runtime_cap(cap=4, logs_dir=logs, environ={"HOLON_FLOW_CAP": "6"}, platform="linux")
        == 4
    )


def test_measure_idle_slot_hours_local_cap_2_vs_hosted_cap_8_and_cli_json(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import slot_keeper_queue

    logs = tmp_path / "todo"
    logs.mkdir()
    for name in ("alpha", "beta"):
        (logs / f"flow-{name}.log").write_text(
            "[2026-12-10T00:00:00Z] ===== LAUNCH run_holon_flow.py todo/a.json =====\n"
            "[2026-12-10T01:00:00Z] INFO: Released the host power assertion\n",
            encoding="utf-8",
        )
    (logs / "slot-keeper.log").write_text("2026-12-10T00:30:00Z live=2 cap=2 launched=- held=-\n", encoding="utf-8")
    start = datetime(2026, 12, 10, 0, 0, tzinfo=UTC)
    end = datetime(2026, 12, 10, 1, 0, tzinfo=UTC)

    monkeypatch.delenv("HOLON_FLOW_CAP", raising=False)
    local_metrics = check_slot_utilisation.measure_idle_slot_hours(logs, start, end)
    assert local_metrics.slot_cap == 2
    assert local_metrics.total_slot_hours == 2.0
    assert local_metrics.busy_slot_hours == 2.0
    assert local_metrics.idle_slot_hours == 0.0
    assert local_metrics.idle_share_pct == 0.0
    assert local_metrics.under_cap_minutes == 0

    hosted_metrics = check_slot_utilisation.measure_idle_slot_hours(logs, start, end, cap=8)
    assert hosted_metrics.slot_cap == 8
    assert hosted_metrics.total_slot_hours == 8.0
    assert hosted_metrics.busy_slot_hours == 2.0
    assert hosted_metrics.idle_slot_hours == 6.0
    assert hosted_metrics.idle_share_pct == 75.0
    assert hosted_metrics.under_cap_minutes == 60

    monkeypatch.setattr(slot_keeper_queue.sys, "platform", "linux")
    monkeypatch.setattr(check_slot_utilisation, "utc_now", lambda: end)
    assert check_slot_utilisation.main(["--root", str(tmp_path), "--measure-idle", "--hours", "1", "--json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["slot_cap"] == 2
    assert payload["idle_slot_hours"] == 0.0

    assert (
        check_slot_utilisation.main(["--root", str(tmp_path), "--measure-idle", "--hours", "1", "--cap", "4", "--json"])
        == 0
    )
    override_payload = json.loads(capsys.readouterr().out)
    assert override_payload["slot_cap"] == 4
    assert override_payload["total_slot_hours"] == 4.0
