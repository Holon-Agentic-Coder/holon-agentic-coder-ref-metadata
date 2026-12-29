from __future__ import annotations

import contextlib
import json
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Generator, Iterable, Sequence
from dataclasses import dataclass
from typing import Any

import harness_shell
from wait_for import redact

STATE_CHANGED = "com.github.pull_request.state.changed.v1"
HEAD_CHANGED = "com.github.pull_request.head.changed.v1"
CHECKS_CHANGED = "com.github.pull_request.check_suite.status.changed.v1"
# why: only a bound for a listener whose parent was killed; gh renews an expired subscription by itself
LISTEN_SECONDS = 86400
TIMED_OUT = 8
NOT_STARTED = 127
NOT_ATTACHED = 124
SHORT_LIFE_SECONDS = 30
ATTACH_SECONDS = 60.0
# why: gh joins a broken stream again by itself, with pauses of up to about 36 s
RECONNECT_SECONDS = 600.0
ORPHAN = re.compile(rf"^\s*(\d+)\s+1\s+\S.* event listen .*--timeout {LISTEN_SECONDS}s", re.MULTILINE)
ATTACHED_LINE = "listening for events"
BROKEN_LINES = ("reconnecting", "retrying", "creating it again")
NEVER = float("inf")
ATTACHED, EVENT, BROKEN, ENDED = "attached", "event", "broken", "ended"

Pull = tuple[str, int]
Report = Callable[[str], None]


@dataclass(frozen=True)
class PullSignal:
    kind: str
    pull: Pull
    code: int = 0
    lifetime: float = 0.0
    last_line: str = ""

    @property
    def is_failure(self) -> bool:
        return self.kind == ENDED and (self.code not in (0, TIMED_OUT) or self.was_short)

    @property
    def was_short(self) -> bool:
        return self.lifetime < SHORT_LIFE_SECONDS

    def failure_text(self) -> str:
        repo, number = self.pull
        return redact(f"listener for {repo}#{number} ended with exit code {self.code}: {self.last_line or 'silent'}")


