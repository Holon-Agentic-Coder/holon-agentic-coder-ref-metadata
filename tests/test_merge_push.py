import contextlib
import fcntl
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

import local_changes
import merge_push
import merge_queue_watcher
import merge_queue_watcher_gh
import merge_steps
import merge_watch_state
import pull_announcements
import pull_listeners
import pytest
from cleanup_guard import DEFERRED_EXIT
from fake_event_gh import REPO, FakeEventGh, event_gh, reply
from harness_shell import utc_now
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
        steps = merge_steps.StepWorker(self.state_path, (REPO,), self.apply, merge_push.say)
        return merge_push.MergeWatch(settings, merge_queue_watcher.run_gh_args, look or self.look, steps).run()

    def in_background(self) -> None:
        self.thread = threading.Thread(target=self._until_ended, daemon=True)
        self.thread.start()

    def _until_ended(self) -> None:
        with contextlib.suppress(SystemExit):
            self.watch(until=False)

    def problem_later(self) -> str:
        blind = merge_watch_state.load_state(self.state_path)
        with (self.state_path.with_name(f".{self.state_path.name}.watcher.lock")).open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            later = utc_now() + merge_watch_state.BLIND_GRACE * 2
            problem = merge_watch_state.push_problem(self.state_path, blind, later)
        return problem[0] if problem else ""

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
    monkeypatch.setattr(merge_steps, "FIRST_RETRY_SECONDS", 0.3)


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
    assert not merge_push.report_merge(settings, REPO, late, None)
    missed = MergedPull(6, "2026-12-29T13:59:00Z", "sha6", "h")
    assert merge_push.report_merge(settings, REPO, missed, None)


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
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    event_gh.opens(7)
    event_gh.refuse(7)
    assert watched.watch(looks=3) == 0
    assert f"listener for {REPO}#7 ended with exit code 1: subscription limit reached" in capsys.readouterr().out
    # why: the watcher ends right after the third look and can stop that listener before it has written its call
    assert len(event_gh.calls("event", "listen")) >= 2
    assert "not every open pull request" in watched.problem_later()


def test_tries_come_with_growing_pauses(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 5.0)
    retry = merge_push.Retry()
    pauses = [round(retry.next_due() - time.monotonic()) for _ in range(10)]
    assert pauses == [5, 10, 20, 40, 80, 160, 300, 300, 300, 300]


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


def test_a_merge_that_the_search_does_not_show_yet_is_read_itself(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7, 8)
    watched.in_background()
    until(lambda: watched.looks == 2)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.opens(8)
    event_gh.cut(8)
    until(lambda: watched.applied == [7])


