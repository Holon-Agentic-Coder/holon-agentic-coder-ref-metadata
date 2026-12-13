#!/usr/bin/env python3
from __future__ import annotations

import re
import subprocess
import sys
from collections.abc import Callable, Collection, Sequence
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_audit_log  # noqa: E402
import check_beans  # noqa: E402
import check_code_shape  # noqa: E402
import check_failure_ledger  # noqa: E402
import check_hac_home  # noqa: E402
import check_self_explaining  # noqa: E402
import check_test_commands  # noqa: E402
import invariant_registry  # noqa: E402
import timestamps  # noqa: E402
from timestamps import BeanEntry, LineTimes  # noqa: E402

LEDGER_PATH = ".agents/ledger/coordinator-failures.jsonl"
AUDITS_PATH = ".beans/self-improvement-audits.md"
REGISTRY_PATH = ".agents/invariants.yml"
BEAN_NUMBER = re.compile(r"-(\d{4})--")


def git_output(repo: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True)


def has_rev(repo: Path, rev: str) -> bool:
    return git_output(repo, "rev-parse", "--verify", "-q", rev).returncode == 0


def parent_ref(repo: Path, rev: str | None) -> str | None:
    candidate = "HEAD" if rev is None else f"{rev}^"
    return candidate if has_rev(repo, candidate) else None


