import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import flow_gates
import flow_quota
import pytest
import run_holon_flow


@pytest.fixture
def maintainer_home(tmp_path: Path) -> Path:
    token_file = tmp_path / flow_gates.AUTH_TOKEN_FILE
    token_file.parent.mkdir(parents=True)
    token_file.write_text("maintainer-secret\n")
    return tmp_path


def write_intent(tmp_path: Path, **fields: object) -> Path:
    import json

    path = tmp_path / "intent.json"
    path.write_text(json.dumps({"slug": "demo", "goal": "g", **fields}))
    return path


def test_skip_review_is_refused_even_with_authorisation(maintainer_home: Path) -> None:
    environ = {flow_gates.AUTH_ENV: "maintainer-secret"}
    refusal = flow_gates.forbidden_flag_refusal({"skip_review": True}, environ, maintainer_home)
    assert refusal is not None
    assert "never allowed" in refusal


@pytest.mark.parametrize("flag", ["skip_preflight", "allow_overlap"])
def test_maintainer_flags_are_refused_without_authorisation(flag: str, maintainer_home: Path) -> None:
    assert flow_gates.forbidden_flag_refusal({flag: True}, {}, maintainer_home)
    assert flow_gates.forbidden_flag_refusal({flag: True}, {flow_gates.AUTH_ENV: "guess"}, maintainer_home)


@pytest.mark.parametrize("flag", ["skip_preflight", "allow_overlap"])
def test_maintainer_flags_pass_with_the_matching_token(flag: str, maintainer_home: Path) -> None:
    environ = {flow_gates.AUTH_ENV: "maintainer-secret"}
    assert flow_gates.forbidden_flag_refusal({flag: True}, environ, maintainer_home) is None


def test_env_value_without_a_token_file_is_not_authorisation(tmp_path: Path) -> None:
    assert not flow_gates.maintainer_authorised({flow_gates.AUTH_ENV: "x"}, tmp_path)


def test_no_flags_means_no_refusal(tmp_path: Path) -> None:
    assert flow_gates.forbidden_flag_refusal({}, {}, tmp_path) is None


def test_budget_scope_without_the_field_is_refused() -> None:
    intent = {"scope": ["holon-config/hygiene/module_budgets.json"]}
    refusal = flow_gates.budget_change_refusal(intent)
    assert refusal is not None
    assert "module_budget_change" in refusal
    assert flow_gates.budget_change_refusal({**intent, "module_budget_change": " "})


def test_budget_scope_with_the_field_and_other_scopes_pass() -> None:
    scope = ["holon-config/hygiene/module_budgets.json"]
    assert flow_gates.budget_change_refusal({"scope": scope, "module_budget_change": "quote"}) is None
    assert flow_gates.budget_change_refusal({"scope": ["a.py"]}) is None


def test_the_filename_0380_no_longer_injects_the_field(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import json

    seen: list[tuple[object, ...]] = []

    def fake_engine(*args: object, **kwargs: object) -> tuple[int, str]:
        seen.append(args)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)
    path = tmp_path / "intent-0380-x.json"
    path.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["holon-config/hygiene/module_budgets.json"]}))
    assert run_holon_flow.run_flow(path, tmp_path, "claude-agent", "m", dry_run=True) == 2
    assert not seen
    assert not list(tmp_path.glob("intent-modified-*"))


def test_run_flow_refuses_skip_review_before_any_work(tmp_path: Path) -> None:
    path = write_intent(tmp_path)
    assert run_holon_flow.run_flow(path, tmp_path, "claude-agent", "m", skip_review=True, dry_run=True) == 2


