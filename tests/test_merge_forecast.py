import json
import os
import socket
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import Any

import merge_forecast
import pytest
from merge_forecast_order import conflict_free_first

LINES = "".join(f"line {number}\n" for number in range(1, 21))


@pytest.fixture(autouse=True)
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "t")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "t@example.com")


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


class Target:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.dir = root / "apps" / "demo"
        self.main = self.dir / "main"
        self.origin = root / "origin.git"
        self.pulls: list[dict[str, Any]] = []
        self.main.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        git(self.main, "init", "-q", "-b", "main")
        git(self.main, "remote", "add", "origin", str(self.origin))
        self.commit(self.main, {"a.py": LINES, "b.py": LINES, "plans/p.md": LINES})
        git(self.main, "push", "-q", "origin", "main")
        self.start = git(self.main, "rev-parse", "HEAD")

    def commit(self, worktree: Path, files: dict[str, str]) -> str:
        for name, text in files.items():
            (worktree / name).parent.mkdir(parents=True, exist_ok=True)
            (worktree / name).write_text(text)
            git(worktree, "add", name)
        git(worktree, "commit", "-q", "-m", "change")
        return git(worktree, "rev-parse", "HEAD")

    def pull_request(self, number: int, files: dict[str, str], draft: bool = False) -> None:
        clone = self.root / f"clone-{number}"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(clone)], check=True)
        git(clone, "checkout", "-q", "-b", f"pr-{number}", self.start)
        self.commit(clone, files)
        git(clone, "push", "-q", "origin", f"HEAD:refs/pull/{number}/head")
        self.pulls.append({"number": number, "title": f"t{number}", "isDraft": draft, "headRefName": f"pr-{number}"})

    def move_main(self, files: dict[str, str]) -> None:
        clone = self.root / "clone-main"
        subprocess.run(["git", "clone", "-q", str(self.origin), str(clone)], check=True)
        self.commit(clone, files)
        git(clone, "push", "-q", "origin", "main")

    def flow(self, slug: str, files: dict[str, str], branch: str = "", pid: int | None = None) -> Path:
        worktree = self.dir / f"flow-{slug}"
        git(self.main, "worktree", "add", "-q", "-b", branch or f"flow-{slug}", str(worktree), self.start)
        self.commit(worktree, files)
        if branch:
            saved = worktree / ".holon" / "flow" / f"checkpoint-{slug}.json"
            saved.parent.mkdir(parents=True)
            saved.write_text(json.dumps({"context": {"execution_branch": branch}}))
        claims = self.root / ".subagent" / "flows"
        claims.mkdir(parents=True, exist_ok=True)
        claim = {"slug": slug, "issue": "demo#1", "pid": pid or os.getpid(), "host": socket.gethostname()}
        (claims / f"{slug}.json").write_text(json.dumps({**claim, "worktree": str(worktree)}))
        return worktree

    def gh(self, _cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess([], 0, json.dumps(self.pulls), "")

    def snapshot(self) -> dict[str, tuple[int, int]]:
        return {
            str(path): (path.stat().st_mtime_ns, path.stat().st_size) for path in self.dir.rglob("*") if path.is_file()
        }


def changed(line: int, text: str) -> str:
    return LINES.replace(f"line {line}\n", f"{text}\n")


@pytest.fixture
def target(tmp_path: Path) -> Target:
    return Target(tmp_path / "root")


@pytest.fixture
def report(target: Target, capsys: pytest.CaptureFixture[str]) -> Callable[..., Any]:
    def read(*flags: str) -> Any:
        argv = ["--harness-root", str(target.root), "--target", "apps/demo", "--repo", "o/demo", *flags]
        assert merge_forecast.main(argv, runner=target.gh) == 0
        out = capsys.readouterr().out
        return json.loads(out) if "--json" in flags else out

    return read


def test_the_forecast_names_conflicts_with_main_and_what_each_merge_would_break(
    target: Target, report: Callable[..., Any]
) -> None:
    target.pull_request(1, {"a.py": changed(2, "one")})
    target.pull_request(2, {"a.py": changed(2, "two"), "plans/p.md": changed(2, "two")})
    target.pull_request(3, {"b.py": changed(2, "three")})
    target.flow("alpha", {"a.py": changed(2, "alpha"), "plans/p.md": changed(2, "alpha")})
    target.flow("beta", {"a.py": changed(18, "beta")})
    target.move_main({"b.py": changed(2, "main")})

    seen = report("--json")
    assert seen["conflicts_with_main"] == {"3": ["b.py"]}
    assert seen["merge_breaks_flows"] == {"1": {"alpha": ["a.py"]}, "2": {"alpha": ["a.py"]}}
    assert seen["merge_breaks_pull_requests"] == {"1": {"2": ["a.py"]}, "2": {"1": ["a.py"]}}

    text = report()
    assert "- PR #3 t3: b.py" in text
    assert "  - flow alpha (demo#1): a.py" in text
    assert "beta" not in text


def test_the_order_merges_the_largest_conflict_free_group_first(target: Target, report: Callable[..., Any]) -> None:
    target.pull_request(1, {"a.py": changed(2, "one"), "b.py": changed(2, "one")})
    target.pull_request(2, {"a.py": changed(2, "two")})
    target.pull_request(3, {"b.py": changed(2, "three")})
    target.pull_request(4, {"a.py": changed(2, "four")}, draft=True)
    assert report("--json")["merge_order"] == [
        {"pull_request": 2, "conflicts": []},
        {"pull_request": 3, "conflicts": []},
        {"pull_request": 1, "conflicts": ["a.py", "b.py"]},
        {"pull_request": 4, "conflicts": ["a.py"]},
    ]


def test_a_pull_request_does_not_break_its_own_flow_and_dead_flows_are_left_out(
    target: Target, report: Callable[..., Any]
) -> None:
    target.pull_request(1, {"a.py": changed(2, "one")})
    target.flow("own", {"a.py": changed(2, "newer")}, branch="pr-1")
    target.flow("dead", {"a.py": changed(2, "dead")}, pid=2**22 + 1)
    seen = report("--json")
    assert seen["merge_breaks_flows"] == {}
    assert list(seen["flows"]) == ["own"]


def test_nothing_is_written_in_the_target_repository_or_a_flow_worktree(
    target: Target, report: Callable[..., Any]
) -> None:
    target.pull_request(1, {"a.py": changed(2, "one")})
    target.flow("alpha", {"a.py": changed(2, "alpha")})
    target.move_main({"b.py": changed(2, "main")})
    before = target.snapshot()
    report()
    assert target.snapshot() == before


def test_an_unreadable_pull_request_fails_instead_of_reporting_no_conflict(
    target: Target, capsys: pytest.CaptureFixture[str]
) -> None:
    target.pulls.append({"number": 9, "title": "t", "isDraft": False, "headRefName": "x"})
    argv = ["--harness-root", str(target.root), "--target", "apps/demo", "--repo", "o/demo"]
    assert merge_forecast.main(argv, runner=target.gh) == 2
    assert "refs/pull/9/head" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("pairs", "needs_work", "flows_hit", "expected"),
    [
        ([], [], {}, [1, 2, 3, 4]),
        ([(1, 2), (1, 3), (1, 4)], [], {}, [2, 3, 4, 1]),
        ([(1, 2), (2, 3), (3, 4)], [2], {}, [1, 3, 4, 2]),
        ([(1, 2)], [], {1: 3}, [2, 3, 4, 1]),
    ],
)
def test_the_order_keeps_the_number_of_pull_requests_to_repair_small(
    pairs: list[tuple[int, int]], needs_work: list[int], flows_hit: dict[int, int], expected: list[int]
) -> None:
    ordered = conflict_free_first([1, 2, 3, 4], [frozenset(pair) for pair in pairs], needs_work, flows_hit)
    assert ordered == expected