def test_a_merge_while_no_watcher_ran_is_reported_by_the_next_one(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    watched.watch(looks=1, until=False)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.opens()
    assert watched.watch() == 0
    assert watched.applied == [7]


def test_unreadable_bytes_do_not_silence_a_listener(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    event_gh.fault(7, "writes bytes that are no text")
    event_gh.event(7)
    assert watched.watch() == 0


def test_a_listener_that_never_attaches_is_named_and_its_merge_is_found(
    event_gh: FakeEventGh, watched: Watched, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(pull_listeners, "ATTACH_SECONDS", 2.0)
    event_gh.opens(7, 8)
    event_gh.fault(8, "hang")
    watched.in_background()
    until(lambda: watched.looks == 2)
    assert "not every open pull request" in watched.problem_later()
    event_gh.is_pull(8, event_gh.pull(8, MERGED_AT))
    event_gh.opens(7)
    until(lambda: watched.applied == [8])
    assert f"listener for {REPO}#8 ended with exit code 124: it did not attach in time" in capsys.readouterr().out


def test_a_listener_that_dies_after_attaching_waits_longer_each_time(
    event_gh: FakeEventGh, watched: Watched, monkeypatch: pytest.MonkeyPatch
) -> None:
    pauses: list[float] = []

    class Counted(merge_push.Retry):
        def next_due(self) -> float:
            pauses.append(self._pause)
            return super().next_due()

    monkeypatch.setattr(merge_push, "Retry", Counted)
    event_gh.opens(7)
    event_gh.fault(7, "dies")
    watched.in_background()
    until(lambda: len(pauses) >= 4)
    assert pauses[:4] == [0.3, 0.6, 1.2, 2.4]


def test_a_gh_without_an_answer_is_a_failed_look(monkeypatch: pytest.MonkeyPatch, event_gh: FakeEventGh) -> None:
    monkeypatch.setattr(merge_queue_watcher_gh, "GH_SECONDS", 0.2)
    (event_gh.home / "gh").write_text("#!/bin/sh\nexec sleep 60\n")
    with pytest.raises(RuntimeError, match="no answer within"):
        merge_queue_watcher.run_gh_args(["api", "x"])


def test_a_deleted_announcement_folder_is_made_again(event_gh: FakeEventGh, watched: Watched) -> None:
    watched.in_background()
    until(lambda: watched.looks == 1)
    folder = watched.root / pull_announcements.FOLDER
    folder.rmdir()
    until(folder.is_dir)
    event_gh.opens(8)
    (folder / "mine").touch()
    until(lambda: len(event_gh.calls("event", "listen")) == 1)


def watcher_process(folder: Path, state: Path, *more: str, repo: str = REPO) -> subprocess.Popen[bytes]:
    command = [sys.executable, str(SCRIPT), "--root", str(folder), "--state", str(state), "--repo", repo, *more]
    return subprocess.Popen(command, stdout=subprocess.DEVNULL)


def named_watcher(state: Path) -> int | None:
    return merge_watch_state.load_state(state).get(merge_watch_state.WATCHER_PID)


def test_the_sign_of_life_goes_from_a_killed_watcher_to_the_second_one(event_gh: FakeEventGh, tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    first = watcher_process(tmp_path, state)
    until(lambda: named_watcher(state) == first.pid)
    second = watcher_process(tmp_path, state)
    try:
        until(lambda: len(event_gh.calls("api", f"repos/{REPO}/pulls?state=open&per_page=100&page=1")) >= 2)
        merge_queue_watcher.main(["--once", "--state", str(state), "--repo", REPO], gh_call=lambda _args: "{}")
        assert named_watcher(state) == first.pid
        assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 0
        first.kill()
        first.wait()
        until(lambda: named_watcher(state) == second.pid)
        assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 0
    finally:
        for one in (first, second):
            one.kill()
            one.wait()
    assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 1


@pytest.mark.parametrize("way", ["stopped", "merged"])
def test_a_waiting_second_watcher_ends_at_once(event_gh: FakeEventGh, tmp_path: Path, way: str) -> None:
    state = tmp_path / "state.json"
    event_gh.opens(7)
    first = watcher_process(tmp_path, state, repo="Holon-Agentic-Coder/another")
    until(lambda: named_watcher(state) == first.pid)
    second = watcher_process(tmp_path, state, *(["--until-merge"] if way == "merged" else []))
    try:
        until(lambda: any(f"/{REPO}/" in args[3] for args in event_gh.calls("event", "listen")))
        if way == "stopped":
            second.terminate()
        else:
            event_gh.is_pull(7, event_gh.pull(7, "2026-12-29T14:00:00Z"))
            event_gh.opens()
            (tmp_path / pull_announcements.FOLDER / "look").touch()
        assert second.wait(60) == (143 if way == "stopped" else 0)
        assert first.poll() is None
    finally:
        for one in (first, second):
            one.kill()
            one.wait()


def test_a_merge_that_another_watcher_reported_still_ends_the_wait_for_it(
    event_gh: FakeEventGh, watched: Watched, capsys: pytest.CaptureFixture[str]
) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7))

    def merged_and_reported_elsewhere() -> merge_push.Look:
        event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
        with merge_watch_state.locked(watched.state_path):
            state = merge_watch_state.load_state(watched.state_path)
            state["repos"].setdefault(REPO, {})[merge_watch_state.REPORTED] = {"7": MERGED_AT}
            merge_watch_state.save_state(watched.state_path, state)
        event_gh.event(7)
        return watched.look()

    assert watched.watch(look=merged_and_reported_elsewhere) == 0
    assert watched.applied == []
    assert f"{REPO}#7 is merged and was reported before" in capsys.readouterr().out


def test_the_pause_after_a_failed_look_grows_whatever_the_listeners_say(
    event_gh: FakeEventGh, watched: Watched, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 1.0)
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7))
    watched.failed_looks = 1000
    watched.in_background()
    until(lambda: watched.looks >= 2)
    looks, end = watched.looks, time.monotonic() + 15
    while time.monotonic() < end:
        event_gh.event(7)
        time.sleep(0.5)
    assert 1 <= watched.looks - looks <= 4


