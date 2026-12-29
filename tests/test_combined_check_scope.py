import contextlib
import dataclasses
import os
from collections.abc import Generator
from pathlib import Path
from types import SimpleNamespace

import batch_ledger
import combined_check
import combined_check_scope
import flow_batch_readiness
import pr_readiness
import pytest
import suite_lock
import test_guard
from pr_readiness_evaluate import evaluate_pr
from test_combined_check import _commit_file, _git, no_github_login, target
from test_flow_batch_readiness import REPO, _pr

__all__ = ["no_github_login", "target"]

HAC = "owner/holon-agentic-coder"
FAKE_UV = (
    "#!/bin/sh\n"
    'case "$*" in sync*) exit 0 ;; esac\n'
    'echo "$(ps -o nice= -p $$) $*" >> "$UV_CALLS"\n'
    'echo "${UV_SUMMARY:-1 passed in 0.1s}"\n'
    'exit "${UV_EXIT:-0}"\n'
)


@pytest.fixture
def uv_calls(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    log = tmp_path / "uv-calls"
    fake = tmp_path / "fake-uv"
    fake.mkdir()
    (fake / "uv").write_text(FAKE_UV)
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
    assert result.tests_not_run.startswith("no selected test ran")


def test_old_ledger_rows_stay_readable_and_a_not_run_row_cancels_nothing(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    heads = {1: "a" * 40, 2: "b" * 40}
    batch_ledger.append(batch_ledger.batch_row(HAC, list(heads.items()), "base", True, "BATCH READY: #1 #2"), ledger)
    assert batch_ledger.verify_sweep(ledger, HAC, "base", heads)["ok"]
    wider = heads | {3: "c" * 40}
    row = batch_ledger.batch_row(HAC, list(wider.items()), "base", False, "not run", verdict=batch_ledger.NOT_RUN)
    batch_ledger.append(row, ledger)
    assert batch_ledger.verify_sweep(ledger, HAC, "base", heads)["ok"]
    held = batch_ledger.verify_sweep(ledger, HAC, "base", wider)["held"]
    assert {"number": 3, "reason": "combined tests not run; CI on the pull request decides"} in held


def test_every_selected_test_skipped_is_not_green(target, uv_calls, monkeypatch: pytest.MonkeyPatch) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    monkeypatch.setenv("UV_SUMMARY", "3 skipped in 0.1s")
    result = check(checkout, two_prs(seed, "src/common.py"))
    assert not result.green
    assert result.tests_not_run.startswith("no selected test ran")


def test_a_pr_that_shares_no_file_keeps_the_whole_batch_from_green(target, uv_calls) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))
    candidates = [*two_prs(seed, "src/common.py"), _commit_file(seed, "pr-third-xx", "lonely.py")]
    result = check(checkout, candidates)
    assert result.tests_not_run == f"PR #{candidates[2].number} shares no file with the other PRs or main"
    assert calls(uv_calls) == []


def test_a_red_selection_is_bisected_with_the_same_files_and_stays_nice(target, uv_calls, monkeypatch) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1) | {"tests/test_workspace_survival_stress.py": "import common\n"})
    monkeypatch.setenv("UV_EXIT", "1")
    monkeypatch.setenv("UV_SUMMARY", "FAILED tests/test_uses_00.py::test_it")
    assert not check(checkout, two_prs(seed, "src/common.py")).green
    runs = pytest_calls(uv_calls)
    assert len(runs) > 2
    assert all(int(run.split()[0]) >= 15 and "tests/test_uses_00.py" in run for run in runs)
    assert not any("survival_stress" in run for run in runs)


def test_a_missing_uv_is_an_environment_failure_not_a_red_main() -> None:
    assert combined_check.classify_environment_failure("/bin/sh: uv: command not found") == "uv is missing"
    assert combined_check.classify_environment_failure("nice: uv: No such file or directory") == "uv is missing"


def test_a_coherence_batch_runs_bounded_commands_and_pushes_no_branch(target, uv_calls, monkeypatch) -> None:
    seed, checkout = target
    seed_main(seed, project("src/common.py", 1))

    def pushed(*_: object, **__: object) -> None:
        raise AssertionError("the throwaway branch route was taken")

    monkeypatch.setattr(combined_check.combined_check_ci, "resolve_ci_verdict", pushed)
    commands = combined_check.suite_commands("owner/holon-coherence")
    assert combined_check.run(checkout, two_prs(seed, "src/common.py"), commands).green
    assert not any("task" in call for call in calls(uv_calls))
    assert all(int(run.split()[0]) >= 15 for run in pytest_calls(uv_calls))


