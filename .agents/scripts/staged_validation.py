#!/usr/bin/env python3
from __future__ import annotations

import subprocess
import sys
from collections.abc import Callable, Sequence
from datetime import datetime
from pathlib import Path

import harness_bootstrap
import check_audit_log
import check_code_shape
import check_failure_ledger
import check_hac_home
import check_self_explaining
import check_test_commands
import invariant_registry
import timestamps

HARNESS_ROOT = harness_bootstrap.ROOT

LEDGER_PATH = ".agents/ledger/coordinator-failures.jsonl"
AUDITS_PATH = "docs/self-improvement-audits.md"
REGISTRY_PATH = ".agents/invariants.yml"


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


def staged_audit_log_problems(repo: Path, now: datetime, rev: str | None = None) -> list[str]:
    audits = blob_at(repo, "" if rev is None else rev, AUDITS_PATH)
    if audits is None:
        return []
    written = timestamps.blame_times(repo, AUDITS_PATH, rev) if rev else None
    return check_audit_log.audit_timestamp_problems(audits, now, written) + check_audit_log.check_audit_log(audits)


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


def staged_registry_problems(repo: Path, rev: str | None = None) -> list[str]:
    text = blob_at(repo, "" if rev is None else rev, REGISTRY_PATH)
    if text is None:
        return []
    try:
        entries = invariant_registry.parse_registry(text)
    except ValueError as error:
        return [str(error)]
    return [problem for entry in entries for problem in invariant_registry.issue_problems(entry)]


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
        if path.endswith((".py", ".sh", ".md", ".yml", ".yaml")) and (text := blob_at(repo, spec, path)) is not None:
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


def staged_type_problems(repo: Path, paths: Sequence[str], runner: TypeRunner = run_ty) -> list[str]:
    # why: ty reads the working tree, not the index; a partly staged file is checked as it stands on disk
    python = [path for path in paths if check_self_explaining.is_harness_python(path) and (repo / path).is_file()]
    if not python:
        return []
    return checker_problems(repo, python, "[tool.ty.", runner)


def revision_problems(repo: Path, paths: Sequence[str], now: datetime, rev: str | None = None) -> list[str]:
    parent = parent_ref(repo, rev)
    problems = []
    if AUDITS_PATH in paths:
        problems += staged_audit_log_problems(repo, now, rev)
    if REGISTRY_PATH in paths:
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
