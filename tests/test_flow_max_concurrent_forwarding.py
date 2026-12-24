import json
import sys
from pathlib import Path

import pytest
import run_holon_flow
import slot_keeper_queue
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
    monkeypatch.setenv("HOLON_FLOW_CAP", "6")
    cmd = launch(tmp_path, monkeypatch, max_concurrent_flows=11)
    assert cmd[cmd.index(FLAG) + 1] == "11"


def test_the_flag_is_forwarded_on_a_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmd = launch(tmp_path, monkeypatch, checkpoint=Path("checkpoint-demo.json"), max_concurrent_flows=4)
    assert "--checkpoint" in cmd
    assert cmd[cmd.index(FLAG) + 1] == "4"


@pytest.mark.parametrize("local_llm", ["0", "1"])
def test_local_and_hosted_runs_get_the_same_slot_count(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, local_llm: str
) -> None:
    monkeypatch.delenv("HOLON_FLOW_CAP", raising=False)
    monkeypatch.setenv("HOLON_LOCAL_LLM", local_llm)
    cmd = launch(tmp_path, monkeypatch)
    assert cmd[cmd.index(FLAG) + 1] == str(slot_keeper_queue.DEFAULT_CAP) == "8"


@pytest.mark.parametrize("ordered", ["6", "11", "14"])
def test_an_ordered_cap_in_the_environment_is_forwarded(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ordered: str
) -> None:
    monkeypatch.setenv("HOLON_FLOW_CAP", ordered)
    cmd = launch(tmp_path, monkeypatch)
    assert cmd[cmd.index(FLAG) + 1] == ordered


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
