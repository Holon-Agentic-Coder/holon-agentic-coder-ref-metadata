import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTION_FILES = [
    ROOT / "AGENTS.md",
    *sorted((ROOT / ".agents").glob("*.md")),
    *sorted((ROOT / ".agents" / "skills").glob("**/SKILL.md")),
]
RECUT_FOR_OMISSION = re.compile(r"re-?cut|re-?scope", re.IGNORECASE)
OMISSION = re.compile(r"omission|missing from scope", re.IGNORECASE)
RESTRICTION = re.compile(r"never|only|not |PARKED|resum", re.IGNORECASE)


def test_harness_instructions_never_tell_the_coordinator_to_recut_for_a_scope_omission() -> None:
    offenders = []
    for path in INSTRUCTION_FILES:
        text = " ".join(path.read_text(encoding="utf-8").split())
        for sentence in re.split(r"(?<=[.;]) ", text):
            if RECUT_FOR_OMISSION.search(sentence) and OMISSION.search(sentence) and not RESTRICTION.search(sentence):
                offenders.append(f"{path.relative_to(ROOT)}: {sentence[:80]}")
    assert offenders == []


def test_agents_md_states_the_recut_only_for_a_wrong_intent_rule() -> None:
    standing = " ".join((ROOT / "AGENTS.md").read_text(encoding="utf-8").split())
    assert "Re-cut only for a wrong intent" in standing
    assert "PARKED" in standing
    assert "holon-agentic-coder#1514" in standing
