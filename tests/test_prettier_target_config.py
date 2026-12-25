from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import launch_readiness_resume
import pytest
import resume_preflight

PINNED = "3.8.4"
STRICT_CONFIG = '{"printWidth": 120, "proseWrap": "always"}\n'
SHORT_WRAPPED = "# Plan\n\nfirst half of a sentence\nand its second half.\n"
UNFORMATTED = "#    Plan\n*    item\n"
PLAN = "plans/I-1-demo/P-2.md"

pytestmark = pytest.mark.skipif(shutil.which("npx") is None, reason="npx is not installed")


def _git(repo: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True)


def _commit(repo: Path, name: str, content: str) -> None:
    path = repo / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    _git(repo, "add", "--", name)
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", name)


def _target_below_strict_parent(root: Path, plan: str, own_files: dict[str, str]) -> Path:
    (root / ".prettierrc.json").write_text(STRICT_CONFIG, encoding="utf-8")
    target = root / "apps" / "target"
    target.mkdir(parents=True)
    _git(target, "init", "-q", "-b", "main")
    workflow = f"steps:\n  - run: npx --yes prettier@{PINNED} --check '**/*.md'\n"
    _commit(target, ".github/workflows/test-hygiene.yml", workflow)
    for name, content in own_files.items():
        _commit(target, name, content)
    _git(target, "update-ref", "refs/remotes/origin/main", "HEAD")
    _commit(target, PLAN, plan)
    return target


def _refusals(target: Path) -> tuple[str | None, list[tuple[str, str]]]:
    return (
        launch_readiness_resume.prettier_check_refusal(target),
        resume_preflight.prettier_failures(target, [PLAN]),
    )


def test_config_above_a_target_without_its_own_is_not_read(tmp_path: Path) -> None:
    target = _target_below_strict_parent(tmp_path, SHORT_WRAPPED, {})

    assert _refusals(target) == (None, [])


@pytest.mark.parametrize(
    "own_files",
    [
        {".prettierrc.json": STRICT_CONFIG},
        {"package.json": '{\n  "prettier": { "printWidth": 120, "proseWrap": "always" }\n}\n'},
        {"plans/.prettierrc": STRICT_CONFIG},
    ],
    ids=["rc-file", "manifest-key", "nested"],
)
def test_target_with_its_own_config_is_judged_by_it(tmp_path: Path, own_files: dict[str, str]) -> None:
    target = _target_below_strict_parent(tmp_path, SHORT_WRAPPED, own_files)

    refusal, failures = _refusals(target)

    assert refusal is not None and PLAN in refusal
    assert failures == [(PLAN, "prettier")]


def test_unformatted_file_is_still_refused(tmp_path: Path) -> None:
    target = _target_below_strict_parent(tmp_path, UNFORMATTED, {})

    refusal, failures = _refusals(target)

    assert refusal is not None and PLAN in refusal
    assert failures == [(PLAN, "prettier")]
