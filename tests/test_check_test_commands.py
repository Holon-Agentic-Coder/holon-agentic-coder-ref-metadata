import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / ".agents" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_test_commands  # noqa: E402
import staged_validation  # noqa: E402


def test_real_harness_passes_test_command_scan() -> None:
    assert check_test_commands.tree_problems(ROOT) == []


def test_bare_pytest_unittest_and_pythonpath_in_docs_and_scripts_are_reported(tmp_path: Path) -> None:
    (tmp_path / ".agents" / "skills" / "demo").mkdir(parents=True)
    (tmp_path / "tests").mkdir()
    (tmp_path / ".github" / "workflows").mkdir(parents=True)

    (tmp_path / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
        "## Test\n\n```bash\npytest -q\nPYTHONPATH=src uv run pytest\npython3 -m unittest\n```\n",
        encoding="utf-8",
    )
    (tmp_path / "tests" / "test_bad.py").write_text("import unittest\n", encoding="utf-8")
    (tmp_path / ".github" / "workflows" / "ci.yml").write_text(
        "steps:\n  - run: python -m pytest tests/\n",
        encoding="utf-8",
    )

    problems = check_test_commands.tree_problems(tmp_path)
    joined = "\n".join(problems)
    assert "bare pytest without 'uv run': pytest -q" in joined
    assert "PYTHONPATH override in command" in joined
    assert "unittest usage in command" in joined
    assert "forbidden import 'unittest'" in joined
    assert "bare pytest without 'uv run': python -m pytest tests/" in joined


def test_uv_run_pytest_and_prohibition_prose_pass(tmp_path: Path) -> None:
    (tmp_path / ".agents" / "skills" / "demo").mkdir(parents=True)
    (tmp_path / ".agents" / "skills" / "demo" / "SKILL.md").write_text(
        "- Never run bare `pytest`, `unittest`, or `PYTHONPATH=src`.\n\n```bash\nuv run pytest tests/ -q\n```\n",
        encoding="utf-8",
    )
    assert check_test_commands.tree_problems(tmp_path) == []


def test_cli_exits_zero_on_clean_and_one_on_violation(tmp_path: Path) -> None:
    (tmp_path / ".agents").mkdir()
    (tmp_path / ".agents" / "run.sh").write_text("#!/bin/sh\npytest\n", encoding="utf-8")
    bad = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_test_commands.py"), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert bad.returncode == 1
    assert "bare pytest" in bad.stderr

    (tmp_path / ".agents" / "run.sh").write_text("#!/bin/sh\nuv run pytest\n", encoding="utf-8")
    clean = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_test_commands.py"), str(tmp_path)],
        capture_output=True,
        text=True,
    )
    assert clean.returncode == 0


def test_staged_validation_and_hygiene_workflow_run_test_command_check(tmp_path: Path) -> None:
    workflow = (ROOT / ".github" / "workflows" / "test-hygiene.yml").read_text(encoding="utf-8")
    assert "check_test_commands.py" in workflow
    assert "check_coding_model.py" in workflow

    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "main"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    skill = repo / ".agents" / "skills" / "demo" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("```bash\npytest -q\n```\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", ".agents/skills/demo/SKILL.md"], check=True)
    problems = staged_validation.staged_problems(repo)
    assert any("bare pytest" in problem for problem in problems)
