#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable, Collection, Sequence
from datetime import datetime
from pathlib import Path
from typing import cast

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_audit_log  # noqa: E402
import check_beans  # noqa: E402
import check_code_shape  # noqa: E402
import check_failure_ledger  # noqa: E402
import check_hac_home  # noqa: E402
import check_self_explaining  # noqa: E402
import invariant_registry  # noqa: E402
import timestamps  # noqa: E402
from timestamps import BeanEntry, LineTimes  # noqa: E402

LEDGER_PATH = ".agents/ledger/coordinator-failures.jsonl"
AUDITS_PATH = ".beans/self-improvement-audits.md"
REGISTRY_PATH = ".agents/invariants.yml"
BEAN_NUMBER = re.compile(r"-(\d{4})--")


def git_output(repo: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True)


def staged_paths(repo: Path) -> list[str]:
    listing = git_output(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMRD")
    return [line for line in listing.stdout.splitlines() if line]


def staged_blob(repo: Path, path: str) -> str | None:
    shown = git_output(repo, "show", f":{path}")
    return shown.stdout if shown.returncode == 0 else None


def head_blob(repo: Path, path: str) -> str | None:
    shown = git_output(repo, "show", f"HEAD:{path}")
    return shown.stdout if shown.returncode == 0 else None


def indexed_paths(repo: Path, prefix: str) -> list[str]:
    listing = git_output(repo, "ls-files", "--cached", "--", prefix)
    return [line for line in listing.stdout.splitlines() if line]


def line_times_for_staged(repo: Path, path: str, text: str, now: datetime) -> LineTimes | None:
    if head_blob(repo, path) == text:
        return None
    count = len(text.splitlines())
    introduced = now if head_blob(repo, path) is None else None
    return {"times": [now] * count, "introduced": introduced}


def changed_bean_names(repo: Path) -> set[str]:
    listing = git_output(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "--", ".beans")
    return {Path(line).name for line in listing.stdout.splitlines() if line}


def staged_bean_entries(repo: Path, now: datetime, changed: Collection[str]) -> list[BeanEntry]:
    entries = []
    for path in indexed_paths(repo, ".beans"):
        name = Path(path).name
        if not name.startswith(check_beans.PREFIX):
            continue
        # why: commit refuses unmerged paths before its hooks run, so every indexed bean has a stage-0 blob
        text = cast(str, staged_blob(repo, path))
        line_times = line_times_for_staged(repo, path, text, now) if name in changed else None
        entries.append((Path(path), text, line_times))
    return entries


def working_tree_only_beans(repo: Path, entries: Sequence[BeanEntry]) -> list[str]:
    indexed = {path.name for path, _, _ in entries}
    return sorted(path.name for path in check_beans.bean_files(repo / ".beans") if path.name not in indexed)


def staged_bean_problems(repo: Path, now: datetime) -> list[str]:
    changed = changed_bean_names(repo)
    entries = staged_bean_entries(repo, now, changed)
    # why: an untracked bean is an id another agent allocated with new_bean.py; it holds its place, not ours to check
    reserved = working_tree_only_beans(repo, entries)
    problems = check_beans.check_collection(entries, now, changed=changed, reserved=reserved)
    for path, text, _ in entries:
        if path.name in changed:
            problems += check_hac_home.bean_hac_home_problems(path, text)
    audits = staged_blob(repo, AUDITS_PATH)
    if audits is not None:
        problems += check_beans.check_audits(audits, now)
        problems += check_audit_log.check_audit_log(audits)
    return problems


def staged_ledger_problems(repo: Path, now: datetime) -> list[str]:
    text = staged_blob(repo, LEDGER_PATH)
    if text is None:
        return []
    lines = [line for line in text.splitlines() if line.strip()]
    head_text = head_blob(repo, LEDGER_PATH) or ""
    head_lines = head_text.splitlines()
    head_written = timestamps.blame_times(repo, LEDGER_PATH, "HEAD") if head_lines else None
    return (
        check_failure_ledger.check_lines(lines, None, now)
        + check_failure_ledger.check_append_only(lines, head_lines, head_written)
        + check_hac_home.ledger_hac_home_problems(lines)
    )


def staged_audit_hac_home_problems(repo: Path, paths: Sequence[str]) -> list[str]:
    problems = []
    for path in paths:
        if path.startswith("docs/ecosystem-audit-report-") and path.endswith(".md"):
            text = staged_blob(repo, path)
            if text is not None:
                problems += check_hac_home.audit_report_hac_home_problems(repo / path, text)
    return problems


def staged_bean_statuses(repo: Path) -> dict[str, str | None]:
    statuses = {}
    for path in indexed_paths(repo, ".beans"):
        number = BEAN_NUMBER.search(Path(path).name)
        text = staged_blob(repo, path)
        if number and text is not None:
            statuses[number.group(1)] = invariant_registry.status_in_bean_text(text)
    return statuses


def staged_registry_problems(repo: Path) -> list[str]:
    text = staged_blob(repo, REGISTRY_PATH)
    if text is None:
        return []
    try:
        entries = invariant_registry.parse_registry(text)
    except ValueError as error:
        return [str(error)]
    statuses = staged_bean_statuses(repo)
    return [problem for entry in entries for problem in invariant_registry.open_bean_problems_by(entry, statuses.get)]


def staged_self_explaining_problems(repo: Path, paths: Sequence[str]) -> list[str]:
    problems = []
    for path in paths:
        text = staged_blob(repo, path) if check_self_explaining.is_harness_python(path) else None
        if text is not None:
            problems += check_self_explaining.file_problems(path, text)
    return problems


def staged_code_shape_problems(repo: Path, paths: Sequence[str]) -> list[str]:
    problems = []
    for path in paths:
        text = staged_blob(repo, path) if check_self_explaining.is_harness_python(path) else None
        if text is not None:
            problems += check_code_shape.file_problems(path, text)
    return problems


def tool_configured(repo: Path, section: str) -> bool:
    pyproject = repo / "pyproject.toml"
    return pyproject.is_file() and section in pyproject.read_text(encoding="utf-8")


def run_dev_tool(repo: Path, tool_command: Sequence[str]) -> subprocess.CompletedProcess[str]:
    command = ["uv", "run", "--frozen", "--group", "dev", *tool_command]
    try:
        return subprocess.run(command, cwd=repo, capture_output=True, text=True)
    except OSError as error:
        return subprocess.CompletedProcess(
            command, 127, stdout="", stderr=f"{tool_command[0]} could not start: {error}"
        )


def run_mypy(repo: Path, paths: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return run_dev_tool(repo, ["mypy", "--follow-imports=silent", *paths])


def run_ty(repo: Path, paths: Sequence[str]) -> subprocess.CompletedProcess[str]:
    return run_dev_tool(repo, ["ty", "check", "--output-format", "concise", "--error-on-warning", *paths])


TypeRunner = Callable[[Path, Sequence[str]], "subprocess.CompletedProcess[str]"]


def checker_problems(repo: Path, python: Sequence[str], section: str, runner: TypeRunner) -> list[str]:
    if not tool_configured(repo, section):
        return []
    done = runner(repo, python)
    if done.returncode == 0:
        return []
    lines = [line for line in (done.stdout + done.stderr).splitlines() if line.strip()]
    return lines or [f"{section} checker exited {done.returncode}"]


def staged_type_problems(
    repo: Path, paths: Sequence[str], runner: TypeRunner = run_mypy, ty_runner: TypeRunner = run_ty
) -> list[str]:
    # why: mypy and ty read the working tree, not the index; a partly staged file is checked as it stands on disk
    python = [path for path in paths if check_self_explaining.is_harness_python(path) and (repo / path).is_file()]
    if not python:
        return []
    return checker_problems(repo, python, "[tool.mypy]", runner) + checker_problems(
        repo, python, "[tool.ty.", ty_runner
    )


def touches_beans(paths: Sequence[str]) -> bool:
    return any(path.startswith(".beans/") for path in paths)


def staged_problems(repo: Path, now: datetime | None = None) -> list[str]:
    now = now or timestamps.utc_now()
    paths = staged_paths(repo)
    problems = []
    if touches_beans(paths):
        problems += staged_bean_problems(repo, now)
    if touches_beans(paths) or REGISTRY_PATH in paths:
        problems += staged_registry_problems(repo)
    if LEDGER_PATH in paths:
        problems += staged_ledger_problems(repo, now)
    problems += staged_audit_hac_home_problems(repo, paths)
    problems += staged_self_explaining_problems(repo, paths)
    problems += staged_code_shape_problems(repo, paths)
    problems += staged_type_problems(repo, paths)
    return problems


def main() -> int:
    repo = Path(git_output(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    problems = staged_problems(repo)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
