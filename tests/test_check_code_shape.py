import re
import subprocess
import tomllib
from pathlib import Path

import check_code_shape
import check_self_explaining
import pytest
import staged_validation

ROOT = Path(__file__).resolve().parent.parent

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


def test_harness_python_has_no_sys_path_mutations_or_e402_noqa() -> None:
    assert [p for p in check_code_shape.tree_problems(ROOT) if "sys.path" in p] == []
    noqa_e402 = re.compile(r"#\s*noqa:[^\n]*\bE402\b")
    e402_hits = [
        path.relative_to(ROOT).as_posix()
        for path in check_self_explaining.harness_python_files(ROOT)
        if noqa_e402.search(path.read_text(encoding="utf-8"))
    ]
    assert e402_hits == []


def test_a_sys_path_insert_append_or_assign_is_reported_and_only_bootstrap_is_exempt() -> None:
    assert frozenset({".agents/scripts/harness_bootstrap.py"}) == check_code_shape.SYS_PATH_EXEMPT
    bad_insert = "import sys\nsys.path.insert(0, 'x')\n"
    bad_append = "import sys\nsys.path.append('x')\n"
    bad_assign = "import sys\nsys.path = ['x']\n"
    assert check_code_shape.file_problems(".agents/scripts/x.py", bad_insert) == [
        f".agents/scripts/x.py:2: {check_code_shape.SYS_PATH_HACK}"
    ]
    assert check_code_shape.file_problems("tests/test_x.py", bad_append) == [
        f"tests/test_x.py:2: {check_code_shape.SYS_PATH_HACK}"
    ]
    assert check_code_shape.file_problems(".agents/scripts/x.py", bad_assign) == [
        f".agents/scripts/x.py:2: {check_code_shape.SYS_PATH_HACK}"
    ]
    assert check_code_shape.file_problems(".agents/scripts/harness_bootstrap.py", bad_insert) == []


def test_ruff_enables_e402_with_no_per_file_ignore() -> None:
    lint = tomllib.loads((ROOT / "pyproject.toml").read_text())["tool"]["ruff"]["lint"]
    assert "E" in lint["select"] or "E402" in lint["select"]
    ignored = {rule for rules in lint.get("per-file-ignores", {}).values() for rule in rules}
    assert "E402" not in ignored


def test_extra_paths_covers_every_harness_script_directory_and_build_backend() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text())
    assert pyproject["build-system"]["build-backend"] == "harness_build"
    extra_paths = set(pyproject["tool"]["ty"]["environment"]["extra-paths"])
    skill_scripts = [
        p.relative_to(ROOT).as_posix() for p in sorted((ROOT / ".agents" / "skills").glob("*/scripts")) if p.is_dir()
    ]
    expected = {".agents/scripts", "tests", *skill_scripts}
    assert expected <= extra_paths
