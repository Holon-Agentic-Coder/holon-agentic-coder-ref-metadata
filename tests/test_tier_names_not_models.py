import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIRECTORY = ROOT / ".agents"
VERSION = r"\d(?:[a-z0-9-]|\.\d)*"
CONCRETE_MODEL_ID = re.compile(rf"\b(?:claude-(?:fable|opus|sonnet|haiku)-{VERSION}|gemini-(?:{VERSION}|pro[a-z-]*))")
# why: these spots show what a flow's own output looks like (a status column, a calibration path), not a model to use
ALLOWED_EXAMPLES = {
    ("skills/bean_progress/SKILL.md", "claude-fable-5-2"),
    ("skills/bean_progress/SKILL.md", "gemini-4-neon"),
    ("skills/holon_flow/SKILL.md", "gemini-3.8-flash-medium"),
}


def harness_docs(directory: Path) -> list[Path]:
    return sorted(path for path in directory.rglob("*.md") if "ledger" not in path.relative_to(directory).parts)


def concrete_model_ids(directory: Path) -> list[str]:
    found = []
    for path in harness_docs(directory):
        relative = path.relative_to(directory).as_posix()
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            found += [
                f"{relative}:{number}: {model}"
                for model in CONCRETE_MODEL_ID.findall(line)
                if (relative, model) not in ALLOWED_EXAMPLES
            ]
    return found


def test_harness_docs_and_skills_name_tiers_never_models() -> None:
    assert concrete_model_ids(AGENTS_DIRECTORY) == []


def test_a_concrete_claude_or_gemini_id_in_a_doc_is_reported(tmp_path: Path) -> None:
    (tmp_path / "skills" / "x").mkdir(parents=True)
    (tmp_path / "skills" / "x" / "SKILL.md").write_text("step down `claude-opus-5-5` then `gemini-4-argon`\n")
    (tmp_path / "notes.md").write_text("launch with gemini-pro-orchestrator, then claude-sonnet-4-6.\n")
    assert concrete_model_ids(tmp_path) == [
        "notes.md:1: gemini-pro-orchestrator",
        "notes.md:1: claude-sonnet-4-6",
        "skills/x/SKILL.md:1: claude-opus-5-5",
        "skills/x/SKILL.md:1: gemini-4-argon",
    ]


def test_tier_words_size_markers_and_ledgers_are_not_reported(tmp_path: Path) -> None:
    (tmp_path / "ledger").mkdir()
    (tmp_path / "ledger" / "rows.md").write_text("claude-haiku-4-5\n")
    (tmp_path / "tiers.md").write_text("top -> middle -> lowest; markers `haiku`, `opus`, `fable`; claude-agent\n")
    assert concrete_model_ids(tmp_path) == []


def test_an_allowed_example_passes_only_in_its_own_file(tmp_path: Path) -> None:
    (tmp_path / "skills" / "bean_progress").mkdir(parents=True)
    (tmp_path / "skills" / "bean_progress" / "SKILL.md").write_text("| Model | `claude-fable-5-2` |\n")
    (tmp_path / "subagents.md").write_text("use `claude-fable-5-2`\n")
    assert concrete_model_ids(tmp_path) == ["subagents.md:1: claude-fable-5-2"]
