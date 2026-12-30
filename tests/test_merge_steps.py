import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path

import merge_handover
import merge_push
import merge_queue_watcher
import merge_steps
import merge_watch_state
import pytest
from fake_event_gh import REPO, FakeEventGh, event_gh
from merge_queue_post_merge import POSTPONED_EXIT
from merge_queue_watcher_post import MergedPull, RepoApplyResult

__all__ = ["event_gh"]

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FAKE_UV = """#!%s -I
import pathlib, sys, time
home = pathlib.Path(%r)
with (home / "steps.log").open("a") as log:
    log.write(sys.argv[3] + "\\n")
while "main_ci_check" in sys.argv[3] and not (home / "main-is-green").exists():
    time.sleep(0.05)
"""


FAKE_HOST = """#!%s -I
import pathlib, sys
flow = pathlib.Path(%r) / "flow-lives"
if pathlib.Path(sys.argv[0]).name == "ps" and flow.exists():
    print("4711 /opt/tools/holon/bin/python /home/me/.local/bin/holon flow intent.json")
"""


def until(is_true: Callable[[], bool], seconds: float = 60) -> None:
    end = time.monotonic() + seconds
    while not is_true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)


def merged(number: int) -> MergedPull:
    return MergedPull(number, f"2026-12-30T12:41:{number:02}Z", f"sha{number}", "head", "a title", "", "")


class Steps:
    def __init__(self) -> None:
        self.batches: list[list[int]] = []
        self.prune_codes: list[int] = []
        self.gate = threading.Event()
        self.gate.set()

    def apply(self, repo: str, pulls: Sequence[MergedPull]) -> RepoApplyResult:
        self.batches.append([pull.number for pull in pulls])
        assert self.gate.wait(60)
        return RepoApplyResult(repo, [], True, self.prune_codes.pop(0) if self.prune_codes else 0)


@pytest.fixture
def steps(monkeypatch: pytest.MonkeyPatch) -> Steps:
    monkeypatch.setattr(merge_steps, "FIRST_RETRY_SECONDS", 0.1)
    return Steps()


@pytest.fixture
def state(tmp_path: Path) -> Path:
    return tmp_path / "state.json"


def worker(state: Path, steps: Steps, said: list[str] | None = None) -> merge_steps.StepWorker:
    return merge_steps.StepWorker(state, (REPO,), steps.apply, (said if said is not None else []).append)


def report(state: Path, number: int, to: merge_steps.StepWorker) -> None:
    assert merge_push.report_merge(merge_push.Settings((REPO,), state), REPO, merged(number), to)


def waiting(state: Path) -> set[int]:
    return {int(ref.split("#")[1]) for ref in merge_handover.read(merge_handover.queue_path(state.parent))["waiting"]}


def due(state: Path) -> list[int]:
    return [entry["number"] for entry in merge_watch_state.load_state(state)["repos"][REPO][merge_steps.STEPS_DUE]]


class Host:
    def __init__(self, gh: FakeEventGh, folder: Path) -> None:
        self.gh = gh
        self.root = folder / "root"
        self.state = self.root / ".subagent" / "state.json"
        self.log = gh.home / "steps.log"
        self.said = folder / "said.log"
        (self.root / ".agents" / "scripts").mkdir(parents=True)
        for name, text in (("uv", FAKE_UV), ("ps", FAKE_HOST), ("docker", FAKE_HOST)):
            (gh.home / name).write_text(text % (sys.executable, str(gh.home)))
            (gh.home / name).chmod(0o755)
        gh.opens(7, 8)
        for number in (7, 8):
            gh.is_pull(number, gh.pull(number))
        script = [sys.executable, str(SCRIPTS / "merge_queue_watcher.py"), "--apply", "--repo", REPO]
        with self.said.open("w") as said:
            self.watcher = subprocess.Popen(
                [*script, "--root", str(self.root), "--state", str(self.state)],
                stdout=said,
                env={**os.environ, "HOME": str(folder)},
            )
        until(lambda: len(gh.calls("event", "listen")) == 2)

    def merges(self, number: int, at: str) -> None:
        self.gh.is_pull(number, self.gh.pull(number, at))
        self.gh.event(number)

    def ran(self, step: str) -> int:
        return self.log.read_text().count(step) if self.log.exists() else 0

    def end(self) -> None:
        (self.gh.home / "main-is-green").touch()
        self.watcher.terminate()
        self.watcher.wait(30)


@pytest.fixture
def host(event_gh: FakeEventGh, tmp_path: Path) -> Iterator[Host]:
    made = Host(event_gh, tmp_path)
    yield made
    made.end()


def test_a_merge_during_the_steps_of_the_one_before_is_queued_at_once(host: Host) -> None:
    host.merges(7, "2026-12-30T12:40:55Z")
    until(lambda: host.ran("main_ci_check") == 1)
    host.merges(8, "2026-12-30T12:41:12Z")
    until(lambda: waiting(host.state) == {7, 8}, seconds=20)
    assert host.ran("main_ci_check") == 1
    (host.gh.home / "main-is-green").touch()
    until(lambda: host.ran("main_ci_check") == 2)
    until(lambda: due(host.state) == [])
    assert host.watcher.poll() is None


