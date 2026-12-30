from __future__ import annotations

import contextlib
import threading
from collections.abc import Callable, Generator, Sequence
from dataclasses import asdict
from pathlib import Path
from subprocess import SubprocessError
from typing import Any

import merge_watch_state
from cleanup_guard import DEFERRED_EXIT
from merge_queue_post_merge import POSTPONED_EXIT
from merge_queue_watcher_post import MergedPull, RepoApplyResult

STEPS_DUE = "steps_due"
FIRST_RETRY_SECONDS = 5.0
LAST_RETRY_SECONDS = 300.0
TRIES_AT_THE_END = 3
# why: a flow, its lease and its containers end one after the other and no single event says that all are gone
POSTPONED_SECONDS = 60.0
FAILURES = (RuntimeError, ValueError, TypeError, LookupError, AttributeError, OSError, SubprocessError)

ApplyBatch = Callable[[str, Sequence[MergedPull]], RepoApplyResult]


def note_due(repo_state: dict[str, Any], merges: Sequence[MergedPull]) -> None:
    due = repo_state.get(STEPS_DUE) or []
    known = {entry["number"] for entry in due}
    repo_state[STEPS_DUE] = [*due, *(asdict(pr) for pr in merges if pr.number not in known)]


class StepWorker:
    # why: the steps wait many minutes for the CI of main, and the watcher must queue the next merge meanwhile

    def __init__(
        self, state_path: Path, repos: Sequence[str], apply_fn: ApplyBatch, say: Callable[[str], None]
    ) -> None:
        self._state_path = state_path
        self._repos = repos
        self._apply_fn = apply_fn
        self._say = say
        self._wake = threading.Event()
        self._is_ending = False
        self._postponed: dict[str, str] = {}
        self._thread = threading.Thread(target=self._work, daemon=True)

    def notice(self) -> None:
        self._wake.set()

    @contextlib.contextmanager
    def working(self) -> Generator[None]:
        self._thread.start()
        try:
            yield
        except BaseException:
            # why: a watcher that is stopped from outside ends at once; what is due stays in the state file
            self._end()
            raise
        self._end()
        self._thread.join()

    def _end(self) -> None:
        self._is_ending = True
        self._wake.set()

    def _work(self) -> None:
        pause, tries_left = FIRST_RETRY_SECONDS, TRIES_AT_THE_END
        while True:
            self._wake.clear()
            is_ending = self._is_ending
            is_whole = all([self._is_settled(repo) for repo in self._repos])
            tries_left -= is_ending
            if is_ending and (is_whole or tries_left <= 0):
                return
            if is_whole:
                pause = FIRST_RETRY_SECONDS
                self._wake.wait(POSTPONED_SECONDS if self._postponed else None)
            else:
                self._wake.wait(pause)
                pause = min(pause * 2, LAST_RETRY_SECONDS)

    def _is_settled(self, repo: str) -> bool:
        try:
            # why: two watchers can run for a while, and the same steps must not run twice at the same time
            with merge_watch_state.locked(self._state_path.with_name("merge_steps")):
                self._run_due(repo)
        except FAILURES as failure:
            self._say(f"ERROR: post-merge steps of {repo} failed and are tried again: {failure!r}")
            return False
        return True

    def _run_due(self, repo: str) -> None:
        due = self._noted(repo)
        if not due:
            self._postponed.pop(repo, None)
            return
        named = ", ".join(f"{repo}#{pr.number}" for pr in due)
        applied = self._apply_fn(repo, due)
        if applied.prune_exit_code == POSTPONED_EXIT:
            self._say_once(repo, f"{' '.join(applied.alerts)}; due: {named}")
            return
        self._postponed.pop(repo, None)
        for update in applied.issue_updates:
            self._say(f"issue {update.issue}: {update.action}")
        for alert in applied.alerts:
            self._say(f"ALERT: {alert}")
        if applied.prune_exit_code not in (0, DEFERRED_EXIT):
            raise RuntimeError(f"post-merge prune exited {applied.prune_exit_code}")
        self._forget(repo, {pr.number for pr in due})
        self._say(f"steps finished: {named}")

    def _say_once(self, repo: str, text: str) -> None:
        if self._postponed.get(repo) != text:
            self._say(text)
        self._postponed[repo] = text

    def _noted(self, repo: str) -> list[MergedPull]:
        repo_state = merge_watch_state.load_state(self._state_path)["repos"].get(repo) or {}
        return [MergedPull(**entry) for entry in repo_state.get(STEPS_DUE) or []]

    def _forget(self, repo: str, numbers: set[int]) -> None:
        with merge_watch_state.locked(self._state_path):
            state = merge_watch_state.load_state(self._state_path)
            repo_state = state["repos"].setdefault(repo, {})
            repo_state[STEPS_DUE] = [
                entry for entry in repo_state.get(STEPS_DUE) or [] if entry["number"] not in numbers
            ]
            merge_watch_state.save_state(self._state_path, state)
