from pathlib import Path
from typing import Any

import post_merge_prune
import post_merge_prune_heads
import pytest

PROMOTE = "holon-ledger-promote/20261217T230000Z"


class Github:
    def __init__(
        self, pulls: dict[int, dict[str, Any]], protected: set[str] | None = None, closed: set[int] | None = None
    ) -> None:
        self.pulls, self.protected, self.closed = pulls, protected or set(), closed or set()

    def pull(self, number: int) -> dict[str, Any]:
        return self.pulls[number]

    def open_pulls(self) -> list[dict[str, Any]]:
        return []

    def open_head_refs(self) -> set[str]:
        return set()

    def branch_protected(self, branch: str) -> bool:
        return branch in self.protected

    def issue_state(self, number: int) -> str:
        return "CLOSED" if number in self.closed else "OPEN"


def git(*args: str, cwd: Path) -> str:
    import subprocess

    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def world(tmp_path: Path) -> dict[str, Path]:
    origin = tmp_path / "origin.git"
    git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    local = tmp_path / "repo"
    git("clone", "-q", str(origin), str(local), cwd=tmp_path)
    git("config", "user.email", "t@example.com", cwd=local)
    git("config", "user.name", "t", cwd=local)
    git("commit", "-q", "--allow-empty", "-m", "base", cwd=local)
    git("push", "-q", "origin", "HEAD:main", cwd=local)
    (tmp_path / "harness" / "todo").mkdir(parents=True)
    return {"origin": origin, "local": local, "harness": tmp_path / "harness", "backups": tmp_path / "backups"}


def branch_with_commit(world: dict[str, Path], name: str, message: str = "work") -> str:
    local = world["local"]
    git("checkout", "-q", "-b", name, cwd=local)
    git("commit", "-q", "--allow-empty", "-m", message, cwd=local)
    git("push", "-q", "origin", name, cwd=local)
    git("checkout", "-q", "main", cwd=local)
    return git("rev-parse", name, cwd=local)


def local_names(world: dict[str, Path]) -> set[str]:
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=world["local"]).splitlines())


def origin_names(world: dict[str, Path]) -> set[str]:
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=world["origin"]).splitlines())


def run(world: dict[str, Path], github: Github, prs: tuple[int, ...] = (9,), extra: tuple[str, ...] = ()) -> int:
    argv = [
        "--repo",
        str(world["local"]),
        "--backup-dir",
        str(world["backups"]),
        "--harness-root",
        str(world["harness"]),
    ]
    argv += ["--gh-repo", "Holon-Agentic-Coder/holon-agentic-coder", "--no-sweep", *extra]
    for number in prs:
        argv += ["--pr", str(number)]
    return post_merge_prune.main(argv, github=github, processes=[])


def promotion(oid: str, state: str = "MERGED") -> dict[int, dict[str, Any]]:
    return {9: {"state": state, "headRefName": PROMOTE, "headRefOid": oid}}


