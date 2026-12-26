from __future__ import annotations

import os
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from harness_shell import git, git_checked

IGNORED_PREFIXES = ("plans/", "executions/", "holon-knowledge/", "intents/")
IDENTITY = {
    "GIT_AUTHOR_NAME": "merge-forecast",
    "GIT_AUTHOR_EMAIL": "merge-forecast@localhost",
    "GIT_COMMITTER_NAME": "merge-forecast",
    "GIT_COMMITTER_EMAIL": "merge-forecast@localhost",
}


@dataclass(frozen=True)
class MergeResult:
    tree: str
    conflicts: list[str]


@dataclass(frozen=True)
class ScratchRepo:
    path: Path

    # why: borrowing the objects lets every fetch and merge write here only, never into a repository flows work in
    @classmethod
    def create(cls, directory: Path, source: Path) -> ScratchRepo:
        path = directory / "scratch.git"
        git_checked(directory, "init", "--quiet", "--bare", str(path))
        objects = git_checked(source, "rev-parse", "--path-format=absolute", "--git-path", "objects").stdout.strip()
        (path / "objects" / "info" / "alternates").write_text(f"{objects}\n", encoding="utf-8")
        return cls(path)

    def fetch(self, origin: str, base: str, numbers: Sequence[int]) -> str:
        pulls = [f"+refs/pull/{number}/head:refs/forecast/{number}" for number in numbers]
        git_checked(
            self.path, "fetch", "--quiet", "--no-tags", origin, f"+refs/heads/{base}:refs/forecast/base", *pulls
        )
        return self._commit("refs/forecast/base")

    def _commit(self, ref: str) -> str:
        return git_checked(self.path, "rev-parse", "--verify", f"{ref}^{{commit}}").stdout.strip()

    def pull_request_head(self, number: int) -> str:
        return self._commit(f"refs/forecast/{number}")

    def merge(self, ours: str, theirs: str) -> MergeResult:
        done = git(self.path, "merge-tree", "--write-tree", "--name-only", "--no-messages", "-z", ours, theirs)
        if done.returncode not in (0, 1):
            raise RuntimeError(f"git merge-tree {ours[:9]} {theirs[:9]} failed: {done.stderr.strip()}")
        tree, *files = [field for field in done.stdout.split("\0") if field]
        return MergeResult(tree, sorted({path for path in files if not path.startswith(IGNORED_PREFIXES)}))

    def commit_merge(self, tree: str, *parents: str) -> str:
        parent_flags = [flag for parent in parents for flag in ("-p", parent)]
        made = git_checked(
            self.path, "commit-tree", tree, *parent_flags, "-m", "forecast", env={**os.environ, **IDENTITY}
        )
        return made.stdout.strip()