def test_no_fast_forward_while_a_flow_lives_and_it_is_done_when_the_flow_has_ended(host: Host) -> None:
    (host.gh.home / "flow-lives").touch()
    (host.gh.home / "main-is-green").touch()
    host.merges(7, "2026-12-30T12:40:55Z")
    until(lambda: "POSTPONED" in host.said.read_text() and "flow process 4711" in host.said.read_text())
    assert waiting(host.state) == {7}
    assert (host.ran("sync_main"), host.ran("install"), due(host.state)) == (0, 0, [7])
    (host.gh.home / "flow-lives").unlink()
    host.merges(8, "2026-12-30T12:41:12Z")
    until(lambda: due(host.state) == [] and host.ran("post_merge_prune") >= 1)
    steps = host.log.read_text().splitlines()
    assert (
        steps.index(next(step for step in steps if "install" in step))
        == steps.index(".agents/scripts/sync_main.py") + 1
    )


def test_merges_during_the_steps_are_the_next_batch(state: Path, steps: Steps) -> None:
    made = worker(state, steps)
    steps.gate.clear()
    with made.working():
        report(state, 7, made)
        until(lambda: steps.batches == [[7]])
        report(state, 8, made)
        report(state, 9, made)
        assert waiting(state) == {7, 8, 9}
        steps.gate.set()
    assert steps.batches == [[7], [8, 9]]
    assert due(state) == []


def test_steps_that_a_stopped_watcher_left_are_run_by_the_next_one(state: Path, steps: Steps) -> None:
    first = worker(state, steps)
    steps.gate.clear()
    with pytest.raises(SystemExit), first.working():
        report(state, 7, first)
        until(lambda: steps.batches == [[7]])
        raise SystemExit(143)
    assert due(state) == [7]
    steps.gate.set()
    until(lambda: due(state) == [])
    report(state, 8, worker(state, steps))
    with worker(state, steps).working():
        pass
    assert steps.batches == [[7], [8]]


def test_two_watchers_do_not_run_the_same_steps_twice(state: Path, steps: Steps) -> None:
    first, second = worker(state, steps), worker(state, steps)
    steps.gate.clear()
    with first.working(), second.working():
        report(state, 7, first)
        second.notice()
        until(lambda: steps.batches == [[7]])
        time.sleep(0.3)
        steps.gate.set()
    assert steps.batches == [[7]]


def test_postponed_steps_are_named_once_stay_due_and_are_done_when_the_flow_has_ended(
    state: Path, steps: Steps, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(merge_steps, "POSTPONED_SECONDS", 0.1)
    said: list[str] = []
    steps.prune_codes = [POSTPONED_EXIT] * 5
    made = worker(state, steps, said)
    with made.working():
        report(state, 7, made)
        until(lambda: len(steps.batches) == 3)
        assert due(state) == [7]
        until(lambda: due(state) == [])
    assert steps.batches == [[7]] * 6
    assert [text for text in said if "due:" in text] == [f"; due: {REPO}#7"]
    assert said[-1] == f"steps finished: {REPO}#7"


def test_failed_steps_are_named_tried_again_and_stop_no_merge(state: Path, steps: Steps) -> None:
    said: list[str] = []
    steps.prune_codes = [1, 1, 0]
    made = worker(state, steps, said)
    with made.working():
        report(state, 7, made)
        until(lambda: due(state) == [])
        report(state, 8, made)
    assert steps.batches == [[7], [7], [7], [8]]
    assert [text for text in said if "ERROR" in text and "prune exited 1" in text] == said[:2]


def test_steps_that_always_fail_do_not_hold_the_end_and_stay_due(state: Path, steps: Steps) -> None:
    steps.prune_codes = [1] * 50
    made = worker(state, steps)
    with made.working():
        report(state, 7, made)
    assert due(state) == [7]
    assert len(steps.batches) <= merge_steps.TRIES_AT_THE_END + 1


def test_a_merge_that_only_the_look_finds_gets_its_steps_later(state: Path) -> None:
    merge_watch_state.save_state(state, {"repos": {REPO: {"last_seen_merged_at": "2026-12-30T12:00:00Z"}}})
    answer = (
        '{"data": {"repository": {}, "search": {"pageInfo": {"hasNextPage": false, "endCursor": null}, "nodes": ['
        '{"number": 7, "mergedAt": "2026-12-30T12:41:00Z", "mergeCommit": {"oid": "x"}, "headRefName": "h"}]}}}'
    )
    found, _ = merge_queue_watcher.poll_once(
        repos=(REPO,), state_path=state, gh_call=lambda _args: answer, is_steps_later=True
    )
    assert [pull.number for pull in found.batches[0].merges] == [7]
    assert (waiting(state), due(state)) == ({7}, [7])
