from __future__ import annotations

import dataclasses
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import harness_shell
import pytest
import suite_lock

HOST = "this-host"
LIVE_PID = 4242
DEAD_PID = 4343


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    path = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return path


def settings() -> suite_lock.SlotSettings:
    return suite_lock.SlotSettings(
        count=2,
        wait_seconds=0.0,
        poll_seconds=0.0,
        hostname=HOST,
        pid=LIVE_PID,
        pid_alive=lambda pid: pid == LIVE_PID,
        sleep=lambda _seconds: None,
    )


def lease(chosen: suite_lock.SlotSettings, token: str = "mine") -> suite_lock.Lease:
    return suite_lock.Lease(chosen, token, 120.0)


def slots_root(repo: Path) -> Path:
    root = suite_lock.slot_root(repo)
    assert root == repo / ".git" / suite_lock.SLOT_DIR_NAME
    return root


def plant(root: Path, name: str, owner: dict[str, object] | None) -> Path:
    slot = root / name
    slot.mkdir()
    if owner is not None:
        (slot / suite_lock.OWNER_FILE).write_text(json.dumps(owner))
    return slot


def owner(pid: int, hostname: str = HOST, expires_in: float = 600.0, token: str = "theirs") -> dict[str, object]:
    return {
        "pid": pid,
        "hostname": hostname,
        "token": token,
        "acquired_at": time.time(),
        "expires_at": time.time() + expires_in,
    }


def test_slots_live_under_the_git_common_dir_the_engine_uses_and_a_linked_worktree_shares_them(repo: Path) -> None:
    subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@t",
            "commit",
            "-q",
            "--allow-empty",
            "-m",
            "base",
        ],
        check=True,
    )
    linked = repo.parent / "linked"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", str(linked)], check=True)
    assert suite_lock.slot_root(linked) == slots_root(repo)


def test_run_locked_runs_the_command_inside_the_workspace(repo: Path, tmp_path: Path) -> None:
    seen = tmp_path / "cwd.txt"
    probe = f"import os, pathlib; pathlib.Path({str(seen)!r}).write_text(os.getcwd())"
    assert suite_lock.run_locked([sys.executable, "-c", probe], repo, 60.0, settings()) == 0
    assert Path(seen.read_text()).resolve() == repo.resolve()


def test_acquire_takes_each_free_slot_and_a_third_holder_times_out(repo: Path) -> None:
    root, chosen = slots_root(repo), settings()
    first = suite_lock.acquire(root, lease(chosen, "a"))
    second = suite_lock.acquire(root, lease(chosen, "b"))
    assert (first, second) == (root / "slot-0", root / "slot-1")
    assert suite_lock.acquire(root, lease(chosen, "c")) is None
    recorded = json.loads((root / "slot-0" / suite_lock.OWNER_FILE).read_text())
    assert (recorded["pid"], recorded["hostname"], recorded["token"]) == (LIVE_PID, HOST, "a")
    assert recorded["expires_at"] - recorded["acquired_at"] == 120.0


def test_release_frees_the_holders_own_slot_and_never_a_lease_it_does_not_own(repo: Path) -> None:
    root, chosen = slots_root(repo), settings()
    slot = suite_lock.acquire(root, lease(chosen, "mine"))
    assert slot is not None
    assert suite_lock.release(slot, "someone-else") is False
    assert slot.is_dir()
    assert suite_lock.release(slot, "mine") is True
    assert not slot.exists()
    assert list(root.iterdir()) == []


@pytest.mark.parametrize(
    ("planted", "reclaimed"),
    [
        (lambda: owner(DEAD_PID), True),
        (lambda: owner(LIVE_PID, expires_in=-1.0), True),
        (lambda: owner(LIVE_PID), False),
        (lambda: owner(DEAD_PID, hostname="another-host"), False),
    ],
    ids=["dead-pid-same-host", "expired-lease", "live-holder", "dead-pid-other-host"],
)
def test_a_stale_lease_is_recovered_by_pid_liveness_or_expiry(
    repo: Path, planted: Callable[[], dict[str, object]], reclaimed: bool
) -> None:
    root = slots_root(repo)
    plant(root, "slot-0", planted())
    slot = suite_lock.acquire(root, lease(dataclasses.replace(settings(), count=1), "mine"))
    assert (slot == root / "slot-0") is reclaimed
    current = json.loads((root / "slot-0" / suite_lock.OWNER_FILE).read_text())
    assert current["token"] == ("mine" if reclaimed else "theirs")


