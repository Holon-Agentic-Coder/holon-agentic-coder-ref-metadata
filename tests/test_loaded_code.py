from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable, Generator
from pathlib import Path

import loaded_code
import pytest
from loaded_code import LoadedCode

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
LONG_AGO = 1_700_000_000
OLD_WORDS, NEW_WORDS = "no main conversation is recorded", "the new code speaks"


def put(path: Path, text: str, age: int) -> None:
    fresh = path.with_suffix(".new")
    fresh.write_text(text, encoding="utf-8")
    os.utime(fresh, (LONG_AGO + age, LONG_AGO + age))
    fresh.replace(path)


def eventually(is_true: Callable[[], bool]) -> bool:
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if is_true():
            return True
        time.sleep(0.05)
    return False


class Loop:
    def __init__(self, folder: Path) -> None:
        self.agents = folder / "checkout" / ".agents"
        self.scripts = self.agents / "scripts"
        shutil.copytree(SCRIPTS.parent, self.agents, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        for path in self.agents.rglob("*"):
            os.utime(path, (LONG_AGO, LONG_AGO))
        script = self.scripts / "wake_orchestrator.py"
        self.text = script.read_text(encoding="utf-8").replace("INTERVAL_SECONDS = 30", "INTERVAL_SECONDS = 0.1")
        put(script, self.text, 0)
        self.home = folder / "home"
        self.log = self.home / ".holon" / "limit-watch" / "wake.log"
        self.first = self.start()

    def start(self) -> subprocess.Popen[bytes]:
        command = [sys.executable, str(self.scripts / "wake_orchestrator.py"), "--loop"]
        return subprocess.Popen(command, env={**os.environ, "HOME": str(self.home), "PYTHONDONTWRITEBYTECODE": "1"})

    def count(self, text: str) -> int:
        return self.log.read_text(encoding="utf-8").count(text) if self.log.is_file() else 0

    def says(self, text: str, times: int = 1) -> bool:
        return eventually(lambda: self.count(text) >= times)

    def change(self, old: str, new: str, age: int) -> None:
        assert old in self.text
        put(self.scripts / "wake_orchestrator.py", self.text.replace(old, new), age)


@pytest.fixture
def running(tmp_path: Path) -> Generator[Loop]:
    loop = Loop(tmp_path)
    try:
        assert loop.says(OLD_WORDS)
        yield loop
    finally:
        loop.first.kill()
        loop.first.wait()


def test_a_running_loop_goes_on_with_the_new_code_in_the_same_process(running: Loop) -> None:
    running.change(OLD_WORDS, NEW_WORDS, 5)
    assert running.says("wake_orchestrator.py changed; starting again with the new code")
    assert running.says(NEW_WORDS, times=3)
    assert running.first.poll() is None
    assert running.count("starting again") == 1


def test_a_changed_module_of_the_loop_counts_too(running: Loop) -> None:
    module = next(running.agents.rglob("limit_reset.py"))
    put(module, module.read_text(encoding="utf-8") + "\n", 5)
    assert running.says("limit_reset.py changed; starting again")


def test_a_version_that_cannot_be_loaded_leaves_the_old_code_running_until_it_is_repaired(running: Loop) -> None:
    running.change("import notify_ntfy\n", "import a_module_that_is_missing\n", 5)
    assert running.says("the new code cannot be loaded, so the old code goes on: exit code 1: ModuleNotFoundError")
    assert running.says(OLD_WORDS, times=running.count(OLD_WORDS) + 2)
    running.change(OLD_WORDS, NEW_WORDS, 9)
    assert running.says(NEW_WORDS)
    assert running.first.poll() is None


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ('"--loop", action', '"--rounds", action'),
        ("        if args.trial:", "        an_undefined_name\n        if args.trial:"),
    ],
)
def test_a_version_whose_start_fails_is_not_started(running: Loop, old: str, new: str) -> None:
    running.change(old, new, 5)
    assert running.says("the new code cannot be loaded, so the old code goes on")
    assert running.says(OLD_WORDS, times=running.count(OLD_WORDS) + 2)
    assert running.first.poll() is None


def test_a_start_that_fails_after_its_trial_leaves_the_reason_in_the_log(running: Loop) -> None:
    running.change("        keep_errors(", "        an_undefined_name\n        keep_errors(", 5)
    assert running.first.wait(timeout=30) == 1
    assert running.says("NameError: name 'an_undefined_name' is not defined")


