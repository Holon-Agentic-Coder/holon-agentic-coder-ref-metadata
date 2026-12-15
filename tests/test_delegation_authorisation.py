from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULE = "Skill-named delegation is authorization"
OLD_INLINE_SANCTION = "If the probe fails (exit 1), or the harness cannot pick a model per subagent, run inline"


def test_the_delegation_authorisation_rule_is_stated_in_every_governing_doc() -> None:
    docs = {
        "AGENTS.md": (ROOT / "AGENTS.md").read_text(encoding="utf-8"),
        ".agents/instructions.md": (ROOT / ".agents/instructions.md").read_text(encoding="utf-8"),
        ".agents/model-tiers.md": (ROOT / ".agents/model-tiers.md").read_text(encoding="utf-8"),
    }
    assert [name for name, text in docs.items() if RULE.lower() not in text.lower()] == []


def test_model_tiers_requires_the_dedicated_subagent_when_the_probe_cannot_rank() -> None:
    text = " ".join((ROOT / ".agents" / "model-tiers.md").read_text(encoding="utf-8").split())
    assert "the child inherits the active model" in text


def test_the_inline_on_probe_failure_sanction_is_gone() -> None:
    text = " ".join((ROOT / ".agents" / "model-tiers.md").read_text(encoding="utf-8").split())
    assert OLD_INLINE_SANCTION not in text
