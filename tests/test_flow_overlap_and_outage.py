import json
from collections.abc import Iterator
from pathlib import Path

import flow_outage
import pytest
import run_holon_flow as rhf

OVERLAP_PR_REFUSAL = (
    "[2026-11-26T05:06:00Z] Stage 3 refused: the touch set overlaps pull request #315 "
    "(branch I-1-other/P-2/_) on flow/a.py, flow/b.py; finish or merge that flow first, "
    "or rerun with --allow-overlap.\n"
)
LOCAL_OVERLAP_REFUSAL = (
    "[2026-11-26T03:02:00Z] Stage 3 refused: the touch set overlaps local flow on branch "
    "I-1-ledger/P-2/_ (worktree /tmp/flow-ledger) on .github/workflows/README.md; "
    "finish or merge that flow first, or rerun with --allow-overlap.\n"
)
OUTAGE_GIVE_UP_OUTPUT = (
    "Pre-flight probe for claude-agent / claude-opus-5-5 returned UNKNOWN.\n"
    "Connectivity outage lasted 1h 0m 0s; gave up after 60 minutes of waiting.\n"
    "Aborting before any branch, checkpoint or ledger write. Use --skip-preflight to bypass this check.\n"
)


def _setup_flow(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> tuple[Path, Path]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["flow/a.py"]}), encoding="utf-8")
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    (worktree / "flow").mkdir(parents=True)
    (worktree / "flow" / "a.py").write_text("x = 1\n", encoding="utf-8")
    chk = worktree / ".holon" / "flow" / "checkpoint-demo.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"completed_stages": ["intent", "plan"], "current_stage": "execute"}), encoding="utf-8")
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    return intent, worktree


def test_0487_wait_for_overlapping_prs_logs_every_poll_state(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    states: dict[int, Iterator[str | None]] = {
        315: iter(["OPEN", None, "MERGED"]),
        316: iter(["OPEN", "CLOSED", "CLOSED"]),
    }
    sleeps: list[float] = []
    monkeypatch.setattr(rhf, "pr_state", lambda num, _wt: next(states[num]))
    monkeypatch.setattr(rhf.time, "sleep", sleeps.append)

    rhf.wait_for_overlapping_prs([315, 316], tmp_path, poll_seconds=5)
    out = capsys.readouterr().out
    assert "Waiting for overlapping pull request(s) #315, #316" in out
    assert "Overlapping pull request #315 is still open." in out
    assert "Overlapping pull request #316 is still open." in out
    assert "Could not read the state of pull request #315; will poll again." in out
    assert "Overlapping pull request #316 is closed." in out
    assert "Overlapping pull request #315 is merged." in out
    assert sleeps == [5, 5]


def test_0487_overlap_wait_logs_blockers_and_files_and_0480_skips_model_probe_under_1h(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent, worktree = _setup_flow(monkeypatch, tmp_path)
    runs = iter([(1, OVERLAP_PR_REFUSAL), (0, "")])
    cmds: list[list[str]] = []
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **k: cmds.append(cmd) or next(runs))
    states = iter(["OPEN", "MERGED"])
    monkeypatch.setattr(rhf, "pr_state", lambda _num, _wt: next(states))
    monkeypatch.setattr(rhf.time, "sleep", lambda _s: None)
    clock_ticks = iter([100.0, 400.0])
    monkeypatch.setattr(rhf.time, "monotonic", lambda: next(clock_ticks, 400.0))

    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", overlap_poll_seconds=3)
    out = capsys.readouterr().out
    assert code == 0
    assert len(cmds) == 2
    assert "--skip-preflight" not in cmds[0]
    assert "--skip-preflight" in cmds[1]
    assert "Stage 3 overlap refusal recorded: blockers=[#315], files=[flow/a.py, flow/b.py]" in out
    assert "Overlapping pull request #315 is still open." in out
    assert "Overlapping pull request #315 is merged." in out
    assert "Overlap cleared; resuming Stage 3 (admission is checked again)." in out


def test_0476_local_flow_overlap_does_not_log_overlap_cleared(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent, worktree = _setup_flow(monkeypatch, tmp_path)
    runs = iter([(1, LOCAL_OVERLAP_REFUSAL), (0, "")])
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **k: next(runs))
    monkeypatch.setattr(rhf.time, "sleep", lambda _s: None)

    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", overlap_poll_seconds=3)
    out = capsys.readouterr().out
    assert code == 0
    assert "Overlap cleared" not in out
    assert "Re-checking local-flow Stage 3 admission..." in out
    assert "files=[.github/workflows/README.md]" in out


def test_0480_preflight_network_retry_recovers_before_failing(tmp_path: Path) -> None:
    attempts = 0
    pauses: list[float] = []
    warnings: list[str] = []

    def flaky() -> str | None:
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            return "Refusing to start: could not read repo main CI (ssh: Could not resolve host api.github.com)."
        return None

    err, outage = flow_outage.retry_preflight_check(
        flaky,
        label="preflight:base-ci",
        warn=warnings.append,
        sleep=pauses.append,
        delays=(5.0, 15.0, 45.0),
    )
    assert err is None and outage is False
    assert attempts == 3 and pauses == [5.0, 15.0] and len(warnings) == 2


def test_0480_preflight_outage_give_up_exits_with_distinct_code_and_timestamp(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent, worktree = _setup_flow(monkeypatch, tmp_path)
    monkeypatch.setattr(rhf, "execute_flow_process", lambda cmd, **k: (1, OUTAGE_GIVE_UP_OUTPUT))
    outcome: dict[str, object] = {"intent": str(intent)}

    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", outcome=outcome)
    err = capsys.readouterr().err
    assert code == flow_outage.OUTAGE_RETRY_EXIT_CODE
    assert "relaunch" in err.lower()
    assert "T" in err and "Z]" in err
    state = rhf.build_flow_state("demo", code, outcome, worktree)
    assert state["status"] == "parked_outage"
    assert "relaunch from checkpoint later" in state["next_action"]
    assert state["worktree"] == str(worktree)
    assert state["intent_path"] == str(intent)


def test_0480_preflight_base_ci_persistent_outage_exits_with_outage_code(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent, worktree = _setup_flow(monkeypatch, tmp_path)
    monkeypatch.setattr(flow_outage, "PREFLIGHT_NETWORK_RETRY_DELAYS", (1.0, 2.0))
    monkeypatch.setattr(flow_outage.time, "sleep", lambda _s: None)
    monkeypatch.setattr(
        rhf,
        "base_ci_refusal",
        lambda *a, **k: "Refusing to start: could not read repo main CI (ENOTFOUND api.github.com).",
    )
    code = rhf.run_flow(intent, worktree, "claude-agent", "claude-opus-5-5", repairs_base="repo#1")
    err = capsys.readouterr().err
    assert code == flow_outage.OUTAGE_RETRY_EXIT_CODE
    assert "relaunch from checkpoint later" in err
