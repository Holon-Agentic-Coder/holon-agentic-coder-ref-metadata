import fcntl
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import post_merge_prune  # noqa: E402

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


class FakeGitHub:
    def __init__(self, pulls, open_heads=()):
        self.pulls = pulls
        self.open_heads = set(open_heads)

    def pull(self, number):
        return self.pulls[number]

    def open_head_refs(self):
        return self.open_heads


def git(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def repos(tmp_path):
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


def local_branches(repos):
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=repos["local"]).splitlines())


def origin_branches(repos):
    return set(git("for-each-ref", "--format=%(refname:short)", "refs/heads/", cwd=repos["origin"]).splitlines())


def run(repos, github, processes=(), extra=()):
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


def merged_pull(state="MERGED"):
    return FakeGitHub({7: {"state": state, "headRefName": HEAD_REF}})


def test_merged_intent_and_earlier_attempts_are_deleted_locally_and_on_origin(repos, capsys):
    assert run(repos, merged_pull()) == 0
    assert "PRUNED CLEAN" in capsys.readouterr().out
    gone = {*MERGED_BRANCHES, *EARLIER_BRANCHES, "flow-feat-x-v2"}
    assert not gone & local_branches(repos)
    assert not gone & origin_branches(repos)
    assert set(SURVIVORS) <= local_branches(repos)
    assert set(SURVIVORS) <= origin_branches(repos)
    assert not repos["worktree"].exists()


def test_an_earlier_attempt_is_bundled_before_it_is_deleted(repos):
    assert run(repos, merged_pull()) == 0
    bundles = list(repos["backups"].glob("feat-x-*.bundle"))
    assert len(bundles) == 1
    heads = git("bundle", "list-heads", str(bundles[0]), cwd=repos["local"])
    assert f"refs/heads/{EARLIER}/P-91-M/_" in heads


def test_a_held_run_lock_refuses_the_intent_and_fails_closed(repos, capsys):
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x-v2.lock"
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, merged_pull()) == 1
    out = capsys.readouterr().out
    assert "REFUSED" in out and "REMAINING" in out
    assert set(MERGED_BRANCHES) <= origin_branches(repos)
    assert repos["worktree"].exists()


def test_a_parked_checkpoint_refuses_the_intent(repos):
    flow_dir = repos["worktree"] / ".holon" / "flow"
    flow_dir.mkdir(parents=True)
    (flow_dir / "checkpoint-feat-x-v2.json").write_text(json.dumps({"admission": {"status": "blocked"}}))
    assert run(repos, merged_pull()) == 1
    assert set(MERGED_BRANCHES) <= local_branches(repos)


def test_a_live_flow_process_refuses_the_intent(repos):
    processes = ["python run_holon_flow.py todo/intent-feat-x-v2.json"]
    assert run(repos, merged_pull(), processes=processes) == 1
    assert set(MERGED_BRANCHES) <= origin_branches(repos)


def test_an_earlier_attempt_with_an_open_pr_is_kept_and_fails_closed(repos, capsys):
    github = FakeGitHub({7: {"state": "MERGED", "headRefName": HEAD_REF}}, open_heads={f"{EARLIER}/_"})
    assert run(repos, github) == 1
    assert f"{EARLIER}/_" in origin_branches(repos)
    assert not set(MERGED_BRANCHES) & origin_branches(repos)
    assert "REMAINING" in capsys.readouterr().out


def test_an_open_pr_is_refused_and_nothing_is_deleted(repos):
    assert run(repos, merged_pull("OPEN")) == 1
    assert set(MERGED_BRANCHES) <= origin_branches(repos)


def test_a_branch_that_survives_deletion_fails_the_post_check(repos, monkeypatch, capsys):
    monkeypatch.setattr(post_merge_prune, "delete_origin_branches", lambda repo, branches: None)
    assert run(repos, merged_pull()) == 1
    out = capsys.readouterr().out
    assert "REMAINING" in out and f"origin/{MERGED}/_" in out


def test_dry_run_deletes_nothing(repos, capsys):
    assert run(repos, merged_pull(), extra=["--dry-run"]) == 0
    assert set(MERGED_BRANCHES) <= origin_branches(repos)
    assert set(EARLIER_BRANCHES) <= local_branches(repos)
    assert "would delete" in capsys.readouterr().out


def test_the_post_merge_skill_runs_the_prune_script():
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "uv run python .agents/scripts/post_merge_prune.py --repo" in step
    assert "xargs" not in step
    assert "non-zero" in step


