from __future__ import annotations

import json
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

TARGETED_TEST_FLAGS = ("--targeted-execute-tests", "--targeted-review-tests")
TARGETED_TEST_ARGUMENTS = " ".join(TARGETED_TEST_FLAGS)

NO_FULL_SUITE_CONSTRAINT = (
    "The plan and every step name only the test files the change affects; no step runs the complete unit test task, "
    "because CI on the pull request runs it."
)


def targeted_test_flags(log: Callable[[str], None]) -> list[str]:
    log(f"No flow runs the full test suite: passing {' '.join(TARGETED_TEST_FLAGS)} to holon flow.")
    return list(TARGETED_TEST_FLAGS)


def full_suite_constraint_refusal(intent: Mapping[str, object]) -> str | None:
    constraints = intent.get("constraints")
    items = [constraints] if isinstance(constraints, str) else constraints if isinstance(constraints, list) else []
    expected = " ".join(NO_FULL_SUITE_CONSTRAINT.split())
    if any(isinstance(item, str) and expected in " ".join(item.split()) for item in items):
        return None
    return f'The intent "constraints" must carry this sentence word for word: "{NO_FULL_SUITE_CONSTRAINT}"'


def keeper_constraint_hold(issue: str, resuming: bool, intent_path: Path) -> str | None:
    if full_suite_constraint_refusal(json.loads(intent_path.read_text(encoding="utf-8"))) is None:
        return None
    if not resuming:
        return "check:no-full-suite-constraint-missing"
    print(f"{issue}: resuming an intent without the test constraint", file=sys.stderr)
    return None
