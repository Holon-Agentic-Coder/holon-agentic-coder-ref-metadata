from __future__ import annotations

import json
import os
import socket
import subprocess
from pathlib import Path

import engine_in_use
import pytest

OWNER = "holon-flow pid={pid} runtime=hosted host={host}"


@pytest.fixture
def answers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, tuple[int, str] | OSError]:
    given: dict[str, tuple[int, str] | OSError] = {"ps": (0, "1 /sbin/launchd\n"), "docker": (0, "")}

    def run(command: list[str], **_options: object) -> subprocess.CompletedProcess[str]:
        answer = given.get(command[0], (1, ""))
        if isinstance(answer, OSError):
            raise answer
        return subprocess.CompletedProcess(command, answer[0], answer[1], "")

    monkeypatch.setattr(engine_in_use.subprocess, "run", run)
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    return given


def lease(home: Path, owner: str) -> None:
    folder = home / ".holon" / "flow-leases"
    folder.mkdir(parents=True)
    (folder / "flow-x.lease.json").write_text(json.dumps({"owner": owner}))


def test_nothing_lives(answers: dict[str, object], tmp_path: Path) -> None:
    assert answers
    lease(tmp_path, OWNER.format(pid=2**22 + 1, host=socket.gethostname()))
    assert engine_in_use.reasons(tmp_path) == []


@pytest.mark.parametrize(
    ("command", "is_flow"),
    [
        ("/x/python /home/me/.local/bin/holon flow a.json", True),
        ("holon flow a.json", True),
        ("/U/me/Library/Application Support/uv/tools/holon/bin/python /U/me/.local/bin/holon flow a.json", True),
        ("uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py a.json", True),
        ("/x/python3 /r/.agents/skills/holon_flow/scripts/run_holon_flow.py --checkpoint c", True),
        ("/x/bin/python -m sandbox_executor.cli flow a.json --resume", True),
        ("/X/Python.app/Contents/MacOS/Python -u /home/me/.local/bin/holon --flow-log-dir /logs flow a.json", True),
        ("holon --flow-log-dir=/logs execute --plan x", True),
        ("/x/python /home/me/.local/bin/holon review-loop", True),
        ("/x/python /home/me/.local/bin/holon calibrate", True),
        ("/x/python -X utf8 /home/me/.local/bin/holon flow a.json", True),
        ("/x/python /home/me/.local/bin/holon launch-check a.json", False),
        ("holon doctor", False),
        ("holon intent-check a.json", False),
        ("holon admission-check a.json", False),
        ("holon flow-runs", False),
        ("holon flow-status", False),
        ("holon watch-slots", False),
        ("/x/python /home/me/.local/bin/holon watch-slots --slot-table t.json --state-dir s --card 1", True),
        ("holon watch-slots --slot-table t.json --once", False),
        ("holon watch-slots --slot-table=t.json --status", False),
        ("holon watch-slots --slot-table t.json --close all", False),
        ("holon watch-slots --slot-table t.json --open=agy-1", False),
        ("holon watch-slots --slot-table t.json --release-card 12", False),
        ("/bin/zsh -c holon watch-slots --slot-table t.json", False),
        ("holon watch-slots --queue q.json --cap 3", True),
        ("holon watch-slots --queue=q.json --status", True),
        ("holon watch-slots --queue q.json --once", True),
        ("holon watch-slots --q q.json", True),
        ("holon watch-slots --slot-table t.json --intent-dir i --job-command run --once --re x", True),
        ("holon watch-slots --slot-table t.json --job-c=run --status", True),
        ("holon watch-slots --slot-table t.json --once --job-command run", False),
        ("holon watch-slots --slot-table t.json --job-timeout-seconds 9 --once", False),
        ("holon watch-slots --slot-tab t.json --state-dir s", True),
        ("holon watch-slots --sl=t.json --settle-superseded --card-repo o/n", True),
        ("holon watch-slots --slot-tab t.json --onc", False),
        ("holon watch-slots --slot-tab t.json --statu", False),
        ("holon watch-slots --sl t.json --cl all", False),
        ("holon watch-slots --sl t.json --op=agy-1", False),
        ("holon watch-slots --sl t.json --rel 12", False),
        ("holon --flow-log-dir /logs watch-merges", False),
        ("/x/python -m sandbox_executor.cli event-hub", False),
        ("vim notes-on-holon flow.md", False),
        ("vim /r/scripts/run_holon_flow.py", False),
        ("tail -f /r/scripts/run_holon_flow.py", False),
        ("grep -rn holon flow", False),
        ("-zsh -c uv run python run_holon_flow.py a.json", False),
        ("/bin/zsh -c uv run python run_holon_flow.py a.json", False),
        ("/x/python .agents/scripts/merge_queue_watcher.py --apply", False),
    ],
)
def test_a_flow_or_its_wrapper_is_seen(answers: dict[str, object], tmp_path: Path, command: str, is_flow: bool) -> None:
    answers["ps"] = (0, f"  1 /sbin/launchd\n 4711 {command}\n")
    assert engine_in_use.reasons(tmp_path) == (["flow process 4711"] if is_flow else [])


