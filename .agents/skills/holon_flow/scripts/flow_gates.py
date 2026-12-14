from __future__ import annotations

import hmac
import json
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path

import check_coding_model
import flow_fallback
import flow_quota

AUTH_ENV = "HOLON_MAINTAINER_AUTH"
AUTH_TOKEN_FILE = Path(".config") / "holon-maintainer" / "auth-token"
BUDGET_FILE = "module_budgets.json"
NEVER_ALLOWED = ("skip_review",)
MAINTAINER_ONLY = ("skip_preflight", "allow_overlap")
DEFAULT_RUNNER = "antigravity-agent"
DEFAULT_RUNNER_TIER = "top"


def _default_runner_model() -> str:
    return flow_fallback.resolve_tier_model(DEFAULT_RUNNER, DEFAULT_RUNNER_TIER) or DEFAULT_RUNNER_TIER


def _stream_is_tty(stream: object) -> bool:
    isatty = getattr(stream, "isatty", None)
    if not callable(isatty):
        return False
    try:
        return bool(isatty())
    except (OSError, ValueError):
        return False


def foreground_run_refusal(
    *,
    foreground: bool = False,
    detach: bool = False,
    dry_run: bool = False,
    environ: Mapping[str, str] | None = None,
    stdin: object | None = None,
    stdout: object | None = None,
) -> str | None:
    if foreground or detach or dry_run:
        return None
    env = os.environ if environ is None else environ
    if env.get("HOLON_FLOW_DETACHED") == "1":
        return None
    in_stream = sys.stdin if stdin is None else stdin
    out_stream = sys.stdout if stdout is None else stdout
    if env.get("PYTEST_CURRENT_TEST") and not _stream_is_tty(in_stream):
        return None
    if _stream_is_tty(in_stream) or _stream_is_tty(out_stream):
        return (
            "Refusing a foreground TTY flow run: a foreground caller timeout kills the flow mid-stage. "
            "Pass --detach to launch detached in the background (writing log path and PID and returning at once), "
            "or pass --foreground for an explicit maintainer terminal run."
        )
    return None


def maintainer_authorised(environ: Mapping[str, str] | None = None, home: Path | None = None) -> bool:
    environ = os.environ if environ is None else environ
    offered = environ.get(AUTH_ENV, "").strip()
    token_file = (home or Path.home()) / AUTH_TOKEN_FILE
    if not offered or not token_file.is_file():
        return False
    expected = token_file.read_text(encoding="utf-8").strip()
    return bool(expected) and hmac.compare_digest(offered.encode(), expected.encode())


def forbidden_flag_refusal(
    flags: Mapping[str, bool], environ: Mapping[str, str] | None = None, home: Path | None = None
) -> str | None:
    for name in NEVER_ALLOWED:
        if flags.get(name):
            return f"--{name.replace('_', '-')} is never allowed: a failing review halts the flow and is reported."
    requested = [name for name in MAINTAINER_ONLY if flags.get(name)]
    if requested and not maintainer_authorised(environ, home):
        names = ", ".join("--" + name.replace("_", "-") for name in requested)
        return f"{names} needs maintainer authorisation ({AUTH_ENV} matching the token in ~/{AUTH_TOKEN_FILE})."
    return None


def budget_change_refusal(intent: Mapping[str, object]) -> str | None:
    touches_budgets = BUDGET_FILE in str(intent.get("scope", []))
    if touches_budgets and not str(intent.get("module_budget_change", "")).strip():
        return (
            f"Intent scope touches {BUDGET_FILE} without a module_budget_change field; only the maintainer's quoted "
            "instruction may be written there, agents never author it."
        )
    return None


def _holon_python() -> str | None:
    holon_bin = shutil.which("holon")
    if not holon_bin:
        return None
    try:
        first_line = Path(holon_bin).read_text(encoding="utf-8", errors="replace").splitlines()[0]
    except (OSError, IndexError):
        return None
    if first_line.startswith("#!"):
        interp = first_line[2:].strip().split()[0]
        if Path(interp).is_file():
            return interp
    return None


def run_preflight_probe(agent: str, model: str) -> flow_quota.ProbeOutcome:
    python_bin = _holon_python() or sys.executable
    snippet = (
        "import json, sys; from sandbox_executor.preflight import run_preflight_probe; "
        "r = run_preflight_probe(sys.argv[1], sys.argv[2]); "
        "print(json.dumps({'status': r.status.value, 'hint': r.hint, 'output_excerpt': r.output_excerpt}))"
    )
    try:
        proc = subprocess.run(
            [python_bin, "-c", snippet, agent, model],
            capture_output=True,
            text=True,
            timeout=flow_quota.PROBE_TIMEOUT_SECONDS + 15,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return flow_quota.run_quota_probe(agent, model)
    if proc.returncode != 0 or not proc.stdout.strip():
        return flow_quota.run_quota_probe(agent, model)
    try:
        pre = json.loads(proc.stdout.splitlines()[-1])
    except ValueError:
        return flow_quota.run_quota_probe(agent, model)
    if not isinstance(pre, dict) or not pre.get("status"):
        return flow_quota.run_quota_probe(agent, model)
    status = str(pre["status"]).lower()
    text = "\n".join(str(part) for part in (pre.get("hint"), pre.get("output_excerpt")) if part)
    if status == "quota_exhausted":
        return flow_quota.ProbeOutcome(
            "quota_exhausted", text, flow_quota.parse_quota_reset(text), flow_quota.is_account_wide_quota(text)
        )
    return flow_quota.ProbeOutcome("ok" if status == "ok" else "error", text)


def non_default_runner_refusal(
    agent: str,
    *,
    model: str | None = None,
    environ: Mapping[str, str] | None = None,
    home: Path | None = None,
    env: Mapping[str, str] | None = None,
    probe: flow_quota.ProbeFn | None = None,
    now: datetime | None = None,
) -> str | None:
    if maintainer_authorised(environ, home):
        return None
    if agent == DEFAULT_RUNNER:
        if model is None:
            return None
        return check_coding_model.check_launch_model(
            agent,
            model,
            expected_runner=DEFAULT_RUNNER,
            ladder=flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER,
        )
    default_model = _default_runner_model()
    marker = flow_quota.read_active_quota_marker(DEFAULT_RUNNER, default_model, home=home, now=now, env=env)
    if marker is not None:
        return None
    outcome = (probe or run_preflight_probe)(DEFAULT_RUNNER, default_model)
    if outcome.status == "ok":
        return (
            f"Refusing non-default runner {agent!r}: {DEFAULT_RUNNER} / {default_model} passes "
            f"run_preflight_probe; use --agent {DEFAULT_RUNNER} or authorise with {AUTH_ENV} matching "
            f"~/{AUTH_TOKEN_FILE}."
        )
    if outcome.status == "quota_exhausted":
        flow_quota.record_quota_marker(
            DEFAULT_RUNNER,
            default_model,
            reset_at=outcome.reset_at,
            account_wide=outcome.account_wide,
            excerpt=outcome.output,
            home=home,
            now=now,
            env=env,
        )
    return None
