from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RULE = "Report waiting maintainer decisions with a recommendation"


def test_the_waiting_maintainer_decisions_rule_is_stated_in_every_governing_doc() -> None:
    docs = {
        "AGENTS.md": (ROOT / "AGENTS.md").read_text(encoding="utf-8"),
        ".agents/instructions.md": (ROOT / ".agents/instructions.md").read_text(encoding="utf-8"),
        ".agents/coordination.md": (ROOT / ".agents/coordination.md").read_text(encoding="utf-8"),
    }
    missing = [
        name for name, text in docs.items() if RULE.lower() not in " ".join(text.split()).lower()
    ]
    assert missing == []


def test_coordination_requires_live_state_and_recommendation() -> None:
    text = " ".join((ROOT / ".agents" / "coordination.md").read_text(encoding="utf-8").split()).lower()
    assert "waiting on you" in text
    assert "recommendation" in text
    assert "never echo waiting items from memory" in text
