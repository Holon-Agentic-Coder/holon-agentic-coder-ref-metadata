import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]*#[^)\s]+)\)")
HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$")
KNOWN_BROKEN_OUTSIDE_THIS_SLICE = frozenset(
    {
        ".agents/skills/pr_review_loop/SKILL.md -> #12-convergence-rules",
        ".agents/skills/pr_review_loop/SKILL.md -> ../../subagents.md#pi-child-sessions-and-other-cli-only-agents",
        ".agents/skills/pr_review_resolver/SKILL.md -> "
        "../pr_review_loop/SKILL.md#10-every-pass-leaves-a-file-the-next-agent-can-read-cold",
        "README.md -> AGENTS.md#-sole-change-path-the-holon-flow",
    }
)
LEDGER_POINTED_RULES = ("CF-0134", "CF-0135", "CF-0136", "CF-0137", "CF-0138", "CF-0139", "CF-0141")
SCRIPT_CHECKS = (
    "plan_branch_pick_refusal",
    "intent_branch_scope_refusal",
    "launch_advisories",
    "maintainer_only_acceptance_refusal",
    "prettier_check_refusal",
)


def _tracked_markdown() -> list[Path]:
    listing = subprocess.run(
        ["git", "ls-files", "*.md"], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()
    return [ROOT / name for name in listing if (ROOT / name).is_file()]


def _slug(heading: str) -> str:
    text = re.sub(r"[`*_]", "", heading.lower())
    text = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"[^\w\- ]", "", text)
    return text.rstrip().replace(" ", "-")


def _anchors(path: Path) -> set[str]:
    seen: dict[str, int] = {}
    anchors: set[str] = set()
    in_fence = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        match = None if in_fence else HEADING.match(line)
        if not match:
            continue
        slug = _slug(match.group(1))
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        anchors.add(slug if count == 0 else f"{slug}-{count}")
    return anchors


def _broken_links() -> list[str]:
    broken: list[str] = []
    for source in _tracked_markdown():
        in_fence = False
        for line in source.read_text(encoding="utf-8").splitlines():
            if line.lstrip().startswith("```"):
                in_fence = not in_fence
            if in_fence:
                continue
            for target in LINK.findall(line):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                name, _, fragment = target.partition("#")
                destination = (source.parent / name).resolve() if name else source
                if destination.suffix != ".md" or not destination.is_file():
                    continue
                if fragment not in _anchors(destination):
                    broken.append(f"{source.relative_to(ROOT)} -> {target}")
    return broken


def test_every_markdown_anchor_link_resolves_to_a_heading() -> None:
    assert set(_broken_links()) - KNOWN_BROKEN_OUTSIDE_THIS_SLICE == set()


def test_known_broken_list_only_holds_links_that_are_still_broken() -> None:
    assert set(_broken_links()) >= KNOWN_BROKEN_OUTSIDE_THIS_SLICE


def test_coordination_headings_are_unique() -> None:
    headings = [
        line
        for line in (ROOT / ".agents/coordination.md").read_text(encoding="utf-8").splitlines()
        if HEADING.match(line) and line.startswith("### ")
    ]
    assert len(headings) == len(set(headings))


@pytest.mark.parametrize("rule", LEDGER_POINTED_RULES)
def test_coordination_points_each_ledger_rule_at_launch_readiness(rule: str) -> None:
    text = (ROOT / ".agents/coordination.md").read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.strip().startswith(f"- {rule} ")]
    assert lines, rule
    block_start = text.index(lines[0])
    block = text[block_start : block_start + 400]
    assert any(check in block for check in SCRIPT_CHECKS)
