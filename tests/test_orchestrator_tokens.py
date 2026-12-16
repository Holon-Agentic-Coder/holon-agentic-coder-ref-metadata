from __future__ import annotations

import json
import os
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import ecosystem_audit
import measure_agent_loop
import orchestrator_tokens
import pytest

SINCE = datetime(2026, 12, 13, 12, 0, 0, tzinfo=UTC)


def _write_transcript(brain_dir: Path, cid: str, rows: list[dict[str, Any]]) -> Path:
    log = brain_dir / cid / ".system_generated" / "logs" / "transcript.jsonl"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    return log


def _planner(ts: str, model: str, inp: int, cache: int, out: int) -> dict[str, Any]:
    return {
        "type": "PLANNER_RESPONSE",
        "created_at": ts,
        "model": model,
        "input_tokens": inp,
        "cache_read_tokens": cache,
        "output_tokens": out,
    }


def _subagent_msg(ts: str, sender: str, body: str) -> dict[str, Any]:
    return {
        "type": "SYSTEM_MESSAGE",
        "created_at": ts,
        "content": (
            "The following is a <SYSTEM_MESSAGE>\n\n"
            f"<SYSTEM_MESSAGE>\n[Message] timestamp={ts} sender={sender} priority=HIGH content={body}"
        ),
    }


def test_aggregates_tree_filters_window_and_splits_categories_and_models(tmp_path: Path) -> None:
    brain = tmp_path / "brain"
    _write_transcript(
        brain,
        "coord-1",
        [
            {"type": "USER_INPUT", "created_at": "2026-12-13T11:00:00Z", "content": "start"},
            _planner("2026-12-13T11:30:00Z", "gemini-4-hydrogen", 9999, 9999, 999),
            _planner("2026-12-13T12:10:00Z", "gemini-4-hydrogen", 1000, 5000, 100),
        ],
    )
    _write_transcript(
        brain,
        "poller-1",
        [
            _subagent_msg("2026-12-13T12:11:00Z", "coord-1", "You are the standing merge-queue watcher."),
            _planner("2026-12-13T12:12:00Z", "gemini-3.5-flash-lite", 200, 1000, 20),
        ],
    )
    _write_transcript(
        brain,
        "drafter-1",
        [
            _subagent_msg("2026-12-13T12:15:00Z", "coord-1", "You are the Drafter for Issue 0951."),
            _planner("2026-12-13T12:16:00Z", "gemini-4-hydrogen", 400, 2000, 40),
        ],
    )
    _write_transcript(
        brain,
        "worker-1",
        [
            _subagent_msg("2026-12-13T12:20:00Z", "coord-1", "Implement, test, and close issues 0951 and 0954."),
            _planner("2026-12-13T12:21:00Z", "gemini-4-neon", 500, 3000, 50),
        ],
    )
    _write_transcript(
        brain,
        "post-1",
        [
            _subagent_msg("2026-12-13T12:25:00Z", "coord-1", "Brief: post-merge\nPull request: #800"),
            _planner("2026-12-13T12:26:00Z", "gemini-4-flash", 300, 1500, 30),
        ],
    )
    _write_transcript(
        brain,
        "audit-1",
        [
            _subagent_msg("2026-12-13T12:30:00Z", "coord-1", "Brief: audit\nThis is a self-improvement audit."),
            _planner("2026-12-13T12:31:00Z", "gemini-4-flash", 600, 2500, 60),
        ],
    )
    _write_transcript(
        brain,
        "driver-1",
        [
            _subagent_msg("2026-12-13T12:35:00Z", "coord-1", "Brief: launch for issue 0945\nrun_holon_flow.py"),
            _planner("2026-12-13T12:36:00Z", "gemini-3.5-flash-lite", 100, 400, 10),
        ],
    )
    _write_transcript(
        brain,
        "grandchild-worker",
        [
            _subagent_msg("2026-12-13T12:40:00Z", "worker-1", "You are delivering a nested helper task."),
            _planner("2026-12-13T12:41:00Z", "gemini-4-neon", 150, 600, 15),
        ],
    )
    _write_transcript(
        brain,
        "stale-worker",
        [
            _subagent_msg("2026-12-13T10:00:00Z", "coord-1", "You are delivering an old task."),
            _planner("2026-12-13T10:05:00Z", "gemini-4-neon", 8000, 8000, 800),
        ],
    )

    with (brain / "coord-1" / ".system_generated" / "logs" / "transcript.jsonl").open("a", encoding="utf-8") as handle:
        handle.write("{not valid json\n")

    res = orchestrator_tokens.measure_orchestrator_tokens(
        brain_dir=brain,
        window_since=SINCE,
        merged_prs=2,
        root_conversation_id="coord-1",
    )
    assert res["status"] == "MEASURED"
    assert res["conversations"] == 8
    assert res["totals"] == {
        "input_tokens": 3250,
        "cache_read_tokens": 16000,
        "output_tokens": 325,
        "turns": 8,
    }
    assert res["orchestrator_tokens_per_merged_pr"] == {
        "input_tokens": 1625.0,
        "cache_read_tokens": 8000.0,
        "output_tokens": 162.5,
        "turns": 4.0,
    }
    assert res["by_category"]["coordinator"] == {
        "conversations": 1,
        "input_tokens": 1000,
        "cache_read_tokens": 5000,
        "output_tokens": 100,
        "turns": 1,
    }
    assert res["by_category"]["harness_workers"] == {
        "conversations": 2,
        "input_tokens": 650,
        "cache_read_tokens": 3600,
        "output_tokens": 65,
        "turns": 2,
    }
    for cat in orchestrator_tokens.CATEGORIES:
        assert res["by_category"][cat]["turns"] >= 1
    assert res["by_model"]["gemini-4-neon"]["turns"] == 2
    assert res["by_model"]["gemini-4-hydrogen"]["input_tokens"] == 1400


