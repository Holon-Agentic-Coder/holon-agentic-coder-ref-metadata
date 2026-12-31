import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from datetime import timedelta
from pathlib import Path

import engine_in_use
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


def late(path: Path, minutes: float) -> list[str]:
    return [one.ref for one in merge_handover.overdue(path, utc_now() + timedelta(minutes=minutes))]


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
        merge_push.report_merge(settings, REPO, merged(7))
    queue.unlink()
    assert merge_push.report_merge(settings, REPO, merged(7))
    assert waiting(queue) == {7}


def test_an_entry_is_taken_once_and_does_not_come_back(queue: Path) -> None:
    merge_handover.put(queue, REPO, [merged(number) for number in range(1, 21)])
    taken: list[str] = []
    takers = [
        threading.Thread(target=lambda name=str(one): taken.extend(merge_handover.take(queue, None, name)))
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
    assert late(queue, 1.5) == []
    assert late(queue, 2.1) == [f"{REPO}#8"]


def test_a_handler_that_died_after_taking_alarms_and_its_entry_can_be_put_back(queue: Path) -> None:
    refs = [f"{REPO}#7", f"{REPO}#8"]
    merge_handover.put(queue, REPO, [merged(7), merged(8)])
    merge_handover.take(queue, None, "died")
    assert list(merge_handover.done(queue, refs[:1])) == refs[:1]
    assert late(queue, 29) == []
    assert late(queue, 31) == refs[1:]
    assert (
        "taken by died and not reported done" in merge_handover.overdue(queue, utc_now() + timedelta(hours=1))[0].detail
    )
    assert list(merge_handover.put_back(queue, refs)) == refs[1:]
    assert waiting(queue) == {8}
    merge_handover.take(queue, refs, "second")
    merge_handover.done(queue, refs)
    assert late(queue, 600) == []
    merge_handover.put(queue, REPO, [merged(7), merged(8)])
    assert waiting(queue) == set()


def test_a_postponed_entry_is_quiet_while_a_flow_lives_and_due_at_once_after_it(
    queue: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    living = ["flow a (pid 1)", "the containers cannot be read"]
    monkeypatch.setattr(engine_in_use, "reasons", lambda root, is_launch: living if root == queue.parents[1] else [])
    refs = [f"{REPO}#7", f"{REPO}#8"]
    merge_handover.put(queue, REPO, [merged(7), merged(8), merged(9)])
    merge_handover.take(queue, refs, "a")
    assert list(merge_handover.postpone(queue, [refs[0], f"{REPO}#9"])) == refs[:1]
    assert late(queue, 60 * 24) == [f"{REPO}#9", refs[1]]
    del living[0]
    assert late(queue, 29) == [f"{REPO}#9"]
    assert refs[0] in late(queue, 31)
    living.clear()
    assert late(queue, 1) == refs[:1]
    detail = merge_handover.overdue(queue, utc_now())[0].detail
    assert "no flow lives any more: fast-forward and installation are due" in detail


def test_a_note_does_not_hide_a_damaged_entry_or_a_time_in_the_future(
    queue: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(engine_in_use, "reasons", lambda root, is_launch: ["flow a (pid 1)"])
    good = {"taken_at": MERGED_AT, "postponed_at": MERGED_AT}
    entries = {
        "o/r#1": good,
        "o/r#2": {**good, "taken_at": None},
        "o/r#3": {**good, "postponed_at": "2099-01-01T00:00:00Z"},
        "o/r#4": {**good, "postponed_at": "soon"},
    }
    soon = (utc_now() + timedelta(minutes=4)).isoformat()
    entries["o/r#5"] = {**good, "postponed_at": soon}
    queue.write_text(json.dumps({"waiting": {}, "taken": entries, "done": {}}))
    found = merge_handover.overdue(queue, utc_now())
    assert [one.ref for one in found] == ["o/r#2", "o/r#3", "o/r#4"]
    assert all("damaged entry" in one.detail and "are due" not in one.detail for one in found)


def test_an_entry_taken_again_is_no_longer_postponed(queue: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(engine_in_use, "reasons", lambda root, is_launch: ["flow a (pid 1)"])
    ref = f"{REPO}#7"
    merge_handover.put(queue, REPO, [merged(7)])
    merge_handover.take(queue, [ref], "a")
    merge_handover.postpone(queue, [ref])
    merge_handover.put_back(queue, [ref])
    merge_handover.take(queue, [ref], "b")
    assert late(queue, 31) == [ref]


def test_postponing_is_refused_without_a_live_flow_and_for_an_entry_nobody_took(
    queue: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    living: list[str] = []
    monkeypatch.setattr(engine_in_use, "reasons", lambda root, is_launch: living)
    merge_handover.put(queue, REPO, [merged(7), merged(8)])
    merge_handover.take(queue, [f"{REPO}#7"], "a")
    before = queue.read_text()
    command = ["--repo-root", str(queue.parents[1]), "--postpone"]
    with pytest.raises(SystemExit, match="no flow lives"):
        merge_handover.main([*command, f"{REPO}#7"])
    living.append("flow a (pid 1)")
    assert merge_handover.main([*command, f"{REPO}#8"]) == 1
    assert "not taken, so nothing changed" in capsys.readouterr().err
    assert queue.read_text() == before
    assert merge_handover.main([*command, f"{REPO}#7"]) == 0
    assert "postponed_at" in capsys.readouterr().out


def test_a_folder_that_cannot_be_written_does_not_end_the_watcher(
    event_gh: FakeEventGh, queue: Path, tmp_path: Path
) -> None:
    event_gh.opens(7)
    event_gh.is_pull(7, event_gh.pull(7, MERGED_AT))
    (queue.parent / f".{queue.name}.tmp").mkdir()
    log = tmp_path / "log"
    command = [sys.executable, str(SCRIPTS / "merge_queue_watcher.py"), "--root", str(tmp_path), "--repo", REPO]
    with log.open("w") as out:
        watcher = subprocess.Popen([*command, "--state", str(queue.parent / "state.json")], stdout=out)
    try:
        until(lambda: bool(event_gh.calls("event", "listen")))
        event_gh.event(7)
        until(lambda: "the queue of merges could not be written" in log.read_text())
        assert watcher.poll() is None
        (queue.parent / f".{queue.name}.tmp").rmdir()
        until(lambda: queue.exists() and waiting(queue) == {7})
        assert watcher.poll() is None
    finally:
        watcher.terminate()
        watcher.wait(30)


def test_a_linked_worktree_uses_the_queue_of_the_root_and_an_empty_one_says_so(
    queue: Path, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    linked = tmp_path / "apps" / "linked"
    linked.mkdir(parents=True)
    (linked / ".git").write_text(f"gitdir: {tmp_path}/.git/worktrees/linked\n")
    command = ["--repo-root", str(linked), "--take-all", "--by", "a"]
    assert merge_handover.main(command) == 0
    assert f"nothing in the queue {queue}" in capsys.readouterr().err
    merge_handover.put(queue, REPO, [merged(7)])
    assert merge_handover.main(command) == 0
    assert json.loads(capsys.readouterr().out)["pull"] == f"{REPO}#7"
    assert merge_handover.main(["--repo-root", str(linked), "--done", f"{REPO}#8"]) == 1
    assert "not taken, so nothing changed" in capsys.readouterr().err


def test_a_merge_of_the_harness_is_queued_and_gets_no_steps_meant_for_the_targets(queue: Path, tmp_path: Path) -> None:
    harness = merge_queue_watcher.HARNESS_REPO
    assert harness in merge_queue_watcher.DEFAULT_REPOS
    state = queue.parent / "state.json"
    merge_watch_state.save_state(state, {"repos": {harness: {"last_seen_merged_at": "2026-12-29T23:00:00Z"}}})
    node = {"number": 7, "mergedAt": MERGED_AT, "mergeCommit": {"oid": "sha7"}, "headRefName": "h", "title": "t"}
    page = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": [node | {"url": "", "body": ""}]}
    answer = json.dumps({"data": {"repository": {}, "search": page}})
    ran: list[object] = []

    def runner(command: Sequence[str], cwd: Path, /) -> tuple[int, str, str]:
        ran.append((command, cwd))
        return 1, "", "no such worktree"

    options = ["--once", "--apply", "--root", str(tmp_path), "--state", str(state), "--repo", harness]
    assert merge_queue_watcher.main(options, gh_call=lambda _args: answer, cmd_runner=runner) == 0
    assert ran == []
    assert set(merge_handover.read(queue)[merge_handover.WAITING]) == {f"{harness}#7"}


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
    assert "not waiting, so nothing changed" in second.stderr
