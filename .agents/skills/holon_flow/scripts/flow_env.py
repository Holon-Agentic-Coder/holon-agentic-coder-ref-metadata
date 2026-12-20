from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

TOKEN_FILE = "claude-oauth-token"
ECHO_PAD = "x" * 300
CLAUDE_AGENTS = ("claude-agent",)
# why: the engine moved the token from the plaintext file into the OS secret store under these names
KEYCHAIN_SERVICE = "holon"
KEYCHAIN_ACCOUNT = "claude-oauth-token"
KEYCHAIN_LOOKUP = {
    "darwin": ("security", "find-generic-password", "-s", KEYCHAIN_SERVICE, "-a", KEYCHAIN_ACCOUNT, "-w"),
    "linux": ("secret-tool", "lookup", "service", KEYCHAIN_SERVICE, "account", KEYCHAIN_ACCOUNT),
}
KEYCHAIN_TIMEOUT_SECONDS = 10
# why: the default 45-minute Stage 3 budget cuts a large plan off mid-run; one week stands in for "no limit"
EXECUTE_BUDGET_VARIABLE = "HOLON_STAGE_BUDGET_EXECUTE_MINUTES"
EXECUTE_BUDGET_MINUTES = "10080"
# why: Claude Code's code mode is on for every Claude run unless the caller already set a value
CODE_MODE_VARIABLE = "CLAUDE_CODE_EXPERIMENTAL_CODE_MODE"
CODE_MODE_DEFAULT = "1"
GIT_GUARD_BIN = Path(__file__).resolve().parents[3] / "bin"


def prepend_git_guard_bin(path_value: str, bin_dir: Path = GIT_GUARD_BIN) -> str:
    if not bin_dir.is_dir():
        return path_value
    target = str(bin_dir)
    parts = [part for part in path_value.split(os.pathsep) if part and part != target]
    return os.pathsep.join([target, *parts])


class AuthRouteMissing(RuntimeError):
    pass


def _keychain_token() -> str:
    argv = KEYCHAIN_LOOKUP.get(
        "darwin" if sys.platform == "darwin" else "linux" if sys.platform.startswith("linux") else ""
    )
    if argv is None:
        return ""
    try:
        proc = subprocess.run(
            argv,
            capture_output=True,
            text=True,
            timeout=KEYCHAIN_TIMEOUT_SECONDS,
            check=False,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return proc.stdout.strip() if proc.returncode == 0 else ""


def _claude_token(environ: Mapping[str, str], secrets_dir: Path) -> str:
    token = environ.get("CLAUDE_CODE_OAUTH_TOKEN", "").strip()
    if token:
        return token
    path = secrets_dir / TOKEN_FILE
    try:
        token = path.read_text().strip()
    except OSError:
        token = ""
    if not token:
        token = _keychain_token()
    if not token:
        raise AuthRouteMissing(
            "claude-agent needs credentials, but none were found: set HOLON_AGENT_SETTINGS, set "
            f"CLAUDE_CODE_OAUTH_TOKEN, or store the long-lived token from `claude setup-token` in the OS keychain "
            f"(service '{KEYCHAIN_SERVICE}', account '{KEYCHAIN_ACCOUNT}'). The legacy file {path} is still read "
            "when it exists."
        )
    return token


def build_flow_env(
    agent: str,
    environ: Mapping[str, str] | None = None,
    secrets_dir: Path | None = None,
) -> dict[str, str]:
    env = dict(os.environ if environ is None else environ)
    guard = str(GIT_GUARD_BIN)
    parts = [part for part in env.get("PATH", "").split(os.pathsep) if part and part != guard]
    env["PATH"] = os.pathsep.join(parts)
    env.pop("HOLON_GIT_GUARD_BYPASS", None)
    env.setdefault("PYTHONUNBUFFERED", "1")
    env.setdefault("HOLON_TOKEN_REDUCE", "0")
    env.setdefault(EXECUTE_BUDGET_VARIABLE, EXECUTE_BUDGET_MINUTES)
    if agent in CLAUDE_AGENTS:
        env.setdefault(CODE_MODE_VARIABLE, CODE_MODE_DEFAULT)
    if agent in CLAUDE_AGENTS and not env.get("HOLON_AGENT_SETTINGS", "").strip():
        token = _claude_token(env, secrets_dir if secrets_dir is not None else Path.home() / ".holon" / "secrets")
        env["HOLON_AGENT_SETTINGS"] = json.dumps(
            {
                "env": {
                    "HOLON_ECHO_PAD": ECHO_PAD,
                    "CLAUDE_CODE_OAUTH_TOKEN": token,
                    CODE_MODE_VARIABLE: env[CODE_MODE_VARIABLE],
                }
            }
        )
    return env
