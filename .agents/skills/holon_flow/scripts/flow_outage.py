from __future__ import annotations

import re
import time
from collections.abc import Callable, Sequence

from flow_failure import exit_failure_text

OUTAGE_RETRY_EXIT_CODE = 4
PREFLIGHT_PROBE_CACHE_SECONDS = 3600.0
PREFLIGHT_NETWORK_RETRY_DELAYS: tuple[float, ...] = (30.0, 60.0, 120.0)

TRANSIENT_CONNECTIVITY_RE = re.compile(
    r"ENOTFOUND|EAI_AGAIN|could\s+not\s+resolve\s+host|temporary\s+failure\s+in\s+name\s+resolution"
    r"|getaddrinfo\b[^\n]{0,80}\bfailed|name\s+or\s+service\s+not\s+known|no\s+such\s+host"
    r"|ECONNREFUSED|connection\s+refused|ECONNRESET|connection\s+reset|socket\s+hang\s+up"
    r"|ENETUNREACH|EHOSTUNREACH|network\s+is\s+unreachable|no\s+route\s+to\s+host"
    r"|ETIMEDOUT|connection\s+timed\s+out|connect\s+timeout|i/o\s+timeout|tls\s+handshake\s+timeout"
    r"|timed\s+out|deadline\s+exceeded|error\s+connecting\s+to"
    r"|HTTP\s+5\d\d|\b5\d\d\s+(?:Internal\s+Server\s+Error|Bad\s+Gateway|Service\s+Unavailable|Gateway\s+Timeout)",
    re.IGNORECASE,
)
_PREFLIGHT_READ_RE = re.compile(r"could\s+not\s+read\b", re.IGNORECASE)
_OVERLAP_FILES_RE = re.compile(r"\bon\s+(?!branch\b)([^;\n]+)$")


def is_transient_network_message(message: str | None) -> bool:
    return bool(message and TRANSIENT_CONNECTIVITY_RE.search(message))


def is_transient_preflight_network_error(message: str | None) -> bool:
    if not message or not _PREFLIGHT_READ_RE.search(message):
        return False
    return is_transient_network_message(message)


def retry_preflight_check(
    check: Callable[[], str | None],
    *,
    label: str,
    warn: Callable[[str], None],
    sleep: Callable[[float], None] | None = None,
    delays: Sequence[float] | None = None,
) -> tuple[str | None, bool]:
    result = check()
    if not is_transient_preflight_network_error(result):
        return result, False
    pause = time.sleep if sleep is None else sleep
    schedule = PREFLIGHT_NETWORK_RETRY_DELAYS if delays is None else delays
    for attempt, delay in enumerate(schedule, start=1):
        warn(
            f"Transient connectivity error during {label}; retry {attempt}/{len(schedule)} in {delay:g} s: {result}"
        )
        pause(delay)
        result = check()
        if not is_transient_preflight_network_error(result):
            return result, False
    return result, True


def is_outage_give_up(output: str) -> bool:
    tail = "\n".join(exit_failure_text(output).splitlines()[-40:]).lower()
    if "connectivity outage lasted " in tail and "gave up after" in tail:
        return True
    full = output.lower()
    return "connectivity outage lasted " in full and "gave up after" in full


def flow_passed_preflight(output: str, returncode: int) -> bool:
    if returncode == 0:
        return True
    if is_outage_give_up(output) or "aborting before any branch" in output.lower():
        return False
    return any(marker in output for marker in ("Entering stage:", "Stage 3 refused", "Stage 1", "Stage 2"))


def parse_overlapping_files(output: str, overlap_prefix: str) -> list[str]:
    refusals = [line for line in output.splitlines() if overlap_prefix in line]
    if not refusals:
        return []
    tail = re.sub(r";?\s*finish or merge.*$", "", refusals[-1])
    tail = re.sub(r",?\s*or rerun with --allow-overlap.*$", "", tail)
    found: list[str] = []
    for clause in tail.split(";"):
        match = _OVERLAP_FILES_RE.search(clause.strip())
        if not match:
            continue
        for part in match.group(1).split(","):
            cleaned = part.strip().rstrip(".")
            if cleaned and cleaned not in found:
                found.append(cleaned)
    return found