def test_a_merged_non_flow_head_is_deleted_locally_and_on_origin(
    world: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    oid = branch_with_commit(world, PROMOTE)
    assert run(world, Github(promotion(oid))) == 0
    assert PROMOTE not in local_names(world) | origin_names(world)
    assert "HEAD DELETED: local" in capsys.readouterr().out


def test_a_tip_that_moved_since_the_pull_request_head_is_kept(
    world: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    branch_with_commit(world, PROMOTE)
    assert run(world, Github(promotion("0" * 40))) == 0
    assert PROMOTE in local_names(world) and PROMOTE in origin_names(world)
    assert "is not the PR head" in capsys.readouterr().out


def test_an_unmerged_pull_request_keeps_its_head(world: dict[str, Path]) -> None:
    oid = branch_with_commit(world, PROMOTE)
    run(world, Github(promotion(oid, state="OPEN")))
    assert PROMOTE in local_names(world) and PROMOTE in origin_names(world)


def test_a_protected_branch_is_kept(world: dict[str, Path], capsys: pytest.CaptureFixture[str]) -> None:
    oid = branch_with_commit(world, PROMOTE)
    run(world, Github(promotion(oid), protected={PROMOTE}))
    assert PROMOTE in origin_names(world)
    assert "protected" in capsys.readouterr().out


def test_main_is_never_deleted(world: dict[str, Path]) -> None:
    oid = git("rev-parse", "main", cwd=world["local"])
    run(world, Github({9: {"state": "MERGED", "headRefName": "main", "headRefOid": oid}}))
    assert "main" in origin_names(world)


def test_a_branch_backing_a_live_worktree_keeps_its_local_branch(world: dict[str, Path], tmp_path: Path) -> None:
    oid = branch_with_commit(world, PROMOTE)
    git("worktree", "add", "-q", str(tmp_path / "wt"), PROMOTE, cwd=world["local"])
    run(world, Github(promotion(oid)))
    assert PROMOTE in local_names(world)
    assert PROMOTE not in origin_names(world)


def test_dry_run_deletes_nothing(world: dict[str, Path], capsys: pytest.CaptureFixture[str]) -> None:
    oid = branch_with_commit(world, PROMOTE)
    run(world, Github(promotion(oid)), extra=("--dry-run",))
    assert PROMOTE in local_names(world) and PROMOTE in origin_names(world)
    assert "would delete merged head" in capsys.readouterr().out


def add_proto(world: dict[str, Path], tmp_path: Path, name: str) -> Path:
    place = world["local"].parent / "apps" / name
    git("worktree", "add", "-q", "--detach", str(place), "main", cwd=world["local"])
    return place


def test_a_proto_worktree_of_a_closed_issue_is_removed_and_dirty_work_saved(
    world: dict[str, Path], tmp_path: Path
) -> None:
    oid = branch_with_commit(world, PROMOTE)
    closed, open_one, other = (
        add_proto(world, tmp_path, n) for n in ("proto-1146-fastpath", "proto-1200-open", "scratch-1146")
    )
    (closed / "new.txt").write_text("draft")
    run(world, Github(promotion(oid), closed={1146}))
    assert not closed.exists() and open_one.exists() and other.exists()
    assert list(world["backups"].glob("proto-1146-fastpath-*.patch"))


def test_a_proto_worktree_named_for_a_merged_flow_slug_is_removed(world: dict[str, Path], tmp_path: Path) -> None:
    flow_head = "I-100-hac-review-default-25/P-1-M/E-2-M/_"
    oid = branch_with_commit(world, flow_head)
    place = add_proto(world, tmp_path, "proto-hac-review-default-25")
    pulls = {9: {"state": "MERGED", "headRefName": flow_head, "headRefOid": oid}}
    run(world, Github(pulls))
    assert not place.exists()


def test_a_proto_worktree_with_a_live_process_is_kept(world: dict[str, Path], tmp_path: Path) -> None:
    oid = branch_with_commit(world, PROMOTE)
    place = add_proto(world, tmp_path, "proto-1146-fastpath")
    argv = [
        "--repo",
        str(world["local"]),
        "--pr",
        "9",
        "--backup-dir",
        str(world["backups"]),
        "--harness-root",
        str(world["harness"]),
        "--gh-repo",
        "o/r",
        "--no-sweep",
    ]
    post_merge_prune.main(argv, github=Github(promotion(oid), closed={1146}), processes=[f"pytest {place}"])
    assert place.exists()


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("proto-1146-fastpath", (1146, "fastpath")),
        ("prototype-1458-fresh", (1458, "fresh")),
        ("proto-hac-x-y", (None, "x-y")),
        ("proto-coh-192-a", (None, "192-a")),
        ("scratch-1", None),
    ],
)
def test_proto_names_split_into_issue_number_and_slug(name: str, expected: tuple[int | None, str] | None) -> None:
    assert post_merge_prune_heads.proto_keys(name) == expected