def test_a_container_and_a_registered_flow_are_seen(answers: dict[str, object], tmp_path: Path) -> None:
    answers["docker"] = (0, "holon-stage-3 run-1\n")
    registry = tmp_path / ".subagent" / "flows"
    registry.mkdir(parents=True)
    (registry / "slug-a.json").write_text(json.dumps({"slug": "slug-a", "pid": os.getpid()}))
    found = engine_in_use.reasons(tmp_path)
    assert found[0].startswith("flow slug-a (pid")
    assert found[1:] == ["container holon-stage-3"]


@pytest.mark.parametrize(
    ("owner", "doubt"),
    [
        (OWNER.format(pid=os.getpid(), host=socket.gethostname()), ""),
        (OWNER.format(pid=2**22 + 1, host="elsewhere"), " (its owner cannot be read on this host)"),
        (OWNER.format(pid=10**20, host=socket.gethostname()), " (its owner cannot be read on this host)"),
        ("odd", " (its owner cannot be read on this host)"),
    ],
)
def test_a_live_foreign_or_unreadable_lease_is_seen(
    answers: dict[str, object], tmp_path: Path, owner: str, doubt: str
) -> None:
    assert answers
    lease(tmp_path, owner)
    assert engine_in_use.reasons(tmp_path) == [f"lease flow-x.lease.json{doubt}"]


@pytest.mark.skipif(os.geteuid() == 0, reason="root reads every folder")
def test_an_unreadable_lease_folder_counts_as_in_use(answers: dict[str, object], tmp_path: Path) -> None:
    assert answers
    lease(tmp_path, OWNER.format(pid=os.getpid(), host=socket.gethostname()))
    folder = tmp_path / ".holon" / "flow-leases"
    folder.chmod(0)
    try:
        assert engine_in_use.reasons(tmp_path) == ["the leases cannot be read"]
    finally:
        folder.chmod(0o700)


def test_what_cannot_be_read_counts_as_in_use(answers: dict[str, object], tmp_path: Path) -> None:
    answers.update(ps=(1, ""), docker=(1, "no daemon"))
    assert engine_in_use.reasons(tmp_path) == ["the processes cannot be read", "the containers cannot be read"]


def test_a_registry_entry_with_an_impossible_pid_counts_as_in_use(answers: dict[str, object], tmp_path: Path) -> None:
    assert answers
    registry = tmp_path / ".subagent" / "flows"
    registry.mkdir(parents=True)
    (registry / "a.json").write_text(json.dumps({"slug": "a", "pid": 10**20}))
    found = engine_in_use.reasons(tmp_path)
    assert len(found) == 1 and engine_in_use.UNREAD in found[0]


def test_a_registry_entry_of_another_host_is_in_doubt(answers: dict[str, object], tmp_path: Path) -> None:
    assert answers
    registry = tmp_path / ".subagent" / "flows"
    registry.mkdir(parents=True)
    (registry / "a.json").write_text(json.dumps({"slug": "a", "pid": 2**22 + 1, "host": "elsewhere"}))
    found = engine_in_use.reasons(tmp_path)
    assert len(found) == 1 and engine_in_use.UNREAD in found[0]


