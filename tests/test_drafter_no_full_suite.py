import argparse
import re
from pathlib import Path

import launch_readiness_checks as checks

ROOT = Path(__file__).resolve().parent.parent
INSTRUCTION_FILES = [
    *sorted((ROOT / ".agents").glob("*.md")),
    *sorted((ROOT / ".agents" / "skills").glob("**/SKILL.md")),
]
OPT_IN_CONTEXT = re.compile(
    r"opt-in|opts? back in|`--full-suite`|HOLON_LAUNCH_FULL_SUITE|never run|never runs|only required|retired",
    re.IGNORECASE,
)
DRAFTER_SUITE_ORDER = re.compile(
    r"(drafter|prototype)[^\n]{0,80}\b(must|runs?|run)\b[^\n]{0,60}suite_lock", re.IGNORECASE
)

BUILD_PROTOTYPE_ORDER = re.compile(
    r"(drafter|brief)[^\n]{0,120}\b(build|builds|create|creates|write|writes|save|saves|make)\b[^\n]{0,40}"
    r"(prototype|proto-)",
    re.IGNORECASE,
)
PROTOTYPE_NEGATION = re.compile(r"never|no prototype|not |opt-in|--prototype", re.IGNORECASE)


def namespace(**overrides: object) -> argparse.Namespace:
    return argparse.Namespace(**{"static_only": False, "full_suite": False, "prototype": None, **overrides})


def test_launch_readiness_defaults_to_static_only() -> None:
    assert checks.is_static_only(namespace(), {}) is True


def test_full_suite_is_an_explicit_opt_in() -> None:
    assert checks.is_static_only(namespace(full_suite=True), {}) is False
    assert checks.is_static_only(namespace(), {checks.FULL_SUITE_ENV: "1"}) is False
    assert checks.is_static_only(namespace(prototype=Path("p.patch")), {}) is False


def test_the_default_issue_checks_never_require_a_full_suite_record(tmp_path: Path) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text('{"slug": "s", "goal": "g", "scope": [], "acceptance_criteria": []}', encoding="utf-8")
    default_names = checks.issue_checks_for(static_only=True)
    assert "full-suite" not in default_names
    assert "full-suite" in checks.issue_checks_for(static_only=False)


def test_the_wrapper_launch_check_skips_the_full_suite_record_unless_opted_in(monkeypatch) -> None:
    import run_holon_flow

    monkeypatch.delenv("HOLON_LAUNCH_FULL_SUITE", raising=False)
    assert run_holon_flow._full_suite_opted_in() is False
    monkeypatch.setenv("HOLON_LAUNCH_FULL_SUITE", "1")
    assert run_holon_flow._full_suite_opted_in() is True


def test_harness_instructions_never_tell_drafters_to_run_the_full_suite() -> None:
    offenders = []
    for path in INSTRUCTION_FILES:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if DRAFTER_SUITE_ORDER.search(line) and not OPT_IN_CONTEXT.search(line):
                offenders.append(f"{path.relative_to(ROOT)}:{number}")
    assert offenders == []
    standing = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "Drafters never run the target's full test suite" in standing


def test_harness_instructions_never_tell_drafters_to_build_a_prototype() -> None:
    offenders = []
    for path in [*INSTRUCTION_FILES, ROOT / "AGENTS.md"]:
        for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
            if BUILD_PROTOTYPE_ORDER.search(line) and not PROTOTYPE_NEGATION.search(line):
                offenders.append(f"{path.relative_to(ROOT)}:{number}")
    assert offenders == []
    standing = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "never a prototype worktree, `proto-*` branch or prototype patch" in standing


def test_the_bad_instruction_pattern_matches_a_prototype_order() -> None:
    assert BUILD_PROTOTYPE_ORDER.search("The drafter builds a prototype worktree first.")
    assert BUILD_PROTOTYPE_ORDER.search("Brief: save the prototype diff as todo/prototype-x.patch")


def test_launch_readiness_looks_for_no_prototype_patch_by_default() -> None:
    import launch_readiness

    assert launch_readiness.prototype_path("slug") is None
    assert launch_readiness.prototype_path("slug", Path("p.patch")) == Path("p.patch")
