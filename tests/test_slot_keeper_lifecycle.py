from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import issue_ref
import pytest
import slot_keeper
import slot_keeper_lifecycle
import slot_keeper_queue
from github_issue_fakes import fake_issue_states

NOW = datetime(2026, 12, 13, 22, 30, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def offline_github_issues(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_issue_states(monkeypatch, {})


@pytest.fixture(autouse=True)
def stub_model_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(slot_keeper_queue.flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)


class FakeRunner:
    def __init__(self, handler: Any) -> None:
        self.handler = handler
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str], cwd: Path) -> tuple[int, str, str]:
        cmd = list(argv)
        self.calls.append(cmd)
        return self.handler(cmd, cwd)


def _write_intent(root: Path, issue: str, slug: str, scope: list[str]) -> str:
    rel = f"todo/intent-{issue_ref.issue_key(issue)}-{slug}.json"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"slug": slug, "scope": scope}) + "\n", encoding="utf-8")
    return rel


def _write_flow_state(root: Path, slug: str, payload: dict[str, Any]) -> Path:
    path = root / ".subagent" / f"flow_{slug}_state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def _env(
    root: Path, runner: FakeRunner, *, cap: int = 3, live: list[str] | None = None
) -> tuple[slot_keeper.Environment, list[list[str]]]:
    launches: list[list[str]] = []
    env = slot_keeper.Environment(
        root=root,
        process_lines=lambda: live or [],
        open_pr_files=dict,
        launch=lambda argv, _cwd, _log: launches.append(argv),
        now=lambda: NOW,
        cap=cap,
        open_pr_heads=dict,
        merged_pr_heads=dict,
        run_command=runner,
    )
    return env, launches


def test_completed_exit_runs_readiness_stamps_issue_and_refills_slot_at_cap_3(tmp_path: Path) -> None:
    done_intent = _write_intent(tmp_path, "holon-agentic-coder#950", "done-flow", ["src/done.py"])
    live1 = _write_intent(tmp_path, "holon-agentic-coder#951", "live-one", ["src/l1.py"])
    live2 = _write_intent(tmp_path, "holon-agentic-coder#952", "live-two", ["src/l2.py"])
    next1 = _write_intent(tmp_path, "holon-agentic-coder#953", "next-one", ["src/n1.py"])
    next2 = _write_intent(tmp_path, "holon-agentic-coder#954", "next-two", ["src/n2.py"])

    state_path = _write_flow_state(
        tmp_path,
        "done-flow",
        {
            "slug": "done-flow",
            "status": "completed",
            "exit_code": 0,
            "pid": 1111,
            "pr_number": 805,
            "pr_url": "https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/805",
            "intent_path": done_intent,
        },
    )
    queue_path = tmp_path / "todo" / "slot-queue.json"
    log_path = tmp_path / "todo" / "slot-keeper.log"
    slot_keeper.write_queue(
        queue_path,
        [
            slot_keeper.Entry(issue="holon-agentic-coder#953", intent_path=next1),
            slot_keeper.Entry(issue="holon-agentic-coder#954", intent_path=next2),
        ],
    )

    def handle(cmd: list[str], _cwd: Path) -> tuple[int, str, str]:
        joined = " ".join(cmd)
        if "pr_readiness.py" in joined and "--record" in joined:
            return 0, json.dumps({"ready": True, "head_sha": "abc123456789"}), ""
        if "gh pr view" in joined:
            payload = {
                "number": 805,
                "state": "OPEN",
                "isDraft": False,
                "headRefOid": "abc123456789",
                "comments": [],
            }
            return 0, json.dumps(payload), ""
        return 0, "", ""

    runner = FakeRunner(handle)
    live = [
        f"python .agents/skills/holon_flow/scripts/run_holon_flow.py {live1} --issue holon-agentic-coder#951",
        f"python .agents/skills/holon_flow/scripts/run_holon_flow.py {live2} --issue holon-agentic-coder#952",
    ]
    env, launches = _env(tmp_path, runner, cap=3, live=live)

    result = slot_keeper.pass_once(env, queue_path, log_path)
    assert result.launched == ["holon-agentic-coder#953"]
    assert result.held == [("holon-agentic-coder#954", "cap")]
    assert len(launches) == 1

    cmds = [" ".join(c) for c in runner.calls]
    assert any("pr_readiness.py 805 --repo Holon-Agentic-Coder/holon-agentic-coder --record --json" in c for c in cmds)
    assert any("pr_readiness.py 805 --repo Holon-Agentic-Coder/holon-agentic-coder --all-ready" in c for c in cmds)
    assert any("gh issue comment 950" in c and "PR #805" in c for c in cmds)
    assert not any("gh pr comment" in c for c in cmds)

    saved_state = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved_state["lifecycle_outcome"] == "completed"
    assert saved_state["lifecycle_pid"] == 1111

    runner.calls.clear()
    slot_keeper.pass_once(env, queue_path, log_path)
    assert runner.calls == []


