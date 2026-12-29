from __future__ import annotations

import contextlib
import os
import select
import sys
import time
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Protocol

Report = Callable[[str], None]
STEP_SECONDS = 5.0


class Watch(Protocol):
    def wait(self, seconds: float | None) -> list[str]:
        raise NotImplementedError

    def close(self) -> None:
        raise NotImplementedError


def is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _mark(path: Path) -> tuple[int, int] | None:
    try:
        found = path.stat()
    except OSError:
        return None
    return found.st_mtime_ns, found.st_size


class SteppedWatch:
    def __init__(self, pids: Iterable[int], paths: Sequence[Path], step: float = STEP_SECONDS) -> None:
        self._pids = {pid for pid in pids if is_alive(pid)}
        self._marks = {path: _mark(path) for path in paths}
        self._step = step

    def _changes(self) -> list[str]:
        ended = [pid for pid in sorted(self._pids) if not is_alive(pid)]
        self._pids.difference_update(ended)
        now = {path: _mark(path) for path in self._marks}
        changed = [str(path) for path, mark in now.items() if mark != self._marks[path]]
        self._marks = now
        return [*(f"process {pid} ended" for pid in ended), *changed]

    def wait(self, seconds: float | None) -> list[str]:
        deadline = float("inf") if seconds is None else time.monotonic() + seconds
        while True:
            left = deadline - time.monotonic()
            if (found := self._changes()) or left <= 0:
                return found
            time.sleep(min(self._step, left))

    def close(self) -> None:
        self._pids.clear()


if sys.platform == "darwin":
    FILE_CHANGES = select.KQ_NOTE_WRITE | select.KQ_NOTE_EXTEND | select.KQ_NOTE_DELETE | select.KQ_NOTE_RENAME
    ADD_ONCE_CLEARED = select.KQ_EV_ADD | select.KQ_EV_CLEAR

    class KernelWatch:
        def __init__(self, pids: Iterable[int], paths: Sequence[Path], report: Report) -> None:
            self._kernel = select.kqueue()
            self._names: dict[int, str] = {}
            try:
                for pid in pids:
                    self._add_process(pid)
                for path in paths:
                    self._add_path(path, report)
            except OSError:
                self.close()
                raise

        def _add_process(self, pid: int) -> None:
            wanted = select.kevent(pid, select.KQ_FILTER_PROC, select.KQ_EV_ADD, select.KQ_NOTE_EXIT)
            # why: a process that ended before is no news, the look that follows this registration sees it as ended
            with contextlib.suppress(ProcessLookupError):
                self._kernel.control([wanted], 0)

        def _add_path(self, path: Path, report: Report) -> None:
            try:
                descriptor = os.open(path, os.O_EVTONLY)
            except OSError as failure:
                report(f"{path} is not watched, only the next look covers it: {failure}")
                return
            self._names[descriptor] = str(path)
            self._kernel.control([select.kevent(descriptor, select.KQ_FILTER_VNODE, ADD_ONCE_CLEARED, FILE_CHANGES)], 0)

        def wait(self, seconds: float | None) -> list[str]:
            events = self._kernel.control(None, 64, None if seconds is None else max(seconds, 0))
            return [
                f"process {event.ident} ended"
                if event.filter == select.KQ_FILTER_PROC
                else self._names.get(event.ident, "a file")
                for event in events
            ]

        def close(self) -> None:
            for descriptor in self._names:
                os.close(descriptor)
            self._names.clear()
            self._kernel.close()


def watch(pids: Iterable[int], paths: Sequence[Path], report: Report) -> Watch:
    wanted = list(pids)
    if sys.platform == "darwin":
        try:
            return KernelWatch(wanted, paths, report)
        except OSError as failure:
            report(f"the kernel announces no changes, looking every {STEP_SECONDS:.0f} s instead: {failure}")
    return SteppedWatch(wanted, paths)
