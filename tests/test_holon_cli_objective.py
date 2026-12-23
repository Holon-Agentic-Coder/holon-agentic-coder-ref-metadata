import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WRAPPER = ROOT / ".agents" / "skills" / "holon_flow" / "scripts" / "run_holon_flow.py"
HOLON_FLOW_DOC = ROOT / ".agents" / "holon-flow.md"
AGENTS = ROOT / "AGENTS.md"
EPIC = "holon-agentic-coder-ref-metadata#353"
GAP_ISSUES = tuple(
    f"holon-agentic-coder#{number}" for number in (1441, 1442, 1443, 1444, 1446, 1448, 1450, 1452, 1454, 1456)
)
FROZEN_WRAPPER_FLAGS = frozenset(
    {
        "--accept-resume-failure",
        "--agent",
        "--allow-overlap",
        "--amend-intent",
        "--attach",
        "--checkpoint",
        "--confirm-adopt-plan",
        "--detach",
        "--dry-run",
        "--exclusive-host-slot",
        "--foreground",
        "--from-stage",
        "--issue",
        "--json",
        "--lines",
        "--max-concurrent-flows",
        "--list",
        "--main-red-fix",
        "--max-review-iterations",
        "--model",
        "--no-fallback",
        "--no-follow",
        "--no-wait-on-overlap",
        "--overlap-poll-seconds",
        "--repairs-base",
        "--retire-plan",
        "--skip-preflight",
        "--skip-review",
        "--stop",
        "--supersedes",
        "--targeted-execute-tests",
        "--targeted-review-tests",
        "--target-worktree",
        "--transient-retry-cap",
        "--wait",
    }
)
FLAG_DEFINITION = re.compile(r'add_argument\(\s*"(--[a-z-]+)"')


def test_the_wrapper_gains_no_new_flag() -> None:
    defined = set(FLAG_DEFINITION.findall(WRAPPER.read_text(encoding="utf-8")))
    assert defined - FROZEN_WRAPPER_FLAGS == set()


def test_agents_md_states_the_objective_the_interim_rule_and_the_epic() -> None:
    text = " ".join(AGENTS.read_text(encoding="utf-8").split())
    assert "**Holon CLI is the sole flow entry point**" in text
    assert EPIC in text and "Interim rule" in text and "Never add a new wrapper-only capability" in text


def test_every_wrapper_only_capability_maps_to_an_open_holon_issue() -> None:
    text = HOLON_FLOW_DOC.read_text(encoding="utf-8")
    assert EPIC in text
    assert [issue for issue in GAP_ISSUES if issue not in text] == []
