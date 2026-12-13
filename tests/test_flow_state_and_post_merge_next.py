import contextlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
for rel in (
    ".agents/scripts",
    ".agents/skills/holon_flow/scripts",
    ".agents/skills/post_pr_merge/scripts",
):
    path = ROOT / rel
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import check_flow_states  # noqa: E402
import post_merge_next  # noqa: E402
import run_holon_flow as rhf  # noqa: E402


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def _init_flow_worktree(worktree: Path, branch: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key, val in {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }.items():
        monkeypatch.setenv(key, val)
    worktree.mkdir(parents=True)
    _git(worktree, "init", "-q", "-b", "main")
    (worktree / "README.md").write_text("base\n")
    _git(worktree, "add", "README.md")
    _git(worktree, "commit", "-q", "-m", "init")
    _git(worktree, "checkout", "-q", "-b", branch)


def test_0654_resume_writes_running_state_with_live_pr_before_engine_exits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    worktree = tmp_path / "apps" / "target" / "flow-demo"
    branch = "I-1796900000-demo/P-1-X/E-1-X/_"
    _init_flow_worktree(worktree, branch, tmp_path, monkeypatch)
    cp = worktree / ".holon" / "flow" / "checkpoint-demo.json"
    cp.parent.mkdir(parents=True)
    cp.write_text(json.dumps({"completed_stages": ["intent", "plan", "execute"], "current_stage": "review"}))
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py"]}))

    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(
        "#!/usr/bin/env python3\n"
        "import json, sys\n"
        "if sys.argv[1:3] == ['pr', 'list']:\n"
        "    print(json.dumps([{'number': 96, 'headRefName': 'I-1796900000-demo/P-1-X/E-1-X/_', "
        "'title': 'demo', 'url': 'https://github.com/o/r/pull/96'}]))\n"
        "    sys.exit(0)\n"
        "sys.exit(1)\n"
    )
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv(rhf.LOG_DIR_ENV, str(tmp_path / "todo"))
    monkeypatch.setattr(rhf, "STATE_DIR", tmp_path / ".subagent")
    monkeypatch.setattr(rhf, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "_notify_outcome", lambda *a: None)
    monkeypatch.setattr(rhf, "host_kept_awake", lambda log, warn: contextlib.nullcontext())

    observed_during_run: list[dict[str, Any]] = []

    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        state_file = tmp_path / ".subagent" / "flow_demo_state.json"
        observed_during_run.append(json.loads(state_file.read_text(encoding="utf-8")))
        return 1, "Review interrupted"

    monkeypatch.setattr(rhf, "execute_flow_process", fake_engine)
    monkeypatch.setattr(
        sys,
        "argv",
        ["run_holon_flow.py", str(intent), "--target-worktree", str(worktree), "--checkpoint", str(cp)],
    )
    with pytest.raises(SystemExit) as caught:
        rhf.main()
    assert caught.value.code == 1
    assert len(observed_during_run) == 1
    running = observed_during_run[0]
    assert running["status"] == "running"
    assert running["pr_number"] == 96
    assert running["pr_url"] == "https://github.com/o/r/pull/96"
    assert running["pid"] == os.getpid()
    assert running["resuming"] is True
    assert running["stage_reached"] == "execute"
    assert running["start_time"]
    assert running["log_path"] == str(tmp_path / "todo" / "flow-demo.log")

    final = json.loads((tmp_path / ".subagent" / "flow_demo_state.json").read_text(encoding="utf-8"))
    assert final["status"] == "failed"
    assert final["pr_number"] == 96


def test_0654_check_flow_states_fails_when_pr_number_null_and_open_pr_exists(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    state_file = state_dir / "flow_coherence-bookkeeping-gate_state.json"
    state_file.write_text(json.dumps({"slug": "coherence-bookkeeping-gate", "status": "failed", "pr_number": None}))

    open_prs = {
        "Holon-Agentic-Coder/holon-coherence": [
            {
                "number": 96,
                "headRefName": "I-1796000000-coherence-bookkeeping-gate/P-1-X/E-1-X/_",
                "url": "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/96",
                "isDraft": False,
            }
        ]
    }
    assert check_flow_states.main(["--state-dir", str(state_dir)], fetcher=lambda repos: open_prs) == 1
    err = capsys.readouterr().err
    assert "flow_coherence-bookkeeping-gate_state.json" in err
    assert "pr_number is null" in err and "PR #96" in err

    state_file.write_text(json.dumps({"slug": "coherence-bookkeeping-gate", "status": "running", "pr_number": 96}))
    assert check_flow_states.main(["--state-dir", str(state_dir)], fetcher=lambda repos: open_prs) == 0
    assert "FLOW STATES OK" in capsys.readouterr().out


def test_0654_post_merge_next_never_recommends_merged_pr_despite_stale_bean_note(tmp_path: Path) -> None:
    beans_dir = tmp_path / ".beans"
    beans_dir.mkdir()
    (beans_dir / "proj-0650--stale-parked.md").write_text(
        "---\n"
        "# proj-0650\n"
        "title: \"Wire log rotation\"\n"
        "status: in-progress\n"
        "priority: high\n"
        "created_at: 2026-12-01T00:00:00Z\n"
        "updated_at: 2026-12-01T01:00:00Z\n"
        "---\n\n"
        "## Notes\n\n"
        "- parked 2026-12-01 on flow-coherence-wire-log-rotation (PR #101)\n"
    )
    (beans_dir / "proj-0651--unblocked-parked.md").write_text(
        "---\n"
        "# proj-0651\n"
        "title: \"Resume me\"\n"
        "status: in-progress\n"
        "priority: high\n"
        "created_at: 2026-12-01T00:00:00Z\n"
        "updated_at: 2026-12-01T01:00:00Z\n"
        "---\n\n"
        "## Notes\n\n"
        "- parked 2026-12-01\n"
    )
    (beans_dir / "proj-0652--running-container.md").write_text(
        "---\n"
        "# proj-0652\n"
        "title: \"Already running\"\n"
        "status: todo\n"
        "priority: critical\n"
        "created_at: 2026-12-01T00:00:00Z\n"
        "updated_at: 2026-12-01T01:00:00Z\n"
        "---\n"
    )
    (beans_dir / "proj-0653--ready-todo.md").write_text(
        "---\n"
        "# proj-0653\n"
        "title: \"Ready todo\"\n"
        "status: todo\n"
        "priority: medium\n"
        "created_at: 2026-12-01T00:00:00Z\n"
        "updated_at: 2026-12-01T01:00:00Z\n"
        "---\n"
    )

    todo = tmp_path / "todo"
    todo.mkdir()
    (todo / "intent-0650-coherence-wire-log-rotation.json").write_text(
        json.dumps({"slug": "coherence-wire-log-rotation"})
    )
    (todo / "intent-0651-resume-me.json").write_text(json.dumps({"slug": "resume-me"}))
    (todo / "intent-0652-active-slug.json").write_text(json.dumps({"slug": "active-slug"}))

    for slug, blocked_by in [
        ("coherence-wire-log-rotation", []),
        ("resume-me", [{"kind": "pull_request", "number": 101}]),
    ]:
        cp = tmp_path / "apps" / "holon-coherence" / f"flow-{slug}" / ".holon" / "flow" / f"checkpoint-{slug}.json"
        cp.parent.mkdir(parents=True)
        cp.write_text(json.dumps({"intent_slug": slug, "admission": {"state": "blocked", "blocked_by": blocked_by}}))

    merged = {
        "Holon-Agentic-Coder/holon-coherence": [
            {
                "number": 101,
                "headRefName": "I-1796000000-coherence-wire-log-rotation/P-1-X/E-1-X/_",
                "title": "Wire log rotation",
                "url": "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/101",
                "mergedAt": "2026-12-01T03:00:00Z",
            }
        ],
        "Holon-Agentic-Coder/holon-agentic-coder": [],
    }

    report = post_merge_next.build_recommendations(
        tmp_path,
        pr_fetcher=lambda repo, state: merged[repo] if state == "merged" else [],
        container_lister=lambda: ["holon-executor-active-slug"],
    )
    recommended_ids = [rec["bean_id"] for rec in report["recommendations"]]
    assert "0650" not in recommended_ids
    assert "0652" not in recommended_ids
    assert recommended_ids == ["0651", "0653"]
    assert [row["bean_id"] for row in report["skipped_merged"]] == ["0650"]
    assert all(rec["evidence"] for rec in report["recommendations"])
    formatted = post_merge_next.format_recommendations(report)
    assert "RESUME bean 0651" in formatted and "evidence:" in formatted
    assert "NEXT bean 0653" in formatted
    assert "SKIPPED (merged) bean 0650" in formatted