def test_a_repo_that_is_not_a_git_directory_exits_2_with_one_line(tmp_path, capsys):
    absent = tmp_path / "holon-nowhere"
    code = post_merge_prune.main(["--repo", str(absent), "--pr", "7"], github=FakeGitHub({}), processes=[])
    out = capsys.readouterr()
    assert code == 2
    assert str(absent) in out.err
    assert "apps/<repo>" in out.err
    assert len(out.err.strip().splitlines()) == 1


def test_a_bare_known_repo_name_resolves_to_its_apps_directory(repos, monkeypatch, tmp_path):
    apps = tmp_path / "apps"
    apps.mkdir()
    (apps / "holon-coherence").symlink_to(repos["local"])
    monkeypatch.setattr(post_merge_prune, "APPS", apps)
    assert post_merge_prune.resolve_repo(Path("holon-coherence")) == apps / "holon-coherence"


def test_a_bare_unknown_repo_name_is_rejected(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(post_merge_prune, "APPS", tmp_path / "apps")
    code = post_merge_prune.main(["--repo", "holon-coherence", "--pr", "7"], github=FakeGitHub({}), processes=[])
    assert code == 2
    assert "apps/<repo>" in capsys.readouterr().err


def aged(path, text="{}"):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    old = time.time() - 3 * 24 * 3600
    os.utime(path, (old, old))
    return path


def bean(repos, bean_id, status):
    beans = repos["harness"] / ".beans"
    beans.mkdir(exist_ok=True)
    (beans / f"holon-agentic-coder-ref-metadata-{bean_id}--x.md").write_text(f"---\nstatus: {status}\n---\n")


def flow_files(repos):
    todo = repos["harness"] / "todo"
    subagent = repos["harness"] / ".subagent"
    url = json.dumps({"status": "completed", "pr_url": "https://github.com/o/holon-coherence/pull/7"})
    return {
        "intent": aged(todo / "intent-0900-feat-x-v2.json"),
        "earlier_intent": aged(todo / "intent-0900-feat-x.json"),
        "coverage": aged(todo / "intent-coverage-0900.json"),
        "log": aged(todo / "flow-feat-x-v2.log"),
        "attempt": aged(todo / "flow-feat-x-v2.log.attempt1"),
        "state": aged(subagent / "flow_feat-x-v2_state.json", url),
        "review": aged(subagent / "holon-coherence_pr7_consensus_review_iter_1_abc.md"),
    }


def keepers(repos):
    todo = repos["harness"] / "todo"
    subagent = repos["harness"] / ".subagent"
    (todo / "stale-worktree-backups").mkdir()
    return {
        "audit": aged(todo / "ecosystem-audit-report-2026-12-05T09-55-08Z-hac.json"),
        "other_intent": aged(todo / "intent-0901-other.json"),
        "other_review": aged(subagent / "holon-coherence_pr8_state.json"),
        "foreign": aged(subagent / "local-llm-eval_pr7_state.json"),
        "fresh_log": todo / "flow-feat-x.log",
    }


def test_a_merged_flow_of_a_completed_bean_loses_its_todo_and_subagent_files(repos, capsys):
    bean(repos, "0900", "completed")
    bean(repos, "0901", "todo")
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


def test_a_bean_that_stays_open_keeps_its_intent_and_coverage(repos, capsys):
    bean(repos, "0900", "in-progress")
    files = flow_files(repos)

    assert run(repos, merged_pull()) == 0

    assert files["intent"].exists() and files["coverage"].exists()
    assert not files["log"].exists()
    assert "TODO KEPT: intent-coverage-0900.json (bean 0900 is in-progress)" in capsys.readouterr().out


def test_a_refused_intent_keeps_every_todo_and_subagent_file(repos):
    bean(repos, "0900", "completed")
    files = flow_files(repos)
    lock = repos["local"] / ".git" / "holon-flow-run-feat-x-v2.lock"
    with lock.open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        assert run(repos, merged_pull()) == 1
    assert all(path.exists() for path in files.values())


def test_dry_run_lists_todo_files_without_removing_them(repos, capsys):
    bean(repos, "0900", "completed")
    files = flow_files(repos)

    assert run(repos, merged_pull(), extra=["--dry-run"]) == 0

    assert all(path.exists() for path in files.values())
    assert "TODO REMOVED: [dry-run] flow-feat-x-v2.log" in capsys.readouterr().out


def test_the_post_merge_skill_cleans_todo_and_reports_it():
    skill = (ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    step = skill.split("#### 4a.", 1)[1].split("#### 4b.", 1)[0]
    assert "TODO REMOVED" in step and "SUBAGENT REMOVED" in step
    assert "--harness-root" not in step
