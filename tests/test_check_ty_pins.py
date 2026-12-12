import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_ty_pins  # noqa: E402

HAC, COH = check_ty_pins.TARGET_COMMON_DIRS
HARNESS = check_ty_pins.HARNESS
GIT_IDENTITY = ("-c", "user.name=t", "-c", "user.email=t@example.invalid", "-c", "commit.gpgsign=false")


def pyproject(*dev: str) -> str:
    listed = ", ".join(f'"{requirement}"' for requirement in dev)
    return f'[project]\nname = "x"\n\n[dependency-groups]\ndev = [{listed}]\n'


def reader(texts: Mapping[str, str | Exception]) -> check_ty_pins.Reader:
    def read(repo: str) -> str:
        text = texts[repo]
        if isinstance(text, Exception):
            raise text
        return text

    return read


def run(texts: Mapping[str, str | Exception], capsys: pytest.CaptureFixture[str]) -> tuple[int, str]:
    exit_code = check_ty_pins.main([], read=reader(texts))
    return exit_code, capsys.readouterr().out


def test_equal_exact_pins_pass_and_name_the_version(capsys) -> None:
    same = pyproject("mypy==1.19.1", "ty==1.4.0")
    exit_code, out = run({HARNESS: same, HAC: same, COH: same}, capsys)
    assert exit_code == 0
    assert f"TY PIN OK: {COH} ty==1.4.0" in out


def test_differing_pins_fail_and_name_every_repo(capsys) -> None:
    texts = {HARNESS: pyproject("ty==1.4.0"), HAC: pyproject("ty==1.4.0"), COH: pyproject("ty==1.5.0")}
    exit_code, out = run(texts, capsys)
    assert exit_code == 1
    assert f"TY PINS DIFFER: {HARNESS} ty==1.4.0, {HAC} ty==1.4.0, {COH} ty==1.5.0" in out
    assert "TY PIN OK" not in out


@pytest.mark.parametrize("requirement", ["ty>=1.4.0", "ty~=1.4", "ty==1.4.*", "ty", "ty>=1.4,<2"])
def test_a_pin_that_is_not_an_exact_version_fails(requirement, capsys) -> None:
    texts = {HARNESS: pyproject("ty==1.4.0"), HAC: pyproject(requirement), COH: pyproject("ty==1.4.0")}
    exit_code, out = run(texts, capsys)
    assert exit_code == 1
    assert f"TY PIN NOT EXACT: {HAC} pins ty" in out


def test_a_repo_without_ty_is_not_yet_adopted_and_does_not_fail(capsys) -> None:
    texts = {HARNESS: pyproject("ty==1.4.0"), HAC: pyproject("mypy==1.19.1"), COH: pyproject("mypy==2.4.1")}
    exit_code, out = run(texts, capsys)
    assert exit_code == 0
    assert f"TY NOT YET ADOPTED: {HAC}" in out
    assert f"TY NOT YET ADOPTED: {COH}" in out
    assert f"TY PIN OK: {HARNESS} ty==1.4.0" in out


def test_an_unreadable_pyproject_fails_closed(capsys) -> None:
    unreadable = check_ty_pins.UnreadablePyproject("git fetch failed")
    texts: dict[str, str | Exception] = {HARNESS: pyproject("ty==1.4.0"), HAC: unreadable, COH: "[broken"}
    exit_code, out = run(texts, capsys)
    assert exit_code == 1
    assert f"TY PIN UNREADABLE: {HAC}: git fetch failed" in out
    assert f"TY PIN UNREADABLE: {COH}:" in out


def test_a_repo_pinning_ty_twice_is_ambiguous(capsys) -> None:
    text = '[dependency-groups]\ndev = ["ty==1.4.0"]\nlint = ["ty==1.5.0"]\n'
    exit_code, out = run({HARNESS: text, HAC: pyproject(), COH: pyproject()}, capsys)
    assert exit_code == 1
    assert f"TY PIN AMBIGUOUS: {HARNESS} pins ty 2 times: ==1.4.0, ==1.5.0" in out


def test_ty_is_found_in_every_dependency_table_by_its_normalised_name() -> None:
    text = (
        "[project]\noptional-dependencies = { dev = [\"TY == 1.4.0 ; python_version >= '3.12'\"] }\n"
        '[dependency-groups]\ndev = ["typer==0.1", { include-group = "lint" }]\nlint = ["tyro==1"]\n'
        '[tool.uv]\ndev-dependencies = ["ty[extra]==1.4.0"]\n'
    )
    assert check_ty_pins.ty_specifiers(text) == ["==1.4.0", "==1.4.0"]


def test_the_harness_pin_is_read_from_its_own_pyproject() -> None:
    assert check_ty_pins.ty_specifiers(check_ty_pins.read_pyproject(HARNESS)) == ["==1.4.0"]


def git(*arguments: str | Path) -> str:
    command = ["git", *GIT_IDENTITY, *map(str, arguments)]
    return subprocess.run(command, check=True, capture_output=True, text=True).stdout


def commit_pyproject(repository: Path, text: str) -> None:
    (repository / "pyproject.toml").write_text(text)
    git("-C", repository, "add", "pyproject.toml")
    git("-C", repository, "commit", "--quiet", "-m", "pin")


def test_a_target_is_read_from_freshly_fetched_origin_main_in_its_common_dir(tmp_path) -> None:
    origin, clone = tmp_path / "origin", tmp_path / "clone"
    git("init", "--quiet", "--initial-branch", "main", origin)
    commit_pyproject(origin, pyproject("ty==1.4.0"))
    git("clone", "--quiet", origin, clone)
    commit_pyproject(origin, pyproject("ty==1.5.0"))
    text = check_ty_pins.read_target_main(clone / ".git")
    assert check_ty_pins.ty_specifiers(text) == ["==1.5.0"]
    assert check_ty_pins.ty_specifiers((clone / "pyproject.toml").read_text()) == ["==1.4.0"]


def test_a_missing_common_dir_is_unreadable(tmp_path) -> None:
    with pytest.raises(check_ty_pins.UnreadablePyproject, match="git fetch"):
        check_ty_pins.read_target_main(tmp_path / "absent" / ".git")


def test_the_post_merge_skill_runs_the_check() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    assert "uv run python .agents/scripts/check_ty_pins.py" in skill
