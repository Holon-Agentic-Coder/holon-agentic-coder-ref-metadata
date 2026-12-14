from __future__ import annotations

import contextlib
import json
import os
import re
import subprocess
import tempfile
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from flow_quota_parse import (
    QUOTA_SCAN_TAIL_LINES as QUOTA_SCAN_TAIL_LINES,
)
from flow_quota_parse import (
    is_account_wide_quota as is_account_wide_quota,
)
from flow_quota_parse import (
    parse_iso_stamp,
)
from flow_quota_parse import (
    parse_quota_reset as parse_quota_reset,
)
from flow_quota_parse import (
    parse_relative_quota_reset as parse_relative_quota_reset,
)

QUOTA_MARKER_DIR_ENV = "HOLON_QUOTA_MARKER_DIR"
QUOTA_MARKER_DIR_PARTS = (".holon", "quota-markers")
LIMIT_WAIT_MAX_SECONDS_ENV = "HOLON_LIMIT_WAIT_MAX_SECONDS"
LIMIT_WAIT_MAX_SECONDS = 3600
LIMIT_WAIT_EXCEEDED_EXIT_CODE = 3
DEFAULT_NO_RESET_TTL_SECONDS = 6 * 3600
PROBE_TIMEOUT_SECONDS = 90
RESUME_MARGIN_SECONDS = 60

_TRUTHY = frozenset({"1", "true", "yes", "on"})
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")
_QUOTA_PROBE_PATTERNS = (
    "hit your session limit",
    "session limit reached",
    "insufficient_quota",
    "resource_exhausted",
    "quota exceeded",
    "quota exhausted",
    "quota_exhausted",
    "usage limit reached",
    "hit your usage limit",
    "hit your limit",
    "rate_limit_exceeded",
    "too many requests",
    "http 429",
    "status 429",
    "credit balance is too low",
    "monthly spend limit",
    "spend limit",
    "individual quota reached",
)


@dataclass(frozen=True)
class ProbeOutcome:
    status: str
    output: str = ""
    reset_at: datetime | None = None
    account_wide: bool = False


ProbeFn = Callable[[str, str], ProbeOutcome]


def is_non_quota_flow(
    agent: str,
    *,
    from_stage: str | None = None,
    env: Mapping[str, str] | None = None,
) -> bool:
    if from_stage == "calibrate":
        return True
    active_env = os.environ if env is None else env
    return agent.strip().lower() == "pi-agent" and str(active_env.get("HOLON_LOCAL_LLM", "")).strip().lower() in _TRUTHY


def marker_dir(home: Path | None = None, env: Mapping[str, str] | None = None) -> Path:
    if home is not None:
        return home.joinpath(*QUOTA_MARKER_DIR_PARTS)
    active_env = os.environ if env is None else env
    override = active_env.get(QUOTA_MARKER_DIR_ENV, "").strip()
    if override:
        return Path(override)
    return Path.home().joinpath(*QUOTA_MARKER_DIR_PARTS)


def _safe_segment(value: str) -> str:
    return _SAFE_NAME_RE.sub("_", value.strip()).strip("._") or "unknown"


def runner_marker_path(agent: str, *, home: Path | None = None, env: Mapping[str, str] | None = None) -> Path:
    return marker_dir(home=home, env=env) / f"{_safe_segment(agent)}.json"


def model_marker_path(
    agent: str, model: str, *, home: Path | None = None, env: Mapping[str, str] | None = None
) -> Path:
    return marker_dir(home=home, env=env) / f"{_safe_segment(agent)}--{_safe_segment(model)}.json"


def _unlink_quiet(path: Path) -> None:
    with contextlib.suppress(OSError):
        path.unlink()


def _valid_marker(path: Path, current_now: datetime) -> dict[str, Any] | None:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return None
    except (OSError, ValueError):
        _unlink_quiet(path)
        return None
    if not isinstance(payload, dict):
        _unlink_quiet(path)
        return None
    expires_raw = payload.get("expires_at")
    expires_at = parse_iso_stamp(expires_raw) if isinstance(expires_raw, str) else None
    if expires_at is None or current_now >= expires_at:
        _unlink_quiet(path)
        return None
    return payload


def read_active_quota_marker(
    agent: str,
    model: str,
    *,
    home: Path | None = None,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any] | None:
    current_now = (now or datetime.now(UTC)).astimezone(UTC)
    for path in (
        runner_marker_path(agent, home=home, env=env),
        model_marker_path(agent, model, home=home, env=env),
    ):
        marker = _valid_marker(path, current_now)
        if marker is not None:
            return marker
    return None


def record_quota_marker(
    agent: str,
    model: str,
    *,
    reset_at: datetime | None = None,
    account_wide: bool = False,
    excerpt: str = "",
    home: Path | None = None,
    now: datetime | None = None,
    ttl_seconds: int = DEFAULT_NO_RESET_TTL_SECONDS,
    env: Mapping[str, str] | None = None,
) -> Path | None:
    current_now = (now or datetime.now(UTC)).astimezone(UTC)
    reset_utc = reset_at.astimezone(UTC) if reset_at is not None else None
    expires_at = (
        reset_utc + timedelta(seconds=RESUME_MARGIN_SECONDS)
        if reset_utc is not None
        else current_now + timedelta(seconds=ttl_seconds)
    )
    if expires_at <= current_now:
        return None
    target = (
        runner_marker_path(agent, home=home, env=env)
        if account_wide
        else model_marker_path(agent, model, home=home, env=env)
    )
    payload = {
        "agent": agent,
        "model": model,
        "scope": "account" if account_wide else "model",
        "recorded_at": current_now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reset_at": reset_utc.strftime("%Y-%m-%dT%H:%M:%SZ") if reset_utc is not None else None,
        "expires_at": expires_at.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "reason": "quota_exhausted",
        "excerpt": excerpt[-400:].strip(),
    }
    try:
        target.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".quota-", suffix=".tmp", dir=target.parent)
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, sort_keys=True)
            os.replace(tmp_path, target)
        except BaseException:
            _unlink_quiet(tmp_path)
            raise
    except OSError:
        return None
    return target


