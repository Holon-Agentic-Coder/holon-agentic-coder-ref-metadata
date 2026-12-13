import json
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Never

import pytest

SCRIPTS_FLOW = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
SCRIPTS_HARNESS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
for path in (SCRIPTS_FLOW, SCRIPTS_HARNESS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import batch_ledger  # noqa: E402
import combined_check  # noqa: E402
import flow_batch_readiness  # noqa: E402
import run_holon_flow as rhf  # noqa: E402

REPO = "Holon-Agentic-Coder/holon-agentic-coder"


def _pr(number: int, *, ready: bool = True, draft: bool = False) -> dict[str, Any]:
    return {
        "number": number,
        "url": f"https://github.com/{REPO}/pull/{number}",
        "state": "OPEN",
        "isDraft": draft,
        "baseRefName": "main",
        "headRefName": f"I-1-demo-{number}/P-2/E-3/_",
        "headRefOid": f"{number:08x}" + "a" * 32,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN",
        "reviews": [
            {
                "state": "COMMENTED",
                "author": {"login": "thomashan"},
                "commit": {"oid": "deadbeef"},
                "body": "**Ensemble Consensus Verdict**: `APPROVED`",
            }
        ]
        if ready
        else [],
        "files": [{"path": "plans/I-1/P-2_calibration.md"}],
        "statusCheckRollup": [{"name": "unit", "status": "COMPLETED", "conclusion": "SUCCESS"}],
    }


def _combined(green: bool, merged: tuple[int, ...] = (10, 11)) -> combined_check.CombinedResult:
    return combined_check.CombinedResult(
        green=green,
        base_sha="feedface12345678",
        merged=merged,
        reason="combined suites green" if green else "adding PR #11 turns the combined suites red",
        breaking_pr=None if green else 11,
    )


def test_two_ready_prs_append_batch_ready_row_and_quote_verdict(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    worktree = tmp_path / "flow-demo"
    seen_worktrees: list[Path] = []

    def fake_combine(
        target_dir: Path, candidates: Sequence[combined_check.Candidate], commands: dict[str, str]
    ) -> combined_check.CombinedResult:
        seen_worktrees.append(target_dir)
        return _combined(True, tuple(c.number for c in candidates))

    logs: list[str] = []
    result = flow_batch_readiness.record_batch_readiness(
        worktree,
        10,
        repo=REPO,
        fetcher=lambda r, n: _pr(n),
        list_open_prs=lambda r: [_pr(10), _pr(11), _pr(12, draft=True), _pr(13, ready=False)],
        combine=fake_combine,
        ci_state=lambda r, s: "green",
        ledger=ledger,
        log=logs.append,
    )

    assert result["status"] == "ready"
    assert result["ready_prs"] == [10, 11]
    assert result["verdict_line"].startswith("BATCH READY: #10 #11")
    assert seen_worktrees == [worktree]
    rows = batch_ledger.rows(ledger)
    assert len(rows) == 1
    assert rows[0]["verdict"] == "ready"
    assert [p["number"] for p in rows[0]["prs"]] == [10, 11]
    assert any("BATCH READY: #10 #11" in line for line in logs)


def test_single_ready_pr_skips_batch_check_and_logs_skipped(tmp_path: Path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    logs: list[str] = []

    def forbid_combine(*args: object, **kwargs: object) -> Never:
        raise AssertionError("combine must not run when only one PR is ready")

    result = flow_batch_readiness.record_batch_readiness(
        tmp_path / "flow-demo",
        10,
        repo=REPO,
        fetcher=lambda r, n: _pr(n),
        list_open_prs=lambda r: [_pr(10), _pr(11, ready=False), _pr(12, draft=True)],
        combine=forbid_combine,
        ledger=ledger,
        log=logs.append,
    )

    assert result["status"] == "skipped"
    assert result["verdict_line"] is None
    assert not ledger.exists()
    assert any("skipped" in line.lower() for line in logs)


def test_failing_combined_check_writes_not_ready_row_and_non_ready_report(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g"}), encoding="utf-8")
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    chk = worktree / ".holon/flow/checkpoint-demo.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"completed_stages": ["intent", "plan", "execute", "review", "calibrate"]}))

    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **k: (0, "Review consensus: APPROVED\n"))
    monkeypatch.setattr(
        rhf,
        "verify_pr_and_calibration",
        lambda *a, **k: {
            "ok": True,
            "problems": [],
            "pr": _pr(10),
            "calibration": ["plans/I-1/P-2_calibration.md"],
            "mergeable": "MERGEABLE",
            "merge_state": "CLEAN",
        },
    )
    monkeypatch.setattr(
        rhf,
        "record_batch_readiness",
        lambda wt, pr_num, log=print: flow_batch_readiness.record_batch_readiness(
            wt,
            pr_num,
            repo=REPO,
            fetcher=lambda r, n: _pr(n),
            list_open_prs=lambda r: [_pr(10), _pr(11)],
            combine=lambda *a: _combined(False),
            ci_state=lambda r, s: "green",
            ledger=ledger,
            log=log,
        ),
    )

    outcome: dict[str, Any] = {}
    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", outcome=outcome)
    assert code == 0
    rows = batch_ledger.rows(ledger)
    assert len(rows) == 1
    assert rows[0]["verdict"] == "not-ready"

    state = rhf.build_flow_state("demo", code, outcome, worktree)
    assert state["batch_readiness_status"] == "not_ready"
    assert state["batch_readiness_verdict"].startswith("batch not ready:")
    assert state["batch_readiness_prs"] == [10, 11]
    assert state["next_action"].startswith("batch not ready:")
