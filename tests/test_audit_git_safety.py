import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import audit_git_safety  # noqa: E402
import check_failure_ledger  # noqa: E402
import check_hac_home  # noqa: E402


def _init_repo(path: Path, branch: str = "flow-demo") -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", "-b", branch, str(path)], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.email", "a@example.com"], check=True)
    subprocess.run(["git", "-C", str(path), "config", "user.name", "Agent"], check=True)
    (path / "file.txt").write_text("one\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(path), "add", "file.txt"], check=True)
    subprocess.run(["git", "-C", str(path), "commit", "-q", "-m", "initial"], check=True)
    return path


def test_clean_repo_initializes_baseline_and_passes(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "repo")
    assert audit_git_safety.check_repo(repo) == []
    assert audit_git_safety.baseline_path(repo).is_file()
    (repo / "file.txt").write_text("two\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "file.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "normal commit"], check=True)
    assert audit_git_safety.check_repo(repo) == []


def test_stash_change_is_flagged_and_recorded_in_ledger(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "repo", branch="docs/harness")
    ledger = tmp_path / "coordinator-failures.jsonl"
    ledger.write_text("", encoding="utf-8")
    assert audit_git_safety.check_repo(repo) == []
    (repo / "file.txt").write_text("stashed\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "stash", "-q"], check=True)
    violations, ledger_id = audit_git_safety.audit_and_record(
        tmp_path, repos=[repo], record_ledger=True, ledger_path=ledger
    )
    assert any("git stash list changed" in item for item in violations)
    assert ledger_id == "CF-0001"
    lines = ledger.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    row = json.loads(lines[0])
    assert row["category"] == "git-safety"
    assert check_failure_ledger.check_lines(lines) == []
    assert check_hac_home.ledger_hac_home_problems(lines, legacy_max=0) == []


@pytest.mark.parametrize(
    "git_args",
    [
        ["reset", "-q", "--hard", "HEAD~1"],
        ["commit", "-q", "--amend", "-m", "rewritten"],
    ],
)
def test_flow_branch_history_rewrite_is_flagged(tmp_path: Path, git_args: list[str]) -> None:
    repo = _init_repo(tmp_path / "flow-repo", branch="I-123-demo/_")
    (repo / "file.txt").write_text("two\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "file.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "second"], check=True)
    assert audit_git_safety.check_repo(repo) == []
    subprocess.run(["git", "-C", str(repo), *git_args], check=True)
    violations = audit_git_safety.check_repo(repo)
    assert any("flow branch history rewrite in reflog" in item for item in violations)


def test_forced_update_in_reflog_is_flagged(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    repo = _init_repo(tmp_path / "repo", branch="docs/harness")
    assert audit_git_safety.check_repo(repo) == []
    monkeypatch.setattr(
        audit_git_safety,
        "reflog_entries",
        lambda _repo, ref: ["abc123|fetch origin: forced-update"] if ref == "HEAD" else [],
    )
    violations = audit_git_safety.check_repo(repo)
    assert any("forced reflog update" in item for item in violations)


def test_real_workspace_root_is_refused_under_test_mode(capsys: pytest.CaptureFixture[str]) -> None:
    code = audit_git_safety.main([])
    assert code == 2
    assert "real harness workspace" in capsys.readouterr().err
