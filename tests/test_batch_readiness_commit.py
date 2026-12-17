import subprocess
from pathlib import Path

import batch_readiness_commit as brc
import pytest

LEDGER = brc.RELATIVE
ROW_A = '{"recorded_at": "2026-12-17T10:00:00Z", "verdict": "ready"}'
ROW_B = '{"recorded_at": "2026-12-17T11:00:00Z", "verdict": "not-ready"}'
ROW_C = '{"recorded_at": "2026-12-17T12:00:00Z", "verdict": "superseded"}'


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    origin = tmp_path / "origin.git"
    git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    root = tmp_path / "root"
    git("clone", "-q", str(origin), str(root), cwd=tmp_path)
    git("config", "user.email", "t@example.com", cwd=root)
    git("config", "user.name", "t", cwd=root)
    (root / LEDGER).parent.mkdir(parents=True)
    (root / LEDGER).write_text(ROW_A + "\n")
    git("add", LEDGER, cwd=root)
    git("commit", "-q", "-m", "base", cwd=root)
    git("push", "-q", "origin", "HEAD:main", cwd=root)
    return root


class Recorder:
    def __init__(self) -> None:
        self.commits: list[tuple[Path, str]] = []
        self.prs: list[str] = []

    def commit(self, worktree: Path, message: str, relative: str) -> None:
        git("add", relative, cwd=worktree)
        git("commit", "-q", "-m", message, cwd=worktree)
        self.commits.append((worktree, message))

    def open_pr(self, worktree: Path, branch: str, title: str, body: str) -> str:
        self.prs.append(branch)
        return f"https://example.test/pull/{len(self.prs)}"


def run(root: Path, recorder: Recorder, dry_run: bool = False) -> int:
    return brc.settle(root, commit=recorder.commit, open_pr=recorder.open_pr, dry_run=dry_run)


def append(root: Path, row: str) -> None:
    with (root / LEDGER).open("a") as handle:
        handle.write(row + "\n")


def test_appended_rows_are_committed_pushed_and_the_checkout_is_restored(checkout: Path) -> None:
    append(checkout, ROW_B)
    recorder = Recorder()
    assert run(checkout, recorder) == 0
    assert git("status", "--short", cwd=checkout) == ""
    branch = recorder.prs[0]
    assert branch.startswith("harness/batch-readiness-rows-")
    assert git("show", f"origin/{branch}:{LEDGER}", cwd=checkout).splitlines() == [ROW_A, ROW_B]
    assert not (checkout / ".subagent" / branch.rsplit("-", 1)[0]).exists()


def test_a_clean_checkout_does_nothing(checkout: Path, capsys: pytest.CaptureFixture[str]) -> None:
    recorder = Recorder()
    assert run(checkout, recorder) == 0
    assert recorder.commits == [] and "nothing to commit" in capsys.readouterr().out


def test_a_ledger_edit_that_is_not_an_append_is_refused_and_untouched(checkout: Path) -> None:
    (checkout / LEDGER).write_text(ROW_B + "\n")
    recorder = Recorder()
    assert run(checkout, recorder) == 1
    assert (checkout / LEDGER).read_text() == ROW_B + "\n"
    assert recorder.commits == []


def test_a_row_already_on_origin_main_is_not_committed_twice(checkout: Path) -> None:
    append(checkout, ROW_B)
    other = checkout.parent / "other"
    git("clone", "-q", str(checkout.parent / "origin.git"), str(other), cwd=checkout.parent)
    git("config", "user.email", "t@example.com", cwd=other)
    git("config", "user.name", "t", cwd=other)
    append(other, ROW_B)
    git("commit", "-q", "-am", "same row landed", cwd=other)
    git("push", "-q", "origin", "HEAD:main", cwd=other)
    recorder = Recorder()
    assert run(checkout, recorder) == 0
    assert recorder.commits == [] and git("status", "--short", cwd=checkout) == ""


def test_a_row_appended_during_the_run_is_kept(checkout: Path) -> None:
    append(checkout, ROW_B)
    recorder = Recorder()

    def commit_then_append(worktree: Path, message: str, relative: str) -> None:
        recorder.commit(worktree, message, relative)
        append(checkout, ROW_C)

    assert brc.settle(checkout, commit=commit_then_append, open_pr=recorder.open_pr) == 0
    assert (checkout / LEDGER).read_text() == ROW_A + "\n" + ROW_C + "\n"


def test_dry_run_changes_nothing(checkout: Path, capsys: pytest.CaptureFixture[str]) -> None:
    append(checkout, ROW_B)
    recorder = Recorder()
    assert run(checkout, recorder, dry_run=True) == 0
    assert recorder.commits == [] and (checkout / LEDGER).read_text().endswith(ROW_B + "\n")
    assert "would commit 1" in capsys.readouterr().out
