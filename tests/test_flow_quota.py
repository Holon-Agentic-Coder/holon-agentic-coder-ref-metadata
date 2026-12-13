import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import flow_quota  # noqa: E402
import run_holon_flow as rhf  # noqa: E402


def _intent(tmp_path: Path, slug: str = "demo") -> Path:
    path = tmp_path / "intent.json"
    path.write_text(json.dumps({"slug": slug, "goal": "g", "scope": ["src/a.py (new)"]}), encoding="utf-8")
    return path


def _stub_common(monkeypatch: pytest.MonkeyPatch, worktree: Path) -> list[str]:
    calls: list[str] = []
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})

    def fake_resolve(target: Path, slug: str, dry_run: bool = False) -> Path:
        calls.append("worktree")
        return worktree

    def fake_exec(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append("exec")
        return 0, ""

    monkeypatch.setattr(rhf, "resolve_flow_worktree", fake_resolve)
    monkeypatch.setattr(rhf, "execute_flow_process", fake_exec)
    return calls


def test_probe_quota_exhausted_refuses_before_worktree_with_reset_time(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    worktree = tmp_path / "flow-demo"
    calls = _stub_common(monkeypatch, worktree)
    reset_at = datetime(2026, 12, 13, 10, 28, tzinfo=UTC)
    now = datetime(2026, 12, 8, 12, 48, tzinfo=UTC)

    def fake_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
        return flow_quota.ProbeOutcome("quota_exhausted", "RESOURCE_EXHAUSTED", reset_at=reset_at, account_wide=True)

    monkeypatch.setattr(
        rhf,
        "quota_probe_refusal",
        lambda agent, model, **kw: flow_quota.quota_probe_refusal(
            agent, model, probe=fake_probe, home=tmp_path, now=now, **kw
        ),
    )

    code = rhf.run_flow(_intent(tmp_path), tmp_path / "main", "antigravity-agent", "gemini-4-neon")
    assert code == 2
    assert calls == []
    assert not worktree.exists()
    assert "2026-12-13T10:28:00Z" in capsys.readouterr().err


def test_quota_park_writes_marker_honoured_before_reset_and_probed_after_reset(tmp_path: Path) -> None:
    t0 = datetime(2026, 12, 8, 12, 48, tzinfo=UTC)
    reset_at = datetime(2026, 12, 8, 18, 0, tzinfo=UTC)
    written = flow_quota.record_quota_marker(
        "antigravity-agent",
        "gemini-4-neon",
        reset_at=reset_at,
        account_wide=True,
        excerpt="Individual quota reached",
        home=tmp_path,
        now=t0,
    )
    assert written is not None and written.is_file()

    probe_calls: list[tuple[str, str]] = []

    def ok_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
        probe_calls.append((agent, model))
        return flow_quota.ProbeOutcome("ok")

    before_reset = flow_quota.quota_probe_refusal(
        "antigravity-agent",
        "gemini-4-argon",
        probe=ok_probe,
        home=tmp_path,
        now=t0 + timedelta(hours=1),
    )
    assert before_reset is not None
    assert "active quota marker" in before_reset
    assert "2026-12-08T18:00:00Z" in before_reset
    assert probe_calls == []

    after_reset = flow_quota.quota_probe_refusal(
        "antigravity-agent",
        "gemini-4-argon",
        probe=ok_probe,
        home=tmp_path,
        now=reset_at + timedelta(minutes=2),
    )
    assert after_reset is None
    assert probe_calls == [("antigravity-agent", "gemini-4-argon")]
    assert not written.exists()


def test_spend_limit_without_reset_writes_model_marker_for_that_model_only(tmp_path: Path) -> None:
    t0 = datetime(2026, 12, 9, 2, 9, tzinfo=UTC)
    flow_quota.record_quota_marker(
        "claude-agent",
        "claude-fable-5-2",
        reset_at=None,
        account_wide=False,
        excerpt="You've hit your monthly spend limit.",
        home=tmp_path,
        now=t0,
    )
    probes: list[str] = []

    def ok_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
        probes.append(model)
        return flow_quota.ProbeOutcome("ok")

    refused = flow_quota.quota_probe_refusal(
        "claude-agent", "claude-fable-5-2", probe=ok_probe, home=tmp_path, now=t0 + timedelta(minutes=10)
    )
    assert refused is not None and probes == []

    allowed = flow_quota.quota_probe_refusal(
        "claude-agent", "claude-opus-5-5", probe=ok_probe, home=tmp_path, now=t0 + timedelta(minutes=10)
    )
    assert allowed is None and probes == ["claude-opus-5-5"]


def test_non_quota_and_dry_run_flows_skip_quota_probe(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []

    def fail_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
        called.append(agent)
        raise AssertionError("probe must not run")

    assert (
        flow_quota.quota_probe_refusal(
            "pi-agent", "local", probe=fail_probe, home=tmp_path, env={"HOLON_LOCAL_LLM": "1"}
        )
        is None
    )
    assert (
        flow_quota.quota_probe_refusal("antigravity-agent", "gemini-4-neon", from_stage="calibrate", probe=fail_probe)
        is None
    )

    worktree = tmp_path / "flow-demo"
    _stub_common(monkeypatch, worktree)
    monkeypatch.setattr(
        rhf,
        "quota_probe_refusal",
        lambda *a, **k: pytest.fail("dry-run must not run quota probe"),
    )
    assert rhf.run_flow(_intent(tmp_path), worktree, "antigravity-agent", "gemini-4-neon", dry_run=True) == 0
    assert called == []


def test_limit_wait_beyond_bound_exits_without_sleeping_and_writes_marker(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    worktree = tmp_path / "flow-demo"
    (worktree / ".git").mkdir(parents=True)
    waits: list[datetime] = []

    monkeypatch.setenv("HOLON_LIMIT_WAIT_MAX_SECONDS", "3600")
    monkeypatch.setattr(rhf, "launch_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "wait_for_limit_reset", lambda reset, slug: waits.append(reset))
    monkeypatch.setattr(
        rhf,
        "execute_flow_process",
        lambda cmd, **k: (1, "RESOURCE_EXHAUSTED (code 429): Individual quota reached. Resets in 117h0m0s."),
    )

    code = rhf.run_flow(_intent(tmp_path), worktree, "antigravity-agent", "gemini-4-neon")
    assert code == flow_quota.LIMIT_WAIT_EXCEEDED_EXIT_CODE
    assert waits == []
    assert "maintainer runner decision needed" in capsys.readouterr().err
    marker = flow_quota.read_active_quota_marker("antigravity-agent", "gemini-4-neon")
    assert marker is not None and marker["scope"] == "account"


def test_parse_limit_reset_scans_only_tail_and_picks_last_match() -> None:
    stale_head = "intent prose: resets 1am (UTC)\n" + "\n".join("log line" for _ in range(250))
    assert rhf.parse_limit_reset(stale_head) is None

    two_in_tail = "earlier resets 1am (UTC)\nlatest error: resets 10:15pm (UTC)\n"
    parsed = rhf.parse_limit_reset(two_in_tail)
    assert parsed is not None
    assert (parsed.hour, parsed.minute, str(parsed.tzinfo)) == (22, 15, "UTC")

    iso_tail = "code -1 (quota (resets 2026-12-13T10:28Z)): account-wide\n"
    iso_parsed = rhf.parse_limit_reset(iso_tail)
    assert iso_parsed == datetime(2026, 12, 13, 10, 28, tzinfo=UTC)
