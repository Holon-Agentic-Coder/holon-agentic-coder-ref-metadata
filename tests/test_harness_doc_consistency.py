import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
AGENTS_DIR = ROOT / ".agents"

FORBIDDEN_SWITCH_PATTERNS = (
    re.compile(r"\bor\s+switch\s+runner\b", re.IGNORECASE),
    re.compile(r"\bautomatically\s+switch\s+`?--agent\b", re.IGNORECASE),
    re.compile(r"--agent\s+<new_agent>"),
)

CANONICAL_FALLBACK_CONSUMERS = (
    ".agents/instructions.md",
    ".agents/workflows.md",
    ".agents/coordination.md",
    ".agents/subagents.md",
    ".agents/model-tiers.md",
    ".agents/skills/holon_flow/SKILL.md",
    ".agents/skills/pr_review_loop/SKILL.md",
    ".agents/skills/pr_review_loop/FLOW_PR_DRIVER.md",
    ".agents/skills/run_247/SKILL.md",
)


def _doc_files() -> list[Path]:
    return sorted([*AGENTS_DIR.glob("*.md"), *(AGENTS_DIR / "skills").rglob("*.md")])


def _normalised(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def test_no_harness_doc_instructs_automatic_cross_runner_switching() -> None:
    hits = [
        f"{path.relative_to(ROOT).as_posix()}: {pattern.pattern}"
        for path in _doc_files()
        for pattern in FORBIDDEN_SWITCH_PATTERNS
        if pattern.search(_normalised(path))
    ]
    assert hits == []


def test_default_runner_is_consistent_across_agents_flow_and_skill() -> None:
    agents = _normalised(ROOT / "AGENTS.md")
    flow = _normalised(AGENTS_DIR / "holon-flow.md")
    skill = _normalised(AGENTS_DIR / "skills" / "holon_flow" / "SKILL.md")
    assert "use `antigravity-agent`" in agents
    assert "Default runner & coding model**: `antigravity-agent`" in flow
    assert "Default agent: `antigravity-agent` (or `claude-agent`)" not in skill
    assert "Default agent: `antigravity-agent`" in skill


def test_fallback_consumers_link_to_canonical_holon_flow_doc() -> None:
    missing = [rel for rel in CANONICAL_FALLBACK_CONSUMERS if "holon-flow.md" not in _normalised(ROOT / rel)]
    assert missing == []


def test_file_size_limits_are_canonical_in_engineering_rules_and_linked_from_rules() -> None:
    eng = _normalised(AGENTS_DIR / "engineering-rules.md")
    rules = _normalised(AGENTS_DIR / "rules.md")
    assert "200-line decomposition guideline" in eng
    assert "holon-config/hygiene/module_budgets.json" in eng
    assert "check_code_shape.py" in eng
    assert "<= 350" in eng and "<= 900" in eng
    assert "1,000 lines" in eng
    assert "engineering-rules.md" in rules


def _fenced_commands(path: Path) -> list[tuple[int, str]]:
    """Lines inside fenced blocks that start with a bare python command."""
    commands: list[tuple[int, str]] = []
    fence = ""
    for lineno, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        stripped = line.strip()
        if stripped.startswith(("```", "~~~")):
            marker = stripped[:3]
            if not fence:
                fence = marker
            elif stripped.startswith(fence):
                fence = ""
            continue
        if fence and re.match(r"^python3?\s+\.agents/", stripped):
            commands.append((lineno, stripped))
    return commands


def test_no_fenced_harness_doc_runs_bare_python_on_agents_scripts() -> None:
    docs = sorted(
        [
            *AGENTS_DIR.glob("*.md"),
            *(AGENTS_DIR / "skills").glob("*/SKILL.md"),
        ]
    )
    hits = [
        f"{path.relative_to(ROOT).as_posix()}:{lineno}: {command}"
        for path in docs
        for lineno, command in _fenced_commands(path)
    ]
    assert hits == []
