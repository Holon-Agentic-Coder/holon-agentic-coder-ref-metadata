import fcntl
import json
import os
import subprocess
import time
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import post_merge_prune
import pytest
from post_merge_prune_superseded import extract_superseded_numbers

ROOT = Path(__file__).resolve().parent.parent
MERGED = "I-100-feat-x-v2"
MERGED_BRANCHES = [
    f"{MERGED}/_",
    f"{MERGED}/P-101-M/_",
    f"{MERGED}/P-101-M/E-102-M/_",
    f"{MERGED}/P-101-M/E-102-M/calibrated",
]
EARLIER = "I-90-feat-x"
EARLIER_BRANCHES = [f"{EARLIER}/_", f"{EARLIER}/P-91-M/_"]
SURVIVORS = ["I-95-feat-xy/_", "I-200-feat-x-v3/_", "I-80-other/_"]
HEAD_REF = f"{MERGED}/P-101-M/E-102-M/_"
Repos = dict[str, Path]


class FakeGitHub:
    def __init__(
        self,
        pulls: dict[int, dict[str, Any]],
        open_heads: Iterable[str] = (),
        open_pulls: Iterable[dict[str, Any]] = (),
    ) -> None:
        self.pulls = pulls
        self.open_heads = set(open_heads)
        self._open_pulls = [dict(pull) for pull in open_pulls]
        self.closed: list[tuple[int, str]] = []

    def pull(self, number: int) -> dict[str, Any]:
        return self.pulls[number]

    def open_pulls(self) -> list[dict[str, Any]]:
        if self._open_pulls:
            known_refs = {str(pull.get("headRefName") or "") for pull in self._open_pulls}
            extras = [{"headRefName": ref} for ref in sorted(self.open_heads - known_refs)]
            return [*self._open_pulls, *extras]
        return [{"headRefName": ref} for ref in sorted(self.open_heads)]

    def open_head_refs(self) -> set[str]:
        refs = {str(pull.get("headRefName") or "") for pull in self._open_pulls if pull.get("headRefName")}
        return self.open_heads | refs

    def close_pull(self, number: int, comment: str) -> None:
        self.closed.append((number, comment))
        if number in self.pulls:
            self.pulls[number]["state"] = "CLOSED"
        removed_refs = {str(p.get("headRefName") or "") for p in self._open_pulls if p.get("number") == number}
        self._open_pulls = [p for p in self._open_pulls if p.get("number") != number]
        self.open_heads -= removed_refs

    def close(self, number: int, comment: str) -> None:
        self.close_pull(number, comment)


def git(*args: str, cwd: Path) -> str:
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repos(tmp_path: Path) -> Repos:
    origin = tmp_path / "origin.git"
    git("init", "-q", "--bare", "-b", "main", str(origin), cwd=tmp_path)
    local = tmp_path / "repo"
    git("clone", "-q", str(origin), str(local), cwd=tmp_path)
    git("config", "user.email", "t@example.com", cwd=local)
    git("config", "user.name", "t", cwd=local)
    git("commit", "-q", "--allow-empty", "-m", "base", cwd=local)
    git("push", "-q", "origin", "HEAD:main", cwd=local)
    for branch in [*MERGED_BRANCHES, *EARLIER_BRANCHES, *SURVIVORS]:
        git("branch", branch, cwd=local)
    git("checkout", "-q", f"{EARLIER}/P-91-M/_", cwd=local)
    git("commit", "-q", "--allow-empty", "-m", "earlier attempt work", cwd=local)
    git("checkout", "-q", "main", cwd=local)
    git("push", "-q", "origin", *MERGED_BRANCHES, f"{EARLIER}/_", *SURVIVORS, cwd=local)
    git("branch", "flow-feat-x-v2", cwd=local)
    worktree = tmp_path / "flow-feat-x-v2"
    git("worktree", "add", "-q", str(worktree), HEAD_REF, cwd=local)
    harness = tmp_path / "harness"
    (harness / "todo").mkdir(parents=True)
    return {"origin": origin, "local": local, "worktree": worktree, "backups": tmp_path / "backups", "harness": harness}


def local_branches(repos: Repos) -> set[str]:
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=repos["local"]).splitlines())


def origin_branches(repos: Repos) -> set[str]:
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=repos["origin"]).splitlines())


