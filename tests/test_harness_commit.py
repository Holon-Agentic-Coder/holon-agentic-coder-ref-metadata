import json
import re
import subprocess
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import harness_commit  # noqa: E402
import harness_lock  # noqa: E402
import new_bean  # noqa: E402
import staged_validation  # noqa: E402

LEDGER = ".agents/ledger/coordinator-failures.jsonl"
PAST = "2026-11-26T10:00:00Z"


def _git(repo: Path, *arguments: str) -> str:
    done = subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, check=True)
    return done.stdout.strip()


def _bean_text(number, created=PAST, status="todo") -> str:
    return (
        f'---\n# holon-agentic-coder-ref-metadata-{number:04d}\ntitle: "Sample {number:04d}"\nstatus: {status}\n'
        f"created_at: {created}\nupdated_at: {created}\n---\n"
    )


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
    (root / ".beans").mkdir()
    (root / ".agents" / "ledger").mkdir(parents=True)
    (root / ".beans" / f"{new_bean.PREFIX}-0001--first.md").write_text(_bean_text(1))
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
        _commit(repo, "dir", [".beans"])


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


def test_another_agents_bad_unstaged_bean_does_not_block_a_commit(repo) -> None:
    (repo / ".beans" / f"{new_bean.PREFIX}-0002--theirs.md").write_text(_bean_text(2, created="2999-01-01T00:00:00Z"))
    (repo / "a.txt").write_text("a\n")
    _commit(repo, "add a", ["a.txt"])
    assert _git(repo, "show", "--name-only", "--format=", "HEAD") == "a.txt"


def _fresh_stamp() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def _bean_path(repo: Path, number: int, slug: str) -> Path:
    return repo / ".beans" / f"{new_bean.PREFIX}-{number:04d}--{slug}.md"


def test_another_agents_untracked_bean_holds_its_id_while_mine_is_committed(repo) -> None:
    _bean_path(repo, 2, "theirs").write_text(_bean_text(2, created="2999-01-01T00:00:00Z"))
    mine = _bean_path(repo, 3, "mine")
    mine.write_text(_bean_text(3, created=_fresh_stamp()))
    _commit(repo, "mine", [str(mine)])
    assert _git(repo, "show", "--name-only", "--format=", "HEAD") == mine.relative_to(repo).as_posix()
    assert "theirs" in _git(repo, "status", "--porcelain")


def test_staged_bean_skipping_an_id_no_file_holds_is_refused(repo) -> None:
    skipped = _bean_path(repo, 3, "skipped")
    skipped.write_text(_bean_text(3))
    with pytest.raises(harness_commit.HarnessCommitError, match="bean id 0002 is missing"):
        _commit(repo, "gap", [str(skipped)])


def test_staged_bean_reusing_an_untracked_beans_id_is_refused(repo) -> None:
    _bean_path(repo, 2, "theirs").write_text(_bean_text(2))
    mine = _bean_path(repo, 2, "mine")
    mine.write_text(_bean_text(2))
    with pytest.raises(harness_commit.HarnessCommitError, match="duplicate bean id 0002"):
        _commit(repo, "duplicate", [str(mine)])


def test_staged_bean_reusing_a_committed_id_is_refused(repo) -> None:
    mine = _bean_path(repo, 1, "again")
    mine.write_text(_bean_text(1))
    with pytest.raises(harness_commit.HarnessCommitError, match="duplicate bean id 0001"):
        _commit(repo, "duplicate", [str(mine)])


def test_a_committed_bean_is_not_rechecked_when_another_bean_is_committed(repo) -> None:
    old = _bean_path(repo, 2, "old")
    old.write_text(_bean_text(2, created="2999-01-01T00:00:00Z"))
    _git(repo, "add", str(old))
    _git(repo, "commit", "-q", "-m", "old")
    mine = _bean_path(repo, 3, "mine")
    mine.write_text(_bean_text(3, created=_fresh_stamp()))
    _commit(repo, "mine", [str(mine)])
    assert _git(repo, "show", "--name-only", "--format=", "HEAD") == mine.relative_to(repo).as_posix()


def test_layout_of_the_committed_bean_is_still_checked(repo, monkeypatch) -> None:
    monkeypatch.setattr(staged_validation.check_beans, "LAYOUT_FROM", 2)
    mine = _bean_path(repo, 2, "no-sections")
    mine.write_text(_bean_text(2))
    with pytest.raises(harness_commit.HarnessCommitError, match="missing top-level section"):
        _commit(repo, "layout", [str(mine)])


