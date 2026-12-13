import subprocess
import sys
import tomllib
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_code_shape  # noqa: E402
import staged_validation  # noqa: E402

RETURN_TYPE_RULES = {"ANN201", "ANN202", "ANN204", "ANN205", "ANN206"}


def _pyproject() -> dict:
    return tomllib.loads((ROOT / "pyproject.toml").read_text())


def test_a_function_without_a_return_annotation_is_reported() -> None:
    source = "def typed() -> int:\n    return 1\n\n\ndef untyped():\n    return 1\n"
    assert check_code_shape.return_annotation_problems("tests/x.py", __import__("ast").parse(source)) == [
        "tests/x.py:5: untyped has no return annotation"
    ]


def test_ruff_requires_a_return_type_on_every_function() -> None:
    assert set(_pyproject()["tool"]["ruff"]["lint"]["select"]) >= RETURN_TYPE_RULES


def test_ty_is_sole_type_checker_and_mypy_is_retired() -> None:
    pyproject = _pyproject()
    dev = pyproject["dependency-groups"]["dev"]
    ty = pyproject["tool"]["ty"]
    assert [dep for dep in dev if dep.startswith("ty")] == ["ty==1.4.0"]
    assert not [dep for dep in dev if dep.startswith("mypy")]
    assert "mypy" not in pyproject["tool"]
    assert not list(ROOT.glob("*mypy*baseline*"))
    assert ty["src"]["include"] == [".agents", "tests"]
    assert ty["environment"]["python-version"] == "3.12"
    assert ".agents/scripts" in ty["environment"]["extra-paths"]
    assert "tests" in ty["environment"]["extra-paths"]
    assert ty["terminal"]["error-on-warning"] is True
    assert "ignore" not in ty.get("rules", {}).values()


def test_hygiene_workflow_runs_ty_only() -> None:
    workflow = (ROOT / ".github" / "workflows" / "test-hygiene.yml").read_text()
    assert "run: uv run ty check --error-on-warning\n" in workflow
    assert "mypy" not in workflow


def _completed(code: int, stdout: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, stdout=stdout, stderr="")


def _configured_repo(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text('[tool.ty.src]\ninclude = [".agents"]\n')
    script = tmp_path / ".agents" / "scripts" / "sample.py"
    script.parent.mkdir(parents=True)
    script.write_text("x: int = 1\n")
    return tmp_path


def test_pre_commit_type_check_reports_ty_errors_for_staged_harness_python(tmp_path: Path) -> None:
    repo = _configured_repo(tmp_path)
    seen: list[Sequence[str]] = []

    def failing(_repo: Path, paths: Sequence[str]) -> subprocess.CompletedProcess[str]:
        seen.append(paths)
        return _completed(1, ".agents/scripts/sample.py:1:1: error[invalid-assignment] bad\nFound 1 diagnostic\n")

    paths = [".agents/scripts/sample.py", "README.md", "apps/x.py"]
    problems = staged_validation.staged_type_problems(repo, paths, failing)
    assert problems == [".agents/scripts/sample.py:1:1: error[invalid-assignment] bad", "Found 1 diagnostic"]
    assert seen == [[".agents/scripts/sample.py"]]


def test_pre_commit_type_check_passes_clean_files_and_skips_unconfigured_repos(tmp_path: Path) -> None:
    repo = _configured_repo(tmp_path)
    assert staged_validation.staged_type_problems(repo, [".agents/scripts/sample.py"], lambda *_: _completed(0)) == []
    (repo / "pyproject.toml").unlink()
    assert staged_validation.staged_type_problems(repo, [".agents/scripts/sample.py"], lambda *_: _completed(1)) == []
    assert staged_validation.staged_type_problems(repo, ["README.md"], lambda *_: _completed(1)) == []