def test_an_ownerless_slot_is_recovered_only_after_the_grace(repo: Path) -> None:
    root = slots_root(repo)
    fresh = plant(root, "slot-0", None)
    assert suite_lock.acquire(root, lease(dataclasses.replace(settings(), count=1))) is None
    aged = time.time() - suite_lock.LEASE_GRACE_SECONDS - 5
    os.utime(fresh, (aged, aged))
    assert suite_lock.acquire(root, lease(dataclasses.replace(settings(), count=1))) == fresh


def test_a_waiter_gets_the_slot_once_the_holder_releases(repo: Path) -> None:
    root = slots_root(repo)
    held = plant(root, "slot-0", owner(LIVE_PID))
    sleeps: list[float] = []

    def holder_finishes(seconds: float) -> None:
        sleeps.append(seconds)
        suite_lock.release(held, "theirs")

    chosen = dataclasses.replace(settings(), count=1, wait_seconds=60.0, poll_seconds=2.0, sleep=holder_finishes)
    assert suite_lock.acquire(root, lease(chosen)) == held
    assert sleeps == [2.0]


GUARD_DIR = Path(suite_lock.__file__).resolve().parent.parent / "bin"
STAGE_ALL = "import subprocess, sys; sys.exit(subprocess.run(['git', 'add', '-A']).returncode)"


def test_without_guard_drops_the_guard_dir_and_the_bypass_variable_only() -> None:
    other_checkout_guard = "/elsewhere/checkout/.agents/bin"
    environment = {
        "PATH": os.pathsep.join(["/a", str(GUARD_DIR), other_checkout_guard, "", "/b"]),
        "HOLON_GIT_GUARD_BYPASS": "1",
        "KEEP": "x",
    }
    clean = harness_shell.without_guard(environment)
    assert clean["PATH"] == os.pathsep.join(["/a", "", "/b"])
    assert clean["KEEP"] == "x"
    assert "HOLON_GIT_GUARD_BYPASS" not in clean


