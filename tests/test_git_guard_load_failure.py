import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / ".agents" / "scripts"
BYPASS = "HOLON_GIT_GUARD_BYPASS"


def imported_modules() -> list[str]:
    probe = (
        f"import sys; sys.path.insert(0, {str(SCRIPTS)!r}); import git_guard; "
        "print(*sorted(name for name, module in sys.modules.items() "
        f"if str(getattr(module, '__file__', '')).startswith({str(SCRIPTS)!r}) and name != 'git_guard'))"
    )
    return subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, check=True).stdout.split()


def hook(scripts: Path, command: str, bypass: str = "") -> subprocess.CompletedProcess[str]:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(scripts)}
    environment = {name: value for name, value in os.environ.items() if name != BYPASS}
    return subprocess.run(
        [sys.executable, str(scripts / "git_guard.py"), "--hook"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=environment | ({BYPASS: bypass} if bypass else {}),
    )


def broken_copy(tmp_path: Path, module: str, damage: str) -> Path:
    scripts = tmp_path / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    (scripts / f"{module}.py").write_text(damage)
    return scripts


def test_the_probe_sees_the_modules_the_guard_imports() -> None:
    assert {"git_guard_git", "git_guard_main_worktree", "git_guard_repl"} <= set(imported_modules())


@pytest.mark.parametrize("damage", ["", "def broken(:\n", "import a_module_that_does_not_exist\n"])
@pytest.mark.parametrize("module", imported_modules())
def test_a_broken_import_refuses_in_hook_mode_and_names_the_file(tmp_path: Path, module: str, damage: str) -> None:
    done = hook(broken_copy(tmp_path, module, damage), "ls")
    assert done.returncode == 2
    assert "cannot load" in done.stderr
    assert module in done.stderr


def test_the_maintainers_bypass_works_when_loading_fails(tmp_path: Path) -> None:
    scripts = broken_copy(tmp_path, "git_guard_git", "def broken(:\n")
    assert hook(scripts, "git add -A", bypass="1").returncode == 0


def test_a_healthy_copy_still_judges_the_command(tmp_path: Path) -> None:
    scripts = tmp_path / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    assert hook(scripts, "ls").returncode == 0
    assert hook(scripts, "git add -A").returncode == 2


def hook_line_with_exit_2() -> str:
    settings = json.loads((SCRIPTS.parents[1] / ".claude" / "settings.json").read_text())
    command = settings["hooks"]["PreToolUse"][0]["hooks"][0]["command"]
    return command.removesuffix(" || exit 2") + " || exit 2"


@pytest.mark.parametrize(
    ("damage", "path", "command", "code"),
    [
        ("", None, "ls", 0),
        ("", None, "git add -A", 2),
        ("def broken(:\n", None, "ls", 2),
        ("", "empty", "ls", 2),
    ],
)
def test_the_hook_line_with_exit_2_also_blocks_what_the_guard_cannot_catch_itself(
    tmp_path: Path, damage: str, path: str | None, command: str, code: int
) -> None:
    scripts = tmp_path / ".agents" / "scripts"
    shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
    if damage:
        (scripts / "git_guard.py").write_text(damage)
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(tmp_path)}
    environment = {name: value for name, value in os.environ.items() if name != BYPASS}
    environment["CLAUDE_PROJECT_DIR"] = str(tmp_path)
    if path:
        environment["PATH"] = str(tmp_path / path)
    done = subprocess.run(
        ["/bin/sh", "-c", hook_line_with_exit_2()],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env=environment,
    )
    assert done.returncode == code
