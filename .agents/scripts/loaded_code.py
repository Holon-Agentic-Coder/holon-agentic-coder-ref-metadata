from __future__ import annotations

import os
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path

JUST_WRITTEN_SECONDS = 10.0
TRIAL_SECONDS = 60.0

Mark = tuple[int, int] | None


def _mark(path: Path) -> Mark:
    try:
        found = path.stat()
    except OSError:
        return None
    return found.st_mtime_ns, found.st_size


def _is_just_written(mark: Mark) -> bool:
    return mark is not None and abs(time.time() - mark[0] / 1e9) <= JUST_WRITTEN_SECONDS


def _first_mark(path: Path) -> Mark:
    mark = _mark(path)
    # why: a file written while this program was loading may not be what was loaded, so it counts as changed
    return None if _is_just_written(mark) else mark


def keep_errors(log: Path) -> None:
    # why: the loop has no terminal, and a start that fails early can only say so on this channel, also after exec
    log.parent.mkdir(parents=True, exist_ok=True)
    with log.open("a", encoding="utf-8") as errors:
        os.dup2(errors.fileno(), sys.stderr.fileno())


def loaded_files(folder: Path) -> list[Path]:
    files = [Path(name).resolve() for module in list(sys.modules.values()) if (name := getattr(module, "__file__", ""))]
    return sorted({path for path in files if path.is_relative_to(folder.resolve())})


class LoadedCode:
    def __init__(self, files: Sequence[Path], command: Sequence[str]) -> None:
        self._marks = {path: _first_mark(path) for path in files}
        self._command = list(command)

    def directories(self) -> list[Path]:
        return sorted({path.parent for path in self._marks})

    def changed(self) -> list[str]:
        return [path.name for path, mark in self._marks.items() if mark is None or _mark(path) != mark]

    def _trial_problem(self) -> str:
        # why: this loop must not vanish for a version that cannot be loaded, so another process loads it first
        try:
            trial = subprocess.run(
                [*self._command, "--trial"], capture_output=True, text=True, errors="replace", timeout=TRIAL_SECONDS
            )
        except (OSError, subprocess.TimeoutExpired) as failure:
            return type(failure).__name__
        said = trial.stderr.strip().splitlines()
        return "" if trial.returncode == 0 else f"exit code {trial.returncode}: {said[-1][:200] if said else 'no text'}"

    def renew(self, say: Callable[[str], None]) -> None:
        changed = self.changed()
        before = {path: _mark(path) for path in self._marks}
        # why: a pull writes one file after the other, and a mixture of old and new files must not be started
        if not changed or any(_is_just_written(mark) for mark in before.values()):
            return
        named = ", ".join(changed[:5]) + (f" and {len(changed) - 5} more" if len(changed) > 5 else "")
        if problem := self._trial_problem():
            say(f"{named} changed, but the new code cannot be loaded, so the old code goes on: {problem}")
            return
        if any(_mark(path) != mark for path, mark in before.items()):
            return
        say(f"{named} changed; starting again with the new code")
        try:
            # why: the process stays the same, and its lock is free only for the moment until the new code takes it
            os.execv(self._command[0], self._command)
        except OSError as failure:
            say(f"the start with the new code failed, so the old code goes on: {failure}")
