import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import test_guard

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / ".agents" / "scripts"
OLDEST_SUPPORTED = (3, 9)


def version_of(interpreter: str) -> tuple[int, int] | None:
    probe = "import sys; print(sys.version_info[0], sys.version_info[1])"
    done = subprocess.run([interpreter, "-c", probe], capture_output=True, text=True)
    if done.returncode != 0:
        return None
    major, minor = done.stdout.split()
    return int(major), int(minor)


def oldest_python() -> str | None:
    names = ["python3", *(f"python3.{minor}" for minor in range(OLDEST_SUPPORTED[1], sys.version_info[1] + 1))]
    candidates = {"/usr/bin/python3", *(found for name in names if (found := shutil.which(name)))}
    versions = {path: version_of(path) for path in candidates if Path(path).exists()}
    usable = [(version, path) for path, version in versions.items() if version and version >= OLDEST_SUPPORTED]
    return min(usable)[1] if usable else None


def target_checkout(tmp_path: Path) -> Path:
    (tmp_path / "pyproject.toml").write_text('[build-system]\nname = "x"\n\n[project]\nname = "holon-coherence"\n')
    return tmp_path


def guard(python: str, cwd: Path, script: str, *arguments: str, stdin: str = "") -> int:
    environment = {name: value for name, value in os.environ.items() if name not in {"CI", "HOLON_GIT_GUARD_BYPASS"}}
    command = [python, str(SCRIPTS / script), *arguments]
    return subprocess.run(command, cwd=cwd, env=environment, input=stdin, capture_output=True, text=True).returncode


def test_the_guards_refuse_and_allow_under_the_oldest_python_of_the_host(tmp_path: Path) -> None:
    python = oldest_python()
    if python is None:
        pytest.skip("no python3 of a supported version on this host")
    cwd = target_checkout(tmp_path)
    hook = {"tool_name": "Bash", "tool_input": {"command": "uv run pytest"}, "cwd": str(cwd)}
    assert guard(python, cwd, "test_guard.py", "uv", "run", "pytest") == 1
    assert guard(python, cwd, "test_guard.py", "uv", "run", "pytest", "tests/a/test_a.py") == 0
    assert guard(python, cwd, "git_guard.py", "--hook", stdin=json.dumps(hook)) == 2
    assert guard(python, cwd, "git_guard.py", "--argv", "add", "-A") == 1
    assert guard(python, cwd, "git_guard.py", "--argv", "status") == 0


def test_the_guards_import_and_refuse_without_tomllib(tmp_path: Path) -> None:
    cwd = str(target_checkout(tmp_path))
    probe = (
        "import sys; sys.modules['tomllib'] = None; "
        f"sys.path.insert(0, {str(SCRIPTS)!r}); import git_guard, test_guard; "
        f"assert test_guard.refusal(['uv', 'run', 'pytest'], {cwd!r}, {{}}); "
        f"assert not test_guard.refusal(['uv', 'run', 'pytest', 'tests/a/test_a.py'], {cwd!r}, {{}}); "
        "assert not test_guard.is_flow_command('holon status flow'); "
        "assert test_guard.is_flow_command('python holon flow x.json')"
    )
    done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True)
    assert (done.returncode, done.stderr) == (0, "")


@pytest.mark.parametrize(
    ("manifest", "name"),
    [
        ('[project]\nname = "holon-agentic-coder"\n', "holon-agentic-coder"),
        ("[project] # table\nversion = '1'\nname='holon-coherence'\n[tool.x]\n", "holon-coherence"),
        ('[tool.x]\nname = "holon-coherence"\n', ""),
        ('[project]\nversion = "1"\n[tool.x]\nname = "holon-coherence"\n', ""),
    ],
)
def test_the_project_name_is_read_from_the_project_table_only(tmp_path: Path, manifest: str, name: str) -> None:
    (tmp_path / "pyproject.toml").write_text(manifest)
    assert test_guard.project_name(tmp_path) == name
