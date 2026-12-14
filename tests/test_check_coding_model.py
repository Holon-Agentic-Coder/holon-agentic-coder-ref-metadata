from pathlib import Path

import check_coding_model
import flow_fallback
import pytest

ROOT = Path(__file__).resolve().parent.parent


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


def test_tier_compliance_rejects_bad_skill_tier_and_fixed_subagent_model_env(tmp_path: Path) -> None:
    assert check_coding_model.tier_compliance_problems(ROOT) == []
    skill = tmp_path / ".agents" / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("> [!NOTE] **Model tier: haiku.**\n", encoding="utf-8")
    settings = tmp_path / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text('{"env": {"CLAUDE_CODE_SUBAGENT_MODEL": "claude-haiku-4-5"}}\n', encoding="utf-8")
    problems = check_coding_model.tier_compliance_problems(tmp_path)
    assert any("invalid Model tier 'haiku'" in p for p in problems)
    assert any("CLAUDE_CODE_SUBAGENT_MODEL" in p for p in problems)