def test_a_launch_counts_flows_but_no_wrapper_that_is_still_launching(
    answers: dict[str, object], tmp_path: Path
) -> None:
    answers["ps"] = (
        0,
        "4711 uv run python run_holon_flow.py a.json\n4712 /x/python -m sandbox_executor.cli flow b.json\n",
    )
    assert engine_in_use.reasons(tmp_path) == ["flow process 4711", "flow process 4712"]
    assert engine_in_use.reasons(tmp_path, is_launch=True) == ["flow process 4712"]


def test_a_launch_counts_a_wrapper_with_a_claim(answers: dict[str, object], tmp_path: Path) -> None:
    assert answers
    registry = tmp_path / ".subagent" / "flows"
    registry.mkdir(parents=True)
    (registry / "slug-a.json").write_text(json.dumps({"slug": "slug-a", "pid": os.getpid()}))
    assert engine_in_use.reasons(tmp_path, is_launch=True) == [f"flow slug-a (pid {os.getpid()})"]


def test_a_launch_skips_only_containers_whose_driver_has_died(answers: dict[str, object], tmp_path: Path) -> None:
    answers["docker"] = (0, "dead run-dead\nlive run-live\nunknown run-unknown\nbroken run-broken\nunlabelled\n")
    runs = tmp_path / ".subagent" / "runs"
    runs.mkdir(parents=True)
    for name, pid in (("dead", 2**22 + 1), ("live", os.getpid()), ("broken", 10**20)):
        (runs / f"run-{name}.json").write_text(json.dumps({"pid": pid, "run_id": f"run-{name}"}))
    (runs / "run-odd.json").write_text("{")
    (runs / "run-empty.json").write_text(json.dumps({"pid": None}))
    for number, text in enumerate(("null", "[]", "7", '"x"')):
        (runs / f"run-no-object-{number}.json").write_text(text)
    doubted = [f"container {name}" for name in ("unknown", "broken", "unlabelled")]
    doubt = " (whether its run lives cannot be read)"
    found = engine_in_use.reasons(tmp_path, is_launch=True)
    assert found == ["container live", *(name + doubt for name in doubted)]
    assert engine_in_use.reasons(tmp_path) == ["container dead", "container live", *doubted]


def test_a_launch_skips_a_dead_run_that_only_the_lock_or_the_old_record_names(
    answers: dict[str, object], tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    dead = 2**22 + 1
    here = socket.gethostname()
    git, old = tmp_path / "apps/holon-agentic-coder/.git", tmp_path / "apps/holon-coherence/flow-b/.holon/flow"
    state = tmp_path / "elsewhere"
    for path, holder in (
        (state / "runs/run-a.json", {"pid": dead, "run_id": "one"}),
        (git / "holon-flow-run-a.lock", {"pid": dead, "run_id": "two", "host": here}),
        (old / "run-b.json", {"pid": dead, "run_id": "three"}),
        (tmp_path / "apps/a-clone/main/.git/holon-flow-run-e.lock", {"pid": dead, "run_id": "six", "host": here}),
        (git / "holon-flow-run-c.lock", {"pid": dead, "run_id": "four", "host": "another"}),
        (state / "runs/run-c.json", {"pid": dead, "run_id": "four"}),
        (state / "runs/run-d.json", {"pid": dead, "run_id": "five"}),
        (git / "holon-flow-run-d.lock", {"pid": os.getpid(), "run_id": "five", "host": here}),
    ):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(holder))
    monkeypatch.setenv("HOLON_FLOW_STATE_DIR", str(state))
    answers["docker"] = (0, "\na one\nb two\nc three\nd four\ne five\nf six\n")
    found = engine_in_use.reasons(tmp_path, is_launch=True)
    assert found == ["container d (whether its run lives cannot be read)", "container e"]


def test_the_containers_are_asked_for_their_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[list[str]] = []
    monkeypatch.setattr(engine_in_use, "_output", lambda command: asked.append(command) or "")
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    assert engine_in_use.reasons(tmp_path) == []
    assert asked[-1][-1] == '{{.Names}} {{.Label "holon.flow.run"}}'


def test_a_host_without_docker_has_no_containers(answers: dict[str, object], tmp_path: Path) -> None:
    answers["docker"] = FileNotFoundError("docker")
    assert engine_in_use.reasons(tmp_path) == []