def test_worker_mentioning_watcher_or_audit_issue_stays_harness_worker(tmp_path: Path) -> None:
    brain = tmp_path / "brain"
    _write_transcript(
        brain,
        "worker-watcher-issue",
        [
            _subagent_msg(
                "2026-12-13T13:00:00Z",
                "coord-1",
                "You are delivering issue 0952 (0-LLM merge-queue-watcher and slot_keeper daemon).",
            ),
            _planner("2026-12-13T13:01:00Z", "gemini-4-neon", 100, 200, 10),
        ],
    )
    res = orchestrator_tokens.measure_orchestrator_tokens(brain_dir=brain, window_since=SINCE, merged_prs=1)
    assert res["by_category"]["harness_workers"]["conversations"] == 1
    assert res["by_category"]["pollers"]["conversations"] == 0


def test_missing_unreadable_and_zero_merged_prs_degrade_to_not_measured(tmp_path: Path) -> None:
    missing = orchestrator_tokens.measure_orchestrator_tokens(brain_dir=tmp_path / "absent", merged_prs=3)
    assert missing["status"] == "NOT_MEASURED"
    assert missing["orchestrator_tokens_per_merged_pr"] == "NOT_MEASURED"

    brain = tmp_path / "brain"
    _write_transcript(
        brain,
        "coord-1",
        [
            {"type": "USER_INPUT", "created_at": "2026-12-13T12:10:00Z", "content": "hi"},
            _planner("2026-12-13T12:11:00Z", "gemini-4-hydrogen", 500, 1000, 50),
        ],
    )
    zero_prs = orchestrator_tokens.measure_orchestrator_tokens(brain_dir=brain, window_since=SINCE, merged_prs=0)
    assert zero_prs["status"] == "NOT_MEASURED"
    assert zero_prs["orchestrator_tokens_per_merged_pr"] == "NOT_MEASURED"
    assert zero_prs["totals"]["turns"] == 1

    if os.geteuid() != 0:
        locked = tmp_path / "locked_brain"
        log = _write_transcript(
            locked,
            "c1",
            [{"type": "USER_INPUT", "created_at": "2026-12-13T12:10:00Z", "content": "hi"}],
        )
        log.chmod(0)
        try:
            unreadable = orchestrator_tokens.measure_orchestrator_tokens(brain_dir=locked, merged_prs=1)
            assert unreadable["status"] == "NOT_MEASURED"
            assert unreadable["orchestrator_tokens_per_merged_pr"] == "NOT_MEASURED"
        finally:
            log.chmod(0o644)


def test_wired_into_measure_agent_loop_and_ecosystem_audit(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    repo = tmp_path / "demo_repo"
    repo.mkdir()
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("def run() -> int:\n    return 1\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "init", "-b", "main"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)
    sha = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
    ).stdout.strip()

    absent_brain = tmp_path / "no-brain"
    loop_res = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha, brain_dir=absent_brain)
    assert loop_res["orchestrator_tokens"]["orchestrator_tokens_per_merged_pr"] == "NOT_MEASURED"
    assert "orchestrator_tokens_per_merged_pr" in loop_res["not_measured"]

    capsys.readouterr()
    rc = ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--brain-dir", str(absent_brain), "--json"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["orchestrator_tokens"]["orchestrator_tokens_per_merged_pr"] == "NOT_MEASURED"
    assert payload["repos"][0]["agent_loop"]["orchestrator_tokens"]["status"] == "NOT_MEASURED"
