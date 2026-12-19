import json
import sys
from pathlib import Path

import pytest
import run_holon_flow
from test_flow_amend_intent_forwarding import stub_launch

FLAG = "--max-review-iterations"


def launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    checkpoint: Path | None = None,
    max_review_iterations: int | None = None,
) -> list[str]:
    intent_path, cmds, _ = stub_launch(tmp_path, monkeypatch)
    code = run_holon_flow.run_flow(
        intent_path,
        tmp_path,
        "claude-agent",
        "claude-opus-5-5",
        checkpoint=checkpoint,
        max_review_iterations=max_review_iterations,
    )
    assert code == 0
    return cmds[0]


def test_the_flag_is_forwarded_when_set(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmd = launch(tmp_path, monkeypatch, max_review_iterations=40)
    assert cmd[cmd.index(FLAG) + 1] == "40"


def test_the_flag_is_forwarded_on_a_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cmd = launch(tmp_path, monkeypatch, checkpoint=Path("checkpoint-demo.json"), max_review_iterations=30)
    assert "--checkpoint" in cmd
    assert cmd[cmd.index(FLAG) + 1] == "30"


def test_the_flag_is_omitted_when_unset(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert FLAG not in launch(tmp_path, monkeypatch)


def run_main(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str) -> dict[str, object]:
    seen: dict[str, object] = {}

    def fake_run_flow(**kwargs: object) -> int:
        seen.update(kwargs)
        return 2

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}))
    monkeypatch.setattr(run_holon_flow, "run_flow", fake_run_flow)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(intent), FLAG, value, "--dry-run"])
    with pytest.raises(SystemExit) as excinfo:
        run_holon_flow.main()
    seen["exit_code"] = excinfo.value.code
    return seen


def test_the_command_line_flag_reaches_run_flow(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert run_main(tmp_path, monkeypatch, "7")["max_review_iterations"] == 7


@pytest.mark.parametrize("value", ["0", "-3", "abc"])
def test_a_value_below_one_is_rejected(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    seen = run_main(tmp_path, monkeypatch, value)
    assert seen["exit_code"] == 2
    assert "max_review_iterations" not in seen
