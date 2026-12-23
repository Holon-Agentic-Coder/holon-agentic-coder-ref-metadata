from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

QUOTA_SCAN_TAIL_LINES = 200

_RELATIVE_RESET_RE = re.compile(r"resets\s+in\s+(?:(\d+)\s*h)?\s*(?:(\d+)\s*m)?\s*(?:(\d+)\s*s)?", re.I)
_CLOCK_RESET_RE = re.compile(r"resets\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)(?:\s*\(([^)]+)\))?", re.I)
_ISO_RESET_RE = re.compile(
    r"(?:resets?(?:\s+at)?|resume\s+after)\s*:?\s*"
    r"(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(?::\d{2})?(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))",
    re.I,
)
_ACCOUNT_WIDE_RE = re.compile(
    r"(?:\borg\b|\borg's|organi[sz]ation|\baccount\b|\bworkspace\b|\bbilling\b)[^\n]{0,40}?"
    r"(?:limit|quota|spend|spending|budget)|credit\s+balance\s+is\s+too\s+low|"
    r"individual\s+quota\s+reached|provider\s+cooldown\s+active|account-wide",
    re.I,
)
_MODEL_ONLY_RE = re.compile(
    r"for\s+this\s+model|\bmodel(?:'s)?\s+(?:spend|spending|rate|usage|token)\s+limit|"
    r"per-model\s+limit|switch\s+to\s+(?:another|a\s+different)\s+model",
    re.I,
)


def tail_text(output: str, tail_lines: int = QUOTA_SCAN_TAIL_LINES) -> str:
    return "\n".join(output.splitlines()[-tail_lines:])


def is_account_wide_quota(output: str) -> bool:
    tail = tail_text(output)
    if _MODEL_ONLY_RE.search(tail):
        return False
    return bool(_ACCOUNT_WIDE_RE.search(tail))


def parse_iso_stamp(raw: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(raw.replace("z", "Z"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(UTC)


def _parse_relative_match(match: re.Match[str], now: datetime | None = None) -> datetime | None:
    if not any(match.groups()):
        return None
    hours, minutes, seconds = (int(part or 0) for part in match.groups())
    base = now if now is not None else datetime.now().astimezone()
    return base + timedelta(hours=hours, minutes=minutes, seconds=seconds)


def _parse_clock_match(match: re.Match[str], now: datetime | None = None) -> datetime:
    hour, minute, ampm, tz_name = int(match.group(1)), int(match.group(2) or 0), match.group(3).lower(), match.group(4)
    hour = hour % 12 + (12 if ampm == "pm" else 0)
    try:
        tz = ZoneInfo(tz_name) if tz_name else None
    except (ZoneInfoNotFoundError, ValueError, OSError, RecursionError):  # why: a bad zone falls back to local time
        tz = None
    base = now.astimezone(tz) if now is not None else datetime.now(tz)
    reset = base.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if reset <= base:
        reset += timedelta(days=1)
    return reset


def parse_relative_quota_reset(
    output: str,
    *,
    now: datetime | None = None,
    tail_lines: int = QUOTA_SCAN_TAIL_LINES,
) -> datetime | None:
    tail = tail_text(output, tail_lines)
    for match in reversed(list(_RELATIVE_RESET_RE.finditer(tail))):
        parsed = _parse_relative_match(match, now=now)
        if parsed is not None:
            return parsed
    return None


def parse_quota_reset(
    output: str,
    *,
    now: datetime | None = None,
    tail_lines: int = QUOTA_SCAN_TAIL_LINES,
) -> datetime | None:
    tail = tail_text(output, tail_lines)
    candidates: list[tuple[int, datetime]] = []
    for match in _ISO_RESET_RE.finditer(tail):
        parsed = parse_iso_stamp(match.group(1))
        if parsed is not None:
            candidates.append((match.end(), parsed))
    for match in _RELATIVE_RESET_RE.finditer(tail):
        parsed = _parse_relative_match(match, now=now)
        if parsed is not None:
            candidates.append((match.end(), parsed))
    for match in _CLOCK_RESET_RE.finditer(tail):
        candidates.append((match.end(), _parse_clock_match(match, now=now)))
    if not candidates:
        return None
    return max(candidates, key=lambda item: item[0])[1]
