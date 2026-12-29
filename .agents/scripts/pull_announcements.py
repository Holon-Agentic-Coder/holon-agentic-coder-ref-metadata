from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable
from pathlib import Path

import local_changes

FOLDER = Path(".subagent") / "pull-announcements"
FLOW_LOGS = Path("todo")
PULL_URL = re.compile(rb"github\.com/([\w.-]+/[\w.-]+)/pull/(\d+)")
RECENT_LOG_SECONDS = 86400.0
# why: a flow writes its log many times a second and one reading covers them all
PAUSE_SECONDS = 0.5
LAST_RETRY_SECONDS = 300.0

Tell = Callable[[str], None]


class Announcements:
    def __init__(self, root: Path, say: Tell) -> None:
        self._root = root
        self._folder = root / FOLDER
        self._say = say
        self._told: set[bytes] = set()
        self._read: dict[Path, int] = {}
        self._mark = self._folder_mark()
        for log in self._logs():
            self._read[log] = log.stat().st_size

    def _folder_mark(self) -> int:
        self._folder.mkdir(parents=True, exist_ok=True)
        return self._folder.stat().st_mtime_ns

    def _logs(self) -> list[Path]:
        logs = [path for path in (self._root / FLOW_LOGS).glob("flow-*.log") if path.is_file()]
        newest = max((path.stat().st_mtime for path in logs), default=0.0)
        return [path for path in logs if newest - path.stat().st_mtime < RECENT_LOG_SECONDS]

    def _new_pulls(self) -> list[str]:
        found = []
        for log in self._logs():
            try:
                with log.open("rb") as handle:
                    start = self._read.get(log, 0)
                    # why: a log shorter than before was written anew, so all of it is new
                    handle.seek(start if start <= log.stat().st_size else 0)
                    text = handle.read()
                    self._read[log] = handle.tell()
            except OSError as failure:
                self._say(f"{log} could not be read: {failure}")
                continue
            for url in PULL_URL.finditer(text):
                if url[0] not in self._told:
                    self._told.add(url[0])
                    found.append(f"{log.name} names {url[1].decode()}#{int(url[2])}")
        return found

    def _follow_once(self, tell: Tell) -> None:
        logs = self._root / FLOW_LOGS
        self._folder.mkdir(parents=True, exist_ok=True)
        changes = local_changes.watch([], [self._folder, *([logs] if logs.is_dir() else []), *self._logs()], self._say)
        try:
            for text in self._new_pulls():
                tell(text)
            # why: compared by time, because a file can arrive while the watch is being registered again
            if self._folder_mark() == self._mark:
                changes.wait(None)
        finally:
            changes.close()
        if (mark := self._folder_mark()) != self._mark:
            self._mark = mark
            tell("a pull request was announced")

    def follow(self, tell: Tell) -> None:
        pause = PAUSE_SECONDS
        while True:
            try:
                self._follow_once(tell)
                pause = PAUSE_SECONDS
            except OSError as failure:
                pause = min(pause * 2, LAST_RETRY_SECONDS)
                self._say(f"ERROR: announcements could not be read, again in {pause:.0f} s: {failure}")
            time.sleep(pause)


def follow(root: Path, tell: Tell, say: Tell) -> None:
    threading.Thread(target=Announcements(root, say).follow, args=(tell,), daemon=True).start()
