import subprocess
import sys
from pathlib import Path
from typing import Never

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_code_shape  # noqa: E402
import harness_shell  # noqa: E402


class Refused(RuntimeError):
    pass


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", "-b", "main", str(tmp_path)], check=True)
    return tmp_path


def test_git_runs_in_the_named_repository_and_never_raises_by_default(repo, tmp_path) -> None:
    assert harness_shell.git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip() in {"main", "HEAD"}
    assert harness_shell.git(tmp_path / "missing", "status").returncode != 0


def test_git_checked_raises_the_callers_error_with_the_git_message(repo) -> None:
    with pytest.raises(Refused, match=r"^git rev-parse no-such-ref failed: "):
        harness_shell.git_checked(repo, "rev-parse", "no-such-ref", error=Refused)


def test_git_stdout_is_none_on_failure(repo) -> None:
    assert harness_shell.git_stdout(repo, "rev-parse", "no-such-ref") is None
    assert (harness_shell.git_stdout(repo, "rev-parse", "--git-dir") or "").strip() == ".git"


def test_git_without_optional_locks_passes_the_global_flag(monkeypatch) -> None:
    seen = []
    monkeypatch.setattr(harness_shell, "run_captured", lambda cmd, **_: seen.append(cmd))
    harness_shell.git("/r", "status", optional_locks=False)
    assert seen == [["git", "--no-optional-locks", "-C", "/r", "status"]]


def _completed(code: int, stdout: str = "", stderr: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, stdout=stdout, stderr=stderr)


def test_gh_returns_stdout_and_feeds_stdin() -> None:
    calls = []

    def runner(
        cmd: list[str], capture_output: bool, text: bool, input: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        calls.append((cmd, input))
        return _completed(0, "out\n")

    assert harness_shell.gh("issue", "create", stdin="body", runner=runner) == "out\n"
    assert calls == [(["gh", "issue", "create"], "body")]


def test_gh_failure_and_missing_binary_raise_the_callers_error() -> None:
    with pytest.raises(Refused, match=r"^gh pr list exited 1: denied$"):
        harness_shell.gh("pr", "list", runner=lambda *_a, **_k: _completed(1, "", "denied"), error=Refused)

    def missing(*_a, **_k) -> Never:
        raise FileNotFoundError("gh")

    with pytest.raises(Refused, match=r"^gh pr list: gh$"):
        harness_shell.gh("pr", "list", runner=missing, error=Refused)


def test_run_cmd_returns_code_and_stripped_output_and_never_raises() -> None:
    assert harness_shell.run_cmd(["echo", "hello"]) == (0, "hello", "")
    code, stdout, stderr = harness_shell.run_cmd(["no-such-binary-for-harness-shell"])
    assert (code, stdout) == (1, "")
    assert stderr


def test_stdout_or_raise_names_the_command_and_exit_code() -> None:
    assert harness_shell.stdout_or_raise(["echo", "x"]) == "x\n"
    with pytest.raises(RuntimeError, match=r"^false exited 1: $"):
        harness_shell.stdout_or_raise(["false"])


def test_run_echoed_dry_run_prints_and_skips(capsys) -> None:
    done = harness_shell.run_echoed(["make", "all"], cwd="/w", dry_run=True, on_failure=print)
    assert done.returncode == 0
    assert capsys.readouterr().out == "  [DRY-RUN] (cwd=/w) make all\n"


def test_run_echoed_reports_and_exits_on_failure() -> None:
    reported: list[str] = []
    with pytest.raises(SystemExit) as stopped:
        harness_shell.run_echoed(["false"], on_failure=reported.append)
    assert stopped.value.code == 1
    assert reported == ["Command failed with exit code 1: false"]


def test_utc_stamp_is_a_strict_utc_second() -> None:
    assert harness_shell.utc_now().tzinfo is not None
    assert len(harness_shell.utc_stamp()) == 20 and harness_shell.utc_stamp().endswith("Z")


def test_a_script_that_redefines_a_shared_helper_is_reported() -> None:
    source = (
        "def git(repo: str, *args: str) -> None:\n    return None\n\n\ndef run(cmd: list) -> None:\n    return None\n"
    )
    assert check_code_shape.file_problems(".agents/scripts/x.py", source) == [
        f".agents/scripts/x.py:1: {check_code_shape.DUPLICATE_HELPER} git",
        f".agents/scripts/x.py:5: {check_code_shape.DUPLICATE_HELPER} run",
    ]
    assert check_code_shape.file_problems("tests/test_x.py", source) == []
    assert check_code_shape.file_problems(check_code_shape.SHARED_SHELL_MODULE, source) == []


def test_no_harness_script_redefines_a_shared_helper() -> None:
    problems = [
        problem for problem in check_code_shape.tree_problems(ROOT) if check_code_shape.DUPLICATE_HELPER in problem
    ]
    assert problems == []
