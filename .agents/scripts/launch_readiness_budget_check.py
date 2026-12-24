from __future__ import annotations

import json
import re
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
BASE_FILE_OPTION = re.compile(r"(?<![\w-])--base(?![\w-])")
BASE_REF_OPTION = re.compile(r"(?<![\w-])--base-ref(?![\w-])")
DEFAULT_MAX_LINES = 350
DECLARING_FIELDS = ("module_budget_change", "goal", "description")
STALE_ENTRY = re.compile(
    r"(?:(?:remove|lower) the override of (?P<a>\S+)|override (?P<b>\S+) (?:names a missing module|"
    r"names an excluded path|is not a discovered source module|\(\d+\) is at or below))"
    r"|(?:Stale override notice|Ratchet notice): (?P<c>\S+) (?:is|shrunk) "
)


class CheckNotRun(RuntimeError):
    pass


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


def _declared_keys(intent: Mapping[str, object], overrides: set[str]) -> set[str]:
    text = "\n".join(str(intent.get(field) or "") for field in DECLARING_FIELDS)
    return {key for key in overrides if key in text}


def _apply_declared_edits(checkout: Path, declared: set[str]) -> None:
    budget_file = checkout / MODULE_BUDGETS_REL
    if not declared or not budget_file.is_file():
        return
    data = json.loads(budget_file.read_text(encoding="utf-8"))
    default_max = int(data.get("default_max_lines", DEFAULT_MAX_LINES))
    overrides = dict(data.get("overrides") or {})
    for key in declared & overrides.keys():
        module = checkout / key
        lines = len(module.read_text(encoding="utf-8").splitlines()) if module.is_file() else 0
        if lines > default_max:
            overrides[key] = lines
        else:
            del overrides[key]
    data["overrides"] = dict(sorted(overrides.items()))
    budget_file.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def _run_script(checkout: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    try:
        return subprocess.run(
            [sys.executable, CHECK_SCRIPT_REL, *arguments],
            cwd=checkout,
            capture_output=True,
            text=True,
            check=False,
            timeout=CHECK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        raise CheckNotRun(f"the script timed out after {CHECK_TIMEOUT_SECONDS}s") from None


def _no_base_arguments(checkout: Path) -> list[str]:
    asked = _run_script(checkout, "--help")
    if asked.returncode != 0:
        raise CheckNotRun(f"--help exited {asked.returncode}: {_last_line(asked.stdout + asked.stderr)}")
    if BASE_FILE_OPTION.search(asked.stdout):
        return ["--base", "none"]
    if BASE_REF_OPTION.search(asked.stdout):
        # why: this interface compares against a base only when asked, so asking for no base takes no argument
        return []
    raise CheckNotRun("unknown interface: --help lists neither --base nor --base-ref")


def _last_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    return lines[-1] if lines else "no output"


def _run_check_on_base(repo_dir: Path, declared: frozenset[str] = frozenset()) -> tuple[int, str]:
    with tempfile.TemporaryDirectory(prefix="launch-budget-") as tmp:
        checkout = Path(tmp) / "base"
        added = subprocess.run(
            ["git", "-C", str(repo_dir), "worktree", "add", "--detach", str(checkout), BASE_REF],
            capture_output=True,
            text=True,
            check=False,
            env=without_guard(),
        )
        try:
            if added.returncode != 0:
                raise CheckNotRun(f"cannot check out {BASE_REF}: {_last_line(added.stderr)}")
            if not (checkout / CHECK_SCRIPT_REL).is_file():
                raise CheckNotRun(f"{CHECK_SCRIPT_REL} is not on {BASE_REF}")
            arguments = _no_base_arguments(checkout)
            _apply_declared_edits(checkout, set(declared))
            done = _run_script(checkout, *arguments)
            output = (done.stdout + done.stderr).strip()
            if done.returncode not in (0, 1) or "Traceback (most recent call last)" in output:
                raise CheckNotRun(f"the script exited {done.returncode}: {_last_line(output)}")
            return done.returncode, output
        finally:
            subprocess.run(
                ["git", "-C", str(repo_dir), "worktree", "remove", "--force", str(checkout)],
                check=False,
                capture_output=True,
                env=without_guard(),
            )


def _remaining_stale_keys(output: str) -> list[str]:
    matches = STALE_ENTRY.finditer(output)
    return sorted({match.group("a") or match.group("b") or match.group("c") for match in matches})


def _summary(output: str, keys: list[str]) -> str:
    lines = [line for line in output.splitlines() if line.strip()]
    flagged = [line for line in lines if not keys or "::notice::" not in line or any(key in line for key in keys)]
    shown = "\n  ".join(flagged[:OUTPUT_LINE_LIMIT])
    more = f"\n  ... {len(flagged) - OUTPUT_LINE_LIMIT} more line(s)" if len(flagged) > OUTPUT_LINE_LIMIT else ""
    return f"{shown}{more}"


def live_budget_check_refusal(intent: Mapping[str, object] | None, repo_dir: Path | None) -> str | None:
    if intent is None or repo_dir is None or git_stdout(repo_dir, "rev-parse", "--verify", BASE_REF) is None:
        return None
    overrides = _base_overrides(repo_dir)
    if overrides is None:
        return None
    triggers = _triggering_paths(intent, overrides)
    if not triggers:
        return None
    names_budget_file = MODULE_BUDGETS_REL.as_posix() in triggers
    declared = _declared_keys(intent, overrides) if names_budget_file else set()
    try:
        code, output = _run_check_on_base(repo_dir, frozenset(declared))
    except CheckNotRun as reason:
        return (
            f"Refused (live-budget-check): check could not run on {BASE_REF} for scope touching "
            f"{', '.join(triggers)}: {reason}. This is not a budget violation; fix the check and rerun."
        )
    remaining = _remaining_stale_keys(output) if names_budget_file else []
    if code == 0 and not remaining:
        return None
    detail = f"remaining entries not in the intent: {', '.join(remaining)}" if remaining else "check failed"
    return (
        f"Refused (live-budget-check): {CHECK_SCRIPT_REL} flags entries on {BASE_REF} for scope touching "
        f"{', '.join(triggers)} ({detail}):\n  {_summary(output, remaining)}\n"
        "Name each remaining key in the intent goal or module_budget_change (widen the intent), "
        "or file the prune card first. A scoped file already over its limit on main blocks launch-check until "
        "hac#1699 is fixed."
    )
