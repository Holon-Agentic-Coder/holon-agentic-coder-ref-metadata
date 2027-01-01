import json
import os
from pathlib import Path

import flow_registry
import launch_readiness
import pytest
import run_holon_flow as rhf


def test_0423_claim_flow_exclusive_create_fields_release_and_dead_pid_takeover(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    env = {"ANTIGRAVITY_CONVERSATION_ID": "conv-123"}
    claim_path = flow_registry.claim_flow(
        state_dir,
        "demo",
        pid=4242,
        issue="holon-agentic-coder#423",
        worktree=tmp_path / "flow-demo",
        intent_path=tmp_path / "todo" / "intent-0423-demo.json",
        log_path=tmp_path / "todo" / "flow-demo.log",
        environ=env,
        is_dead=lambda p: p != 4242,
    )
    data = json.loads(claim_path.read_text(encoding="utf-8"))
    assert claim_path == state_dir / "flows" / "demo.json"
    assert data["session"] == "conv-123" and data["runtime"] == "antigravity"
    assert data["pid"] == 4242 and data["issue"] == "holon-agentic-coder#423" and data["slug"] == "demo"
    assert str(tmp_path / "flow-demo") in data["worktree"]
    assert str(tmp_path / "todo" / "flow-demo.log") in data["log_path"]

    with pytest.raises(flow_registry.FlowClaimError) as conflict:
        flow_registry.claim_flow(
            state_dir,
            "demo",
            pid=9999,
            environ={"CLAUDE_SESSION_ID": "claude-1"},
            is_dead=lambda p: p != 4242,
        )
    assert "pid=4242" in str(conflict.value) and "conv-123" in str(conflict.value)

    taken = flow_registry.claim_flow(
        state_dir,
        "demo",
        pid=os.getpid(),
        issue="holon-agentic-coder#423",
        environ={"CLAUDE_SESSION_ID": "claude-2"},
        is_dead=lambda p: p == 4242,
    )
    taken_data = json.loads(taken.read_text(encoding="utf-8"))
    assert taken_data["pid"] == os.getpid() and taken_data["runtime"] == "claude-code"

    assert flow_registry.release_flow_claim(state_dir, "demo", pid=999999) is False
    assert claim_path.is_file()
    assert flow_registry.release_flow_claim(state_dir, "demo", pid=os.getpid()) is True
    assert not claim_path.exists()


def test_0423_registry_admission_refuses_at_cap_names_holders_and_ignores_waiting(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    for idx in range(4):
        flow_registry.claim_flow(
            state_dir,
            f"flow-{idx}",
            pid=1000 + idx,
            environ={"CLAUDE_SESSION_ID": f"s-{idx}"},
            is_dead=lambda _p: False,
        )
    flow_registry.claim_flow(
        state_dir,
        "waiting-flow",
        pid=2000,
        phase="waiting",
        environ={"ANTIGRAVITY_CONVERSATION_ID": "agy-1"},
        is_dead=lambda _p: False,
    )
    assert (
        flow_registry.registry_admission_refusal(
            state_dir, "candidate", cap=5, current_pid=9999, is_dead=lambda _p: False
        )
        is None
    )
    refusal = flow_registry.registry_admission_refusal(
        state_dir, "candidate", cap=4, current_pid=9999, is_dead=lambda _p: False
    )
    assert refusal is not None
    assert "4/4 live engines" in refusal
    assert "flow-0" in refusal and "flow-3" in refusal and "waiting-flow" not in refusal


def test_0423_timing_measurement_takes_exclusive_host_slot(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    assert flow_registry.is_timing_measurement_intent(
        {"slug": "bench", "goal": "g", "acceptance_criteria": ["Timing measurement passes within 5%"]}
    )
    assert not flow_registry.is_timing_measurement_intent({"slug": "fix", "goal": "fix timeout"})

    flow_registry.claim_flow(state_dir, "normal-flow", pid=1001, is_dead=lambda _p: False)
    blocked = flow_registry.registry_admission_refusal(
        state_dir, "timing-flow", timing_exclusive=True, current_pid=9999, is_dead=lambda _p: False
    )
    assert blocked is not None and "exclusive host slot" in blocked and "normal-flow" in blocked

    flow_registry.release_flow_claim(state_dir, "normal-flow", pid=1001)
    flow_registry.claim_flow(state_dir, "timing-flow", pid=1002, timing_exclusive=True, is_dead=lambda _p: False)
    other_blocked = flow_registry.registry_admission_refusal(
        state_dir, "normal-flow", timing_exclusive=False, current_pid=9999, is_dead=lambda _p: False
    )
    assert other_blocked is not None and "timing-flow" in other_blocked


def test_0423_launch_admission_refusal_ignores_waiting_wrappers_in_registry(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state_dir = tmp_path / ".subagent"
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state_dir))
    flow_registry.claim_flow(
        state_dir,
        "waiter",
        pid=os.getpid(),
        intent_path="todo/intent-0900-live.json",
        phase="waiting",
        is_dead=lambda _p: False,
    )
    script = ".agents/skills/holon_flow/scripts/run_holon_flow.py"
    lines = [f"uv run python {script} todo/intent-090{i}-live.json --issue holon-agentic-coder#90{i}" for i in range(8)]
    assert launch_readiness.launch_admission_refusal("todo/intent-0999-new.json", process_lines=lines) is None


def test_0423_run_flow_claims_updates_waiting_phase_and_releases_on_exit(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    state_dir = tmp_path / ".subagent"
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state_dir))
    intent = tmp_path / "intent-0423-demo.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}), encoding="utf-8")
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)

    seen_phases: list[str] = []
    calls = [0]

    monkeypatch.setattr(rhf, "refresh_stale_flow_worktree", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda _w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda _a: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(rhf, "wait_for_overlapping_prs", lambda *a, **k: None)

    def fake_exec(_cmd: list[str], **_kw: object) -> tuple[int, str]:
        claim = json.loads((state_dir / "flows" / "demo.json").read_text(encoding="utf-8"))
        seen_phases.append(claim["phase"])
        calls[0] += 1
        if calls[0] == 1:
            return (
                1,
                "Stage 3 refused: the touch set overlaps pull request #10 on src/a.py; or rerun with --allow-overlap",
            )
        return 0, "done"

    def record_wait_phase(*_a: object, **_k: object) -> None:
        claim = json.loads((state_dir / "flows" / "demo.json").read_text(encoding="utf-8"))
        seen_phases.append(f"during_wait:{claim['phase']}")

    monkeypatch.setattr(rhf, "coverage_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "full_suite_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "maintainer_only_acceptance_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "wait_for_overlapping_prs", record_wait_phase)
    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)

    rc = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", issue="holon-agentic-coder#423")
    assert rc == 0
    assert seen_phases == ["running", "during_wait:waiting", "running"]
    assert not (state_dir / "flows" / "demo.json").exists()


def test_0950_released_slot_marker_excludes_live_process_from_active_keys(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    flow_registry.mark_slot_released(state_dir, "demo", pid=1001, intent_path="todo/intent-0950-demo.json")
    live = {"todo/intent-0950-demo.json", "todo/intent-0951-other.json"}
    filtered = flow_registry.filter_active_flow_keys(state_dir, live, is_dead=lambda p: p != 1001)
    assert filtered == {"todo/intent-0951-other.json"}
    assert flow_registry.clear_released_slot(state_dir, "demo", pid=9999) is False
    assert flow_registry.clear_released_slot(state_dir, "demo", pid=1001) is True
    assert not flow_registry.released_slot_path(state_dir, "demo").exists()


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        ({"ANTIGRAVITY_AGENT": "1"}, "antigravity"),
        ({"ANTIGRAVITY_CONVERSATION_ID": "conv-1"}, "antigravity"),
        ({"ANTIGRAVITY_CLI": "1"}, "antigravity"),
        ({"AGY_SESSION_ID": "agy-1"}, "antigravity"),
        ({"CLAUDECODE": "1"}, "claude-code"),
        ({"CLAUDE_CODE_ENTRYPOINT": "cli"}, "claude-code"),
        ({"CLAUDE_SESSION_ID": "claude-1"}, "claude-code"),
        ({"CODEX_THREAD_ID": "thread-1"}, "codex"),
        ({"CODEX_SESSION_ID": "codex-1"}, "codex"),
        ({"PI_CODING_AGENT_DIR": "/tmp/pi"}, "pi"),
        ({"PI_PROVIDER": "local"}, "pi"),
        ({"PI_MODEL": "qwen"}, "pi"),
        ({"PI_SESSION_ID": "pi-1"}, "pi"),
        ({"PI_CODING_AGENT_SESSION_DIR": "/tmp/pi-sessions"}, "pi"),
        ({"HOLON_SLOT_KEEPER": "1"}, "slot-keeper"),
        ({"HOLON_RUNTIME": "custom"}, "custom"),
        ({"HOLON_RUNTIME": "custom", "ANTIGRAVITY_AGENT": "1"}, "custom"),
        ({}, "cli"),
    ],
)
def test_detect_runtime(env: dict[str, str], expected: str) -> None:
    assert flow_registry.detect_runtime(env) == expected


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        ({"HOLON_SESSION_ID": "holon-1", "PI_SESSION_ID": "pi-1"}, "holon-1"),
        ({"ANTIGRAVITY_CONVERSATION_ID": "conv-1"}, "conv-1"),
        ({"CLAUDE_SESSION_ID": "claude-1"}, "claude-1"),
        ({"PI_SESSION_ID": "pi-1"}, "pi-1"),
        ({"CODEX_SESSION_ID": "codex-1"}, "codex-1"),
        ({"CODEX_THREAD_ID": "thread-1"}, "thread-1"),
        ({"TERM_SESSION_ID": "term-1"}, "term-1"),
    ],
)
def test_detect_session(env: dict[str, str], expected: str) -> None:
    assert flow_registry.detect_session(env) == expected