def test_staged_future_bean_timestamp_is_refused(repo) -> None:
    path = repo / ".beans" / f"{new_bean.PREFIX}-0002--future.md"
    path.write_text(_bean_text(2, created="2999-01-01T00:00:00Z"))
    with pytest.raises(harness_commit.HarnessCommitError, match="future"):
        _commit(repo, "future bean", [str(path)])


def test_lock_is_released_after_a_failed_commit(repo) -> None:
    with pytest.raises(harness_commit.HarnessCommitError):
        _commit(repo, "nothing", ["missing.txt"])
    with harness_lock.exclusive_harness_lock(repo, timeout=0.5):
        pass


def test_lock_serialises_holders(repo) -> None:
    with (
        harness_lock.exclusive_harness_lock(repo),
        pytest.raises(harness_lock.HarnessLockTimeout),
        harness_lock.exclusive_harness_lock(repo, timeout=0.3),
    ):
        pass


def test_concurrent_allocations_get_distinct_ids(repo) -> None:
    created = []
    guard = threading.Lock()

    def allocate(index) -> None:
        path = new_bean.create_bean(repo, f"Concurrent bean {index}")
        with guard:
            created.append(path)

    threads = [threading.Thread(target=allocate, args=(index,)) for index in range(12)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    numbers = sorted(_bean_number(path) for path in created)
    assert numbers == list(range(2, 14))


def _bean_number(path: Path) -> int:
    match = re.search(r"-(\d{4})--", path.name)
    assert match is not None
    return int(match.group(1))


def test_concurrent_allocations_across_processes_get_distinct_ids(repo) -> None:
    script = SCRIPT_DIR / "new_bean.py"
    processes = [
        subprocess.Popen(
            [sys.executable, str(script), f"Process bean {index}"], cwd=repo, stdout=subprocess.PIPE, text=True
        )
        for index in range(6)
    ]
    paths = [Path(process.communicate()[0].strip()) for process in processes]
    assert all(process.returncode == 0 for process in processes)
    assert len({path.name.split("--")[0] for path in paths}) == 6


def test_new_bean_skeleton_is_valid_and_clock_stamped(repo) -> None:
    before = datetime.now(UTC).replace(microsecond=0)
    path = new_bean.create_bean(repo, "A Fresh Bean!", bean_type="bug", priority="high", tags=["harness"])
    assert path.name == f"{new_bean.PREFIX}-0002--a-fresh-bean.md"
    text = path.read_text()
    stamp = next(line.split(": ")[1] for line in text.splitlines() if line.startswith("created_at"))
    assert before <= datetime.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    _git(repo, "add", str(path))
    assert staged_validation.staged_problems(repo) == []


def test_new_bean_skeleton_has_a_top_level_acceptance_section_between_notes_and_resolution(repo) -> None:
    text = new_bean.create_bean(repo, "Sectioned").read_text()
    assert "### Acceptance" not in text
    assert text.index("\n## Notes\n") < text.index("\n## Acceptance\n") < text.index("\n## Resolution\n")


def _registry_text(status, open_beans) -> str:
    beans = "".join(f'      - "{bean}"\n' for bean in open_beans)
    open_field = f"    open_beans:\n{beans}" if open_beans else "    open_beans: []\n"
    return (
        'invariants:\n  - id: "sample"\n    agents_rules: []\n'
        f'    status: "{status}"\n{open_field}    runs_at:\n      - "ci"\n    checks:\n      - "script:x.py"\n'
    )


def _stage_registry_and_bean(repo, registry, bean_status) -> None:
    (repo / staged_validation.REGISTRY_PATH).write_text(registry)
    bean = repo / ".beans" / f"{new_bean.PREFIX}-0001--first.md"
    bean.write_text(_bean_text(1, status=bean_status))
    _git(repo, "add", staged_validation.REGISTRY_PATH, str(bean))


def test_closing_a_bean_still_open_in_the_registry_is_refused(repo) -> None:
    _stage_registry_and_bean(repo, _registry_text("partial", ["0001"]), "completed")
    problems = staged_validation.staged_problems(repo)
    assert "sample: bean 0001 is completed; update the entry" in problems


def test_closing_a_bean_with_the_registry_updated_passes(repo) -> None:
    _stage_registry_and_bean(repo, _registry_text("enforced", []), "completed")
    assert staged_validation.staged_problems(repo) == []


def test_a_registry_naming_a_missing_bean_is_refused_when_only_the_registry_is_staged(repo) -> None:
    (repo / staged_validation.REGISTRY_PATH).write_text(_registry_text("missing", ["0042"]))
    _git(repo, "add", staged_validation.REGISTRY_PATH)
    assert staged_validation.staged_problems(repo) == ["sample: bean 0042 does not exist"]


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
