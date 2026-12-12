import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_main_worktrees  # noqa: E402

IDENTITY = ["-c", "user.name=t", "-c", "user.email=t@example.com"]


def git(path, *arguments) -> None:
    subprocess.run(["git", "-C", str(path), *IDENTITY, *arguments], check=True, capture_output=True)


@pytest.fixture
def worktree(tmp_path: Path) -> Path:
    origin = tmp_path / "origin"
    origin.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(origin)], check=True)
    (origin / "a.txt").write_text("a")
    git(origin, "add", "a.txt")
    git(origin, "commit", "-q", "-m", "first")
    clone = tmp_path / "root" / "apps" / "holon-agentic-coder" / "main"
    subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
    return clone


def violations(worktree: Path) -> list[str]:
    return check_main_worktrees.check_worktree(worktree)


def test_pristine_worktree_passes(worktree) -> None:
    assert violations(worktree) == []


def test_untracked_todo_directory_is_reported(worktree) -> None:
    (worktree / "todo").mkdir()
    (worktree / "todo" / "note.md").write_text("n")
    assert any("todo/" in violation for violation in violations(worktree))


def test_untracked_but_ignored_files_are_not_reported_as_unclean(worktree) -> None:
    (worktree / ".git" / "info" / "exclude").write_text("todo/\n")
    (worktree / "todo").mkdir()
    (worktree / "todo" / "note.md").write_text("n")
    assert violations(worktree) == []


def test_behind_origin_is_allowed(worktree) -> None:
    origin = worktree.parents[3] / "origin"
    (origin / "b.txt").write_text("b")
    git(origin, "add", "b.txt")
    git(origin, "commit", "-q", "-m", "second")
    git(worktree, "fetch", "-q", "origin")
    assert violations(worktree) == []


def test_other_branch_is_reported(worktree) -> None:
    git(worktree, "checkout", "-q", "-b", "flow-slug")
    assert any("not main" in violation for violation in violations(worktree))


def test_detached_head_is_reported(worktree) -> None:
    git(worktree, "checkout", "-q", "--detach")
    assert any("not main" in violation for violation in violations(worktree))


def test_tracked_modification_is_reported(worktree) -> None:
    (worktree / "a.txt").write_text("changed")
    assert any("not clean" in violation for violation in violations(worktree))


def test_other_untracked_file_is_reported(worktree) -> None:
    (worktree / "scratch.txt").write_text("s")
    assert any("scratch.txt" in violation for violation in violations(worktree))


def test_local_commit_ahead_of_origin_is_reported(worktree) -> None:
    (worktree / "b.txt").write_text("b")
    git(worktree, "add", "b.txt")
    git(worktree, "commit", "-q", "-m", "local only")
    assert any("origin/main" in violation for violation in violations(worktree))


def test_missing_worktree_is_reported(tmp_path) -> None:
    assert violations(tmp_path / "absent") == [f"{tmp_path / 'absent'}: missing"]


def test_main_exit_code_reflects_state(worktree, tmp_path) -> None:
    root = worktree.parents[2]
    coherence = root / "apps" / "holon-coherence" / "main"
    subprocess.run(
        ["git", "clone", "-q", str(worktree.parent.parent.parent.parent / "origin"), str(coherence)], check=True
    )
    assert check_main_worktrees.main([str(root)]) == 0
    (worktree / "a.txt").write_text("changed")
    assert check_main_worktrees.main([str(root)]) == 1


TOOL_STATE_IGNORES = ".venv/\n.mypy_cache/\n.pytest_cache/\n__pycache__/\n"


@pytest.fixture
def ignoring(worktree: Path) -> Path:
    (worktree / ".git" / "info" / "exclude").write_text(TOOL_STATE_IGNORES)
    return worktree


def site_packages(worktree: Path) -> Path:
    path = worktree / ".venv" / "lib" / "python3.12" / "site-packages"
    path.mkdir(parents=True, exist_ok=True)
    return path


def test_new_venv_after_baseline_is_reported(ignoring) -> None:
    assert violations(ignoring) == []
    (site_packages(ignoring) / "mypy.py").write_text("m")
    assert any(".venv" in violation and "tool state" in violation for violation in violations(ignoring))


def test_changed_site_packages_is_reported(ignoring) -> None:
    (site_packages(ignoring) / "existing.py").write_text("e")
    assert violations(ignoring) == []
    (site_packages(ignoring) / "pytest.py").write_text("p")
    assert any(".venv" in violation for violation in violations(ignoring))


def test_new_mypy_and_pytest_caches_are_reported(ignoring) -> None:
    assert violations(ignoring) == []
    for cache in (".mypy_cache", ".pytest_cache"):
        (ignoring / cache).mkdir()
        (ignoring / cache / "CACHEDIR.TAG").write_text("t")
    reported = violations(ignoring)
    assert any(".mypy_cache" in violation for violation in reported)
    assert any(".pytest_cache" in violation for violation in reported)


def test_unchanged_venv_passes_on_every_run(ignoring) -> None:
    (site_packages(ignoring) / "existing.py").write_text("e")
    assert violations(ignoring) == []
    assert violations(ignoring) == []


def test_bytecode_from_the_editable_cli_is_not_tool_state(ignoring) -> None:
    assert violations(ignoring) == []
    (ignoring / "__pycache__").mkdir()
    (ignoring / "__pycache__" / "a.cpython-312.pyc").write_text("c")
    assert violations(ignoring) == []


def test_a_reported_change_is_not_absorbed_into_the_baseline(ignoring) -> None:
    assert violations(ignoring) == []
    (site_packages(ignoring) / "mypy.py").write_text("m")
    assert violations(ignoring) != []
    assert violations(ignoring) != []


def test_accepting_tool_state_records_a_new_baseline(ignoring) -> None:
    assert violations(ignoring) == []
    (site_packages(ignoring) / "mypy.py").write_text("m")
    assert check_main_worktrees.check_worktree(ignoring, accept_tool_state=True) == []
    assert violations(ignoring) == []


def test_unreadable_baseline_fails_closed(ignoring) -> None:
    assert violations(ignoring) == []
    check_main_worktrees.baseline_path(ignoring).write_text("{not json")
    assert any("baseline" in violation for violation in violations(ignoring))


def test_main_exit_code_reflects_tool_state(ignoring) -> None:
    root = ignoring.parents[2]
    coherence = root / "apps" / "holon-coherence" / "main"
    subprocess.run(["git", "clone", "-q", str(root.parent / "origin"), str(coherence)], check=True)
    assert check_main_worktrees.main([str(root)]) == 0
    (site_packages(ignoring) / "mypy.py").write_text("m")
    assert check_main_worktrees.main([str(root)]) == 1
    assert check_main_worktrees.main([str(root), "--accept-tool-state"]) == 0
    assert check_main_worktrees.main([str(root)]) == 0
