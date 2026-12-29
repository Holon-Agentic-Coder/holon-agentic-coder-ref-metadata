from __future__ import annotations

import signal
import subprocess
import time
from collections.abc import Callable, Sequence
from types import FrameType

import wait_for
from pull_listeners import (
    BROKEN,
    CHECKS_CHANGED,
    HEAD_CHANGED,
    STATE_CHANGED,
    PullListeners,
    PullSignal,
    listening,
    read_pull,
)

# why: the event of the last check suite can arrive before its checks read as finished
SECOND_LOOK_SECONDS = 30.0
LAST_RETRY_SECONDS = 900.0
Look = Callable[[], int | None]
Poll = Callable[[float], int]


class Unread(Exception):
    pass


def _news(listeners: PullListeners, seconds: float) -> list[PullSignal]:
    # why: a connection that breaks is no news of the pull request; attaching again is
    deadline = time.monotonic() + seconds
    while True:
        found = listeners.wait(max(deadline - time.monotonic(), 0))
        news = [one for one in found if one.kind != BROKEN]
        if news or time.monotonic() >= deadline:
            return news


def wait_with_push(repo: str, pr: int, events: list[str], timeout: float, look: Look, poll: Poll) -> int:
    pull = (repo, pr)
    deadline = time.monotonic() + timeout
    with listening(events) as listeners:
        listeners.listen([pull])
        pause, retry = None, SECOND_LOOK_SECONDS
        while True:
            try:
                verdict = look()
                retry = SECOND_LOOK_SECONDS
            except Unread as failure:
                wait_for.emit_redacted(f"{repo}#{pr} could not be read, again in {retry:.0f}s: {failure}")
                verdict, pause, retry = None, retry, min(retry * 2, LAST_RETRY_SECONDS)
            if verdict is not None:
                return verdict
            left = deadline - time.monotonic()
            if left <= 0:
                wait_for.emit_redacted(f"timeout: {repo}#{pr} is undecided after {int(timeout)}s")
                return wait_for.EXIT_TIMEOUT
            found = _news(listeners, left if pause is None else min(left, pause))
            if failed := next((signal for signal in found if signal.is_failure), None):
                wait_for.emit_redacted(f"{failed.failure_text()}; polling from here on")
                return poll(max(deadline - time.monotonic(), 0))
            listeners.listen([pull])
            pause = SECOND_LOOK_SECONDS if found else None


def ci(repo: str, pr: int, sha: str | None, timeout: float, interval: int) -> int:
    def poll(left: float) -> int:
        return wait_for.wait_ci(repo, pr, sha, left, interval)

    was_read = False

    def look() -> int | None:
        nonlocal was_read
        try:
            verdict = wait_for.look_at_ci(repo, pr, sha)
        except (TimeoutError, subprocess.TimeoutExpired) as failure:
            raise Unread(str(failure)) from failure
        # why: an error of gh after a good read is a short failure of GitHub and no wrong login or number
        if verdict == wait_for.EXIT_ERROR and was_read:
            raise Unread("gh gave an error instead of the checks")
        was_read = True
        return verdict

    return wait_with_push(repo, pr, [CHECKS_CHANGED, HEAD_CHANGED, STATE_CHANGED], timeout, look, poll)


def merged(repo: str, pr: int, timeout: float, interval: int) -> int:
    def gh_call(args: Sequence[str]) -> str:
        done = wait_for.run_gh(args, 60)
        if done.returncode != 0:
            raise RuntimeError(done.stderr.strip())
        return done.stdout

    def look() -> int | None:
        try:
            facts = read_pull(gh_call, (repo, pr))
        except FileNotFoundError:
            raise
        except (RuntimeError, OSError, subprocess.TimeoutExpired) as failure:
            raise Unread(str(failure)) from failure
        if facts["state"] == "open":
            return None
        if not facts.get("merged_at"):
            wait_for.emit_redacted(f"closed without merge: {repo}#{pr}")
            return wait_for.EXIT_FAILED
        wait_for.emit_redacted(f"merged: {repo}#{pr} merge_commit={facts.get('merge_commit_sha') or ''}")
        return wait_for.EXIT_OK

    def poll(left: float) -> int:
        return wait_for.wait_merged(repo, pr, left, interval)

    return wait_with_push(repo, pr, [STATE_CHANGED], timeout, look, poll)


def _stop(number: int, _frame: FrameType | None) -> None:
    raise SystemExit(128 + number)


def end_listeners_when_stopped() -> None:
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGHUP, _stop)