@pytest.fixture
def started(monkeypatch: pytest.MonkeyPatch) -> list[object]:
    # why: a real exec would replace the test run itself, which then ends without a failure
    commands: list[object] = []
    monkeypatch.setattr(os, "execv", lambda *command: commands.append(command))
    return commands


def test_files_that_are_still_being_written_are_not_started(tmp_path: Path, started: list[object]) -> None:
    changed, other = tmp_path / "changed.py", tmp_path / "other.py"
    put(changed, "", 0)
    put(other, "", 0)
    code = LoadedCode([changed, other], [str(tmp_path / "python")])
    said: list[str] = []
    put(changed, "", 5)
    other.touch()
    code.renew(said.append)
    assert said == []
    put(other, "", 5)
    code.renew(said.append)
    assert (len(said), started) == (1, [])


def test_files_that_change_during_the_trial_are_not_started(tmp_path: Path, started: list[object]) -> None:
    changed = tmp_path / "changed.py"
    put(changed, "", 0)
    write = f"import pathlib; pathlib.Path({str(changed)!r}).write_text('more')"
    code = LoadedCode([changed], [sys.executable, "-c", write])
    put(changed, "", 5)
    said: list[str] = []
    code.renew(said.append)
    assert (started, said) == ([], [])


def test_a_trial_that_hangs_is_ended_and_said(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, started: list[object]
) -> None:
    monkeypatch.setattr(loaded_code, "TRIAL_SECONDS", 0.2)
    said: list[str] = []
    LoadedCode([tmp_path / "gone.py"], [sys.executable, "-c", "import time; time.sleep(5)"]).renew(said.append)
    assert said == ["gone.py changed, but the new code cannot be loaded, so the old code goes on: TimeoutExpired"]
    assert started == []


def test_another_size_with_the_same_time_counts_as_changed(tmp_path: Path) -> None:
    old = tmp_path / "old.py"
    put(old, "a", 0)
    code = LoadedCode([old], [])
    put(old, "ab", 0)
    assert code.changed() == ["old.py"]


def test_a_second_loop_ends_before_and_after_the_first_one_starts_again(running: Loop) -> None:
    assert running.start().wait(timeout=30) == 0
    running.change(OLD_WORDS, NEW_WORDS, 5)
    assert running.says(NEW_WORDS)
    assert running.start().wait(timeout=30) == 0
    assert running.first.poll() is None


def test_many_starts_during_the_change_leave_exactly_one_loop(running: Loop) -> None:
    others: list[subprocess.Popen[bytes]] = []
    try:
        running.change(OLD_WORDS, NEW_WORDS, 5)
        others += [running.start() for _ in range(6)]
        assert running.says(NEW_WORDS, times=5)
        everyone = [running.first, *others]
        assert eventually(lambda: sum(one.poll() is None for one in everyone) == 1)
        assert running.says(NEW_WORDS, times=running.count(NEW_WORDS) + 5)
        assert sum(one.poll() is None for one in everyone) == 1
    finally:
        for other in others:
            other.kill()
            other.wait()


def test_a_file_written_while_it_was_loaded_counts_as_changed(tmp_path: Path) -> None:
    fresh, old = tmp_path / "fresh.py", tmp_path / "old.py"
    fresh.touch()
    put(old, "", 0)
    assert LoadedCode([fresh, old], []).changed() == ["fresh.py"]


def test_a_removed_file_counts_as_changed(tmp_path: Path) -> None:
    old = tmp_path / "old.py"
    put(old, "", 0)
    code = LoadedCode([old], [])
    assert code.changed() == []
    old.unlink()
    assert code.changed() == ["old.py"]


def test_a_start_that_fails_after_a_good_trial_is_said_and_the_old_code_goes_on(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def refused(*_: object) -> None:
        raise OSError("no more processes")

    monkeypatch.setattr(os, "execv", refused)
    said: list[str] = []
    LoadedCode([tmp_path / "gone.py"], [sys.executable, "-c", ""]).renew(said.append)
    assert said[-1] == "the start with the new code failed, so the old code goes on: no more processes"


def test_a_missing_interpreter_is_said_and_starts_nothing(tmp_path: Path, started: list[object]) -> None:
    said: list[str] = []
    LoadedCode([tmp_path / "gone.py"], [str(tmp_path / "python")]).renew(said.append)
    assert said == ["gone.py changed, but the new code cannot be loaded, so the old code goes on: FileNotFoundError"]
    assert started == []