def test_a_deleted_state_file_names_the_watcher_again(event_gh: FakeEventGh, tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    watcher = watcher_process(tmp_path, state)
    try:
        until(lambda: named_watcher(state) == watcher.pid)
        until(lambda: (tmp_path / pull_announcements.FOLDER).is_dir())
        state.unlink()
        (tmp_path / pull_announcements.FOLDER / "look").touch()
        until(lambda: named_watcher(state) == watcher.pid)
        assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 0
    finally:
        watcher.kill()
        watcher.wait()


def test_the_interval_way_is_the_sign_of_life_once_the_push_watcher_has_ended(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    merge_watch_state.record_watcher(state, 1)
    merge_watch_state.record_end(state, 1)
    merge_queue_watcher.main(
        ["--interval", "1", "--max-cycles", "1", "--state", str(state), "--repo", REPO],
        gh_call=lambda _args: json.dumps(
            {"data": {"repository": {}, "search": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": []}}}
        ),
    )
    assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 0


def test_a_failing_github_with_a_listener_down_is_asked_with_growing_pauses(
    event_gh: FakeEventGh, watched: Watched, monkeypatch: pytest.MonkeyPatch
) -> None:
    event_gh.opens(7)
    watched.in_background()
    until(lambda: watched.looks >= 2)
    event_gh.answers("open.json", *[reply("", 1, "HTTP 502")] * 50)
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 1.0)
    looks = watched.looks
    os.kill(int((event_gh.home / "pid-7").read_text()), signal.SIGKILL)
    time.sleep(10)
    assert 1 <= watched.looks - looks <= 6


def test_a_reused_process_number_is_no_sign_of_life(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    merge_watch_state.record_watcher(state, os.getpid())
    assert merge_queue_watcher.main(["--status", "--state", str(state)]) == 1


def test_a_process_whose_arguments_are_no_text_stops_no_watcher(event_gh: FakeEventGh) -> None:
    odd = subprocess.Popen([b"sh", b"-c", b"sleep 60; : \xff\xfe"], start_new_session=True)
    try:
        pull_listeners.end_orphans()
    finally:
        os.killpg(odd.pid, signal.SIGKILL)
        odd.wait()


def test_a_refused_listener_keeps_its_pause_whatever_else_brings_a_look(
    event_gh: FakeEventGh, watched: Watched, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(merge_push, "FIRST_RETRY_SECONDS", 600.0)
    event_gh.opens(7, 8)
    event_gh.fault(7, "dies")
    watched.in_background()
    until(lambda: watched.looks >= 2)
    for number in range(3):
        looks = watched.looks
        (watched.root / pull_announcements.FOLDER / f"other-{number}").touch()
        until(lambda before=looks: watched.looks > before)
    starts = [args for args in event_gh.calls("event", "listen") if args[3].endswith("/pull/7")]
    assert len(starts) == 1


def test_a_subscription_that_cannot_be_renewed_counts_as_broken(event_gh: FakeEventGh, watched: Watched) -> None:
    event_gh.opens(7)
    event_gh.fault(7, "expires")
    watched.in_background()
    until(lambda: bool(merge_watch_state.load_state(watched.state_path).get(merge_watch_state.BLIND_SINCE)))
    until(lambda: watched.looks >= 2)
    time.sleep(1)
    assert merge_watch_state.load_state(watched.state_path).get(merge_watch_state.BLIND_SINCE)


def test_the_listener_of_a_killed_watcher_is_ended_by_the_next_one(event_gh: FakeEventGh, tmp_path: Path) -> None:
    event_gh.opens(7)
    command = [sys.executable, str(SCRIPT), "--root", str(tmp_path), "--state", str(tmp_path / "s"), "--repo", REPO]
    watcher = subprocess.Popen(command, stdout=subprocess.DEVNULL)
    noted = event_gh.home / "pid-7"
    until(noted.exists)
    until(lambda: bool(noted.read_text()))
    listener = int(noted.read_text())
    watcher.kill()
    watcher.wait()
    assert local_changes.is_alive(listener)
    pull_listeners.end_orphans()
    until(lambda: not local_changes.is_alive(listener))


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
