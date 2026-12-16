import json
import subprocess
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import harness_commit
import harness_lock
import pytest
import staged_validation

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"

LEDGER = ".agents/ledger/coordinator-failures.jsonl"
PAST = "2026-11-26T10:00:00Z"


def _git(repo: Path, *arguments: str) -> str:
    done = subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def _ledger_row(number: int, category: str = "brief", created: str = PAST) -> str:
    return json.dumps(
        {
            "id": f"CF-{number:04d}",
            "created_at": created,
            "session_date": "2026-11-26",
            "category": category,
            "failure": "f",
            "my_part": "m",
            "cost": "c",
            "rule": "r",
            "refs": [],
        }
    )


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "docs/harness-test")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    (root / ".agents" / "ledger").mkdir(parents=True)
    (root / "seed.txt").write_text("seed\n")
    (root / LEDGER).write_text(_ledger_row(1) + "\n")
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "seed")
    return root


def _no_format(repo, paths) -> None:
    return None


def _commit(repo: Path, message: str, paths: list[str]) -> str:
    return harness_commit.commit_and_push(repo, message, paths, push=False, formatter=_no_format, index_wait=0.3)


def test_commits_named_paths_and_leaves_unnamed_changes_alone(repo) -> None:
    (repo / "a.txt").write_text("a\n")
    (repo / "other.txt").write_text("other\n")
    sha = _commit(repo, "add a", ["a.txt"])
    assert _git(repo, "rev-parse", "--short", "HEAD") == sha
    assert _git(repo, "show", "--name-only", "--format=", "HEAD") == "a.txt"
    assert "other.txt" in _git(repo, "status", "--porcelain")
    assert _git(repo, "diff", "--cached", "--name-only") == ""


def test_refuses_empty_path_list_and_directories(repo) -> None:
    with pytest.raises(harness_commit.HarnessCommitError):
        _commit(repo, "nothing", [])
    with pytest.raises(harness_commit.HarnessCommitError):
        _commit(repo, "dir", [".agents"])


def test_refuses_main_branch(repo) -> None:
    _git(repo, "checkout", "-q", "-b", "main")
    (repo / "a.txt").write_text("a\n")
    with pytest.raises(harness_commit.HarnessCommitError, match="refusing"):
        _commit(repo, "on main", ["a.txt"])


def test_waits_then_fails_when_another_agent_left_the_index_dirty(repo) -> None:
    (repo / "theirs.txt").write_text("t\n")
    _git(repo, "add", "theirs.txt")
    (repo / "mine.txt").write_text("m\n")
    with pytest.raises(harness_commit.HarnessCommitError, match="index not empty"):
        _commit(repo, "mine", ["mine.txt"])
    assert _git(repo, "diff", "--cached", "--name-only") == "theirs.txt"


def test_bad_staged_ledger_row_is_refused_and_unstaged(repo) -> None:
    (repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="no-such-category") + "\n")
    with pytest.raises(harness_commit.HarnessCommitError, match="bad category"):
        _commit(repo, "bad row", [LEDGER])
    assert _git(repo, "diff", "--cached", "--name-only") == ""
    assert _git(repo, "rev-list", "--count", "HEAD") == "1"


def test_validation_reads_the_staged_blob_not_the_working_tree(repo) -> None:
    (repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="no-such-category") + "\n")
    _git(repo, "add", LEDGER)
    (repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2) + "\n")
    problems = staged_validation.staged_problems(repo)
    assert any("bad category" in problem for problem in problems)


def test_clean_staged_state_passes_validation(repo) -> None:
    (repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2) + "\n")
    _git(repo, "add", LEDGER)
    assert staged_validation.staged_problems(repo) == []


def test_lock_is_released_after_a_failed_commit(repo) -> None:
    with pytest.raises(harness_commit.HarnessCommitError):
        _commit(repo, "nothing", ["missing.txt"])
    with harness_lock.exclusive_harness_lock(repo, timeout=0.5):
        pass


def _registry_text(status, issues) -> str:
    listed = "".join(f'      - "{issue}"\n' for issue in issues)
    issues_field = f"    issues:\n{listed}" if issues else "    issues: []\n"
    return (
        'invariants:\n  - id: "sample"\n    agents_rules: []\n'
        f'    status: "{status}"\n{issues_field}    runs_at:\n      - "ci"\n    checks:\n      - "script:x.py"\n'
    )


def _stage_registry(repo, registry) -> None:
    (repo / staged_validation.REGISTRY_PATH).parent.mkdir(parents=True, exist_ok=True)
    (repo / staged_validation.REGISTRY_PATH).write_text(registry)
    _git(repo, "add", staged_validation.REGISTRY_PATH)


def test_a_staged_registry_entry_naming_an_issue_passes(repo) -> None:
    _stage_registry(repo, _registry_text("partial", ["holon-agentic-coder#880"]))
    assert staged_validation.staged_problems(repo) == []


def test_a_staged_missing_entry_without_an_issue_is_refused(repo) -> None:
    _stage_registry(repo, _registry_text("missing", []))
    assert staged_validation.staged_problems(repo) == ["sample: missing without an open issue"]


def test_a_staged_registry_entry_with_a_malformed_issue_reference_is_refused(repo) -> None:
    _stage_registry(repo, _registry_text("partial", ["0042"]))
    assert staged_validation.staged_problems(repo) == ["sample: issue '0042' must be written repo#N"]


def test_lock_serialises_holders(repo) -> None:
    with (
        harness_lock.exclusive_harness_lock(repo),
        pytest.raises(harness_lock.HarnessLockTimeout),
        harness_lock.exclusive_harness_lock(repo, timeout=0.3),
    ):
        pass


def test_mismatched_staged_file_is_refused_and_preserved(repo) -> None:
    mine = repo / "mine.txt"
    mine.write_text("v1\n")
    _git(repo, "add", "mine.txt")
    mine.write_text("v2\n")
    with pytest.raises(harness_commit.HarnessCommitError, match="index not empty"):
        _commit(repo, "update mine", ["mine.txt"])
    assert _git(repo, "show", ":mine.txt") == "v1"
    assert mine.read_text() == "v2\n"
    assert _git(repo, "rev-list", "--count", "HEAD") == "1"


def test_concurrent_commits_serialise_under_the_lock(repo) -> None:
    (repo / "first.txt").write_text("one\n")
    (repo / "second.txt").write_text("two\n")
    barrier = threading.Barrier(2)

    def run_commit(name: str) -> str:
        barrier.wait(timeout=5)
        return harness_commit.commit_and_push(repo, f"add {name}", [name], push=False, formatter=_no_format)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run_commit, ("first.txt", "second.txt")))
    assert len(results) == 2
    assert _git(repo, "rev-list", "--count", "HEAD") == "3"
    assert _git(repo, "diff", "--cached", "--name-only") == ""
