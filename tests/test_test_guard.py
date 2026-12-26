import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import git_guard
import pytest
import run_holon_flow
import test_guard

ROOT = Path(__file__).resolve().parents[1]


def checkout(tmp_path: Path, name: str) -> Path:
    root = tmp_path / name
    (root / "apps" / "x" / "tests").mkdir(parents=True)
    (root / "pyproject.toml").write_text(f'[project]\nname = "{name}"\n')
    return root


@pytest.fixture(autouse=True)
def outside_ci(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CI", raising=False)


@pytest.mark.parametrize(
    "command",
    [
        "uv run task test",
        "task test",
        "uv run pytest",
        "uv run pytest apps/x/tests",
        "uv run pytest -k name",
        "uv run pytest --ignore apps/x/tests/e2e",
        "uv run pytest -n auto apps/x/tests/test_a.py",
        "uv run pytest -nauto apps/x/tests/test_a.py",
        "uv run pytest --numprocesses=8 apps/x/tests/test_a.py",
        "uv run python -m pytest",
        "nice -n 15 timeout 600 uv run task test",
        "bash -c 'uv run task test'",
        "uv run python .agents/scripts/suite_lock.py run -- uv run task test",
    ],
)
def test_a_whole_or_wide_run_in_a_target_checkout_is_refused(tmp_path: Path, command: str) -> None:
    reason = git_guard.check_command(command, str(checkout(tmp_path, "holon-agentic-coder")))
    assert reason and "uv run pytest tests/<folder>" in reason


@pytest.mark.parametrize(
    "command",
    [
        "uv run pytest apps/x/tests/test_a.py",
        "uv run pytest apps/x/tests/flow",
        "nice -n 15 uv run pytest -n 2 apps/x/tests/test_a.py::test_one -q",
        "uv run pytest -m 'not stress' apps/x/tests/test_a.py",
        "uv run task lint",
        "uv sync",
    ],
)
def test_named_tests_and_other_commands_pass(tmp_path: Path, command: str) -> None:
    assert git_guard.check_command(command, str(checkout(tmp_path, "holon-coherence"))) is None


def test_the_harness_and_ci_are_not_guarded(tmp_path: Path) -> None:
    harness = checkout(tmp_path, "holon-agentic-coder-ref-metadata")
    assert test_guard.refusal(["uv", "run", "pytest"], str(harness)) is None
    target = checkout(tmp_path, "holon-agentic-coder")
    assert test_guard.refusal(["uv", "run", "task", "test"], str(target), {"CI": "true"}) is None
    assert test_guard.refusal(["uv", "--directory", str(target), "run", "task", "test"], str(harness))


def test_the_uv_shim_stops_a_script_and_passes_the_rest_on(tmp_path: Path) -> None:
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "uv").write_text('#!/bin/sh\necho real "$@"\n')
    (fake / "uv").chmod(0o755)
    path = os.pathsep.join([str(ROOT / ".agents" / "bin"), str(fake), os.environ["PATH"]])
    environment = {name: value for name, value in os.environ.items() if name != "CI"} | {"PATH": path}
    target = checkout(tmp_path, "holon-agentic-coder")

    def run(script: str) -> subprocess.CompletedProcess[str]:
        shell = shutil.which("sh") or "/bin/sh"
        return subprocess.run([shell, "-c", script], cwd=target, env=environment, capture_output=True, text=True)

    refused = run("uv run task test")
    assert (refused.returncode, refused.stdout) == (1, "")
    assert "test-guard blocked" in refused.stderr
    assert run("uv run pytest apps/x/tests/test_a.py").stdout == "real run pytest apps/x/tests/test_a.py\n"


def shimmed(tmp_path: Path) -> tuple[dict[str, str], Path]:
    fake = tmp_path / "fake"
    fake.mkdir()
    (fake / "uv").write_text('#!/bin/sh\nfor argument in "$@"; do echo "[$argument]"; done\nexit 7\n')
    (fake / "uv").chmod(0o755)
    path = os.pathsep.join([str(ROOT / ".agents" / "bin"), str(fake), os.environ["PATH"]])
    environment = {name: value for name, value in os.environ.items() if name != "CI"} | {"PATH": path}
    return environment, fake / "uv"


@pytest.mark.parametrize(
    "arguments",
    [
        ["run", "--project", "/some where", "holon", "flow", "todo/a b.json"],
        ["tool", "install", "--force", "./apps/sandbox-executor"],
        ["run", "python", ".agents/scripts/harness_commit.py", "a message; with $HOME", "x.md"],
        ["run", "--frozen", "ruff", "format", "a.md"],
        ["run", "task", "lint"],
        ["lock"],
    ],
)
def test_other_uv_commands_pass_the_shim_unchanged(tmp_path: Path, arguments: list[str]) -> None:
    environment, _ = shimmed(tmp_path)
    target = checkout(tmp_path, "holon-agentic-coder")
    done = subprocess.run(["uv", *arguments], cwd=target, env=environment, capture_output=True, text=True)
    assert (done.returncode, done.stderr) == (7, "")
    assert done.stdout.splitlines() == [f"[{argument}]" for argument in arguments]


def test_the_shim_adds_no_noticeable_time(tmp_path: Path) -> None:
    environment, real = shimmed(tmp_path)

    def quickest(program: str) -> float:
        times = []
        for _ in range(5):
            started = time.monotonic()
            subprocess.run([program, "run", "python", "x.py"], cwd=tmp_path, env=environment, capture_output=True)
            times.append(time.monotonic() - started)
        return min(times)

    assert quickest(str(ROOT / ".agents" / "bin" / "uv")) - quickest(str(real)) < 0.5


