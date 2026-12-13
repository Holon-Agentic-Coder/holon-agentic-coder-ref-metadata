import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / ".agents" / "scripts"
FLOW_SCRIPTS = ROOT / ".agents" / "skills" / "holon_flow" / "scripts"
for _path in (SCRIPTS, FLOW_SCRIPTS):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import check_coding_model  # noqa: E402
import flow_fallback  # noqa: E402


def test_real_harness_matches_agents_default_coding_model_rule() -> None:
    assert check_coding_model.tree_problems(ROOT) == []


def test_mismatched_fallback_ladder_is_reported(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "AGENTS.md").write_text(
        "- **Default Holon coding model**: use `antigravity-agent` with `gemini-4-neon` then `gemini-4-argon`.\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(flow_fallback, "ANTIGRAVITY_HARD_RULE_LADDER", ("gemini-4-neon",))
    problems = check_coding_model.tree_problems(tmp_path)
    assert any("ANTIGRAVITY_HARD_RULE_LADDER" in p for p in problems)


def test_check_launch_model_refuses_off_ladder_model_and_unexpected_runner() -> None:
    ladder = ("gemini-4-neon", "gemini-4-argon")
    assert (
        check_coding_model.check_launch_model(
            "antigravity-agent", "gemini-4-neon", expected_runner="antigravity-agent", ladder=ladder
        )
        is None
    )
    assert (
        check_coding_model.check_launch_model(
            "antigravity-agent", "gemini-4-argon-medium", expected_runner="antigravity-agent", ladder=ladder
        )
        is None
    )
    off = check_coding_model.check_launch_model(
        "antigravity-agent", "other-model", expected_runner="antigravity-agent", ladder=ladder
    )
    assert off is not None and "not on the antigravity-agent ladder" in off
    other = check_coding_model.check_launch_model(
        "claude-agent", "claude-opus-5-5", expected_runner="antigravity-agent", ladder=ladder
    )
    assert other is not None and "not default runner" in other
