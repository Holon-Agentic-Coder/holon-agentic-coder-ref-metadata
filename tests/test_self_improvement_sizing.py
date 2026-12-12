from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PHRASES = ("at most 2 turns", "large increments", "at most 3 files per slice")
FILES = ("AGENTS.md", ".agents/self-improvement-audit.md", ".agents/coordination.md")


def test_the_sizing_rule_is_stated_in_all_three_places() -> None:
    missing = [
        (name, phrase)
        for name in FILES
        for phrase in PHRASES
        if phrase not in " ".join((ROOT / name).read_text().split())
    ]
    assert missing == []
