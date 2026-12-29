import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import merge_push
import merge_queue_watcher
import merge_watch_state
import pull_announcements
import pytest
from cleanup_guard import DEFERRED_EXIT
from fake_event_gh import REPO, FakeEventGh, event_gh, reply
from merge_queue_watcher_post import MergedPull, RepoApplyResult

__all__ = ["event_gh"]

MERGED_AT = "2026-12-29T14:00:00Z"
SCRIPT = Path(__file__).resolve().parent.parent / ".agents" / "scripts" / "merge_queue_watcher.py"


class Watched:
    def __init__(self, folder: Path) -> None:
        self.root = folder
        self.state_path = folder / "state.json"
        self.applied: list[int] = []
        self.looks = 0
        self.failed_looks = 0
        self.prune_codes = [0]
        self.thread: threading.Thread | None = None
        self.is_over = False

    def apply(self, repo: str, prs: Any) -> RepoApplyResult:
        self.applied.extend(pr.number for pr in prs)
        code = self.prune_codes.pop(0) if len(self.prune_codes) > 1 else self.prune_codes[0]
        return RepoApplyResult(repo, [], True, code)

    def look(self) -> merge_push.Look:
        if self.is_over:
            raise SystemExit
        self.looks += 1
        return merge_push.Look(False, self.looks <= self.failed_looks)

    def watch(self, looks: int = 0, look: Callable[[], merge_push.Look] | None = None, until: bool = True) -> int:
        settings = merge_push.Settings((REPO,), self.state_path, until, looks, self.root)
        return merge_push.MergeWatch(settings, merge_queue_watcher.run_gh_args, look or self.look, self.apply).run()

    def in_background(self) -> None:
        self.thread = threading.Thread(target=self._until_ended, daemon=True)
        self.thread.start()

    def _until_ended(self) -> None:
        with contextlib.suppress(SystemExit):
            self.watch(until=False)

    def end(self) -> None:
        if self.thread is not None:
            self.is_over = True
            (self.root / pull_announcements.FOLDER / "end").touch()
            self.thread.join(20)


def until(is_true: Callable[[], bool], seconds: float = 120) -> None:
    end = time.monotonic() + seconds
    while not is_true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)


def settled(count: Callable[[], int]) -> int:
    end = time.monotonic() + 120
    last = count()
    while time.monotonic() < end:
        time.sleep(1)
        if last == (last := count()):
            return last
    raise AssertionError("it goes on asking although nothing happens")


@pytest.fixture(autouse=True)
def quick(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(merge_push, "TOGETHER_SECONDS", 0.2)
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 0.3)


@pytest.fixture
def watched(tmp_path: Path) -> Iterator[Watched]:
    made = Watched(tmp_path)
    yield made
    made.end()


