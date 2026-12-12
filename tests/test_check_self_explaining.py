import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_self_explaining  # noqa: E402
import staged_validation  # noqa: E402

FAILING_SOURCE = '''"""Module prose."""


class Ledger:
    """Class prose."""

    def append(self, row):
        """Function prose."""
        # Append the row.
        return row  # trailing prose
'''

PASSING_SOURCE = '''#!/usr/bin/env python3
import os  # noqa: F401

LIMIT = 3


def capped(values: list) -> list:
    # why: the upstream API rejects pages longer than three rows
    return values[:LIMIT]  # type: ignore[index]


TEMPLATE = "# not a comment"
DOC = """not a docstring, an assigned string"""
'''


def _git(repo: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, check=True).stdout


def test_failing_file_reports_every_docstring_and_prose_comment() -> None:
    kinds = [(finding.line, finding.kind) for finding in check_self_explaining.python_findings(FAILING_SOURCE)]
    assert kinds == [
        (1, "module docstring"),
        (5, "class docstring"),
        (8, "function docstring"),
        (9, "prose comment"),
        (10, "prose comment"),
    ]


def test_passing_file_with_only_why_and_machine_comments_has_no_findings() -> None:
    assert check_self_explaining.python_findings(PASSING_SOURCE) == []


def test_unparsable_python_fails_closed() -> None:
    assert [finding.kind for finding in check_self_explaining.python_findings("def broken(:\n")] == [
        "unparsable Python"
    ]


@pytest.mark.parametrize(
    ("path", "checked"),
    [
        (".agents/scripts/stamp.py", True),
        (".agents/skills/holon_flow/scripts/run_holon_flow.py", True),
        ("tests/test_stamp.py", True),
        (".agents/scripts/__pycache__/stamp.py", False),
        ("apps/holon-agentic-coder/main/scripts/x.py", False),
        (".agents/scripts/validate-links.js", False),
    ],
)
def test_scope_is_harness_python_only(path, checked) -> None:
    assert check_self_explaining.is_harness_python(path) is checked


def test_cli_fails_on_a_tree_with_a_docstring_and_passes_once_clean(tmp_path) -> None:
    script = tmp_path / ".agents" / "scripts" / "sample.py"
    script.parent.mkdir(parents=True)
    script.write_text(FAILING_SOURCE)
    assert check_self_explaining.main([str(tmp_path)]) == 1
    script.write_text(PASSING_SOURCE)
    assert check_self_explaining.main([str(tmp_path)]) == 0


def test_harness_python_is_self_explaining() -> None:
    assert check_self_explaining.tree_problems(ROOT) == []


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    _git(root, "init", "-q", "-b", "docs/harness-test")
    _git(root, "config", "user.email", "t@example.com")
    _git(root, "config", "user.name", "t")
    (root / "README").write_text("seed\n")
    _git(root, "add", "README")
    _git(root, "commit", "-q", "-m", "seed")
    return root


def test_pre_commit_refuses_a_staged_docstring_and_reads_the_staged_blob(repo) -> None:
    script = repo / "tests" / "test_sample.py"
    script.parent.mkdir()
    script.write_text(FAILING_SOURCE)
    _git(repo, "add", "tests/test_sample.py")
    script.write_text(PASSING_SOURCE)
    problems = staged_validation.staged_problems(repo)
    assert any("tests/test_sample.py:1: module docstring" in problem for problem in problems)


def test_pre_commit_passes_a_staged_self_explaining_file_and_ignores_target_paths(repo) -> None:
    script = repo / ".agents" / "scripts" / "sample.py"
    script.parent.mkdir(parents=True)
    script.write_text(PASSING_SOURCE)
    outside = repo / "apps" / "x.py"
    outside.parent.mkdir()
    outside.write_text(FAILING_SOURCE)
    _git(repo, "add", ".agents/scripts/sample.py", "apps/x.py")
    assert staged_validation.staged_problems(repo) == []


def test_pre_commit_hook_runs_the_staged_validation() -> None:
    hook = (ROOT / ".agents" / "hooks" / "pre-commit").read_text()
    assert ".agents/scripts/staged_validation.py" in hook