def staged_paths(repo: Path) -> list[str]:
    listing = git_output(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMRD")
    return [line for line in listing.stdout.splitlines() if line]


def staged_acmr_paths(repo: Path) -> list[str]:
    listing = git_output(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR")
    return [line for line in listing.stdout.splitlines() if line]


def commit_paths(repo: Path, rev: str, prefix: str | None = None, diff_filter: str = "ACMRD") -> list[str]:
    cmd = ["diff-tree", "--no-commit-id", "--name-only", "-r", "--root", f"--diff-filter={diff_filter}", rev]
    if prefix:
        cmd += ["--", prefix]
    return [line for line in git_output(repo, *cmd).stdout.splitlines() if line]


def unstaged_mismatch_problems(repo: Path, paths: Sequence[str]) -> list[str]:
    if not paths:
        return []
    listing = git_output(repo, "diff", "--name-only", "--", *paths)
    return [
        f"{path}: staged content differs from working tree; stage or discard unstaged changes"
        for path in listing.stdout.splitlines()
        if path
    ]


def blob_at(repo: Path, spec: str | None, path: str) -> str | None:
    if spec is None:
        return None
    shown = git_output(repo, "show", f"{spec}:{path}")
    return shown.stdout if shown.returncode == 0 else None


def blobs_at(repo: Path, spec: str, paths: Sequence[str]) -> dict[str, str]:
    if not paths:
        return {}
    request = ("\n".join(f"{spec}:{path}" for path in paths) + "\n").encode("utf-8")
    done = subprocess.run(["git", "cat-file", "--batch"], cwd=repo, input=request, capture_output=True)
    if done.returncode != 0:
        return {}
    raw = done.stdout
    pos = 0
    result: dict[str, str] = {}
    for path in paths:
        newline = raw.find(b"\n", pos)
        if newline == -1:
            break
        header = raw[pos:newline].decode("utf-8", errors="replace")
        pos = newline + 1
        if header.endswith(" missing"):
            continue
        size = int(header.rsplit(" ", 1)[1])
        result[path] = raw[pos : pos + size].decode("utf-8", errors="replace")
        pos += size + 1
    return result


def indexed_paths(repo: Path, prefix: str, rev: str | None = None) -> list[str]:
    if rev is None:
        listing = git_output(repo, "ls-files", "--cached", "--", prefix)
    else:
        listing = git_output(repo, "ls-tree", "-r", "--name-only", rev, "--", prefix)
    return [line for line in listing.stdout.splitlines() if line]


def line_times_for_revision(text: str, now: datetime, previous: str | None) -> LineTimes | None:
    if previous == text:
        return None
    count = len(text.splitlines())
    introduced = now if previous is None else None
    return {"times": [now] * count, "introduced": introduced}


def changed_bean_names(repo: Path, rev: str | None = None) -> set[str]:
    if rev is None:
        listing = git_output(repo, "diff", "--cached", "--name-only", "--diff-filter=ACMR", "--", ".beans")
        lines = listing.stdout.splitlines()
    else:
        lines = commit_paths(repo, rev, ".beans", "ACMR")
    return {Path(line).name for line in lines if line}


def staged_bean_entries(
    repo: Path, now: datetime, changed: Collection[str], rev: str | None = None, parent: str | None = "HEAD"
) -> list[BeanEntry]:
    entries = []
    spec = "" if rev is None else rev
    paths = [path for path in indexed_paths(repo, ".beans", rev) if Path(path).name.startswith(check_beans.PREFIX)]
    blobs = blobs_at(repo, spec, paths)
    changed_paths = [path for path in paths if Path(path).name in changed]
    parent_blobs = blobs_at(repo, parent, changed_paths) if parent and changed_paths else {}
    for path in paths:
        # why: commit refuses unmerged paths before its hooks run, so every indexed bean has a stage-0 blob
        text = blobs[path]
        line_times = line_times_for_revision(text, now, parent_blobs.get(path)) if Path(path).name in changed else None
        entries.append((Path(path), text, line_times))
    return entries


def working_tree_only_beans(repo: Path, entries: Sequence[BeanEntry]) -> list[str]:
    indexed = {path.name for path, _, _ in entries}
    return sorted(path.name for path in check_beans.bean_files(repo / ".beans") if path.name not in indexed)


def staged_bean_problems(
    repo: Path, now: datetime, rev: str | None = None, parent: str | None = "HEAD", check_audits: bool = True
) -> list[str]:
    changed = changed_bean_names(repo, rev)
    entries = staged_bean_entries(repo, now, changed, rev, parent)
    # why: an untracked bean is an id another agent allocated with new_bean.py; it holds its place, not ours to check
    reserved = working_tree_only_beans(repo, entries) if rev is None else ()
    problems = check_beans.check_collection(entries, now, changed=changed, reserved=reserved)
    for path, text, _ in entries:
        if path.name in changed:
            problems += check_hac_home.bean_hac_home_problems(path, text)
    if check_audits:
        audits = blob_at(repo, "" if rev is None else rev, AUDITS_PATH)
        if audits is not None:
            written = timestamps.blame_times(repo, AUDITS_PATH, rev) if rev else None
            problems += check_beans.check_audits(audits, now, written)
            problems += check_audit_log.check_audit_log(audits)
    return problems


def staged_ledger_problems(repo: Path, now: datetime, rev: str | None = None, parent: str | None = "HEAD") -> list[str]:
    text = blob_at(repo, "" if rev is None else rev, LEDGER_PATH)
    if text is None:
        return []
    lines = [line for line in text.splitlines() if line.strip()]
    parent_text = blob_at(repo, parent, LEDGER_PATH) or ""
    parent_lines = parent_text.splitlines()
    parent_written = timestamps.blame_times(repo, LEDGER_PATH, parent) if (parent and parent_lines) else None
    written = timestamps.blame_times(repo, LEDGER_PATH, rev) if rev else None
    return (
        check_failure_ledger.check_lines(lines, written, now)
        + check_failure_ledger.check_append_only(lines, parent_lines, parent_written)
        + check_hac_home.ledger_hac_home_problems(lines)
    )


def staged_audit_hac_home_problems(repo: Path, paths: Sequence[str], rev: str | None = None) -> list[str]:
    problems = []
    spec = "" if rev is None else rev
    for path in paths:
        if path.startswith("docs/ecosystem-audit-report-") and path.endswith(".md"):
            text = blob_at(repo, spec, path)
            if text is not None:
                problems += check_hac_home.audit_report_hac_home_problems(repo / path, text)
    return problems


def staged_bean_statuses(repo: Path, rev: str | None = None) -> dict[str, str | None]:
    statuses = {}
    spec = "" if rev is None else rev
    paths = indexed_paths(repo, ".beans", rev)
    blobs = blobs_at(repo, spec, paths)
    for path in paths:
        number = BEAN_NUMBER.search(Path(path).name)
        text = blobs.get(path)
        if number and text is not None:
            statuses[number.group(1)] = invariant_registry.status_in_bean_text(text)
    return statuses


def staged_registry_problems(repo: Path, rev: str | None = None) -> list[str]:
    text = blob_at(repo, "" if rev is None else rev, REGISTRY_PATH)
    if text is None:
        return []
    try:
        entries = invariant_registry.parse_registry(text)
    except ValueError as error:
        return [str(error)]
    statuses = staged_bean_statuses(repo, rev)
    return [problem for entry in entries for problem in invariant_registry.open_bean_problems_by(entry, statuses.get)]


def staged_self_explaining_problems(repo: Path, paths: Sequence[str], rev: str | None = None) -> list[str]:
    problems = []
    spec = "" if rev is None else rev
    for path in paths:
        text = blob_at(repo, spec, path) if check_self_explaining.is_harness_python(path) else None
        if text is not None:
            problems += check_self_explaining.file_problems(path, text)
    return problems


def staged_code_shape_problems(repo: Path, paths: Sequence[str], rev: str | None = None) -> list[str]:
    problems = []
    spec = "" if rev is None else rev
    for path in paths:
        text = blob_at(repo, spec, path) if check_self_explaining.is_harness_python(path) else None
        if text is not None:
            problems += check_code_shape.file_problems(path, text)
    return problems


def staged_test_command_problems(repo: Path, paths: Sequence[str], rev: str | None = None) -> list[str]:
    problems = []
    spec = "" if rev is None else rev
    for path in paths:
        if (
            path.endswith((".py", ".sh", ".md", ".yml", ".yaml"))
            and not path.startswith(".beans/")
            and (text := blob_at(repo, spec, path)) is not None
        ):
            problems += check_test_commands.file_problems(path, text)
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


def revision_problems(repo: Path, paths: Sequence[str], now: datetime, rev: str | None = None) -> list[str]:
    parent = parent_ref(repo, rev)
    problems = []
    if touches_beans(paths):
        check_audits = rev is None or AUDITS_PATH in paths
        problems += staged_bean_problems(repo, now, rev, parent, check_audits=check_audits)
    if touches_beans(paths) or REGISTRY_PATH in paths:
        problems += staged_registry_problems(repo, rev)
    if LEDGER_PATH in paths:
        problems += staged_ledger_problems(repo, now, rev, parent)
    problems += staged_audit_hac_home_problems(repo, paths, rev)
    problems += staged_self_explaining_problems(repo, paths, rev)
    problems += staged_code_shape_problems(repo, paths, rev)
    problems += staged_test_command_problems(repo, paths, rev)
    if rev is None:
        problems += staged_type_problems(repo, paths)
    return problems


def commit_problems(repo: Path, rev: str, now: datetime) -> list[str]:
    return revision_problems(repo, commit_paths(repo, rev), now, rev=rev)


def staged_problems(repo: Path, now: datetime | None = None) -> list[str]:
    now = now or timestamps.utc_now()
    paths = staged_paths(repo)
    return unstaged_mismatch_problems(repo, staged_acmr_paths(repo)) + revision_problems(repo, paths, now)


def main() -> int:
    repo = Path(git_output(Path.cwd(), "rev-parse", "--show-toplevel").stdout.strip())
    problems = staged_problems(repo)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