def test_harness_launchers_start_git_with_the_guard_removed(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (repo / "f.txt").write_text("x")
    monkeypatch.setenv("PATH", os.pathsep.join([str(GUARD_DIR), os.environ["PATH"]]))
    assert harness_shell.git(repo, "add", "-A").returncode == 0


def test_a_fixture_git_add_all_passes_under_run_while_agent_typed_git_stays_refused(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    (repo / "f.txt").write_text("x")
    monkeypatch.delenv("HOLON_GIT_GUARD_BYPASS", raising=False)
    monkeypatch.setenv("PATH", os.pathsep.join([str(GUARD_DIR), os.environ["PATH"]]))
    typed = subprocess.run([sys.executable, "-c", STAGE_ALL], cwd=repo, capture_output=True)
    assert typed.returncode != 0
    assert suite_lock.run_locked([sys.executable, "-c", STAGE_ALL], repo, 60.0, settings()) == 0
    assert os.environ["PATH"].startswith(str(GUARD_DIR))


def test_run_hands_the_lease_to_the_suite_pid_passes_its_exit_code_and_releases(repo: Path) -> None:
    probe = (
        "import json, os, sys; "
        f"owner = json.load(open({str(repo / '.git' / suite_lock.SLOT_DIR_NAME / 'slot-0' / 'owner.json')!r})); "
        "sys.exit(3 if owner['pid'] == os.getpid() else 5)"
    )
    chosen = dataclasses.replace(settings(), pid=os.getpid(), pid_alive=suite_lock.pid_is_alive)
    assert suite_lock.run_locked([sys.executable, "-c", probe], repo, 60.0, chosen) == 3
    assert list(slots_root(repo).iterdir()) == []


def test_a_run_past_its_timeout_is_stopped_and_its_slot_released(repo: Path) -> None:
    started = time.monotonic()
    code = suite_lock.run_locked([sys.executable, "-c", "import time; time.sleep(60)"], repo, 0.5, settings())
    assert code == suite_lock.RUN_TIMEOUT_EXIT
    assert time.monotonic() - started < 30
    assert list(slots_root(repo).iterdir()) == []


def test_zero_slots_runs_without_a_lease_and_the_cli_needs_a_command(
    repo: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv(suite_lock.SLOTS_ENV, "0")
    assert suite_lock.main(["run", "--workspace", str(repo), "--", sys.executable, "-c", "pass"]) == 0
    assert not (repo / ".git" / suite_lock.SLOT_DIR_NAME).exists()
    with pytest.raises(SystemExit):
        suite_lock.main(["run", "--workspace", str(repo), "--"])


def test_wait_logs_the_slot_step_and_an_unresolvable_workspace_runs_without_a_slot(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    with suite_lock.suite_slot(tmp_path / "not-a-repo", 10.0, settings()) as held:
        assert held.slot is None
    err = capsys.readouterr().err
    assert f"step start: {suite_lock.STEP}" in err
    assert f"({suite_lock.UNAVAILABLE}," in err


def target_with_fake_uv(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    workspace = tmp_path / "scratch-clone"
    workspace.mkdir()
    (workspace / "pyproject.toml").write_text('[project]\nname = "holon-agentic-coder"\n')
    (tmp_path / "bin").mkdir()
    (tmp_path / "bin" / "uv").write_text('#!/bin/sh\necho real "$@"\n')
    (tmp_path / "bin" / "uv").chmod(0o755)
    monkeypatch.delenv("CI", raising=False)
    monkeypatch.setenv("PATH", os.pathsep.join([str(tmp_path / "bin"), os.environ["PATH"]]))
    return workspace


def locked_shell(workspace: Path, command: str) -> subprocess.CompletedProcess[str]:
    lock = f'"{sys.executable}" "{suite_lock.__file__}" run --workspace "{workspace}" --'
    return subprocess.run(["sh", "-c", f'FILES=""; {lock} {command}'], capture_output=True, text=True)


@pytest.mark.parametrize(
    "command",
    ["uv run pytest -n 2 $FILES", "uv run pytest -n 2 $(true)", 'uv run pytest -n 2 "$FILES"', "uv run task test"],
)
def test_run_refuses_a_whole_suite_before_it_starts_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    done = locked_shell(target_with_fake_uv(tmp_path, monkeypatch), command)
    assert (done.returncode, done.stdout) == (2, "")
    assert "only CI runs the whole suite" in done.stderr


def test_run_still_runs_a_named_test_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    done = locked_shell(target_with_fake_uv(tmp_path, monkeypatch), "uv run pytest tests/a/test_a.py")
    assert (done.returncode, done.stdout) == (0, "real run pytest tests/a/test_a.py\n")


@pytest.mark.parametrize("through", ["sh", "script"])
def test_a_shell_or_a_script_below_run_cannot_start_a_whole_suite(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, through: str
) -> None:
    workspace = target_with_fake_uv(tmp_path, monkeypatch)
    (workspace / "scenario.sh").write_text('FILES=""\nuv run pytest -n 2 $FILES\n')
    command = {"sh": """sh -c 'FILES=""; uv run pytest -n 2 $FILES'""", "script": "sh scenario.sh"}[through]
    done = locked_shell(workspace, command)
    assert (done.returncode, done.stdout) == (1, "")
    assert "test-guard blocked" in done.stderr


def test_a_named_test_file_runs_through_a_shell_below_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    workspace = target_with_fake_uv(tmp_path, monkeypatch)
    done = locked_shell(workspace, "sh -c 'uv run pytest tests/a/test_a.py'")
    assert (done.returncode, done.stdout) == (0, "real run pytest tests/a/test_a.py\n")