def run(repos: Repos, github: FakeGitHub, processes: Iterable[str] = (), extra: Iterable[str] = ()) -> int:
    argv = [
        "--repo",
        str(repos["local"]),
        "--pr",
        "7",
        "--backup-dir",
        str(repos["backups"]),
        "--harness-root",
        str(repos["harness"]),
        "--gh-repo",
        "Holon-Agentic-Coder/holon-coherence",
        *extra,
    ]
    return post_merge_prune.main(argv, github=github, processes=list(processes))


def merged_pull(state: str = "MERGED") -> FakeGitHub:
    return FakeGitHub({7: {"state": state, "headRefName": HEAD_REF}})


def test_merged_intent_and_earlier_attempts_are_deleted_locally_and_on_origin(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run(repos, merged_pull()) == 0
    assert "PRUNED CLEAN" in capsys.readouterr().out
    gone = {*MERGED_BRANCHES, *EARLIER_BRANCHES, "flow-feat-x-v2"}
    assert not gone & local_branches(repos)
    assert not gone & origin_branches(repos)
    assert set(SURVIVORS) <= local_branches(repos)
    assert set(SURVIVORS) <= origin_branches(repos)
    assert not repos["worktree"].exists()


def test_an_earlier_attempt_is_bundled_before_it_is_deleted(repos: Repos) -> None:
    assert run(repos, merged_pull()) == 0
    bundles = list(repos["backups"].glob("feat-x-*.bundle"))
    assert len(bundles) == 1
    heads = git("bundle", "list-heads", str(bundles[0]), cwd=repos["local"])
    assert f"refs/heads/{EARLIER}/P-91-M/_" in heads


def test_a_body_supersedes_marker_closes_and_prunes_the_renamed_v2_attempt(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF, "body": "Supersedes #90"},
            90: {"state": "OPEN", "headRefName": f"{EARLIER}/P-91-M/_"},
        },
        open_heads=[f"{EARLIER}/P-91-M/_"],
    )
    assert run(repos, github, extra=("--close-superseded",)) == 0
    out = capsys.readouterr().out
    assert "CLOSED SUPERSEDED PR: #90 (Superseded by merged PR #7)" in out
    assert github.closed == [(90, "Superseded by merged PR #7")]
    assert not set(EARLIER_BRANCHES) & local_branches(repos)
    assert not set(EARLIER_BRANCHES) & origin_branches(repos)


def test_the_supersedes_flag_matches_a_renamed_slug_without_a_body_marker(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF, "body": ""},
            90: {"state": "OPEN", "headRefName": f"{EARLIER}/P-91-M/_"},
        },
        open_heads=[f"{EARLIER}/P-91-M/_"],
    )
    assert run(repos, github, extra=("--supersedes", "90", "--close-superseded")) == 0
    assert "CLOSED SUPERSEDED PR: #90 (Superseded by merged PR #7)" in capsys.readouterr().out
    assert not set(EARLIER_BRANCHES) & local_branches(repos)


def test_without_close_superseded_an_open_earlier_pr_still_refuses(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF, "body": "Supersedes #90"},
            90: {"state": "OPEN", "headRefName": f"{EARLIER}/P-91-M/_"},
        },
        open_heads=[f"{EARLIER}/P-91-M/_"],
    )
    assert run(repos, github) == 1
    out = capsys.readouterr().out
    assert "REFUSED" in out
    assert github.closed == []
    assert set(EARLIER_BRANCHES) <= local_branches(repos)


def test_a_held_run_lock_refuses_the_intent_and_fails_closed(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x-v2.lock"
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, merged_pull()) == 1
    out = capsys.readouterr().out
    assert "REFUSED" in out and "REMAINING" in out
    assert set(MERGED_BRANCHES) <= origin_branches(repos)
    assert repos["worktree"].exists()


def test_a_parked_checkpoint_refuses_the_intent(repos: Repos) -> None:
    flow_dir = repos["worktree"] / ".holon" / "flow"
    flow_dir.mkdir(parents=True)
    (flow_dir / "checkpoint-feat-x-v2.json").write_text(json.dumps({"admission": {"status": "blocked"}}))
    assert run(repos, merged_pull()) == 1
    assert set(MERGED_BRANCHES) <= local_branches(repos)


def test_a_live_flow_process_refuses_the_intent(repos: Repos) -> None:
    processes = ["python run_holon_flow.py todo/intent-feat-x-v2.json"]
    assert run(repos, merged_pull(), processes=processes) == 1
    assert set(MERGED_BRANCHES) <= origin_branches(repos)


