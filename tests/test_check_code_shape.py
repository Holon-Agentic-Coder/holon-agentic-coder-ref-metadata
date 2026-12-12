import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_code_shape  # noqa: E402
import staged_validation  # noqa: E402

SILENT_SOURCE = """import json


def load(path: Path) -> object:
    try:
        return json.loads(path.read_text())
    except ValueError:
        pass
"""

EXPLICIT_SOURCE = """import contextlib
import json


def load(path: Path) -> object:
    try:
        return json.loads(path.read_text())
    except ValueError:
        return None


def remove(path: Path) -> None:
    with contextlib.suppress(FileNotFoundError):
        path.unlink()
"""


def _branchy_source(branches) -> str:
    body = "".join(f"    if value == {index}:\n        return {index}\n" for index in range(branches))
    return f"def pick(value: int) -> int | None:\n{body}    return None\n"


NESTED_SOURCE = """def walk(rows: list) -> object:
    for row in rows:
        if row:
            for cell in row:
                with open(cell) as handle:
                    if handle:
                        return handle
"""


def _git(repo: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, check=True).stdout


def test_a_silent_except_pass_is_reported_with_its_line() -> None:
    assert check_code_shape.file_problems("tests/x.py", SILENT_SOURCE) == [
        f"tests/x.py:7: {check_code_shape.SILENT_HANDLER}"
    ]


def test_handlers_that_act_or_suppress_explicitly_pass() -> None:
    assert check_code_shape.file_problems("tests/x.py", EXPLICIT_SOURCE) == []


def test_harness_python_has_no_silent_handlers() -> None:
    assert check_code_shape.tree_problems(ROOT) == []


def test_a_function_over_complexity_15_is_reported_and_15_passes() -> None:
    assert check_code_shape.file_problems(".agents/scripts/x.py", _branchy_source(14)) == []
    assert check_code_shape.file_problems(".agents/scripts/x.py", _branchy_source(15)) == [
        ".agents/scripts/x.py:1: pick has complexity 16 and nesting 1; limits are 15 and 4"
    ]


def test_a_function_nested_deeper_than_4_is_reported() -> None:
    assert check_code_shape.file_problems("tests/test_x.py", NESTED_SOURCE) == [
        "tests/test_x.py:1: walk has complexity 6 and nesting 5; limits are 15 and 4"
    ]


def test_only_run_flow_of_the_port_pending_flow_wrapper_is_exempt() -> None:
    exempt_path = ".agents/skills/holon_flow/scripts/run_holon_flow.py"
    assert {exempt_path: frozenset({"run_flow"})} == check_code_shape.COMPLEXITY_EXEMPT
    source = _branchy_source(20).replace("def pick", "def run_flow")
    assert check_code_shape.file_problems(exempt_path, source) == []
    assert check_code_shape.file_problems(exempt_path, _branchy_source(20))


def test_harness_python_stays_within_complexity_limits() -> None:
    assert [problem for problem in check_code_shape.tree_problems(ROOT) if "limits are" in problem] == []


def test_a_source_file_over_350_lines_is_reported_and_350_passes() -> None:
    assert check_code_shape.size_problems(".agents/scripts/x.py", "x = 1\n" * 350) == []
    assert check_code_shape.size_problems(".agents/scripts/x.py", "x = 1\n" * 351) == [
        ".agents/scripts/x.py: 351 lines; split it, the limit is 350"
    ]


def test_a_test_file_may_reach_900_lines_but_not_more() -> None:
    assert check_code_shape.size_problems("tests/test_x.py", "x = 1\n" * 900) == []
    assert check_code_shape.size_problems("tests/test_x.py", "x = 1\n" * 901) == [
        "tests/test_x.py: 901 lines; split it, the limit is 900"
    ]


def test_only_the_port_pending_flow_wrapper_is_size_exempt() -> None:
    assert {".agents/skills/holon_flow/scripts/run_holon_flow.py"} == check_code_shape.SIZE_EXEMPT


def test_harness_python_files_stay_within_size_limits() -> None:
    assert [problem for problem in check_code_shape.tree_problems(ROOT) if "split it" in problem] == []


def test_ruff_gates_complexity_at_15() -> None:
    lint = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["ruff"]["lint"]
    assert "C90" in lint["select"]
    assert lint["mccabe"]["max-complexity"] == check_code_shape.MAX_COMPLEXITY == 15


def test_ruff_bans_blind_and_silent_excepts_and_unittest() -> None:
    lint = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["ruff"]["lint"]
    assert {"BLE", "S110", "S112", "TID251"} <= set(lint["select"])
    assert {"unittest", "unittest.mock"} <= set(lint["flake8-tidy-imports"]["banned-api"])


def test_cli_fails_on_a_silent_handler_and_passes_once_explicit(tmp_path) -> None:
    script = tmp_path / ".agents" / "scripts" / "sample.py"
    script.parent.mkdir(parents=True)
    script.write_text(SILENT_SOURCE)
    assert check_code_shape.main([str(tmp_path)]) == 1
    script.write_text(EXPLICIT_SOURCE)
    assert check_code_shape.main([str(tmp_path)]) == 0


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


def test_pre_commit_refuses_a_staged_silent_handler_and_reads_the_staged_blob(repo) -> None:
    script = repo / ".agents" / "scripts" / "sample.py"
    script.parent.mkdir(parents=True)
    script.write_text(SILENT_SOURCE)
    _git(repo, "add", ".agents/scripts/sample.py")
    script.write_text(EXPLICIT_SOURCE)
    assert f".agents/scripts/sample.py:7: {check_code_shape.SILENT_HANDLER}" in staged_validation.staged_problems(repo)
