import json
import sys
from pathlib import Path

import pytest
import run_holon_flow
from flow_local_cap import HOSTED_FLOW_CAP, LOCAL_FLOW_CAP, effective_max_concurrent_flows
from test_flow_amend_intent_forwarding import stub_launch

FLAG = "--max-concurrent-flows"


def launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    checkpoint: Path | None = None,
    max_concurrent_flows: int | None = None,
) -> list[str]:
    intent_path, cmds, _ = stub_launch(tmp_path, monkeypatch)
    code = run_holon_flow.run_flow(
        intent_path,
        tmp_path,
        "claude-agent",
        "claude-opus-5-5",
        checkpoint=checkpoint,
        max_concurrent_flows=max_concurrent_flows,
    )
    assert code == 0
    return cmds[0]


def test_the_flag_is_forwarded_on_a_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HOLON_LOCAL_LLM", raising=False)
    cmd = launch(tmp_path, monkeypatch, max_concurrent_flows=5)
    assert cmd[cmd.index(FLAG) + 1] == "5"


def test_the_flag_is_forwarded_on_a_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HOLON_LOCAL_LLM", raising=False)
    cmd = launch(tmp_path, monkeypatch, checkpoint=Path("checkpoint-demo.json"), max_concurrent_flows=4)
    assert "--checkpoint" in cmd
    assert cmd[cmd.index(FLAG) + 1] == "4"


def test_the_local_default_applies_when_the_flag_is_absent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOLON_LOCAL_LLM", "1")
    cmd = launch(tmp_path, monkeypatch)
    assert cmd[cmd.index(FLAG) + 1] == str(LOCAL_FLOW_CAP) == "3"


def test_an_explicit_flag_overrides_the_local_default(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("HOLON_LOCAL_LLM", "1")
    cmd = launch(tmp_path, monkeypatch, max_concurrent_flows=2)
    assert cmd[cmd.index(FLAG) + 1] == "2"


def test_the_hosted_default_applies_when_the_flag_is_absent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("HOLON_LOCAL_LLM", raising=False)
    monkeypatch.delenv("HOLON_HOSTED_FLOW_CAP", raising=False)
    cmd = launch(tmp_path, monkeypatch)
    assert cmd[cmd.index(FLAG) + 1] == str(HOSTED_FLOW_CAP) == "11"


def test_a_hosted_cap_in_the_environment_is_left_to_the_engine(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("HOLON_LOCAL_LLM", raising=False)
    monkeypatch.setenv("HOLON_HOSTED_FLOW_CAP", "6")
    assert FLAG not in launch(tmp_path, monkeypatch)


def test_the_slot_keeper_caps_agree_with_the_forwarded_caps() -> None:
    import slot_keeper_queue

    assert slot_keeper_queue.LOCAL_CAP == LOCAL_FLOW_CAP
    assert slot_keeper_queue.DEFAULT_CAP == HOSTED_FLOW_CAP


def test_the_resolver_ignores_a_falsy_local_llm_value() -> None:
    assert effective_max_concurrent_flows(None, {"HOLON_LOCAL_LLM": "0"}) == HOSTED_FLOW_CAP
    assert effective_max_concurrent_flows(None, {"HOLON_LOCAL_LLM": "true"}) == LOCAL_FLOW_CAP


def test_the_command_line_flag_reaches_run_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        seen.update(kwargs)
        return 2

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(intent), FLAG, "3", "--dry-run"])
    with pytest.raises(SystemExit):
        run_holon_flow.main()
    assert seen["max_concurrent_flows"] == 3
