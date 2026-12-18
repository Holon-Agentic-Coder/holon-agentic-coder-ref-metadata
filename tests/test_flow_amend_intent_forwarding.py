import json
import sys
from pathlib import Path

import pytest
import run_holon_flow

CHECKPOINT = "checkpoint-demo.json"


def stub_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, list[list[str]], list[str]]:
    cmds: list[list[str]] = []
    claims: list[str] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        cmds.append(cmd)
        return 0, ""

    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["a.py"]}))
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda worktree, base, issue: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resume_preflight_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "claim_flow", lambda *a, **k: claims.append("claim"))
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)
    return intent_path, cmds, claims


def launch(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, checkpoint: Path | None = None, amend_intent: bool = False
) -> tuple[int, list[list[str]], list[str]]:
    intent_path, cmds, claims = stub_launch(tmp_path, monkeypatch)
    code = run_holon_flow.run_flow(
        intent_path,
        tmp_path,
        "claude-agent",
        "claude-opus-5-5",
        checkpoint=checkpoint,
        amend_intent=amend_intent,
    )
    return code, cmds, claims


def test_the_command_carries_amend_intent_after_the_checkpoint_when_the_flag_is_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, cmds, _ = launch(tmp_path, monkeypatch, checkpoint=Path(CHECKPOINT), amend_intent=True)
    assert code == 0
    assert "--amend-intent" in cmds[0]
    assert cmds[0].index("--amend-intent") == cmds[0].index("--checkpoint") + 2


def test_the_command_omits_amend_intent_when_the_flag_is_not_set(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, cmds, _ = launch(tmp_path, monkeypatch, checkpoint=Path(CHECKPOINT))
    assert code == 0
    assert "--checkpoint" in cmds[0]
    assert "--amend-intent" not in cmds[0]


def test_amend_intent_without_a_checkpoint_is_refused_before_any_claim(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    code, cmds, claims = launch(tmp_path, monkeypatch, amend_intent=True)
    assert code == 2
    assert cmds == []
    assert claims == []


def test_the_command_line_flag_reaches_run_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        seen.update(kwargs)
        return 2

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(
        sys, "argv", ["run_holon_flow.py", str(intent), "--checkpoint", CHECKPOINT, "--amend-intent", "--dry-run"]
    )
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert seen["amend_intent"] is True


def test_the_detached_process_is_given_the_original_arguments(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    given: list[list[str]] = []
    monkeypatch.setattr(run_holon_flow, "detach_flow_process", lambda script, argv, log: given.append(argv) or 1)
    monkeypatch.delenv(run_holon_flow.DETACHED_ENV, raising=False)
    argv = [
        "run_holon_flow.py",
        str(tmp_path / "intent.json"),
        "--checkpoint",
        CHECKPOINT,
        "--amend-intent",
        "--detach",
    ]
    monkeypatch.setattr(sys, "argv", argv)
    args = run_holon_flow._build_arg_parser().parse_args(argv[1:])
    assert run_holon_flow._maybe_detach(args, "demo") is True
    assert given == [argv[1:]]
    assert "--amend-intent" in given[0]


def test_an_amend_intent_run_is_recorded_as_a_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    recorded: list[bool] = []
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    argv = [str(intent), "--checkpoint", CHECKPOINT, "--amend-intent"]
    args = run_holon_flow._build_arg_parser().parse_args(argv)
    monkeypatch.setattr(run_holon_flow, "run_flow", lambda **kwargs: 0)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "write_flow_state", lambda *a, **k: tmp_path / "state.json")
    (tmp_path / "state.json").write_text("{}")
    monkeypatch.setattr(run_holon_flow, "record_flow_run", lambda state_dir, state, resuming: recorded.append(resuming))
    monkeypatch.setattr(run_holon_flow, "_notify_outcome", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "_effective_state_dir", lambda: tmp_path)
    assert run_holon_flow.run_flow_and_record(args, {"step_log": run_holon_flow.StepLog()}) == 0
    assert recorded == [True]
