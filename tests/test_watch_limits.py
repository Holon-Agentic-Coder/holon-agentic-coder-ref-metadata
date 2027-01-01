import json
import subprocess
import sys
from pathlib import Path

import flow_env
import pytest
import watch_limits

RUN_247_SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "run_247" / "scripts"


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
    assert "--targeted-execute-tests" in launched[0][0]
    assert "--targeted-review-tests" in launched[0][0]
    assert "HOLON_AGENT_SETTINGS" not in launched[0][1]


def test_relaunch_supports_pi_agent_with_targeted_tests(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(Path, "home", staticmethod(lambda: tmp_path))
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "pi-demo"}), encoding="utf-8")
    info = {
        "intent": str(intent),
        "worktree": str(tmp_path),
        "agent": "pi-agent",
        "model": "qwen",
        "allow_overlap": "",
    }
    dry = watch_limits.relaunch(info, dry_run=True)
    assert dry.startswith("would run:")
    assert "--agent pi-agent" in dry
    assert "--targeted-execute-tests" in dry
    assert "--targeted-review-tests" in dry


@pytest.mark.parametrize(
    ("agent", "model", "expected_binary", "expected_args"),
    [
        (
            "claude-agent",
            "claude-sonnet-4-6",
            "/bin/claude",
            ["-p", watch_limits.PROBE_PROMPT, "--model", "claude-sonnet-4-6"],
        ),
        (
            "antigravity-agent",
            "gemini-4-neon",
            "/bin/agy",
            ["--print", "--model", "gemini-4-neon", watch_limits.PROBE_PROMPT],
        ),
        ("pi-agent", "qwen", "/bin/pi", ["-p", "--model", "qwen", watch_limits.PROBE_PROMPT]),
    ],
)
def test_credit_available_builds_probe_per_agent(
    monkeypatch: pytest.MonkeyPatch,
    agent: str,
    model: str,
    expected_binary: str,
    expected_args: list[str],
) -> None:
    calls: list[list[str]] = []

    monkeypatch.setattr(watch_limits.shutil, "which", lambda name: f"/bin/{name}")
    monkeypatch.setattr(watch_limits, "agent_env", lambda _agent: {"PATH": "/bin"})

    def fake_run(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0, "OK", "")

    monkeypatch.setattr(watch_limits.subprocess, "run", fake_run)
    assert watch_limits.credit_available(model, agent=agent) is True
    assert calls == [[expected_binary, *expected_args]]


def test_relaunch_refuses_unknown_agent(tmp_path: Path) -> None:
    info = {"intent": "x.json", "worktree": str(tmp_path), "agent": "unknown-agent", "model": "m", "allow_overlap": ""}
    assert watch_limits.relaunch(info, dry_run=True) == "not relaunched: unsupported agent unknown-agent"


def test_credit_available_skips_unknown_agent_and_missing_credentials(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    assert watch_limits.credit_available("m", agent="unknown-agent") is False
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