def test_an_earlier_attempt_with_an_open_pr_is_kept_and_fails_closed(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub({7: {"state": "MERGED", "headRefName": HEAD_REF}}, open_heads={f"{EARLIER}/_"})
    assert run(repos, github) == 1
    assert f"{EARLIER}/_" in origin_branches(repos)
    assert not set(MERGED_BRANCHES) & origin_branches(repos)
    assert "REMAINING" in capsys.readouterr().out


def test_an_open_pr_is_refused_and_nothing_is_deleted(repos: Repos) -> None:
    assert run(repos, merged_pull("OPEN")) == 1
    assert set(MERGED_BRANCHES) <= origin_branches(repos)


def test_a_branch_that_survives_deletion_fails_the_post_check(
    repos: Repos, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(post_merge_prune, "delete_origin_branches", lambda repo, branches: None)
    assert run(repos, merged_pull()) == 1
    out = capsys.readouterr().out
    assert "REMAINING" in out and f"origin/{MERGED}/_" in out


def test_dry_run_deletes_nothing(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    assert run(repos, merged_pull(), extra=["--dry-run"]) == 0
    assert set(MERGED_BRANCHES) <= origin_branches(repos)
    assert set(EARLIER_BRANCHES) <= local_branches(repos)
    assert "would delete" in capsys.readouterr().out


def settling_into(calls: list[Path], code: int = 0, error: Exception | None = None) -> Callable[[Path], int]:
    def settle(root: Path) -> int:
        calls.append(root)
        if error is not None:
            raise error
        return code

    return settle


def run_settling(repos: Repos, settle: Callable[[Path], int], extra: Iterable[str] = ()) -> int:
    argv = [
        "--repo",
        str(repos["local"]),
        "--pr",
        "7",
        "--backup-dir",
        str(repos["backups"]),
        "--harness-root",
        str(repos["harness"]),
        "--gh-repo",
        "Holon-Agentic-Coder/holon-coherence",
        *extra,
    ]
    return post_merge_prune.main(argv, github=merged_pull(), processes=[], batch_settle=settle)


def test_a_real_prune_settles_the_batch_readiness_rows_once(repos: Repos) -> None:
    calls: list[Path] = []
    assert run_settling(repos, settling_into(calls)) == 0
    assert calls == [repos["harness"]]


def test_a_dry_run_never_settles_the_batch_readiness_rows(repos: Repos) -> None:
    calls: list[Path] = []
    run_settling(repos, settling_into(calls), extra=["--dry-run"])
    assert calls == []


def test_a_failed_settle_is_reported_without_undoing_the_prune(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    assert run_settling(repos, settling_into([], error=RuntimeError("boom"))) == 0
    out = capsys.readouterr().out
    assert "PRUNED CLEAN" in out and "BATCH-READINESS ROWS NOT SETTLED: boom" in out
    assert not (set(MERGED_BRANCHES) & origin_branches(repos))


def test_the_prune_script_entry_point_settles_through_batch_readiness_commit() -> None:
    source = (ROOT / ".agents/scripts/post_merge_prune.py").read_text(encoding="utf-8")
    assert "main(batch_settle=settle_batch_rows)" in source
    assert post_merge_prune.settle_batch_rows.__globals__["batch_readiness_commit"].settle


def test_the_post_merge_skill_runs_the_prune_script() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "uv run python .agents/scripts/post_merge_prune.py --repo" in step
    assert "xargs" not in step
    assert "non-zero" in step


def test_a_repo_that_is_not_a_git_directory_exits_2_with_one_line(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    absent = tmp_path / "holon-nowhere"
    code = post_merge_prune.main(["--repo", str(absent), "--pr", "7"], github=FakeGitHub({}), processes=[])
    out = capsys.readouterr()
    assert code == 2
    assert str(absent) in out.err
    assert "apps/<repo>" in out.err
    assert len(out.err.strip().splitlines()) == 1


def test_a_bare_known_repo_name_resolves_to_its_apps_directory(
    repos: Repos, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    apps = tmp_path / "apps"
    apps.mkdir()
    (apps / "holon-coherence").symlink_to(repos["local"])
    monkeypatch.setattr(post_merge_prune, "APPS", apps)
    assert post_merge_prune.resolve_repo(Path("holon-coherence")) == apps / "holon-coherence"


def test_a_bare_unknown_repo_name_is_rejected(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(post_merge_prune, "APPS", tmp_path / "apps")
    code = post_merge_prune.main(["--repo", "holon-coherence", "--pr", "7"], github=FakeGitHub({}), processes=[])
    assert code == 2
    assert "apps/<repo>" in capsys.readouterr().err


def aged(path: Path, text: str = "{}") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    old = time.time() - 3 * 24 * 3600
    os.utime(path, (old, old))
    return path


ISSUE_STATES: dict[int, str] = {}


@pytest.fixture(autouse=True)
def issue_states(monkeypatch: pytest.MonkeyPatch) -> None:
    ISSUE_STATES.clear()
    monkeypatch.setattr("clean_workspace_todo.issue_state_via_gh", lambda ref: ISSUE_STATES.get(ref.number, "OPEN"))


def issue(_repos: Repos, number: int, state: str) -> None:
    ISSUE_STATES[number] = state


def intent_text(number: int) -> str:
    url = f"https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/{number}"
    return json.dumps({"issue_number": number, "issue_url": url})


def flow_files(repos: Repos) -> dict[str, Path]:
    todo = repos["harness"] / "todo"
    subagent = repos["harness"] / ".subagent"
    url = json.dumps({"status": "completed", "pr_url": "https://github.com/o/holon-coherence/pull/7"})
    return {
        "intent": aged(todo / "intent-0900-feat-x-v2.json", intent_text(900)),
        "earlier_intent": aged(todo / "intent-0900-feat-x.json", intent_text(900)),
        "coverage": aged(todo / "intent-coverage-0900.json"),
        "log": aged(todo / "flow-feat-x-v2.log"),
        "attempt": aged(todo / "flow-feat-x-v2.log.attempt1"),
        "state": aged(subagent / "flow_feat-x-v2_state.json", url),
        "review": aged(subagent / "holon-coherence_pr7_consensus_review_iter_1_abc.md"),
    }


def keepers(repos: Repos) -> dict[str, Path]:
    todo = repos["harness"] / "todo"
    subagent = repos["harness"] / ".subagent"
    (todo / "stale-worktree-backups").mkdir()
    return {
        "audit": aged(todo / "ecosystem-audit-report-2026-12-05T09-55-08Z-hac.json"),
        "other_intent": aged(todo / "intent-0901-other.json", intent_text(901)),
        "other_review": aged(subagent / "holon-coherence_pr8_state.json"),
        "foreign": aged(subagent / "local-llm-eval_pr7_state.json"),
        "fresh_log": todo / "flow-feat-x.log",
    }


def test_a_merged_flow_of_a_closed_issue_loses_its_todo_and_subagent_files(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    issue(repos, 900, "CLOSED")
    issue(repos, 901, "OPEN")
    files, kept = flow_files(repos), keepers(repos)
    kept["fresh_log"].write_text("live")

    assert run(repos, merged_pull()) == 0

    out = capsys.readouterr().out
    assert not any(path.exists() for path in files.values())
    assert all(path.exists() for path in kept.values())
    assert (repos["harness"] / "todo" / "stale-worktree-backups").is_dir()
    archive = repos["harness"] / ".subagent" / "holon-coherence_pr7_archive"
    assert (archive / "flow_feat-x-v2_state.json").exists()
    for name in ("intent-0900-feat-x-v2.json", "intent-coverage-0900.json", "flow-feat-x-v2.log.attempt1"):
        assert f"TODO REMOVED: {name}" in out
    assert "TODO KEPT: flow-feat-x.log (modified within 24h)" in out
    assert "SUBAGENT REMOVED: .subagent/holon-coherence_pr7_consensus_review_iter_1_abc.md" in out


def test_an_issue_that_stays_open_keeps_its_intent_and_coverage(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    issue(repos, 900, "OPEN")
    files = flow_files(repos)

    assert run(repos, merged_pull()) == 0

    assert files["intent"].exists() and files["coverage"].exists()
    assert not files["log"].exists()
    assert "TODO KEPT: intent-coverage-0900.json (issue 900 is open)" in capsys.readouterr().out


def test_a_refused_intent_keeps_every_todo_and_subagent_file(repos: Repos) -> None:
    issue(repos, 900, "CLOSED")
    files = flow_files(repos)
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x-v2.lock"
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, merged_pull()) == 1
    assert all(path.exists() for path in files.values())


def test_dry_run_lists_todo_files_without_removing_them(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    issue(repos, 900, "CLOSED")
    files = flow_files(repos)

    assert run(repos, merged_pull(), extra=["--dry-run"]) == 0

    assert all(path.exists() for path in files.values())
    assert "TODO REMOVED: [dry-run] flow-feat-x-v2.log" in capsys.readouterr().out


def long_expired(path: Path) -> Path:
    aged(path)
    old = time.time() - 400 * 24 * 3600
    os.utime(path, (old, old))
    return path


def sibling_flow_files(repos: Repos) -> dict[str, Path]:
    todo = repos["harness"] / "todo"
    subagent = repos["harness"] / ".subagent"
    return {
        "sibling_log": aged(todo / "flow-sibling.log"),
        "sibling_attempt": aged(todo / "flow-sibling.log.attempt1"),
        "scratch": aged(todo / "scratch.tmp"),
        "expired_archive": long_expired(subagent / "holon-coherence_pr3_archive" / "holon-coherence_pr3_review.md"),
    }


def test_no_sweep_removes_only_the_merged_flows_files(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    issue(repos, 900, "CLOSED")
    files, kept, siblings = flow_files(repos), keepers(repos), sibling_flow_files(repos)

    assert run(repos, merged_pull(), extra=["--no-sweep"]) == 0

    out = capsys.readouterr().out
    assert not any(path.exists() for path in files.values())
    assert all(path.exists() for path in siblings.values())
    assert all(path.exists() for name, path in kept.items() if name != "fresh_log")
    assert (repos["harness"] / ".subagent" / "holon-coherence_pr7_archive" / "flow_feat-x-v2_state.json").exists()
    assert out.count("SWEEP:") == 1
    assert "SWEEP: skipped (--no-sweep)" in out


def test_the_default_run_sweeps_stale_files_and_reports_the_count(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    issue(repos, 900, "CLOSED")
    files, siblings = flow_files(repos), sibling_flow_files(repos)

    assert run(repos, merged_pull()) == 0

    out = capsys.readouterr().out
    assert not any(path.exists() for path in files.values())
    assert not any(path.exists() for path in siblings.values())
    assert out.count("SWEEP:") == 1
    assert f"SWEEP: {len(siblings)} file(s)" in out


def test_a_refused_intent_reports_the_skipped_sweep(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    siblings = sibling_flow_files(repos)
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x-v2.lock"
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, merged_pull()) == 1
    assert all(path.exists() for path in siblings.values())
    assert "SWEEP: skipped (an intent was refused)" in capsys.readouterr().out


def test_the_post_merge_skill_names_the_no_sweep_flag() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "--no-sweep" in step and "SWEEP:" in step
    assert "--harness-root" not in step


def test_the_post_merge_skill_cleans_todo_and_reports_it() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "TODO REMOVED" in step and "SUBAGENT REMOVED" in step
    assert "--harness-root" not in step


def _commit_calibration(repo: Path, branch: str, rel_path: str, message: str) -> None:
    git("checkout", "-q", branch, cwd=repo)
    file_path = repo / rel_path
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text("# calibration\n")
    git("add", rel_path, cwd=repo)
    git("commit", "-q", "-m", message, cwd=repo)
    git("checkout", "-q", "main", cwd=repo)


def test_merged_pr_with_unmerged_calibrated_branch_preserves_calibrated_branch(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    cal_branch = f"{MERGED}/P-101-M/E-102-M/calibrated"
    _commit_calibration(repos["local"], cal_branch, f"plans/{MERGED}/P-101-M_calibration.md", "cal report")
    git("push", "-q", "origin", cal_branch, cwd=repos["local"])

    assert run(repos, merged_pull()) == 0
    out = capsys.readouterr().out
    assert f"PRESERVED CALIBRATED: {cal_branch}" in out
    assert "PRUNED CLEAN" in out
    assert cal_branch in local_branches(repos)
    assert cal_branch in origin_branches(repos)
    assert f"{MERGED}/_" not in local_branches(repos)
    assert f"{MERGED}/_" not in origin_branches(repos)


def test_squash_merged_pr_with_calibration_on_main_deletes_calibrated_branch(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    cal_branch = f"{MERGED}/P-101-M/E-102-M/calibrated"
    cal_rel = f"plans/{MERGED}/P-101-M_calibration.md"
    _commit_calibration(repos["local"], cal_branch, cal_rel, "cal commit")
    git("push", "-q", "origin", cal_branch, cwd=repos["local"])
    _commit_calibration(repos["local"], "main", cal_rel, "squash merge PR onto main")
    git("push", "-q", "origin", "main", cwd=repos["local"])

    assert run(repos, merged_pull()) == 0
    out = capsys.readouterr().out
    assert "PRESERVED CALIBRATED" not in out
    assert cal_branch not in local_branches(repos)
    assert cal_branch not in origin_branches(repos)


def test_superseded_attempt_calibrated_branch_is_backed_up_and_deleted(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    superseded_cal = f"{EARLIER}/P-91-M/E-92-M/calibrated"
    git("branch", superseded_cal, f"{EARLIER}/P-91-M/_", cwd=repos["local"])
    _commit_calibration(repos["local"], superseded_cal, f"plans/{EARLIER}/P-91-M_calibration.md", "superseded cal")
    git("push", "-q", "origin", superseded_cal, cwd=repos["local"])

    assert run(repos, merged_pull()) == 0
    out = capsys.readouterr().out
    assert "PRESERVED CALIBRATED" not in out
    assert superseded_cal not in local_branches(repos)
    assert superseded_cal not in origin_branches(repos)
    bundles = list(repos["backups"].glob("feat-x-*.bundle"))
    assert len(bundles) == 1
    assert f"refs/heads/{superseded_cal}" in git("bundle", "list-heads", str(bundles[0]), cwd=repos["local"])


def _seed_attempt(
    repos: Repos,
    prefix: str,
    slug: str,
    *,
    with_worktree: bool = False,
    with_commit: bool = True,
) -> tuple[list[str], Path | None]:
    branches = [f"{prefix}/_", f"{prefix}/P-1-M/_"]
    for branch in branches:
        git("branch", branch, cwd=repos["local"])
    if with_commit:
        git("checkout", "-q", branches[1], cwd=repos["local"])
        git("commit", "-q", "--allow-empty", "-m", f"work on {slug}", cwd=repos["local"])
        git("checkout", "-q", "main", cwd=repos["local"])
    git("push", "-q", "origin", *branches, cwd=repos["local"])
    wt_path: Path | None = None
    if with_worktree:
        git("branch", f"flow-{slug}", cwd=repos["local"])
        wt_path = repos["local"].parent / f"flow-{slug}"
        git("worktree", "add", "-q", str(wt_path), branches[1], cwd=repos["local"])
    return branches, wt_path


def test_supersedes_flag_matches_renamed_v2_slug_and_closes_when_requested(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    renamed_prefix = "I-85-restore-feat-x"
    renamed_branches, renamed_wt = _seed_attempt(repos, renamed_prefix, "restore-feat-x", with_worktree=True)
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF},
            5: {"state": "OPEN", "headRefName": renamed_branches[1]},
        },
        open_pulls=[{"number": 5, "headRefName": renamed_branches[1]}],
    )
    assert run(repos, github, extra=["--supersedes", "5", "--close-superseded"]) == 0
    out = capsys.readouterr().out
    assert "CLOSED SUPERSEDED PR: #5 (Superseded by merged PR #7)" in out
    assert "PRUNED CLEAN" in out
    assert github.closed == [(5, "Superseded by merged PR #7")]
    assert not set(renamed_branches) & local_branches(repos)
    assert not set(renamed_branches) & origin_branches(repos)
    assert renamed_wt is not None and not renamed_wt.exists()
    assert list(repos["backups"].glob("restore-feat-x-*.bundle"))


def test_pr_body_and_checkpoint_supersedes_discover_renamed_v2_slugs(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    b_closed, _ = _seed_attempt(repos, "I-84-old-closed", "old-closed")
    b_open_body, _ = _seed_attempt(repos, "I-85-old-body", "old-body")
    b_open_cp, _ = _seed_attempt(repos, "I-86-old-cp", "old-cp")
    flow_dir = repos["worktree"] / ".holon" / "flow"
    flow_dir.mkdir(parents=True, exist_ok=True)
    (flow_dir / "checkpoint-feat-x-v2.json").write_text(
        json.dumps({"current_stage": "completed", "context": {"superseded_pull_requests": [8]}})
    )
    github = FakeGitHub(
        {
            7: {
                "state": "MERGED",
                "headRefName": HEAD_REF,
                "body": "Summary\n\nSupersedes #5\nSupersedes: #6\n",
            },
            5: {"state": "CLOSED", "headRefName": b_closed[1]},
            6: {"state": "OPEN", "headRefName": b_open_body[1]},
            8: {"state": "OPEN", "headRefName": b_open_cp[1]},
        },
        open_pulls=[
            {"number": 6, "headRefName": b_open_body[1]},
            {"number": 8, "headRefName": b_open_cp[1]},
        ],
    )
    assert run(repos, github, extra=["--close-superseded"]) == 0
    assert "PRUNED CLEAN" in capsys.readouterr().out
    assert github.closed == [
        (6, "Superseded by merged PR #7"),
        (8, "Superseded by merged PR #7"),
    ]
    gone = {*b_closed, *b_open_body, *b_open_cp, *MERGED_BRANCHES, *EARLIER_BRANCHES}
    assert not gone & local_branches(repos)
    assert not gone & origin_branches(repos)


def test_superseded_by_marker_on_open_pr_discovers_and_closes_for_specific_pr(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    other_branches, _ = _seed_attempt(repos, "I-110-unrelated", "unrelated")
    draft_branches, _ = _seed_attempt(repos, "I-85-renamed-draft", "renamed-draft")
    pulls: dict[int, dict[str, Any]] = {
        6: {"state": "MERGED", "headRefName": other_branches[1]},
        7: {"state": "MERGED", "headRefName": HEAD_REF},
        5: {
            "state": "OPEN",
            "headRefName": draft_branches[1],
            "comments": [{"body": "**On Hold**\n\n<!-- holon-pr-superseded-by:#7 -->"}],
        },
    }
    open_pulls = [
        {
            "number": 5,
            "headRefName": draft_branches[1],
            "comments": [{"body": "**On Hold**\n\n<!-- holon-pr-superseded-by:#7 -->"}],
        }
    ]
    assert run(repos, FakeGitHub(pulls, open_pulls=open_pulls), extra=["--pr", "6"]) == 1
    assert set(draft_branches) <= origin_branches(repos)
    assert not set(MERGED_BRANCHES) & origin_branches(repos)
    assert not set(other_branches) & origin_branches(repos)
    capsys.readouterr()

    b2_merged, _ = _seed_attempt(repos, "I-120-second-merged", "second-merged")
    b2_other, _ = _seed_attempt(repos, "I-130-other-merged", "other-merged")
    github2 = FakeGitHub(
        {
            16: {"state": "MERGED", "headRefName": b2_other[1]},
            17: {"state": "MERGED", "headRefName": b2_merged[1]},
            15: pulls[5],
        },
        open_pulls=[
            {
                "number": 15,
                "headRefName": draft_branches[1],
                "comments": [{"body": "<!-- holon-pr-superseded-by:#17 -->"}],
            }
        ],
    )
    code = post_merge_prune.main(
        [
            "--repo",
            str(repos["local"]),
            "--pr",
            "16",
            "--pr",
            "17",
            "--close-superseded",
            "--backup-dir",
            str(repos["backups"]),
            "--harness-root",
            str(repos["harness"]),
            "--gh-repo",
            "Holon-Agentic-Coder/holon-coherence",
        ],
        github=github2,
        processes=[],
    )
    assert code == 0
    assert github2.closed == [(15, "Superseded by merged PR #17")]
    assert not set(draft_branches) & origin_branches(repos)


def test_base_slug_open_pr_is_closed_bundled_and_cleaned_with_close_superseded(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    issue(repos, 900, "CLOSED")
    files = flow_files(repos)
    old_review = aged(repos["harness"] / ".subagent" / "holon-coherence_pr5_consensus_review_iter_1.md")
    github = FakeGitHub(
        {7: {"state": "MERGED", "headRefName": HEAD_REF}, 5: {"state": "OPEN", "headRefName": f"{EARLIER}/_"}},
        open_pulls=[{"number": 5, "headRefName": f"{EARLIER}/_"}],
    )
    assert run(repos, github, extra=["--close-superseded"]) == 0
    out = capsys.readouterr().out
    assert "PRUNED CLEAN" in out
    assert github.closed == [(5, "Superseded by merged PR #7")]
    assert not set(EARLIER_BRANCHES) & origin_branches(repos)
    assert not any(path.exists() for path in files.values())
    assert not old_review.exists()
    assert (repos["harness"] / ".subagent" / "holon-coherence_pr5_archive" / old_review.name).exists()
    assert list(repos["backups"].glob("feat-x-*.bundle"))


def test_unclosed_superseded_open_pr_does_not_block_merged_cleanup_or_sweep(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    issue(repos, 900, "CLOSED")
    files, siblings = flow_files(repos), sibling_flow_files(repos)
    github = FakeGitHub({7: {"state": "MERGED", "headRefName": HEAD_REF}}, open_heads={f"{EARLIER}/_"})
    assert run(repos, github) == 1
    out = capsys.readouterr().out
    assert f"{EARLIER}/_" in origin_branches(repos)
    assert not set(MERGED_BRANCHES) & origin_branches(repos)
    assert not files["log"].exists()
    assert not files["review"].exists()
    assert (repos["harness"] / ".subagent" / "holon-coherence_pr7_archive" / "flow_feat-x-v2_state.json").exists()
    assert not any(path.exists() for path in siblings.values())
    assert not files["earlier_intent"].exists()
    assert f"SWEEP: {len(siblings) + 1} file(s)" in out


def test_close_superseded_refuses_when_primary_is_closed_not_merged(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github_closed = FakeGitHub(
        {7: {"state": "CLOSED", "headRefName": HEAD_REF}, 5: {"state": "OPEN", "headRefName": f"{EARLIER}/_"}},
        open_pulls=[{"number": 5, "headRefName": f"{EARLIER}/_"}],
    )
    assert run(repos, github_closed, extra=["--close-superseded"]) == 1
    assert github_closed.closed == []
    assert f"{EARLIER}/_" in origin_branches(repos)
    assert "not MERGED" in capsys.readouterr().out


PROSE_BODY = (
    "Test: --supersedes 7 --supersedes 9\n\n"
    "`--supersedes 9`\n\n"
    "```\nSupersedes #9\n--supersedes 9\n```\n"
    "see Supersedes #9 in text"
)


def test_flag_prose_and_code_mentions_do_not_declare_a_supersede(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    merged_other, _ = _seed_attempt(repos, "I-75-already-merged", "already-merged")
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF, "body": PROSE_BODY},
            9: {"state": "MERGED", "headRefName": merged_other[1]},
        }
    )
    assert extract_superseded_numbers(PROSE_BODY) == []
    assert run(repos, github, extra=["--close-superseded"]) == 0
    assert "REFUSED" not in capsys.readouterr().out
    assert set(merged_other) <= origin_branches(repos)


def test_structured_declarations_still_count() -> None:
    assert extract_superseded_numbers("Summary\n\nSupersedes #5") == [5]
    assert extract_superseded_numbers("Supersedes: #5, #6") == [5, 6]
    assert extract_superseded_numbers("x <!-- holon-pr-supersedes: #8 --> y") == [8]
    assert extract_superseded_numbers("prose says Supersedes #5 mid-line") == []


def test_a_body_referenced_merged_pr_warns_and_is_skipped(repos: Repos, capsys: pytest.CaptureFixture[str]) -> None:
    merged_other, _ = _seed_attempt(repos, "I-75-already-merged", "already-merged")
    github = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF, "body": "Supersedes #9"},
            9: {"state": "MERGED", "headRefName": merged_other[1]},
        }
    )
    assert run(repos, github, extra=["--close-superseded"]) == 0
    assert "WARNING: PR #9" in capsys.readouterr().out
    assert set(merged_other) <= origin_branches(repos)


def test_supersedes_refuses_when_target_pr_is_already_merged(repos: Repos) -> None:
    merged_other, _ = _seed_attempt(repos, "I-75-already-merged", "already-merged")
    github_merged_target = FakeGitHub(
        {
            7: {"state": "MERGED", "headRefName": HEAD_REF},
            9: {"state": "MERGED", "headRefName": merged_other[1]},
        }
    )
    assert run(repos, github_merged_target, extra=["--supersedes", "9", "--close-superseded"]) == 1
    assert set(merged_other) <= origin_branches(repos)


def test_close_superseded_refuses_and_does_not_close_locked_earlier_attempt(repos: Repos) -> None:
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x.lock"
    github_locked = FakeGitHub(
        {7: {"state": "MERGED", "headRefName": HEAD_REF}, 5: {"state": "OPEN", "headRefName": f"{EARLIER}/_"}},
        open_pulls=[{"number": 5, "headRefName": f"{EARLIER}/_"}],
    )
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, github_locked, extra=["--close-superseded"]) == 1
    assert github_locked.closed == []
    assert f"{EARLIER}/_" in origin_branches(repos)


def test_close_superseded_dry_run_reports_without_closing_or_deleting(
    repos: Repos, capsys: pytest.CaptureFixture[str]
) -> None:
    github = FakeGitHub(
        {7: {"state": "MERGED", "headRefName": HEAD_REF}, 5: {"state": "OPEN", "headRefName": f"{EARLIER}/_"}},
        open_pulls=[{"number": 5, "headRefName": f"{EARLIER}/_"}],
    )
    assert run(repos, github, extra=["--close-superseded", "--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "would close superseded PR #5: Superseded by merged PR #7" in out
    assert github.closed == []
    assert set(EARLIER_BRANCHES) <= local_branches(repos)
    assert set(MERGED_BRANCHES) <= origin_branches(repos)


def test_the_post_merge_skill_wires_close_superseded() -> None:
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "--close-superseded" in step
    assert "--supersedes" in step