def test_a_git_failure_is_not_measurable_and_the_slot_wait_is_shorter_than_the_prune_age(tmp_path: Path) -> None:
    assert combined_check_scope.select(tmp_path, "0" * 40, [combined_check.Candidate(1, "x", "1" * 40)]) == (
        [],
        "git merge-base failed",
    )
    assert combined_check_scope.SLOT_WAIT_SECONDS < combined_check.STALE_WORKTREE_SECONDS / 2


def test_a_not_run_row_holds_no_single_pr_that_is_ready_on_its_own(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    heads = {1: "a" * 40, 2: "b" * 40}
    row = batch_ledger.batch_row(HAC, list(heads.items()), "base", False, "not run", verdict=batch_ledger.NOT_RUN)
    batch_ledger.append(row, ledger)
    alone = batch_ledger.verify_sweep(ledger, HAC, "base", {1: heads[1]}, {1})
    assert alone["ok"] and alone["own_ci"]
    assert not batch_ledger.verify_sweep(ledger, HAC, "base", {1: heads[1]})["ok"]
    assert not batch_ledger.verify_sweep(ledger, HAC, "base", heads, {1, 2})["ok"]
    assert flow_batch_readiness._batch_status(False, batch_ledger.NOT_RUN) == "not_run"


def not_run_main(tmp_path: Path, ledger: Path, *, ready: bool = True, sweep: bool = False) -> int:
    def combine(*_: object) -> combined_check.CombinedResult:
        return combined_check_scope.not_run("base", (10,), "why")

    return pr_readiness.main(
        ["10", "--verify-sweep" if sweep else "--combined", "--target-dir", str(tmp_path)],
        fetcher=lambda _, number: _pr(number, ready=ready),
        combine=combine,
        ledger=ledger,
        base_sha_fn=lambda _: "base",
    )


def test_a_single_ready_pr_passes_without_a_combined_run(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    assert not_run_main(tmp_path, ledger) == 0
    expected = "not-run: origin/main `base` + #10: merge clean, combined tests not run: why; its own"
    assert expected in capsys.readouterr().out
    assert [row["verdict"] for row in batch_ledger.rows(ledger)] == [batch_ledger.NOT_RUN]
    assert not_run_main(tmp_path, ledger, sweep=True) == 0
    assert "#10 not-run on origin/main `base`" in capsys.readouterr().out
    assert not_run_main(tmp_path, ledger, ready=False, sweep=True) == 1


def test_a_red_row_still_holds_a_single_pr_that_was_not_run_afterwards(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    heads = [(10, _pr(10)["headRefOid"])]
    batch_ledger.append(batch_ledger.batch_row(REPO, heads, "base", False, "red"), ledger)
    assert not_run_main(tmp_path, ledger) == 0
    assert not_run_main(tmp_path, ledger, sweep=True) == 1


def test_a_pr_that_is_not_ready_is_never_recorded_as_not_run(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    reports = [evaluate_pr(_pr(10, ready=False), repo=HAC)]
    result = combined_check_scope.not_run("base", (10,), "why")
    assert batch_ledger.resolve_verdict(reports, False, "line", result, None) == (False, "line", None)
    assert not_run_main(tmp_path, ledger, ready=False) == 1
    assert batch_ledger.NOT_RUN not in [row["verdict"] for row in batch_ledger.rows(ledger)]


def test_the_slot_wait_is_capped_and_the_rerun_stays_nice(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    waits: list[float] = []

    @contextlib.contextmanager
    def record(_: Path, __: float, settings: suite_lock.SlotSettings) -> Generator[SimpleNamespace]:
        waits.append(settings.wait_seconds)
        yield SimpleNamespace(slot=0)

    monkeypatch.setattr(suite_lock, "suite_slot", record)
    monkeypatch.setenv("HOLON_TEST_SLOT_WAIT_SECONDS", "3600")
    with combined_check_scope.test_slot(tmp_path, True):
        pass
    assert waits == [combined_check_scope.SLOT_WAIT_SECONDS]
    assert waits[0] == 600.0
    assert combined_check.pytest_rerun_command(["a"]).startswith("nice -n 15 ")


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
