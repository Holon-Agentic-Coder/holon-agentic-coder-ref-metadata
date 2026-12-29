import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from datetime import timedelta
from pathlib import Path

import merge_handover
import merge_push
import merge_queue_watcher
import merge_watch_state
import pytest
from fake_event_gh import REPO, FakeEventGh, event_gh
from harness_shell import utc_now
from merge_queue_watcher_post import MergedPull

__all__ = ["event_gh"]

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
MERGED_AT = "2026-12-29T23:30:00Z"


def until(is_true: Callable[[], bool], seconds: float = 60) -> None:
    end = time.monotonic() + seconds
    while not is_true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)


def merged(number: int) -> MergedPull:
    return MergedPull(number, MERGED_AT, f"sha{number}", "head", "a title", "", "")


@pytest.fixture
def queue(tmp_path: Path) -> Path:
    path = merge_handover.queue_path(tmp_path / ".subagent")
    path.parent.mkdir()
    return path


def waiting(path: Path) -> set[int]:
    return {int(ref.split("#")[1]) for ref in merge_handover.read(path)[merge_handover.WAITING]}


def test_two_merges_within_ten_seconds_are_both_queued_by_a_watcher_that_goes_on(
    event_gh: FakeEventGh, queue: Path, tmp_path: Path
) -> None:
    event_gh.opens(7, 8, 9)
    for number in (7, 8, 9):
        event_gh.is_pull(number, event_gh.pull(number))
    state = queue.parent / "merge_queue_watcher_state.json"
    command = [sys.executable, str(SCRIPTS / "merge_queue_watcher.py"), "--root", str(tmp_path), "--repo", REPO]
    watcher = subprocess.Popen([*command, "--state", str(state)], stdout=subprocess.DEVNULL)
    try:
        until(lambda: len(event_gh.calls("event", "listen")) == 3)
        for number in (7, 8):
            event_gh.is_pull(number, event_gh.pull(number, MERGED_AT))
            event_gh.event(number)
            until(lambda found=number: found in waiting(queue))
        assert watcher.poll() is None
        event_gh.is_pull(9, event_gh.pull(9, MERGED_AT))
        event_gh.event(9)
        until(lambda: waiting(queue) == {7, 8, 9})
        assert watcher.poll() is None
    finally:
        watcher.terminate()
        watcher.wait(30)


def test_a_merge_that_only_the_look_finds_is_queued_too(queue: Path) -> None:
    state = queue.parent / "state.json"
    merge_watch_state.save_state(state, {"repos": {REPO: {"last_seen_merged_at": "2026-12-29T23:00:00Z"}}})
    node = {"number": 7, "mergedAt": MERGED_AT, "mergeCommit": {"oid": "sha7"}, "headRefName": "h", "title": "t"}
    page = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": [node | {"url": "", "body": ""}]}
    answer = json.dumps({"data": {"repository": {}, "search": page}})
    report, _ = merge_queue_watcher.poll_once(repos=[REPO], state_path=state, gh_call=lambda _args: answer)
    assert report.errors == []
    assert waiting(queue) == {7}


def test_a_queue_that_cannot_be_written_leaves_the_merge_unreported(queue: Path) -> None:
    queue.write_text("{")
    settings = merge_push.Settings((REPO,), queue.parent / "state.json")
    with pytest.raises(RuntimeError, match="unreadable queue"):
        merge_push.report_merge(settings, REPO, merged(7), None)
    queue.unlink()
    assert merge_push.report_merge(settings, REPO, merged(7), None)
    assert waiting(queue) == {7}


def test_an_entry_is_taken_once_and_does_not_come_back(queue: Path) -> None:
    merge_handover.put(queue, REPO, [merged(number) for number in range(1, 21)])
    taken: list[str] = []
    takers = [
        threading.Thread(target=lambda name=str(one): taken.extend(merge_handover.take(queue, [], name)))
        for one in range(8)
    ]
    for one in takers:
        one.start()
    for one in takers:
        one.join()
    assert sorted(taken) == sorted(f"{REPO}#{number}" for number in range(1, 21))
    merge_handover.put(queue, REPO, [merged(7)])
    assert waiting(queue) == set()


def test_only_entries_nobody_took_for_two_minutes_are_overdue(queue: Path) -> None:
    merge_handover.put(queue, REPO, [merged(7), merged(8)])
    merge_handover.take(queue, [f"{REPO}#7"], "post-merge")
    assert merge_handover.overdue(queue, utc_now() + timedelta(seconds=100)) == {}
    assert list(merge_handover.overdue(queue, utc_now() + timedelta(seconds=121))) == [f"{REPO}#8"]


def test_the_wait_ends_at_a_new_entry_and_at_once_when_one_was_left(queue: Path) -> None:
    command = [sys.executable, str(SCRIPTS / "merge_handover.py"), "--repo-root", str(queue.parents[1])]
    waiter = subprocess.Popen([*command, "--wait"], stdout=subprocess.PIPE, text=True)
    try:
        with pytest.raises(subprocess.TimeoutExpired):
            waiter.wait(2)
        merge_handover.put(queue, REPO, [merged(7)])
        assert json.loads(waiter.communicate(timeout=60)[0])["pull"] == f"{REPO}#7"
    finally:
        waiter.kill()
        waiter.wait()
    again = subprocess.run([*command, "--wait"], capture_output=True, text=True, timeout=60)
    assert json.loads(again.stdout)["pull"] == f"{REPO}#7"
    short = f"{REPO.split('/')[1]}#7"
    first = subprocess.run([*command, "--take", short, "--by", "a"], capture_output=True, text=True, timeout=60)
    second = subprocess.run([*command, "--take", short, "--by", "b"], capture_output=True, text=True, timeout=60)
    assert (first.returncode, second.returncode) == (0, 1)
    assert "not waiting, so not taken" in second.stderr
