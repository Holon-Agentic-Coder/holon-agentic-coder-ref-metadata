import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for path in (SCRIPTS, FLOW_SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import flow_worktree  # noqa: E402
import launch_readiness  # noqa: E402
import run_holon_flow  # noqa: E402


@pytest.fixture(autouse=True)
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key in ("GIT_AUTHOR_NAME", "GIT_AUTHOR_EMAIL", "GIT_COMMITTER_NAME", "GIT_COMMITTER_EMAIL"):
        monkeypatch.setenv(key, "t@example.com" if "EMAIL" in key else "t")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout.strip()


def _commit(repo: Path, rel_path: str, content: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-q", "-m", f"update {rel_path}")
    return _git(repo, "rev-parse", "HEAD")


def _setup_repo_with_remote(tmp_path: Path) -> tuple[Path, Path]:
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "clone", "-q", str(remote), str(seed)], check=True)
    _git(seed, "checkout", "-q", "-b", "main")
    _commit(seed, "src/app.py", "v1\n")
    _git(seed, "push", "-q", "-u", "origin", "main")
    main_wt = tmp_path / "apps" / "target" / "main"
    main_wt.parent.mkdir(parents=True)
    subprocess.run(["git", "clone", "-q", str(remote), str(main_wt)], check=True)
    return remote, main_wt


def _fake_gh_empty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    gh = bin_dir / "gh"
    gh.write_text("#!/usr/bin/env python3\nimport sys\nif sys.argv[1:3] == ['pr', 'list']:\n    print('[]')\n")
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")


def test_refresh_fast_forwards_stale_flow_worktree_with_no_commits(tmp_path: Path) -> None:
    remote, main_wt = _setup_repo_with_remote(tmp_path)
    old_sha = _git(main_wt, "rev-parse", "HEAD")
    flow_wt = main_wt.parent / "flow-demo"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-demo", str(flow_wt), "origin/main")
    assert _git(flow_wt, "rev-parse", "HEAD") == old_sha

    updater = tmp_path / "updater"
    subprocess.run(["git", "clone", "-q", str(remote), str(updater)], check=True)
    new_sha = _commit(updater, "src/other.py", "main advanced\n")
    _git(updater, "push", "-q", "origin", "main")

    logs: list[str] = []
    assert flow_worktree.refresh_stale_flow_worktree(main_wt, "demo", log=logs.append) is True
    assert _git(flow_wt, "rev-parse", "HEAD") == new_sha
    assert any("Fast-forwarded stale flow worktree" in line for line in logs)


def test_refresh_never_overwrites_local_commits_or_dirty_tree(tmp_path: Path) -> None:
    remote, main_wt = _setup_repo_with_remote(tmp_path)
    flow_committed = main_wt.parent / "flow-committed"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-committed", str(flow_committed), "origin/main")
    local_sha = _commit(flow_committed, "src/local.py", "wip\n")

    flow_dirty = main_wt.parent / "flow-dirty"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-dirty", str(flow_dirty), "origin/main")
    dirty_base = _git(flow_dirty, "rev-parse", "HEAD")
    (flow_dirty / "untracked.txt").write_text("keep me", encoding="utf-8")

    updater = tmp_path / "updater"
    subprocess.run(["git", "clone", "-q", str(remote), str(updater)], check=True)
    _commit(updater, "src/other.py", "main advanced\n")
    _git(updater, "push", "-q", "origin", "main")

    assert flow_worktree.refresh_stale_flow_worktree(main_wt, "committed") is False
    assert _git(flow_committed, "rev-parse", "HEAD") == local_sha
    assert flow_worktree.refresh_stale_flow_worktree(main_wt, "dirty") is False
    assert _git(flow_dirty, "rev-parse", "HEAD") == dirty_base


def test_fresh_launch_fast_forwards_refused_worktree_before_overlap_and_ignores_main_commits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _fake_gh_empty(tmp_path, monkeypatch)
    remote, main_wt = _setup_repo_with_remote(tmp_path)
    flow_demo = main_wt.parent / "flow-demo"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-demo", str(flow_demo), "origin/main")
    flow_stale = main_wt.parent / "flow-stale"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-stale", str(flow_stale), "origin/main")

    updater = tmp_path / "updater"
    subprocess.run(["git", "clone", "-q", str(remote), str(updater)], check=True)
    _commit(
        updater,
        "holon-config/hygiene/whole_tree_ratchets.json",
        '{"scan_roots": ["src/"], "ratchet_paths": ["tests/test_ratchet.py"]}\n',
    )
    _commit(updater, "tests/test_ratchet.py", "assert True\n")
    new_sha = _commit(updater, "src/app.py", "v2\n")
    _git(updater, "push", "-q", "origin", "main")

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/app.py"]}))

    seen_head_at_overlap: list[str] = []
    real_launch_refusal = run_holon_flow.launch_refusal

    def spy_launch_refusal(target: Path, intent_data: dict, supersedes: tuple[int, ...] = ()) -> str | None:
        seen_head_at_overlap.append(_git(flow_demo, "rev-parse", "HEAD"))
        return real_launch_refusal(target, intent_data, supersedes)

    launched: list[list[str]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        launched.append(cmd)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "launch_refusal", spy_launch_refusal)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)

    code = run_holon_flow.run_flow(intent, main_wt, "claude-agent", "claude-opus-5-5")
    assert code == 0
    assert seen_head_at_overlap == [new_sha]
    assert len(launched) == 1
    assert launch_readiness.launch_refusal(main_wt, {"slug": "demo", "scope": ["src/app.py"]}) is None


def test_resume_does_not_fast_forward_flow_worktree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    remote, main_wt = _setup_repo_with_remote(tmp_path)
    old_sha = _git(main_wt, "rev-parse", "HEAD")
    flow_demo = main_wt.parent / "flow-demo"
    _git(main_wt, "worktree", "add", "--no-track", "-q", "-b", "flow-demo", str(flow_demo), "origin/main")

    updater = tmp_path / "updater"
    subprocess.run(["git", "clone", "-q", str(remote), str(updater)], check=True)
    _commit(updater, "src/other.py", "main advanced\n")
    _git(updater, "push", "-q", "origin", "main")

    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/app.py"]}))

    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", lambda cmd, **k: (0, ""))

    code = run_holon_flow.run_flow(intent, main_wt, "claude-agent", "claude-opus-5-5", from_stage="review")
    assert code == 0
    assert _git(flow_demo, "rev-parse", "HEAD") == old_sha