class PullListeners:
    def __init__(self, events: Sequence[str], seconds: int = LISTEN_SECONDS) -> None:
        self._events = ",".join(events)
        self._seconds = seconds
        self._signals: queue.Queue[PullSignal] = queue.Queue()
        self._running: dict[Pull, subprocess.Popen[str]] = {}
        self._attach_by: dict[Pull, float] = {}

    @property
    def pulls(self) -> set[Pull]:
        return set(self._running)

    def listen(self, pulls: Iterable[Pull]) -> None:
        for pull in pulls:
            if pull not in self._running:
                self._start(pull)

    def _start(self, pull: Pull) -> None:
        repo, number = pull
        command = ["gh", "event", "listen", "--resource", f"https://github.com/{repo}/pull/{number}"]
        command += ["--event", self._events, "--follow", "--timeout", f"{self._seconds}s"]
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                env=harness_shell.without_guard(),
            )
        except OSError as failure:
            self._signals.put(PullSignal(ENDED, pull, NOT_STARTED, last_line=str(failure)))
            return
        self._running[pull] = process
        self._attach_by[pull] = time.monotonic() + ATTACH_SECONDS
        threading.Thread(target=self._read, args=(pull, process), daemon=True).start()

    def _read(self, pull: Pull, process: subprocess.Popen[str]) -> None:
        attached_at, last_line = None, ""
        for line in process.stdout or ():
            if line.startswith("{"):
                self._signals.put(PullSignal(EVENT, pull))
            elif ATTACHED_LINE in line.lower():
                attached_at = attached_at or time.monotonic()
                self._signals.put(PullSignal(ATTACHED, pull))
            else:
                last_line = line.strip() or last_line
                if any(broken in line.lower() for broken in BROKEN_LINES):
                    self._signals.put(PullSignal(BROKEN, pull, last_line=last_line))
        code = process.wait()
        if self._running.get(pull) is process:
            del self._running[pull]
            lifetime = time.monotonic() - attached_at if attached_at else 0.0
            self._signals.put(PullSignal(ENDED, pull, code, lifetime, last_line))

    def _give_up_the_overdue(self) -> list[PullSignal]:
        overdue = [pull for pull, moment in self._attach_by.items() if moment <= time.monotonic()]
        for pull in overdue:
            self.drop(pull)
        return [PullSignal(ENDED, pull, NOT_ATTACHED, last_line="it did not attach in time") for pull in overdue]

    def _follow_attaching(self, found: Iterable[PullSignal]) -> None:
        for one in found:
            if one.kind == BROKEN and one.pull in self._running:
                self._attach_by.setdefault(one.pull, time.monotonic() + RECONNECT_SECONDS)
            elif one.kind == ENDED or one.kind == ATTACHED:
                self._attach_by.pop(one.pull, None)

    def drop(self, pull: Pull) -> None:
        self._attach_by.pop(pull, None)
        if process := self._running.pop(pull, None):
            process.terminate()

    def put(self, signal: PullSignal) -> None:
        self._signals.put(signal)

    def pids(self) -> list[int]:
        return [process.pid for process in self._running.values()]

    def _next(self, deadline: float) -> list[PullSignal]:
        try:
            due = min([deadline, *self._attach_by.values()])
            found = [self._signals.get(timeout=None if due == NEVER else max(due - time.monotonic(), 0))]
        except queue.Empty:
            return self._give_up_the_overdue()
        while True:
            try:
                found.append(self._signals.get_nowait())
            except queue.Empty:
                self._follow_attaching(found)
                return list(dict.fromkeys(found))

    def wait(self, seconds: float | None) -> list[PullSignal]:
        deadline = NEVER if seconds is None else time.monotonic() + seconds
        while True:
            if (found := self._next(deadline)) or time.monotonic() >= deadline:
                return found

    def close(self) -> None:
        for pull in list(self._running):
            self.drop(pull)


def end_orphans() -> None:
    # why: a parent that was killed outright cannot end its listeners, and they would live for a day
    try:
        shown = subprocess.run(
            ["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True, errors="replace", check=False
        ).stdout
    except OSError as failure:
        print(f"listeners of killed programs were not looked for: {failure}", file=sys.stderr, flush=True)
        return
    for pid in ORPHAN.findall(shown):
        with contextlib.suppress(ProcessLookupError):
            os.kill(int(pid), signal.SIGTERM)


@contextlib.contextmanager
def listening(events: Sequence[str]) -> Generator[PullListeners]:
    end_orphans()
    listeners = PullListeners(events)
    try:
        yield listeners
    finally:
        listeners.close()


GhCall = Callable[[Sequence[str]], str]


def _rest(gh_call: GhCall, path: str) -> Any:
    try:
        return json.loads(gh_call(["api", path]))
    except json.JSONDecodeError as failure:
        raise RuntimeError(f"gh api {path} returned invalid JSON: {failure}") from failure


def read_pull(gh_call: GhCall, pull: Pull) -> dict[str, Any]:
    found = _rest(gh_call, f"repos/{pull[0]}/pulls/{pull[1]}")
    if not isinstance(found, dict) or "state" not in found:
        raise RuntimeError(f"gh api returned no pull request for {pull[0]}#{pull[1]}")
    return found


def open_pulls(gh_call: GhCall, repo: str) -> set[Pull]:
    numbers: set[int] = set()
    page = 1
    while True:
        found = _rest(gh_call, f"repos/{repo}/pulls?state=open&per_page=100&page={page}")
        if not isinstance(found, list):
            raise RuntimeError(f"gh api returned no list of pull requests for {repo}")
        numbers.update(int(pull["number"]) for pull in found)
        if len(found) < 100:
            return {(repo, number) for number in numbers}
        page += 1
