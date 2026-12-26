from __future__ import annotations

import contextlib
import subprocess
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from harness_shell import git_stdout, run_captured
from launch_readiness_paths import matches

MAIN_REF = "refs/remotes/origin/main"
COMMIT_MARK = "\x01"
SHOWN = 10
FETCH_TIMEOUT_SECONDS = 60


@dataclass(frozen=True)
class MainCommit:
    sha: str
    subject: str
    files: tuple[str, ...]


@dataclass(frozen=True)
class MainMoves:
    commits: tuple[MainCommit, ...]
    touching: tuple[tuple[str, MainCommit], ...]
    unverified: str = ""

    @property
    def clear(self) -> bool:
        return bool(self.commits) and not self.touching and not self.unverified

    def refusal_detail(self) -> str:
        if self.unverified:
            return f"The files main changed since the plan could not be checked: {self.unverified}."
        named = [f"{path} in {commit.sha} ({commit.subject})" for path, commit in self.touching]
        return f"Since the plan, main changed files of the plan or intent: {shortened(named)}."

    def approval_line(self, label: str) -> str:
        checked = shortened([f"{commit.sha} ({commit.subject})" for commit in self.commits])
        return (
            f"plan-tip-ancestry: main moved on since plan '{label}', but none of its {len(self.commits)} new commit(s) "
            f"touches a file of the plan or intent, so the maintainer's standing approval applies. Checked: {checked}."
        )


def shortened(items: Sequence[str]) -> str:
    rest = f"; and {len(items) - SHOWN} more" if len(items) > SHOWN else ""
    return "; ".join(items[:SHOWN]) + rest


def commits_missing_from(worktree: Path, base: str) -> list[MainCommit] | None:
    listed = git_stdout(
        worktree,
        "-c",
        "core.quotePath=false",
        "log",
        "--no-renames",  # why: with rename detection a planned file that main moved away would not be listed
        "--diff-merges=first-parent",
        "--name-only",
        f"--format={COMMIT_MARK}%h%x09%s",
        MAIN_REF,
        f"^{base}",
    )
    if listed is None:
        return None
    found = []
    for block in listed.split(COMMIT_MARK)[1:]:
        header, _, names = block.partition("\n")
        sha, _, subject = header.partition("\t")
        found.append(MainCommit(sha, subject, tuple(name for name in names.splitlines() if name)))
    return found


def holds(path: str, planned: str) -> bool:
    return matches(path, planned) or path.startswith(planned.rstrip("/") + "/")


def refresh_main(worktree: Path) -> None:
    with contextlib.suppress(OSError, subprocess.TimeoutExpired):
        run_captured(["git", "-C", str(worktree), "fetch", "--quiet", "origin", "main"], timeout=FETCH_TIMEOUT_SECONDS)


def main_moves(worktree: Path, bases: Iterable[str], planned: set[str]) -> MainMoves:
    if not planned:
        return MainMoves((), (), "the plan or intent names no files")
    commits: dict[str, MainCommit] = {}
    for base in bases:
        missing = commits_missing_from(worktree, base)
        if missing is None:
            return MainMoves((), (), f"git could not list the commits since {base}")
        commits.update({commit.sha: commit for commit in missing})
    touching = [
        (path, commit)
        for commit in commits.values()
        for path in commit.files
        if any(holds(path, entry) for entry in planned)
    ]
    return MainMoves(tuple(commits.values()), tuple(touching))
