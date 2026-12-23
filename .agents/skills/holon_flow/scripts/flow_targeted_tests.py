from __future__ import annotations

import contextlib
import json
from collections.abc import Callable
from pathlib import Path

TARGETED_TEST_FLAGS = {
    "targeted_execute_tests": "--targeted-execute-tests",
    "targeted_review_tests": "--targeted-review-tests",
}


def stored_targeted_flags(checkpoint: object) -> list[str]:
    context = checkpoint.get("context") if isinstance(checkpoint, dict) else None
    if not isinstance(context, dict):
        return []
    return [flag for key, flag in TARGETED_TEST_FLAGS.items() if context.get(key) is True]


def targeted_test_flags(
    execute: bool, review: bool, resume_checkpoint: Path | None, log: Callable[[str], None]
) -> list[str]:
    checkpoint: object = None
    if resume_checkpoint is not None:
        with contextlib.suppress(OSError, ValueError):
            checkpoint = json.loads(resume_checkpoint.read_text(encoding="utf-8"))
    requested = [flag for flag, given in zip(TARGETED_TEST_FLAGS.values(), (execute, review), strict=True) if given]
    stored = stored_targeted_flags(checkpoint)
    inherited = [flag for flag in stored if flag not in requested]
    if inherited:
        log(f"Keeping the test mode the checkpoint records: {' '.join(inherited)}")
    return [flag for flag in TARGETED_TEST_FLAGS.values() if flag in requested or flag in stored]