def test_halted_exit_reverts_open_pr_to_draft_posts_on_hold_stamps_and_backfills(tmp_path: Path) -> None:
    halted_intent = _write_intent(tmp_path, "holon-agentic-coder#960", "halted-flow", ["src/halted.py"])
    queued_intent = _write_intent(tmp_path, "holon-agentic-coder#961", "queued-flow", ["src/queued.py"])
    _write_flow_state(
        tmp_path,
        "halted-flow",
        {
            "slug": "halted-flow",
            "status": "failed",
            "exit_code": 1,
            "pid": 2222,
            "pr_number": 190,
            "pr_url": "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/190",
            "intent_path": halted_intent,
            "problems": ["Stage 4 resolver tests failed"],
        },
    )
    queue_path = tmp_path / "todo" / "slot-queue.json"
    log_path = tmp_path / "todo" / "slot-keeper.log"
    slot_keeper.write_queue(queue_path, [slot_keeper.Entry(issue="holon-agentic-coder#961", intent_path=queued_intent)])

    def handle(cmd: list[str], _cwd: Path) -> tuple[int, str, str]:
        if cmd[:3] == ["gh", "pr", "view"]:
            return (
                0,
                json.dumps(
                    {
                        "number": 190,
                        "state": "OPEN",
                        "isDraft": False,
                        "headRefOid": "cafebabe9999",
                        "comments": [],
                    }
                ),
                "",
            )
        return 0, "", ""

    runner = FakeRunner(handle)
    env, launches = _env(tmp_path, runner, cap=8)

    result = slot_keeper.pass_once(env, queue_path, log_path)
    assert result.launched == ["holon-agentic-coder#961"]
    assert len(launches) == 1

    cmds = [" ".join(c) for c in runner.calls]
    assert any("gh pr ready --undo 190 --repo Holon-Agentic-Coder/holon-coherence" in c for c in cmds)
    comment_cmd = next(c for c in runner.calls if c[:3] == ["gh", "pr", "comment"])
    body = comment_cmd[comment_cmd.index("--body") + 1]
    assert "On Hold" in body
    assert "Stage 4 resolver tests failed" in body
    assert "<!-- holon-pr-on-hold:flow-halted -->" in body
    assert any("gh issue comment 960" in c and "PR #190 on hold" in c for c in cmds)


def test_completed_exit_posts_superseding_ready_comment_naming_head_sha_when_on_hold_present(tmp_path: Path) -> None:
    intent = _write_intent(tmp_path, "holon-agentic-coder#970", "resumed-flow", ["src/r.py"])
    _write_flow_state(
        tmp_path,
        "resumed-flow",
        {
            "slug": "resumed-flow",
            "status": "completed",
            "exit_code": 0,
            "pid": 3333,
            "pr_number": 820,
            "pr_url": "https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/820",
            "intent_path": intent,
            "lifecycle_handled_at": "2026-12-13T21:00:00Z",
            "lifecycle_pid": 2222,
            "lifecycle_outcome": "halted",
        },
    )

    def handle(cmd: list[str], _cwd: Path) -> tuple[int, str, str]:
        joined = " ".join(cmd)
        if "pr_readiness.py" in joined and "--record" in joined:
            return 0, json.dumps({"ready": True, "head_sha": "deadbeef123456"}), ""
        if cmd[:3] == ["gh", "pr", "view"]:
            return (
                0,
                json.dumps(
                    {
                        "number": 820,
                        "state": "OPEN",
                        "isDraft": False,
                        "headRefOid": "deadbeef123456",
                        "comments": [
                            {"body": "**On Hold (Holon Flow Halted)**\n\n<!-- holon-pr-on-hold:flow-halted -->"}
                        ],
                    }
                ),
                "",
            )
        return 0, "", ""

    runner = FakeRunner(handle)
    env, _ = _env(tmp_path, runner, cap=8)
    actions = slot_keeper_lifecycle.process_exited_flows(env)
    assert len(actions) == 1
    assert actions[0].posted_ready_to_merge is True
    comment_cmd = next(c for c in runner.calls if c[:3] == ["gh", "pr", "comment"])
    body = comment_cmd[comment_cmd.index("--body") + 1]
    assert "Ready to merge:" in body
    assert "deadbee" in body
    assert "supersedes the earlier on-hold comment" in body


def test_parked_flows_are_not_handled_as_halted_exits(tmp_path: Path) -> None:
    intent = _write_intent(tmp_path, "holon-agentic-coder#980", "parked-flow", ["src/p.py"])
    _write_flow_state(
        tmp_path,
        "parked-flow",
        {
            "slug": "parked-flow",
            "status": "parked",
            "exit_code": 1,
            "pid": 4444,
            "pr_number": 830,
            "intent_path": intent,
        },
    )
    runner = FakeRunner(lambda _cmd, _cwd: (0, "", ""))
    env, _ = _env(tmp_path, runner, cap=3)
    assert slot_keeper_lifecycle.process_exited_flows(env) == []
    assert runner.calls == []