def _probe_quota_from_doctor(agent: str, model: str, timeout: int = PROBE_TIMEOUT_SECONDS) -> ProbeOutcome:
    cmd = ["holon", "doctor", "--agent", agent, "--model", model, "--json", "--timeout", str(timeout)]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout + 15, check=False)
    except (OSError, subprocess.TimeoutExpired) as exc:
        return ProbeOutcome("skipped", str(exc))
    combined = f"{proc.stdout}\n{proc.stderr}"
    try:
        payload = json.loads(proc.stdout)
    except ValueError:
        payload = None
    if isinstance(payload, dict) and isinstance(payload.get("preflight"), dict):
        pre = payload["preflight"]
        status = str(pre.get("status") or "unknown").lower()
        text = "\n".join(str(part) for part in (pre.get("hint"), pre.get("output_excerpt")) if part)
        if status == "quota_exhausted":
            return ProbeOutcome("quota_exhausted", text, parse_quota_reset(text), is_account_wide_quota(text))
        return ProbeOutcome("ok" if status == "ok" else "error", text)
    if any(pattern in combined.lower() for pattern in _QUOTA_PROBE_PATTERNS):
        return ProbeOutcome("quota_exhausted", combined, parse_quota_reset(combined), is_account_wide_quota(combined))
    return ProbeOutcome("skipped", combined)


def run_quota_probe(agent: str, model: str) -> ProbeOutcome:
    return _probe_quota_from_doctor(agent, model)


def _format_refusal(agent: str, model: str, reset_at: str | None, expires_at: str | None, *, from_marker: bool) -> str:
    source = "active quota marker" if from_marker else "preflight quota probe"
    if reset_at:
        timing = f"resets at {reset_at}"
    elif expires_at:
        timing = f"no reset time named (marker expires at {expires_at})"
    else:
        timing = "no reset time named"
    return (
        f"Refusing launch ({source}): {agent} / {model} quota exhausted ({timing}). "
        "Wait for the reset or ask the maintainer for a runner decision."
    )


def quota_probe_refusal(
    agent: str,
    model: str,
    *,
    from_stage: str | None = None,
    probe: ProbeFn | None = None,
    home: Path | None = None,
    now: datetime | None = None,
    env: Mapping[str, str] | None = None,
) -> str | None:
    if is_non_quota_flow(agent, from_stage=from_stage, env=env):
        return None
    marker = read_active_quota_marker(agent, model, home=home, now=now, env=env)
    if marker is not None:
        return _format_refusal(agent, model, marker.get("reset_at"), marker.get("expires_at"), from_marker=True)
    outcome = (probe or run_quota_probe)(agent, model)
    if outcome.status != "quota_exhausted":
        return None
    written = record_quota_marker(
        agent,
        model,
        reset_at=outcome.reset_at,
        account_wide=outcome.account_wide,
        excerpt=outcome.output,
        home=home,
        now=now,
        env=env,
    )
    reset_str = outcome.reset_at.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%SZ") if outcome.reset_at else None
    expires_str = None
    if written is not None and (saved := _valid_marker(written, (now or datetime.now(UTC)).astimezone(UTC))):
        expires_str = saved.get("expires_at")
    return _format_refusal(agent, model, reset_str, expires_str, from_marker=False)


def limit_wait_max_seconds(env: Mapping[str, str] | None = None) -> int:
    active_env = os.environ if env is None else env
    raw = active_env.get(LIMIT_WAIT_MAX_SECONDS_ENV, "").strip()
    if not raw:
        return LIMIT_WAIT_MAX_SECONDS
    try:
        parsed = int(raw)
    except ValueError:
        return LIMIT_WAIT_MAX_SECONDS
    return max(0, parsed)


def limit_wait_exceeded_message(
    agent: str,
    model: str,
    reset: datetime,
    max_wait_seconds: int | None = None,
    *,
    now: datetime | None = None,
) -> str | None:
    bound = LIMIT_WAIT_MAX_SECONDS if max_wait_seconds is None else max_wait_seconds
    current_now = (now or datetime.now(UTC)).astimezone(UTC)
    reset_utc = reset.astimezone(UTC)
    remaining_seconds = (reset_utc - current_now).total_seconds()
    if remaining_seconds <= bound:
        return None
    remaining_minutes = max(1, round(remaining_seconds / 60))
    bound_minutes = round(bound / 60)
    return (
        f"Quota limit reset for {agent} / {model} at {reset_utc.strftime('%Y-%m-%dT%H:%M:%SZ')} is "
        f"{remaining_minutes} min away (exceeds {bound_minutes} min limit-wait bound); exiting without sleeping — "
        "maintainer runner decision needed."
    )