@pytest.mark.parametrize(
    ("issue", "intent_path", "worktree", "expected"),
    [
        ("holon-agentic-coder#1971", None, None, "holon-agentic-coder#1971"),
        ("1971", "todo/intent-hac-1971-demo.json", None, "hac#1971"),
        ("1971", "todo/intent-1971-demo.json", "apps/holon-agentic-coder/flow-demo", "holon-agentic-coder#1971"),
        ("1971", None, "/Users/apps/git/meta/apps/holon-coherence/flow-demo", "holon-coherence#1971"),
        (1971, None, "/repo/apps/holon-agentic-coder/flow-demo", "holon-agentic-coder#1971"),
        ("1971", None, "/tmp/flow-demo", "1971"),
        ("1971", None, None, "1971"),
        (None, "todo/intent-hac-1971-demo.json", None, "hac#1971"),
        (None, None, None, None),
    ],
)
def test_extract_issue_normalizes_bare_numeric_refs(
    issue: str | int | None,
    intent_path: str | None,
    worktree: str | None,
    expected: str | None,
) -> None:
    assert flow_registry.extract_issue(issue, intent_path, worktree) == expected


def test_claim_flow_normalizes_bare_numeric_issue_from_worktree(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    claim_path = flow_registry.claim_flow(
        state_dir,
        "demo-1971",
        pid=4242,
        issue="1971",
        worktree=tmp_path / "apps" / "holon-agentic-coder" / "flow-demo-1971",
        intent_path=tmp_path / "todo" / "intent-1971-demo.json",
        environ={"ANTIGRAVITY_AGENT": "1"},
        is_dead=lambda p: p != 4242,
    )
    data = json.loads(claim_path.read_text(encoding="utf-8"))
    assert data["issue"] == "holon-agentic-coder#1971"
    assert data["runtime"] == "antigravity"
