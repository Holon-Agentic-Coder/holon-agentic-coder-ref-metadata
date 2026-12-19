from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from collections.abc import Mapping
from pathlib import Path

from harness_shell import git_stdout, without_guard
from launch_readiness_hygiene import MODULE_BUDGETS_REL
from launch_readiness_paths import clean_path, intent_files

BASE_REF = "origin/main"
CHECK_SCRIPT_REL = "scripts/check_module_budgets.py"
CHECK_TIMEOUT_SECONDS = 60
OUTPUT_LINE_LIMIT = 20


def _base_overrides(repo_dir: Path) -> set[str] | None:
    text = git_stdout(repo_dir, "show", f"{BASE_REF}:{MODULE_BUDGETS_REL.as_posix()}")
    if text is None:
        return None
    try:
        return {str(key) for key in (json.loads(text).get("overrides") or {})}
    except (ValueError, AttributeError):
        return None


def _triggering_paths(intent: Mapping[str, object], overrides: set[str]) -> list[str]:
    scoped = {clean_path(path) for path in intent_files(dict(intent))}
    named_budget_file = MODULE_BUDGETS_REL.as_posix() in scoped
    return (
        sorted(scoped & overrides)
        if not named_budget_file
        else sorted({MODULE_BUDGETS_REL.as_posix(), *scoped & overrides})
    )


def _run_check_on_base(repo_dir: Path) -> tuple[int, str] | None:
    with tempfile.TemporaryDirectory(prefix="launch-budget-") as tmp:
        checkout = Path(tmp) / "base"
        added = subprocess.run(
            ["git", "-C", str(repo_dir), "worktree", "add", "--detach", str(checkout), BASE_REF],
            capture_output=True,
            text=True,
            check=False,
            env=without_guard(),
        )
        if added.returncode != 0 or not (checkout / CHECK_SCRIPT_REL).is_file():
            subprocess.run(
                ["git", "-C", str(repo_dir), "worktree", "remove", "--force", str(checkout)],
                check=False,
                capture_output=True,
                env=without_guard(),
            )
            return None
        try:
            done = subprocess.run(
                [sys.executable, CHECK_SCRIPT_REL, "--base", "none"],
                cwd=checkout,
                capture_output=True,
                text=True,
                check=False,
                timeout=CHECK_TIMEOUT_SECONDS,
            )
            return done.returncode, (done.stdout + done.stderr).strip()
        except subprocess.TimeoutExpired:
            return 1, f"check timed out after {CHECK_TIMEOUT_SECONDS}s"
        finally:
            subprocess.run(
                ["git", "-C", str(repo_dir), "worktree", "remove", "--force", str(checkout)],
                check=False,
                capture_output=True,
                env=without_guard(),
            )


def live_budget_check_refusal(intent: Mapping[str, object] | None, repo_dir: Path | None) -> str | None:
    if intent is None or repo_dir is None or git_stdout(repo_dir, "rev-parse", "--verify", BASE_REF) is None:
        return None
    overrides = _base_overrides(repo_dir)
    if overrides is None:
        return None
    triggers = _triggering_paths(intent, overrides)
    if not triggers:
        return None
    outcome = _run_check_on_base(repo_dir)
    if outcome is None or outcome[0] == 0:
        return None
    lines = [line for line in outcome[1].splitlines() if line.strip()]
    shown = "\n  ".join(lines[:OUTPUT_LINE_LIMIT])
    more = f"\n  ... {len(lines) - OUTPUT_LINE_LIMIT} more line(s)" if len(lines) > OUTPUT_LINE_LIMIT else ""
    return (
        f"Refused (live-budget-check): {CHECK_SCRIPT_REL} fails on {BASE_REF} for scope touching "
        f"{', '.join(triggers)}:\n  {shown}{more}\n"
        "The remaining stale, orphaned or over-limit entries must be handled first: widen the intent to cover them, "
        "or file the prune card first. A scoped file already over its limit on main blocks launch-check until "
        "hac#1699 is fixed."
    )
