import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from workspace_guard import RealWorkspaceGuard, RealWorkspaceMutation

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import harness_root_guard  # noqa: E402
import post_merge_prune  # noqa: E402

PROBE = "workspace-guard-probe-never-created"
CLEAN_WORKSPACE = ROOT / ".agents" / "skills" / "clean_workspace" / "scripts" / "clean_workspace.py"
POST_MERGE_PRUNE = SCRIPT_DIR / "post_merge_prune.py"


def real(area: str) -> Path:
    return ROOT / area / PROBE


def append(area: str) -> None:
    with open(real(area), "a"):
        pass


MUTATIONS = {
    "unlink": lambda area: real(area).unlink(),
    "os.remove": lambda area: os.remove(real(area)),
    "rmtree": lambda area: shutil.rmtree(real(area)),
    "rename out": lambda area: real(area).rename(real(area).with_suffix(".moved")),
    "move in": lambda area: shutil.move("/nonexistent-source", real(area)),
    "mkdir": lambda area: real(area).mkdir(),
    "write_text": lambda area: real(area).write_text("x"),
    "append": append,
    "touch": lambda area: real(area).touch(),
}


@pytest.mark.parametrize("area", ["todo", ".subagent"])
@pytest.mark.parametrize("mutation", sorted(MUTATIONS))
def test_any_mutation_of_the_real_workspace_trips_the_guard(
    real_workspace_guard: RealWorkspaceGuard, mutation: str, area: str
) -> None:
    with pytest.raises(RealWorkspaceMutation):
        MUTATIONS[mutation](area)
    assert real_workspace_guard.violations
    assert not real(area).exists()
    real_workspace_guard.violations.clear()


def test_reading_the_real_workspace_and_writing_tmp_paths_pass(
    real_workspace_guard: RealWorkspaceGuard, tmp_path: Path
) -> None:
    (tmp_path / "todo").mkdir()
    (tmp_path / "todo" / "x.log").write_text("x")
    (tmp_path / "todo" / "x.log").unlink()
    assert (ROOT / "AGENTS.md").read_text()
    assert real_workspace_guard.violations == []


def test_the_guard_marks_the_session_as_under_test() -> None:
    assert harness_root_guard.under_test()


class UnreachedGitHub:
    def pull(self, number: int) -> dict[str, object]:
        raise AssertionError(f"pull {number} must not be reached")

    def open_head_refs(self) -> set[str]:
        raise AssertionError("open head refs must not be reached")

    def close(self, number: int, comment: str) -> None:
        raise AssertionError(f"close {number} must not be reached ({comment})")


def test_post_merge_prune_refuses_the_default_real_harness_root(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path / "repo")], check=True)
    code = post_merge_prune.main(
        ["--repo", str(tmp_path / "repo"), "--pr", "7"], github=UnreachedGitHub(), processes=[]
    )
    err = capsys.readouterr().err
    assert code == 2
    assert "--harness-root" in err
    assert "--backup-dir" in err


def test_post_merge_prune_refuses_the_real_root_as_a_subprocess(tmp_path: Path) -> None:
    subprocess.run(["git", "init", "-q", str(tmp_path / "repo")], check=True)
    argv = [sys.executable, str(POST_MERGE_PRUNE), "--repo", str(tmp_path / "repo"), "--pr", "7", "--dry-run"]
    argv += ["--gh-repo", "o/r", "--backup-dir", str(tmp_path / "backups"), "--harness-root", str(ROOT)]
    result = subprocess.run(argv, capture_output=True, text=True, env=os.environ.copy())
    assert result.returncode == 2
    assert "real harness workspace" in result.stderr


def test_clean_workspace_refuses_to_run_in_the_real_harness_under_test() -> None:
    argv = [sys.executable, str(CLEAN_WORKSPACE), "--dry-run", "--todo-only"]
    result = subprocess.run(argv, cwd=ROOT, capture_output=True, text=True, env=os.environ.copy())
    assert result.returncode != 0
    assert "real harness workspace" in result.stderr
