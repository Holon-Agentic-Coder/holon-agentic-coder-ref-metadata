import json
import subprocess
import sys
import threading
import time
from collections.abc import Callable
from pathlib import Path

import flow_changes
import loaded_code
import local_changes
import pytest
import timestamps

Make = Callable[[list[int], list[Path]], local_changes.Watch]


def stepped(pids: list[int], paths: list[Path]) -> local_changes.Watch:
    return local_changes.SteppedWatch(pids, paths, step=0.05)


def best(pids: list[int], paths: list[Path]) -> local_changes.Watch:
    return local_changes.watch(pids, paths, lambda _text: None)


@pytest.fixture(params=[stepped, best])
def make(request: pytest.FixtureRequest) -> Make:
    return request.param


def test_the_end_of_a_process_wakes_at_once(make: Make) -> None:
    process = subprocess.Popen(["sleep", "0.3"])
    threading.Thread(target=process.wait, daemon=True).start()
    watch = make([process.pid], [])
    began = time.monotonic()
    assert watch.wait(600) == [f"process {process.pid} ended"]
    assert time.monotonic() - began < 120
    watch.close()


def test_a_process_that_ended_before_the_watch_does_not_wake_again_and_again(make: Make) -> None:
    process = subprocess.Popen(["true"])
    process.wait()
    watch = make([process.pid], [])
    assert watch.wait(0.2) == []
    watch.close()


def test_a_written_file_and_a_new_file_in_a_folder_wake(make: Make, tmp_path: Path) -> None:
    log, folder = tmp_path / "runs.jsonl", tmp_path / "flows"
    log.write_text("")
    folder.mkdir()
    watch = make([], [log, folder])
    with log.open("a") as handle:
        handle.write("x\n")
    assert watch.wait(5) == [str(log)]
    (folder / "a.json").write_text("{}")
    assert watch.wait(5) == [str(folder)]
    assert watch.wait(0.1) == []
    watch.close()


def test_a_refusing_kernel_is_named_and_the_stepped_watch_takes_over(monkeypatch: pytest.MonkeyPatch) -> None:
    if sys.platform != "darwin":
        pytest.skip("only macOS has the kernel watch")

    def refuse(*_args: object) -> None:
        raise OSError("too many open files")

    monkeypatch.setattr(local_changes, "KernelWatch", refuse)
    said: list[str] = []
    assert isinstance(local_changes.watch([], [], said.append), local_changes.SteppedWatch)
    assert "too many open files" in said[0]


def register(root: Path, pid: int, claimed_at: str) -> None:
    folder = root / flow_changes.REGISTRY
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{pid}.json").write_text(json.dumps({"pid": pid, "claimed_at": claimed_at}))


def test_a_flow_that_ends_during_the_look_is_looked_at_again(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(flow_changes, "SETTLE_SECONDS", 0)
    flow = subprocess.Popen(["sleep", "60"])
    register(tmp_path, flow.pid, "2026-12-29T00:00:00Z")
    looks: list[float] = []

    def look() -> bool:
        looks.append(time.monotonic())
        flow.kill()
        flow.wait()
        return len(looks) == 2

    flow_changes.look_at_each_change(tmp_path, look)
    assert looks[1] - looks[0] < flow_changes.LOCAL_LOOK_SECONDS / 4


def test_a_new_flow_is_looked_at_when_its_start_limit_is_over(tmp_path: Path) -> None:
    fresh = timestamps.utc_now().strftime("%Y-%m-%dT%H:%M:%SZ")
    register(tmp_path, 1, fresh)
    changes = flow_changes.FlowChanges(tmp_path)
    assert 595 < changes._start_limit <= 605
    register(tmp_path, 1, "2026-12-29T00:00:00Z")
    assert flow_changes.FlowChanges(tmp_path)._start_limit == flow_changes.LOCAL_LOOK_SECONDS


def test_an_unreadable_registry_entry_is_named_and_the_others_are_watched(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    register(tmp_path, 1, "2026-12-29T00:00:00Z")
    (tmp_path / flow_changes.REGISTRY / "broken.json").write_text("{")
    flow_changes.FlowChanges(tmp_path)
    assert "broken.json could not be read" in capsys.readouterr().err


def test_an_alarm_is_due_again_after_its_repeat_time(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    assert flow_changes.seconds_to_repeat(state, 1200) == 1200
    state.write_text(json.dumps({"a": {"at": time.time() - 1100}, "b": {"at": time.time()}}))
    assert 95 < flow_changes.seconds_to_repeat(state, 1200) <= 100


def test_loaded_code_directories_and_look_at_each_change_renews_and_shortens_wait(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    dir_a, dir_b = tmp_path / "a", tmp_path / "b"
    dir_a.mkdir()
    dir_b.mkdir()
    file_a, file_b = dir_a / "one.py", dir_b / "two.py"
    file_a.write_text("x = 1\n")
    file_b.write_text("y = 2\n")
    code = loaded_code.LoadedCode([file_b, file_a], [])
    assert code.directories() == sorted([dir_a, dir_b])

    events: list[object] = []

    class FakeChanges:
        def __init__(self, _root: Path, watch_dirs: tuple[Path, ...] | list[Path] = ()) -> None:
            events.append(("watch", list(watch_dirs)))

        def wait(self, seconds: float = flow_changes.LOCAL_LOOK_SECONDS) -> list[str]:
            events.append(("wait", seconds))
            return []

    monkeypatch.setattr(flow_changes, "FlowChanges", FakeChanges)
    monkeypatch.setattr(code, "changed", lambda: ["one.py"])
    monkeypatch.setattr(code, "renew", lambda _say: events.append(("renew",)))
    looks = 0

    def look() -> bool:
        nonlocal looks
        looks += 1
        events.append(("look", looks))
        return looks == 2

    flow_changes.look_at_each_change(tmp_path, look, code=code)
    assert events == [
        ("watch", sorted([dir_a, dir_b])),
        ("renew",),
        ("look", 1),
        ("wait", loaded_code.JUST_WRITTEN_SECONDS + 1.0),
        ("renew",),
        ("watch", sorted([dir_a, dir_b])),
        ("renew",),
        ("look", 2),
    ]
