import os
import shutil
import subprocess
from pathlib import Path

import git_guard
import pytest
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
