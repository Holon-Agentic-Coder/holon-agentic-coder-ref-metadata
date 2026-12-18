import re
from pathlib import Path

import pytest

SKILLS = Path(__file__).resolve().parents[1] / ".agents" / "skills"
SCRIPT_WRITES_TIME = re.compile(r"datetime\.now|utcnow|strftime|stamp\.py|timestamp")
DOC_WRITES_TIME = re.compile(r"timestamp|date -u|stamp\.py", re.IGNORECASE)
RULE_LINE = re.compile(r"Clock-read UTC timestamps only.*stamp\.py.*rules\.md")


def timestamp_writing_skills() -> list[Path]:
    found = []
    for skill_md in sorted(SKILLS.glob("*/SKILL.md")):
        scripts = sorted(skill_md.parent.glob("scripts/*.py"))
        if DOC_WRITES_TIME.search(skill_md.read_text()) or any(
            SCRIPT_WRITES_TIME.search(script.read_text()) for script in scripts
        ):
            found.append(skill_md)
    return found


def test_timestamp_writing_skills_are_derived_not_empty() -> None:
    names = {path.parent.name for path in timestamp_writing_skills()}
    assert {"post_pr_merge", "holon_flow", "ecosystem_audit", "prioritise_issues"} <= names


@pytest.mark.parametrize("skill_md", timestamp_writing_skills(), ids=lambda p: p.parent.name)
def test_every_timestamp_writing_skill_states_the_clock_read_rule(skill_md: Path) -> None:
    assert RULE_LINE.search(skill_md.read_text().replace("\n", " ")), skill_md
