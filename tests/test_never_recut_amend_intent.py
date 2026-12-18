import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTION_FILES = [
    ROOT / "AGENTS.md",
    *sorted((ROOT / ".agents").glob("*.md")),
    *sorted((ROOT / ".agents" / "skills").glob("**/SKILL.md")),
]
RECUT_INSTRUCTION = re.compile(r"\b(?:re-?cut|re-?cutting)\b", re.IGNORECASE)
PROHIBITION = re.compile(
    r"never|halt|amend|wastes|throws away|orphans|splits|costs|zeroes|no flow|not |"
    r"without|replace|superseded|supersedes|\brate\b|counts?\b|credit|drafters|history|ledger|1\[",
    re.IGNORECASE,
)


def squashed(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_no_harness_instruction_tells_the_coordinator_to_recut() -> None:
    offenders = []
    for path in INSTRUCTION_FILES:
        for sentence in re.split(r"(?<=\.) ", squashed(path)):
            if RECUT_INSTRUCTION.search(sentence) and not PROHIBITION.search(sentence):
                offenders.append(f"{path.relative_to(ROOT)}: {sentence[:100]}")
    assert offenders == []


def test_agents_md_states_the_never_recut_rule() -> None:
    standing = squashed(ROOT / "AGENTS.md")
    assert "**Never re-cut; amend the intent**" in standing
    assert "--amend-intent" in standing
    assert "holon-agentic-coder#1604" in standing
    assert "PARKED" in standing or "park the flow" in standing


def test_holon_flow_documents_the_reasons_and_mechanics() -> None:
    text = squashed(ROOT / ".agents" / "holon-flow.md")
    section = text.split("## Never re-cut; amend the intent", 1)[1].split("## Flow principles", 1)[0]
    for required in (
        "doubles the effort and wastes tokens",
        "calibration history",
        "superseded-PR bookkeeping",
        "append-only ledgers",
        "1[merged without re-cut]",
        "--amend-intent",
        "--accept-resume-failure",
        "Never re-cut.",
    ):
        assert required in section


def test_instructions_link_the_principle_to_the_full_section() -> None:
    assert "holon-flow.md#never-re-cut-amend-the-intent" in squashed(ROOT / ".agents" / "instructions.md")