def test_the_engine_child_of_the_launcher_runs_without_the_guard_directory() -> None:
    path = os.pathsep.join([str(ROOT / ".agents" / "bin"), "/usr/bin", "/bin"])
    code, output = run_holon_flow.execute_flow_process(["sh", "-c", 'echo "$PATH"'], env={"PATH": path})
    assert code == 0
    assert ".agents/bin" not in output and "/usr/bin" in output


def old_path(tmp_path: Path) -> dict[str, str]:
    environment, real = shimmed(tmp_path)
    real.write_text('#!/bin/sh\necho real "$@"\n')
    return environment


@pytest.mark.parametrize("folder", ["apps/holon-agentic-coder/flow-x", "apps/holon-agentic-coder/flow-x/apps"])
def test_an_engine_step_in_a_flow_worktree_passes_the_shim(tmp_path: Path, folder: str) -> None:
    worktree = checkout(tmp_path / "apps" / "holon-agentic-coder", "flow-x")
    (worktree / "pyproject.toml").write_text('[project]\nname = "holon-agentic-coder"\n')
    done = subprocess.run(
        ["uv", "run", "task", "test"], cwd=tmp_path / folder, env=old_path(tmp_path), capture_output=True, text=True
    )
    assert (done.returncode, done.stdout) == (0, "real run task test\n")


@pytest.mark.parametrize("starter", [["run_holon_flow.py"], ["holon", "flow"]])
def test_a_step_below_a_launcher_started_before_the_update_passes(tmp_path: Path, starter: list[str]) -> None:
    target = checkout(tmp_path, "holon-agentic-coder")
    program = tmp_path / starter[0]
    program.write_text(
        'import subprocess\nraise SystemExit(subprocess.run(["uv", "run", "task", "test"]).returncode)\n'
    )
    done = subprocess.run(
        [sys.executable, str(program), *starter[1:]], cwd=target, env=old_path(tmp_path), capture_output=True, text=True
    )
    assert (done.returncode, done.stdout, done.stderr) == (0, "real run task test\n", "")


@pytest.mark.parametrize("folder", ["scratch-clone", "apps/holon-agentic-coder/fix-something"])
def test_an_agent_in_a_scratch_clone_or_own_worktree_is_still_refused(tmp_path: Path, folder: str) -> None:
    target = checkout(tmp_path / Path(folder).parent, "holon-agentic-coder").rename(tmp_path / folder)
    done = subprocess.run(
        ["sh", "-c", "echo holon flow run_holon_flow.py; uv run task test"],
        cwd=target,
        env=old_path(tmp_path),
        capture_output=True,
        text=True,
    )
    assert done.returncode == 1 and "test-guard blocked" in done.stderr


def test_only_a_launcher_or_engine_process_counts_as_a_flow() -> None:
    table = "\n".join(
        [
            "2 1 /usr/bin/python3 .agents/skills/holon_flow/scripts/run_holon_flow.py intent.json",
            "3 2 sh -c uv run task test",
            "4 1 /bin/zsh -c grep 'holon flow' run_holon_flow.py && uv run task test",
            "5 4 python3 test_guard.py uv run task test",
            "6 1 /Library/Application Support/uv/tools/holon/bin/python /x/bin/holon flow intent.json",
            "7 6 python3 test_guard.py",
        ]
    )
    assert [test_guard.started_by_a_flow(pid, table) for pid in ("3", "5", "7")] == [True, False, True]


@pytest.mark.parametrize(
    "command",
    [
        "uv run pytest apps/x/tests/test_workspace_survival_stress.py",
        "uv run pytest apps/x/tests/test_workspace_survival_stress.py::test_one -n 2",
        "uv run pytest -m stress apps/x/tests/test_a.py",
        "uv run pytest '-mstress or integration_test' apps/x/tests/test_a.py",
        "uv run pytest apps/x/tests/test_sandbox_hermetic_guard.py",
    ],
)
def test_a_test_that_starts_the_suite_itself_is_refused(tmp_path: Path, command: str) -> None:
    reason = git_guard.check_command(command, str(checkout(tmp_path, "holon-agentic-coder")))
    assert reason and "starts the whole suite" in reason


@pytest.mark.parametrize(
    "command",
    [
        "uv run pytest -m 'not integration_test and not stress' apps/x/tests/test_a.py",
        "uv run pytest -m 'not stress' apps/x/tests/test_sandbox_hermetic_guard.py",
    ],
)
def test_a_run_that_leaves_the_stress_tests_out_passes(tmp_path: Path, command: str) -> None:
    assert git_guard.check_command(command, str(checkout(tmp_path, "holon-agentic-coder"))) is None


@pytest.mark.parametrize("folder", ["scratch-clone", "scratch-clone/apps/x/tests"])
@pytest.mark.parametrize(
    "script",
    [
        'FILES=""; uv run pytest -n 2 $FILES',
        "uv run pytest -n 2 $(true)",
        'FILES=""; uv run pytest -n 2 "$FILES"',
    ],
)
def test_a_file_list_that_is_empty_at_run_time_is_refused(tmp_path: Path, folder: str, script: str) -> None:
    checkout(tmp_path / "scratch-clone", "")
    (tmp_path / "scratch-clone" / "pyproject.toml").write_text('[project]\nname = "holon-agentic-coder"\n')
    done = subprocess.run(
        ["sh", "-c", script], cwd=tmp_path / folder, env=old_path(tmp_path), capture_output=True, text=True
    )
    assert (done.returncode, done.stdout) == (1, "")
    assert "test-guard blocked" in done.stderr
