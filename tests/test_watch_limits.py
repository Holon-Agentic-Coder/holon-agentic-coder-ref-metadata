import json
import subprocess
import sys
from pathlib import Path

import pytest

RUN_247_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "run_247" / "scripts"
FLOW_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
for path in (RUN_247_SCRIPTS, FLOW_SCRIPTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import flow_env  # noqa: E402
import watch_limits  # noqa: E402


@pytest.mark.parametrize(
    "line",
    [
        "You've hit your monthly spend limit",
        "Error: organization spending limit exceeded",
        "QUOTA_EXHAUSTED",
        "Quota exceeded for model",
    ],
)
def test_limit_re_matches_spend_limit_and_quota_exhausted(line: str) -> None:
    assert watch_limits.LIMIT_RE.search(line) is not None


def test_agent_env_uses_flow_env_keychain_lookup(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.delenv("HOLON_AGENT_SETTINGS", raising=False)
    monkeypatch.setattr(flow_env, "_keychain_token", lambda: "keychain-secret")
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    env = watch_limits.agent_env("claude-agent")
    assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "keychain-secret"
    settings = json.loads(env["HOLON_AGENT_SETTINGS"])
    assert settings["env"]["CLAUDE_CODE_OAUTH_TOKEN"] == "keychain-secret"
    assert env["HOLON_TURN_STALL_SECONDS"] == "600"


def test_relaunch_supports_antigravity_agent_without_claude_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.delenv("HOLON_AGENT_SETTINGS", raising=False)
    monkeypatch.setattr(flow_env, "_keychain_token", lambda: "")
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    launched: list[tuple[list[str], dict[str, str]]] = []

    class FakeProc:
        pass

    def fake_popen(cmd: list[str], env: dict[str, str], **_kwargs: object) -> FakeProc:
        launched.append((cmd, dict(env)))
        return FakeProc()

    monkeypatch.setattr(watch_limits.subprocess, "Popen", fake_popen)
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "demo"}), encoding="utf-8")
    log_path = tmp_path / "flow-demo.log"
    info = {
        "intent": str(intent),
        "worktree": str(tmp_path),
        "agent": "antigravity-agent",
        "model": "gemini-4-neon",
        "allow_overlap": "",
    }
    assert watch_limits.relaunch(info, dry_run=True, log_path=log_path).startswith("would run:")
    status = watch_limits.relaunch(info, dry_run=False, log_path=log_path)
    assert status == "relaunched from checkpoint"
    assert len(launched) == 1
    assert "--agent" in launched[0][0] and "antigravity-agent" in launched[0][0]
    assert "HOLON_AGENT_SETTINGS" not in launched[0][1]


def test_relaunch_refuses_unknown_agent(tmp_path: Path) -> None:
    info = {"intent": "x.json", "worktree": str(tmp_path), "agent": "unknown-agent", "model": "m", "allow_overlap": ""}
    assert watch_limits.relaunch(info, dry_run=True) == "not relaunched: unsupported agent unknown-agent"


def test_credit_available_skips_non_claude_and_missing_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert watch_limits.credit_available("gemini-4-neon", agent="antigravity-agent") is False
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    monkeypatch.delenv("HOLON_AGENT_SETTINGS", raising=False)
    monkeypatch.setattr(flow_env, "_keychain_token", lambda: "")
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    monkeypatch.setattr(watch_limits.shutil, "which", lambda _name: "/usr/local/bin/claude")
    assert watch_limits.credit_available("claude-sonnet-4-6", agent="claude-agent") is False


def test_watch_limits_self_test_exits_zero() -> None:
    done = subprocess.run(
        [sys.executable, str(RUN_247_SCRIPTS / "watch_limits.py"), "--self-test"],
        capture_output=True,
        text=True,
    )
    assert done.returncode == 0, done.stderr
    assert "ok" in done.stdout
