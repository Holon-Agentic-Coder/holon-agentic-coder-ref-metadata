from __future__ import annotations

import os
import signal
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import FrameType
from typing import Any

import merge_handover
import merge_watch_state
import pull_announcements
from cleanup_guard import DEFERRED_EXIT
from harness_shell import utc_stamp
from merge_queue_watcher_post import MergedPull, RepoApplyResult
from pull_listeners import (
    ATTACHED,
    BROKEN,
    ENDED,
    EVENT,
    STATE_CHANGED,
    GhCall,
    Pull,
    PullListeners,
    PullSignal,
    listening,
    open_pulls,
    read_pull,
)

FIRST_RETRY_SECONDS = 5.0
LAST_RETRY_SECONDS = 300.0
# why: ten listeners attach within seconds of each other and one look answers all of them
TOGETHER_SECONDS = 2.0
BASE_BRANCH = "main"
ANNOUNCED = "announced"
NEVER = float("inf")
NO_PULL: Pull = ("", 0)
UNREADABLE = (RuntimeError, ValueError, KeyError, TypeError)

ApplyBatch = Callable[[str, Sequence[MergedPull]], RepoApplyResult]


@dataclass(frozen=True)
class Settings:
    repos: Sequence[str]
    state_path: Path
    until_merge: bool = False
    max_looks: int = 0
    root: Path | None = None


@dataclass(frozen=True)
class Look:
    merged: bool
    failed: bool


class Retry:
    def __init__(self) -> None:
        self._pause = FIRST_RETRY_SECONDS

    def next_due(self) -> float:
        pause, self._pause = self._pause, min(self._pause * 2, LAST_RETRY_SECONDS)
        return time.monotonic() + pause


def say(text: str) -> None:
    print(f"{utc_stamp()} {text}", flush=True)


def merged_pull(facts: dict[str, Any]) -> MergedPull | None:
    if not facts.get("merged_at") or (facts.get("base") or {}).get("ref") != BASE_BRANCH:
        return None
    return MergedPull(
        number=int(facts["number"]),
        merged_at=str(facts["merged_at"]),
        merge_commit=str(facts.get("merge_commit_sha") or ""),
        head_ref=str((facts.get("head") or {}).get("ref") or ""),
        title=str(facts.get("title") or ""),
        url=str(facts.get("html_url") or ""),
        body=str(facts.get("body") or ""),
    )


def report_merge(settings: Settings, repo: str, pr: MergedPull, apply_fn: ApplyBatch | None) -> bool:
    with merge_watch_state.locked(settings.state_path):
        state = merge_watch_state.load_state(settings.state_path)
        repo_state = state["repos"].setdefault(repo, {})
        if pr.number in (repo_state.get("last_seen_prs") or []) or merge_watch_state.is_reported(repo_state, pr.number):
            return False
        merge_handover.put(merge_handover.queue_path(settings.state_path.parent), repo, [pr])
        say(f"MERGED {repo}#{pr.number} commit={pr.merge_commit} head={pr.head_ref} merged_at={pr.merged_at}")
        if apply_fn is not None:
            applied = apply_fn(repo, [pr])
            for update in applied.issue_updates:
                say(f"issue {update.issue}: {update.action}")
            for alert in applied.alerts:
                say(f"ALERT: {alert}")
            if applied.prune_exit_code not in (0, DEFERRED_EXIT):
                raise RuntimeError(f"post-merge prune exited {applied.prune_exit_code}")
        merge_watch_state.remember_reported(repo_state, pr)
        merge_watch_state.save_state(settings.state_path, state)
        return True