def test_run_flow_refuses_allow_overlap_without_authorisation(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(flow_gates.AUTH_ENV, raising=False)
    path = write_intent(tmp_path)
    assert run_holon_flow.run_flow(path, tmp_path, "claude-agent", "m", allow_overlap=True, dry_run=True) == 2


def test_the_command_line_refuses_skip_review(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    path = write_intent(tmp_path)
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", str(path), "--skip-review", "--dry-run"])
    with pytest.raises(SystemExit) as caught:
        run_holon_flow.main()
    assert caught.value.code == 2


def test_0671_non_default_runner_refused_when_antigravity_probe_passes(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    probed: list[tuple[str, str]] = []

    def ok_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
        probed.append((agent, model))
        return flow_quota.ProbeOutcome("ok")

    refusal = flow_gates.non_default_runner_refusal("claude-agent", environ={}, home=tmp_path, env={}, probe=ok_probe)
    assert refusal is not None
    assert "claude-agent" in refusal and "antigravity-agent" in refusal and "gemini-4-neon" in refusal
    assert probed == [("antigravity-agent", "gemini-4-neon")]

    intent = write_intent(tmp_path, scope=["src/a.py"])
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(
        run_holon_flow,
        "non_default_runner_refusal",
        lambda agent, **kw: flow_gates.non_default_runner_refusal(
            agent, environ={}, home=tmp_path, env={}, probe=ok_probe
        ),
    )
    launched: list[object] = []

    def fake_engine(*a: object, **k: object) -> tuple[int, str]:
        launched.append(a)
        return (0, "")

    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)
    code = run_holon_flow.run_flow(intent, tmp_path, "claude-agent", "claude-opus-5-5")
    assert code == 2 and launched == []
    assert "antigravity-agent" in capsys.readouterr().err


def test_0671_non_default_runner_allowed_with_auth_or_exhausted_cooldown(tmp_path: Path, maintainer_home: Path) -> None:
    def fail_if_probed(agent: str, model: str) -> flow_quota.ProbeOutcome:
        raise AssertionError(f"probe should not run for {agent}/{model}")

    assert (
        flow_gates.non_default_runner_refusal(
            "antigravity-agent", environ={}, home=tmp_path, env={}, probe=fail_if_probed
        )
        is None
    )
    assert (
        flow_gates.non_default_runner_refusal(
            "claude-agent",
            environ={flow_gates.AUTH_ENV: "maintainer-secret"},
            home=maintainer_home,
            env={},
            probe=fail_if_probed,
        )
        is None
    )

    now = datetime(2026, 12, 13, 12, 0, tzinfo=UTC)
    flow_quota.record_quota_marker(
        "antigravity-agent",
        "gemini-4-neon",
        reset_at=now + timedelta(hours=2),
        account_wide=True,
        home=tmp_path,
        now=now,
    )
    assert (
        flow_gates.non_default_runner_refusal(
            "claude-agent", environ={}, home=tmp_path, env={}, probe=fail_if_probed, now=now + timedelta(minutes=5)
        )
        is None
    )

    fresh_home = tmp_path / "fresh"
    fresh_home.mkdir()
    assert (
        flow_gates.non_default_runner_refusal(
            "claude-agent",
            environ={},
            home=fresh_home,
            env={},
            probe=lambda a, m: flow_quota.ProbeOutcome("quota_exhausted", "RESOURCE_EXHAUSTED", account_wide=True),
            now=now,
        )
        is None
    )
    assert (
        flow_quota.read_active_quota_marker("antigravity-agent", "gemini-4-neon", home=fresh_home, now=now) is not None
    )


def test_0671_run_preflight_probe_invokes_holon_python_and_parses_status(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_holon = tmp_path / "holon"
    fake_holon.write_text(f"#!{sys.executable}\n")
    monkeypatch.setattr(flow_gates.shutil, "which", lambda name: str(fake_holon) if name == "holon" else None)

    seen_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], **_kw: object) -> object:
        seen_cmds.append(cmd)

        class Proc:
            returncode = 0
            stdout = json.dumps({"status": "ok", "hint": "", "output_excerpt": "OK"})
            stderr = ""

        return Proc()

    monkeypatch.setattr(flow_gates.subprocess, "run", fake_run)
    outcome = flow_gates.run_preflight_probe("antigravity-agent", "gemini-4-neon")
    assert outcome.status == "ok"
    assert seen_cmds[0][0] == sys.executable
    assert "run_preflight_probe" in seen_cmds[0][2]


def test_0575_default_runner_off_ladder_model_refused_unless_authorised(
    tmp_path: Path, maintainer_home: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    assert (
        flow_gates.non_default_runner_refusal("antigravity-agent", model="gemini-4-neon", environ={}, home=tmp_path)
        is None
    )
    assert (
        flow_gates.non_default_runner_refusal(
            "antigravity-agent", model="gemini-4-carbon-medium", environ={}, home=tmp_path
        )
        is None
    )
    refusal = flow_gates.non_default_runner_refusal(
        "antigravity-agent", model="gemini-2.5-pro", environ={}, home=tmp_path
    )
    assert refusal is not None and "not on the antigravity-agent ladder" in refusal
    assert (
        flow_gates.non_default_runner_refusal(
            "antigravity-agent",
            model="gemini-2.5-pro",
            environ={flow_gates.AUTH_ENV: "maintainer-secret"},
            home=maintainer_home,
        )
        is None
    )
    intent = write_intent(tmp_path, scope=["src/a.py"])
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(
        run_holon_flow,
        "non_default_runner_refusal",
        lambda agent, **kw: flow_gates.non_default_runner_refusal(
            agent, model=kw.get("model"), environ={}, home=tmp_path
        ),
    )
    launched: list[object] = []
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", lambda *a, **k: (launched.append(a), (0, ""))[1])
    code = run_holon_flow.run_flow(intent, tmp_path, "antigravity-agent", "gemini-2.5-pro")
    assert code == 2 and launched == []
    assert "not on the antigravity-agent ladder" in capsys.readouterr().err


def test_0605_foreground_run_refusal_blocks_tty_unless_foreground_detach_dry_run_or_detached() -> None:
    class FakeStream:
        def __init__(self, tty: bool) -> None:
            self._tty = tty

        def isatty(self) -> bool:
            return self._tty

    tty = FakeStream(True)
    pipe = FakeStream(False)
    refusal = flow_gates.foreground_run_refusal(environ={}, stdin=tty, stdout=tty)
    assert refusal is not None and "--detach" in refusal and "--foreground" in refusal
    assert flow_gates.foreground_run_refusal(environ={}, stdin=pipe, stdout=tty) is not None
    assert flow_gates.foreground_run_refusal(environ={}, stdin=pipe, stdout=pipe) is None
    assert flow_gates.foreground_run_refusal(foreground=True, environ={}, stdin=tty, stdout=tty) is None
    assert flow_gates.foreground_run_refusal(detach=True, environ={}, stdin=tty, stdout=tty) is None
    assert flow_gates.foreground_run_refusal(dry_run=True, environ={}, stdin=tty, stdout=tty) is None
    assert flow_gates.foreground_run_refusal(environ={"HOLON_FLOW_DETACHED": "1"}, stdin=tty, stdout=tty) is None
