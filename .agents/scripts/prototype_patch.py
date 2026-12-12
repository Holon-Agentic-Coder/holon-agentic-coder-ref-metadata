from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from harness_shell import git_stdout

FILE_HEADER = re.compile(r"^diff --git a/(?P<old>\S+) b/(?P<new>\S+)$")
HUNK_HEADER = re.compile(r"^@@ -(?P<old>\d+)(?:,(?P<old_count>\d+))? \+(?P<new>\d+)(?:,\d+)? @@")
NO_NEWLINE_MARKER = "\\ No newline at end of file"


class PrototypeUnreadable(RuntimeError):
    pass


@dataclass
class Hunk:
    old_start: int
    old_count: int
    lines: list[str] = field(default_factory=list)


@dataclass
class FileChange:
    path: str
    new_file: bool = False
    deleted: bool = False
    hunks: list[Hunk] = field(default_factory=list)

    def added_lines(self) -> set[int]:
        return {number for number, line in self._numbered_new_lines() if line.startswith("+")}

    def removed_old_lines(self) -> set[int]:
        removed: set[int] = set()
        for hunk in self.hunks:
            number = hunk.old_start
            for line in hunk.lines:
                if line.startswith("-"):
                    removed.add(number)
                if not line.startswith("+"):
                    number += 1
        return removed

    def _numbered_new_lines(self) -> list[tuple[int, str]]:
        numbered: list[tuple[int, str]] = []
        offset = 0
        for hunk in self.hunks:
            number = hunk.old_start + offset if hunk.old_count else hunk.old_start + offset + 1
            for line in hunk.lines:
                if not line.startswith("-"):
                    numbered.append((number, line))
                    number += 1
            offset += sum(1 for line in hunk.lines if line.startswith("+")) - sum(
                1 for line in hunk.lines if line.startswith("-")
            )
        return numbered


def parse_patch(text: str) -> dict[str, FileChange]:
    changes: dict[str, FileChange] = {}
    current: FileChange | None = None
    for line in text.splitlines():
        header = FILE_HEADER.match(line)
        if header:
            current = changes.setdefault(header.group("new"), FileChange(header.group("new")))
            continue
        if current is None:
            continue
        _read_patch_line(current, line)
    return changes


def _read_patch_line(current: FileChange, line: str) -> None:
    hunk = HUNK_HEADER.match(line)
    if hunk:
        old_count = hunk.group("old_count")
        current.hunks.append(Hunk(int(hunk.group("old")), 1 if old_count is None else int(old_count)))
        return
    if not current.hunks:
        current.new_file = current.new_file or line.startswith("--- /dev/null")
        current.deleted = current.deleted or line.startswith("+++ /dev/null")
        return
    if line == "" or (line[:1] in {" ", "+", "-"} and not line.startswith(("+++ ", "--- "))):
        current.hunks[-1].lines.append(line or " ")


def apply_change(base: str, change: FileChange) -> str:
    if change.deleted:
        return ""
    lines = [] if change.new_file else base.splitlines()
    result: list[str] = []
    cursor = 0
    for hunk in change.hunks:
        start = hunk.old_start - 1 if hunk.old_count else hunk.old_start
        if start < cursor:
            raise PrototypeUnreadable(f"{change.path}: overlapping hunks")
        result.extend(lines[cursor:start])
        cursor = start
        for line in hunk.lines:
            body = line[1:]
            if line.startswith("+"):
                result.append(body)
                continue
            if cursor >= len(lines) or lines[cursor] != body:
                raise PrototypeUnreadable(f"{change.path}: hunk at line {hunk.old_start} does not apply at the base")
            if line.startswith(" "):
                result.append(body)
            cursor += 1
    result.extend(lines[cursor:])
    return "\n".join(result) + "\n"


@dataclass
class Prototype:
    repo: Path
    base: str
    changes: dict[str, FileChange]
    tracked: set[str]
    _base_texts: dict[str, str] = field(default_factory=dict)
    _post_texts: dict[str, str] = field(default_factory=dict)

    def base_text(self, path: str) -> str:
        if path not in self._base_texts:
            shown = git_stdout(self.repo, "show", f"{self.base}:{path}") if path in self.tracked else None
            self._base_texts[path] = shown or ""
        return self._base_texts[path]

    def post_text(self, path: str) -> str:
        if path not in self.changes:
            return self.base_text(path)
        if path not in self._post_texts:
            self._post_texts[path] = apply_change(self.base_text(path), self.changes[path])
        return self._post_texts[path]

    def files_after(self) -> set[str]:
        removed = {path for path, change in self.changes.items() if change.deleted}
        return (self.tracked | set(self.changes)) - removed


def read_prototype(repo: Path, base: str, patch_text: str) -> Prototype:
    resolved = git_stdout(repo, "rev-parse", "--verify", f"{base}^{{commit}}")
    if not resolved:
        raise PrototypeUnreadable(f"base {base} is not a commit in {repo}")
    listed = git_stdout(repo, "ls-tree", "-r", "--name-only", resolved.strip()) or ""
    changes = parse_patch(patch_text)
    if not changes:
        raise PrototypeUnreadable("the prototype patch names no file")
    prototype = Prototype(repo, resolved.strip(), changes, set(listed.splitlines()))
    for path in changes:
        prototype.post_text(path)
    return prototype