class MergeWatch:
    def __init__(
        self, settings: Settings, gh_call: GhCall, look: Callable[[], Look], apply_fn: ApplyBatch | None
    ) -> None:
        self._settings = settings
        self._gh_call = gh_call
        self._look = look
        self._apply_fn = apply_fn
        self._attached: set[Pull] = set()
        self._changed: set[Pull] = set()
        self._wanted = {
            (repo, number)
            for repo in settings.repos
            for number in merge_watch_state.open_before(settings.state_path, repo)
        }
        self._looking = Retry()
        self._pauses: dict[Pull, Retry] = {}
        self._not_before: dict[Pull, float] = {}

    def _listen_to_open_pulls(self, listeners: PullListeners) -> bool:
        whole = True
        # why: a pause that is over leads to one look only; after a failed look its own growing pause counts
        self._not_before = {pull: at for pull, at in self._not_before.items() if at > time.monotonic()}
        for repo in self._settings.repos:
            try:
                wanted = open_pulls(self._gh_call, repo)
            except UNREADABLE as failure:
                say(f"ERROR: open pull requests of {repo} could not be read, the listeners stay as they are: {failure}")
                whole = False
                continue
            ours = {pull for pull in listeners.pulls | self._attached | self._wanted if pull[0] == repo}
            # why: the search can show a merge late, so each pull request that left the open list is read itself
            self._changed |= ours - wanted
            listeners.listen(wanted - self._not_before.keys())
            self._wanted |= wanted
        return whole

    def _merged_now(self, listeners: PullListeners, pull: Pull) -> bool:
        facts = read_pull(self._gh_call, pull)
        if facts["state"] != "open":
            merged = merged_pull(facts)
            if merged is not None and not report_merge(self._settings, pull[0], merged, self._apply_fn):
                say(f"{pull[0]}#{pull[1]} is merged and was reported before")
            listeners.drop(pull)
            self._attached.discard(pull)
            self._wanted.discard(pull)
            self._changed.discard(pull)
            return merged is not None
        self._changed.discard(pull)
        return False

    def _read_changed(self, listeners: PullListeners) -> tuple[bool, bool]:
        merged, whole = False, True
        for pull in sorted(self._changed):
            try:
                merged = self._merged_now(listeners, pull) or merged
            except UNREADABLE as failure:
                say(f"ERROR: {pull[0]}#{pull[1]} is not settled: {failure}")
                whole = False
        return merged, whole

    def _note(self, found: PullSignal) -> None:
        if found.kind == EVENT:
            self._changed.add(found.pull)
        elif found.kind == ATTACHED:
            self._attached.add(found.pull)
        elif found.kind in (BROKEN, ENDED):
            self._attached.discard(found.pull)
            say(found.failure_text() if found.kind == ENDED else f"{found.pull[0]}#{found.pull[1]}: {found.last_line}")

    def _next_signals(self, listeners: PullListeners, seconds: float | None) -> list[PullSignal]:
        found = listeners.wait(seconds)
        if found:
            time.sleep(TOGETHER_SECONDS)
            found += listeners.wait(0)
        return found

    def _look_everywhere(self, listeners: PullListeners, reason: str) -> Look:
        # why: the listeners start first, so one of the two sees a merge between them
        whole = self._listen_to_open_pulls(listeners)
        merged, settled = self._read_changed(listeners)
        is_covered = self._wanted <= listeners.pulls | self._not_before.keys()
        seen = self._look()
        say(f"looked because {reason}; {len(self._attached)} of {len(listeners.pulls)} listeners attached")
        return Look(merged or seen.merged, seen.failed or not (whole and settled and is_covered))

    def _one_round(self, listeners: PullListeners, reason: str) -> tuple[bool, bool]:
        if reason:
            seen = self._look_everywhere(listeners, reason)
            merged, whole = seen.merged, not seen.failed
        else:
            merged, whole = self._read_changed(listeners)
        for repo in self._settings.repos:
            numbers = sorted(number for name, number in self._wanted | self._changed if name == repo)
            merge_watch_state.record_open(self._settings.state_path, repo, numbers)
        merge_watch_state.record_present(self._settings.state_path)
        merge_watch_state.record_blind(self._settings.state_path, not whole or bool(self._wanted - self._attached))
        return merged, whole

    def _follow_announcements(self, listeners: PullListeners) -> None:
        if self._settings.root is not None:
            pull_announcements.follow(
                self._settings.root, lambda text: listeners.put(PullSignal(ANNOUNCED, NO_PULL, last_line=text)), say
            )

    def run(self) -> int:
        reason, looks, due = "the watcher starts", 0, NEVER
        with listening([STATE_CHANGED]) as listeners:
            self._follow_announcements(listeners)
            while True:
                merged, whole = self._one_round(listeners, reason)
                looks += bool(reason)
                if (merged and self._settings.until_merge) or 0 < self._settings.max_looks <= looks:
                    return 0
                due = self._due_after(whole, bool(reason), due)
                reason, due = self._wait(listeners, due)

    def _due_after(self, whole: bool, looked: bool, due: float) -> float:
        # why: no event says that GitHub answers again, so a failed look and a refused listener set a deadline
        if not whole and (looked or due == NEVER):
            return self._looking.next_due()
        if not looked:
            return due
        self._looking = Retry()
        return NEVER

    def _next_start(self, listeners: PullListeners) -> float:
        return min((self._not_before.get(pull, NEVER) for pull in self._wanted - listeners.pulls), default=NEVER)

    def _wait(self, listeners: PullListeners, due: float) -> tuple[str, float]:
        next_try = min(due, self._next_start(listeners))
        found = self._next_signals(listeners, None if next_try == NEVER else next_try - time.monotonic())
        for one in found:
            self._note(one)
            if one.is_failure:
                # why: only a listener that worked for a while may start again soon, else it would start in a tight loop
                if not one.was_short:
                    self._pauses.pop(one.pull, None)
                self._not_before[one.pull] = self._pauses.setdefault(one.pull, Retry()).next_due()
        is_due = time.monotonic() >= min(due, self._next_start(listeners))
        return _reason(found) or ("a new try is due" if is_due else ""), due


def _reason(found: Sequence[PullSignal]) -> str:
    reasons = [
        one.last_line if one.kind == ANNOUNCED else f"{one.pull[0]}#{one.pull[1]} {one.kind}"
        for one in found
        if one.kind in (ATTACHED, ENDED, ANNOUNCED) and not one.is_failure
    ]
    more = f" and {len(reasons) - 2} more" if len(reasons) > 2 else ""
    return ", ".join(reasons[:2]) + more


def _stop(number: int, _frame: FrameType | None) -> None:
    signal.signal(number, signal.SIG_IGN)
    raise SystemExit(128 + number)


def watch(settings: Settings, gh_call: GhCall, look: Callable[[], Look], apply_fn: ApplyBatch | None) -> int:
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGHUP, _stop)
    with merge_watch_state.sign_of_life(settings.state_path, os.getpid(), say):
        return _run_to_its_end(MergeWatch(settings, gh_call, look, apply_fn), settings.state_path)


def _run_to_its_end(watcher: MergeWatch, state_path: Path) -> int:
    reason = "an unexpected error"
    try:
        code = watcher.run()
        reason = "done"
        return code
    except (KeyboardInterrupt, SystemExit) as stop:
        reason = f"stopped from outside ({type(stop).__name__} {stop})"
        raise
    finally:
        say(f"MERGE WATCHER ENDED: {reason}")
        merge_watch_state.record_end(state_path, os.getpid())
