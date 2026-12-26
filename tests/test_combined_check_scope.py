import dataclasses
import os
from pathlib import Path

import batch_ledger
import combined_check
import combined_check_scope
import pr_readiness
import pytest
import suite_lock
import test_guard
from pr_readiness_evaluate import evaluate_pr
from test_combined_check import _commit_file, _git, no_github_login, target
from test_flow_batch_readiness import _pr

__all__ = ["no_github_login", "target"]

HAC = "owner/holon-agentic-coder"


@pytest.fixture
def uv_calls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    log = tmp_path / "uv-calls"
    fake = tmp_path / "fake-uv"
    fake.mkdir()
    (fake / "uv").write_text('#!/bin/sh\necho "$(ps -o nice= -p $$) $*" >> "$UV_CALLS"\nexit "${UV_EXIT:-0}"\n')
    (fake / "uv").chmod(0o755)
    monkeypatch.setenv("UV_CALLS", str(log))
    monkeypatch.setenv("PATH", os.pathsep.join([str(fake), os.environ["PATH"]]))
    monkeypatch.setenv(suite_lock.WAIT_ENV, "0")
    return log


def seed_main(seed: Path, files: dict[str, str]) -> None:
    _git(seed, "checkout", "-q", "-B", "main", "origin/main")
    for name, text in files.items():
        (seed / name).parent.mkdir(parents=True, exist_ok=True)
        (seed / name).write_text(text)
        _git(seed, "add", name)
    _git(seed, "commit", "-q", "-m", "seed files")
    _git(seed, "push", "-q", "origin", "HEAD:refs/heads/main")


def two_prs(seed: Path, shared: str) -> list[combined_check.Candidate]:
    return [
        _commit_file(seed, "pr-first", shared, "first = 1\n\n\n\n\n\nsecond = 0\n"),
        _commit_file(seed, "pr-second-x", shared, "first = 0\n\n\n\n\n\nsecond = 2\n"),
    ]


def project(shared: str, test_count: int) -> dict[str, str]:
    files = {shared: "first = 0\n\n\n\n\n\nsecond = 0\n", "src/test_helpers.py": "import common\n"}
    files |= {f"tests/test_uses_{index:02}.py": "import common\n" for index in range(test_count)}
    return files | {"tests/test_other.py": "import other\n"}


def check(checkout: Path, candidates: list[combined_check.Candidate]) -> combined_check.CombinedResult:
    return combined_check.run(checkout, candidates, combined_check.suite_commands(HAC))


def calls(log: Path) -> list[str]:
    return log.read_text().splitlines() if log.exists() else []


def pytest_calls(log: Path) -> list[str]:
    return [call for call in calls(log) if " pytest " in call]


def test_only_the_tests_of_a_file_both_prs_touch_run_with_two_workers_and_nice(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 2))
    result = check(checkout, two_prs(seed, "src/common.py"))
    assert result.green, result.reason
    unit = pytest_calls(uv_calls)[0]
    assert unit.endswith("tests/test_uses_00.py tests/test_uses_01.py")
    assert " -n 2 " in unit
    assert int(unit.split()[0]) >= 15
    unwanted = ("-n auto", "test_other", "src/test_helpers.py")
    assert not [call for call in calls(uv_calls) if any(text in call for text in unwanted)]
    arguments = unit.split()[unit.split().index("pytest") + 1 :]
    arguments = [*arguments[: arguments.index("-m")], *arguments[arguments.index("-m") + 4 :]]
    assert test_guard.pytest_problem(arguments, str(checkout)) is None


@pytest.mark.parametrize(
    ("files", "shared", "reason"),
    [
        (project("src/common.py", 21), "src/common.py", "21 test files are affected, above the limit of 20"),
        (project("settings.toml", 1), "settings.toml", "the effect of settings.toml on the tests cannot be measured"),
        (project("src/lonely.py", 1), "src/lonely.py", "no test file is affected"),
    ],
)
def test_an_unbounded_or_unmeasurable_selection_runs_nothing(
    target, uv_calls, files: dict[str, str], shared: str, reason: str
) -> None:
    seed, checkout = target
    seed_main(seed, files)
    result = check(checkout, two_prs(seed, shared))
    assert not result.green
    assert reason in result.tests_not_run
    assert calls(uv_calls) == []


def test_prs_that_share_no_file_run_nothing_and_are_never_called_green(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    candidates = [_commit_file(seed, "pr-a", "a.py"), _commit_file(seed, "pr-b-x", "b.py")]
    reports = [
        dataclasses.replace(
            evaluate_pr(_pr(candidate.number), repo=HAC), head_ref=candidate.head_ref, head_sha=candidate.head_sha
        )
        for candidate in candidates
    ]
    ready, line, result = pr_readiness.check_batch(reports, checkout, ["unit"])
    assert not ready
    assert "merge clean, combined tests not run: no file is touched by more than one side" in line
    assert "CI on the pull request decides" in line
    assert "green" not in line
    assert result is not None
    assert calls(uv_calls) == []


def test_a_file_that_main_moved_since_the_fork_counts_as_shared(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    candidate = _commit_file(seed, "pr-late", "src/common.py", "first = 1\n\n\n\n\n\nsecond = 0\n")
    seed_main(seed, {"src/common.py": "first = 0\n\n\n\n\n\nsecond = 2\n"})
    assert check(checkout, [candidate]).green
    assert pytest_calls(uv_calls)[0].endswith("tests/test_uses_00.py")


def test_without_a_free_test_slot_nothing_runs(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    candidates = two_prs(seed, "src/common.py")
    settings = suite_lock.SlotSettings(wait_seconds=0.0)
    with suite_lock.suite_slot(checkout, 60.0, settings), suite_lock.suite_slot(checkout, 60.0, settings):
        result = check(checkout, candidates)
    assert result.tests_not_run == "no test slot became free"
    assert calls(uv_calls) == []


def test_a_selection_with_no_test_to_run_is_not_a_red_main_and_not_green(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    (uv_calls.parent / "fake-uv" / "uv").write_text('#!/bin/sh\ncase "$*" in *pytest*) exit 5 ;; esac\n')
    result = check(checkout, two_prs(seed, "src/common.py"))
    assert not result.green
    assert not result.base_red
    assert result.tests_not_run == "the selected files hold no test to run"


def test_old_ledger_rows_stay_readable_beside_a_not_run_row(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    heads = {1: "a" * 40, 2: "b" * 40}
    batch_ledger.append(batch_ledger.batch_row(HAC, list(heads.items()), "base", True, "BATCH READY: #1 #2"), ledger)
    assert batch_ledger.verify_sweep(ledger, HAC, "base", heads)["ok"]
    line = "batch not ready: merge clean, combined tests not run: x, CI on the pull request decides"
    batch_ledger.append(batch_ledger.batch_row(HAC, list(heads.items()), "base", False, line), ledger)
    assert not batch_ledger.verify_sweep(ledger, HAC, "base", heads)["ok"]
    assert [row["verdict"] for row in batch_ledger.rows(ledger)] == ["ready", "not-ready"]


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("tests/test_a.py", True),
        ("apps/x/tests/a_test.py", True),
        ("src/test_failure_classify.py", False),
        ("tests/e2e/test_flow.py", False),
    ],
)
def test_only_a_file_below_a_test_folder_is_a_test_file(path: str, expected: bool) -> None:
    assert combined_check_scope.is_test_file(path) is expected