def test_a_merge_event_is_reported_at_once(
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.event(7)
    assert watched.watch() == 0
    assert watched.applied == [7]
    assert f"MERGED {REPO}#7 commit=sha7" in capsys.readouterr().out


def test_nothing_is_asked_while_nothing_happens(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    watched.in_background()
    until(lambda: watched.looks == 2)
    asked = settled(lambda: len(event_gh.calls()))
    time.sleep(3)
    assert (len(event_gh.calls()), watched.looks) == (asked, 2)


def test_repeated_events_and_a_restart_give_one_report(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.event(7, times=3)
    assert watched.watch() == 0
    event_gh.event(7, times=2)
    watched.watch(looks=2, until=False)
    assert watched.applied == [7]


def test_a_merge_the_slow_look_reported_is_not_reported_again_by_a_late_event(tmp_path: Path, watched: Watched) -> None:
    def graphql(_args: object) -> str:
        nodes = [
            {"number": number, "mergedAt": at, "mergeCommit": {"oid": "x"}, "headRefName": "h"}
            for number, at in ((7, MERGED_AT), (8, "2026-12-29T14:05:00Z"))
        ]
        return json.dumps({"data": {"repository": {}, "search": {"nodes": nodes}}})

    first, _ = merge_queue_watcher.poll_once(
        repos=(REPO,), state_path=watched.state_path, since="2026-12-29T13:00:00Z", gh_call=graphql
    )
    assert [pr.number for pr in first.batches[0].merges] == [7, 8]
    settings = merge_push.Settings((REPO,), watched.state_path)
    late = MergedPull(7, MERGED_AT, "sha7", "h")
    assert not merge_push.report_merge(settings, REPO, late, watched.apply)
    missed = MergedPull(6, "2026-12-29T13:59:00Z", "sha6", "h")
    assert merge_push.report_merge(settings, REPO, missed, watched.apply)


def test_a_merge_reported_by_its_event_is_not_reported_by_the_slow_look(watched: Watched) -> None:
    def graphql(_args: object) -> str:
        nodes = [{"number": 7, "mergedAt": MERGED_AT, "mergeCommit": {"oid": "x"}, "headRefName": "h"}]
        return json.dumps({"data": {"repository": {}, "search": {"nodes": nodes}}})

    settings = merge_push.Settings((REPO,), watched.state_path)
    merge_push.report_merge(settings, REPO, MergedPull(7, MERGED_AT, "x", "h"), None)
    report, _ = merge_queue_watcher.poll_once(
        repos=(REPO,), state_path=watched.state_path, since="2026-12-29T13:00:00Z", gh_call=graphql
    )
    assert report.batches[0].merges == []


@pytest.mark.parametrize("change", [{"state": "closed"}, {"state": "open"}, {"merged_at": MERGED_AT, "base": "dev"}])
def test_a_closed_draft_or_foreign_base_change_is_no_merge(
    event_gh: FakeEventGh, watched: Watched, change: dict[str, str]
) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, **change))
    event_gh.event(7)
    watched.in_background()
    until(lambda: bool(event_gh.calls("api", f"repos/{REPO}/pulls/7")))
    time.sleep(0.5)
    assert watched.applied == []


def test_a_listener_that_attaches_again_brings_a_look(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    watched.in_background()
    until(lambda: watched.looks == 2)
    event_gh.cut(7)
    until(lambda: watched.looks == 3)


def test_a_new_pull_is_found_by_its_announcement_and_by_a_flow_log(event_gh: FakeEventGh, watched: Watched) -> None:
    log = watched.root / "todo" / "flow-demo.log"
    log.parent.mkdir()
    log.write_text(f"old https://github.com/{REPO}/pull/1\n")
    watched.in_background()
    until(lambda: watched.looks == 1)
    event_gh.opens(8)
    (watched.root / pull_announcements.FOLDER / "mine").touch()
    until(lambda: len(event_gh.calls("event", "listen")) == 1)
    event_gh.opens(8, 9)
    with log.open("a") as handle:
        handle.write(f"opened https://github.com/{REPO}/pull/9\n")
    until(lambda: len(event_gh.calls("event", "listen")) == 2)


def test_a_refused_listener_is_named_tried_again_and_shown_as_blind(
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.opens(7)
    event_gh.refuse(7)
    assert watched.watch(looks=3) == 0
    assert f"listener for {REPO}#7 ended with exit code 1: subscription limit reached" in capsys.readouterr().out
    # why: the watcher ends right after the third look and can stop that listener before it has written its call
    assert len(event_gh.calls("event", "listen")) >= 2
    problem = merge_watch_state.push_problem(merge_watch_state.load_state(watched.state_path))
    assert problem is not None and "none of its listeners" in problem[0]


def test_tries_come_with_growing_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 5.0)
    retry = merge_push.Retry()
    pauses = [round(retry.next_due() - time.monotonic()) for _ in range(10)]
    assert pauses == [5, 10, 20, 40, 80, 160, 320, 640, 900, 900]


def test_a_killed_listener_is_named_and_started_again(
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.opens(7)
    watched.in_background()
    until(lambda: watched.looks == 2)
    os.kill(int((event_gh.home / "pid-7").read_text()), signal.SIGKILL)
    until(lambda: len(event_gh.calls("event", "listen")) == 2)
    assert f"listener for {REPO}#7 ended with exit code -9" in capsys.readouterr().out


def test_an_unreadable_list_of_pulls_is_named_and_read_again(
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.answers("open.json", reply("", 1, "HTTP 502"), reply([{"number": 7}]))
    watched.in_background()
    until(lambda: len(event_gh.calls("event", "listen")) == 1)
    assert "could not be read, the listeners stay as they are" in capsys.readouterr().out


def test_a_failed_look_is_repeated_until_it_works(event_gh: FakeEventGh, watched: Watched) -> None:
    watched.failed_looks = 2
    watched.in_background()
    until(lambda: watched.looks == 3)
    time.sleep(2)
    assert watched.looks == 3


def test_a_pull_that_cannot_be_read_after_its_event_is_read_again(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, reply("", 1, "HTTP 502"), event_gh.pull(7, MERGED_AT))
    event_gh.event(7)
    assert watched.watch() == 0
    assert watched.applied == [7]


def test_a_postponed_cleanup_is_noted_and_the_merge_is_not_reported_again(
    event_gh: FakeEventGh, watched: Watched
) -> None:
    watched.prune_codes = [DEFERRED_EXIT, 0]
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.event(7)
    assert watched.watch() == 0
    watched.watch(looks=2, until=False)
    assert watched.applied == [7]


def test_a_failed_post_merge_is_tried_again(event_gh: FakeEventGh, watched: Watched) -> None:
    watched.prune_codes = [1, 0]
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.event(7)
    assert watched.watch() == 0
    assert watched.applied == [7, 7]


def test_ten_pulls_at_once_are_each_reported_once(event_gh: FakeEventGh, watched: Watched) -> None:
    numbers = range(1, 11)
    event_gh.opens(*numbers)
    for number in numbers:
        event_gh.is_pull(number, event_gh.pull(number, f"2026-12-29T14:00:{number:02}Z"))
        event_gh.event(number, times=2)
    watched.in_background()
    until(lambda: len(watched.applied) >= 10)
    time.sleep(1)
    assert sorted(watched.applied) == list(numbers)


def test_the_status_follows_the_process_and_the_command_never_ends_silently(
    event_gh: FakeEventGh, tmp_path: Path
) -> None:
    state = tmp_path / "state.json"
    state.write_text(json.dumps({"last_polled_at": "2026-12-29T00:00:00Z", "repos": {}}))
    command = [sys.executable, str(SCRIPT), "--root", str(tmp_path), "--state", str(state), "--repo", REPO]
    watcher = subprocess.Popen(command, stdout=subprocess.PIPE, text=True)
    try:
        until(lambda: merge_watch_state.load_state(state).get(merge_watch_state.WATCHER_PID) == watcher.pid)
        assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 0
        watcher.terminate()
        shown = watcher.communicate(timeout=120)[0]
    finally:
        watcher.kill()
    assert "MERGE WATCHER ENDED: stopped from outside" in shown
    assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 1
