import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_commit_replay  # noqa: E402
import install_git_hooks  # noqa: E402
import staged_validation  # noqa: E402

LEDGER = ".agents/ledger/coordinator-failures.jsonl"
PAST = "2026-11-26T10:00:00Z"


def _git(repo: Path, *arguments: str, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    merged_env = {**os.environ, **(env or {})}
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, env=merged_env)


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


def _copy_py_dir(source: Path, dest: Path) -> None:
    dest.mkdir(parents=True, exist_ok=True)
    for item in source.glob("*.py"):
        shutil.copy2(item, dest / item.name)


@pytest.fixture
def hooked_repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "docs/harness-test")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    _copy_py_dir(ROOT / ".agents" / "scripts", root / ".agents" / "scripts")
    _copy_py_dir(
        ROOT / ".agents" / "skills" / "ecosystem_audit" / "scripts",
        root / ".agents" / "skills" / "ecosystem_audit" / "scripts",
    )
    hooks_src = root / ".agents" / "hooks"
    hooks_src.mkdir(parents=True)
    shutil.copy2(ROOT / ".agents" / "hooks" / "pre-commit", hooks_src / "pre-commit")
    (root / ".agents" / "ledger").mkdir(parents=True)
    (root / LEDGER).write_text(_ledger_row(1) + "\n", encoding="utf-8")
    assert _git(root, "add", ".").returncode == 0
    assert _git(root, "commit", "--no-verify", "-q", "-m", "seed").returncode == 0
    install_git_hooks.install_hooks(hooks_src, install_git_hooks.git_hooks_directory(root))
    return root


def test_pre_commit_hook_fails_when_bad_ledger_row_is_staged_and_working_tree_is_fixed(hooked_repo: Path) -> None:
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="post-merge-bad") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="conflict-handling") + "\n")
    commit = _git(hooked_repo, "commit", "-q", "-m", "attempt bypass")
    assert commit.returncode != 0
    assert "bad category" in commit.stderr
    assert "staged content differs from working tree" in commit.stderr
    assert _git(hooked_repo, "rev-list", "--count", "HEAD").stdout.strip() == "1"


def test_pre_commit_hook_fails_when_valid_staged_file_differs_from_working_tree(hooked_repo: Path) -> None:
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="brief") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="verification") + "\n")
    commit = _git(hooked_repo, "commit", "-q", "-m", "mismatched")
    assert commit.returncode != 0
    assert "staged content differs from working tree" in commit.stderr
    assert _git(hooked_repo, "rev-list", "--count", "HEAD").stdout.strip() == "1"


def test_pre_commit_hook_runs_head_validators_ignoring_unstaged_validator_edits(hooked_repo: Path) -> None:
    checker = hooked_repo / ".agents" / "scripts" / "check_failure_ledger.py"
    checker.write_text(checker.read_text().replace('"brief",', '"brief",\n    "made-up-category",'))
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="made-up-category") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    commit = _git(hooked_repo, "commit", "-q", "-m", "widen validator in working tree")
    assert commit.returncode != 0
    assert "bad category" in commit.stderr
    assert _git(hooked_repo, "rev-list", "--count", "HEAD").stdout.strip() == "1"


def test_commit_replay_catches_bad_row_fixed_in_later_commit(hooked_repo: Path) -> None:
    base = _git(hooked_repo, "rev-parse", "HEAD").stdout.strip()
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="no-such-category") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    assert _git(hooked_repo, "commit", "--no-verify", "-q", "-m", "bad intermediate").returncode == 0
    bad_sha = _git(hooked_repo, "rev-parse", "HEAD").stdout.strip()
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="brief") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    assert _git(hooked_repo, "commit", "--no-verify", "-q", "-m", "fix later").returncode == 0
    assert staged_validation.staged_problems(hooked_repo) == []
    problems = check_commit_replay.replay_range(hooked_repo, f"{base}..HEAD")
    assert any(bad_sha[:12] in p and "bad category" in p for p in problems)
    assert check_commit_replay.main(["--repo", str(hooked_repo), "--range", f"{base}..HEAD"]) == 1


def test_commit_replay_passes_clean_range(hooked_repo: Path) -> None:
    base = _git(hooked_repo, "rev-parse", "HEAD").stdout.strip()
    (hooked_repo / LEDGER).write_text(_ledger_row(1) + "\n" + _ledger_row(2, category="brief") + "\n")
    assert _git(hooked_repo, "add", LEDGER).returncode == 0
    assert _git(hooked_repo, "commit", "--no-verify", "-q", "-m", "clean row").returncode == 0
    assert check_commit_replay.main(["--repo", str(hooked_repo), "--range", f"{base}..HEAD"]) == 0


def test_hygiene_workflow_runs_commit_replay_on_pull_requests() -> None:
    workflow = (ROOT / ".github" / "workflows" / "test-hygiene.yml").read_text(encoding="utf-8")
    assert "check_commit_replay.py --range" in workflow
