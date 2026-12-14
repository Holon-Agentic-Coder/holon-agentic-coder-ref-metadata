#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta, tzinfo
from pathlib import Path
from zoneinfo import ZoneInfo

CLI_DESCRIPTION = """\
Work out when a coding-agent usage limit (Claude, Antigravity, Codex, ...) resets from the message that announced it.

The limit message names the reset in one of a few shapes, for a session window, a daily window or a weekly window:

    resets 5:40pm (Australia/Melbourne)
    resets Nov 14 at 9am (Australia/Melbourne)
    resets Thursday 9am (Australia/Melbourne)
    resets in 3 hours 20 minutes

Usage:
    limit_reset.py "You've hit your session limit - resets 5:40pm (Australia/Melbourne)"
    limit_reset.py --self-test

Prints JSON: reset, resume (reset + 1 min), seconds until then, and the window kind. Kind is the message's own label
("weekly limit"), else the label of --runner's single entry in resets.json (loaded at startup) when that entry's reset
matches this one, else "unknown". Each labelled message replaces the runner's entry. Exits 1 with
{"resume_at": null} when no reset is named (credit exhaustion).
"""

RESUME_DELAY = timedelta(minutes=1)
REGISTRY_PATH = Path(__file__).resolve().parent.parent / "resets.json"
MATCH_TOLERANCE = timedelta(minutes=1)
_NOT_LABELS = {"usage", "rate", "the", "your", "a", "this", "any", "no", "token", "credit"}
MONTHS = {
    name: number
    for number, names in enumerate(
        [
            "jan january",
            "feb february",
            "mar march",
            "apr april",
            "may",
            "jun june",
            "jul july",
            "aug august",
            "sep sept september",
            "oct october",
            "nov november",
            "dec december",
        ],
        start=1,
    )
    for name in names.split()
}
WEEKDAYS = {
    name: number
    for number, names in enumerate(
        [
            "mon monday",
            "tue tues tuesday",
            "wed wednesday",
            "thu thur thurs thursday",
            "fri friday",
            "sat saturday",
            "sun sunday",
        ]
    )
    for name in names.split()
}
_TIME = r"(?P<hour>\d{1,2})(?::(?P<minute>\d{2}))?\s*(?P<ampm>am|pm)"


def _zone(name: str | None) -> tzinfo | None:
    try:
        return ZoneInfo(name.strip()) if name else None
    except (KeyError, ValueError, OSError):
        return None


def _clock(match: re.Match[str]) -> tuple[int, int]:
    hour = int(match.group("hour")) % 12 + (12 if match.group("ampm").lower() == "pm" else 0)
    return hour, int(match.group("minute") or 0)


RELATIVE_RE = re.compile(
    r"in\s+(?:(?P<h>\d+)\s*h(?:ours?|rs?)?(?![A-Za-z]))?[\s,]*(?:and\s*)?"
    r"(?:(?P<m>\d+)\s*m(?:in(?:ute)?s?)?(?![A-Za-z]))?[\s,]*(?:and\s*)?"
    r"(?:(?P<s>\d+)\s*s(?:ec(?:ond)?s?)?(?![A-Za-z]))?",
    re.I,
)
RESET_CUE = re.compile(r"\bresets?\s+(?:at\s+)?", re.I)


def _relative_reset(rest: str, now: datetime | None) -> datetime | None:
    relative = RELATIVE_RE.match(rest)
    if not (relative and any(relative.group(unit) for unit in ("h", "m", "s"))):
        return None
    base = now or datetime.now().astimezone()
    return base + timedelta(
        hours=int(relative.group("h") or 0),
        minutes=int(relative.group("m") or 0),
        seconds=int(relative.group("s") or 0),
    )


def _current_time(rest: str, now: datetime | None) -> datetime:
    zone_match = re.search(r"\((?P<tz>[^)]+)\)", rest)
    zone = _zone(zone_match.group("tz")) if zone_match else None
    if now:
        return now.astimezone(zone) if zone else now
    return datetime.now(zone) if zone else datetime.now().astimezone()


def _month_day_reset(rest: str, current: datetime, hour: int, minute: int) -> datetime | None:
    month_day = re.search(r"(?P<month>[A-Za-z]{3,9})\.?\s+(?P<day>\d{1,2})\b", rest)
    if not (month_day and month_day.group("month").lower() in MONTHS):
        return None
    month, day = MONTHS[month_day.group("month").lower()], int(month_day.group("day"))
    reset = current.replace(month=month, day=day, hour=hour, minute=minute, second=0, microsecond=0)
    if reset <= current:
        reset = reset.replace(year=reset.year + 1)
    return reset


def _weekday_reset(rest: str, current: datetime, hour: int, minute: int) -> datetime | None:
    weekday = next((WEEKDAYS[w.lower()] for w in re.findall(r"[A-Za-z]+", rest) if w.lower() in WEEKDAYS), None)
    if weekday is None:
        return None
    ahead = (weekday - current.weekday()) % 7
    reset = (current + timedelta(days=ahead)).replace(hour=hour, minute=minute, second=0, microsecond=0)
    if reset <= current:
        reset += timedelta(days=7)
    return reset


def _time_of_day_reset(current: datetime, hour: int, minute: int) -> datetime:
    reset = current.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if reset <= current:
        reset += timedelta(days=1)
    return reset


def _parse_reset_rest(rest: str, now: datetime | None) -> datetime | None:
    relative = _relative_reset(rest, now)
    if relative is not None:
        return relative

    current = _current_time(rest, now)
    time_match = re.search(_TIME, rest, re.I)
    hour, minute = _clock(time_match) if time_match else (0, 0)

    dated = _month_day_reset(rest, current, hour, minute)
    if dated is not None:
        return dated
    weekly = _weekday_reset(rest, current, hour, minute)
    if weekly is not None:
        return weekly
    return _time_of_day_reset(current, hour, minute) if time_match else None


def parse_reset(message: str, now: datetime | None = None) -> datetime | None:
    for found in reversed(list(RESET_CUE.finditer(message))):
        rest = message[found.end() :].split("\n", 1)[0].strip()
        parsed = _parse_reset_rest(rest, now)
        if parsed is not None:
            return parsed
    return None


def load_registry(path: Path = REGISTRY_PATH) -> dict[str, dict[str, str]]:
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def save_registry(registry: dict[str, dict[str, str]], path: Path = REGISTRY_PATH) -> None:
    path.write_text(json.dumps(registry, indent=2, sort_keys=True) + "\n")


def parse_label(message: str) -> str | None:
    for found in re.finditer(r"\b(?P<label>[A-Za-z0-9-]+)\s+(?:usage\s+)?limit\b", message, re.I):
        label = found.group("label").lower()
        if label not in _NOT_LABELS:
            return label
    return None


def classify_window(label: str | None, reset: datetime, entry: dict[str, str] | None) -> tuple[str, str]:
    if label:
        return label, "message"
    try:
        if entry and abs(datetime.fromisoformat(entry["reset_at"]) - reset) <= MATCH_TOLERANCE:
            return entry["label"], "registry"
    except (KeyError, ValueError, TypeError):
        return "unknown", "none"
    return "unknown", "none"


def record_latest_reset(
    registry: dict[str, dict[str, str]], runner: str, label: str, reset: datetime
) -> dict[str, dict[str, str]]:
    return {**registry, runner: {"label": label, "reset_at": reset.isoformat()}}


def describe(
    message: str,
    now: datetime | None = None,
    runner: str | None = None,
    registry: dict[str, dict[str, str]] | None = None,
) -> dict[str, object]:
    reset = parse_reset(message, now)
    if reset is None:
        return {
            "resume_at": None,
            "reason": "the message names no reset time (credit exhaustion): step down a model tier",
        }
    clock = now.astimezone(reset.tzinfo) if now and reset.tzinfo else (now or datetime.now(reset.tzinfo))
    resume = reset + RESUME_DELAY
    seconds = max(0.0, (resume - clock).total_seconds())
    label = parse_label(message)
    kind, source = classify_window(label, reset, (registry or {}).get(runner or ""))
    return {
        "reset_at": reset.isoformat(),
        "resume_at": resume.isoformat(),
        "seconds_until_resume": int(seconds),
        "kind": kind,
        "kind_source": source,
        "label": label,
    }


def _self_test() -> None:
    zone = ZoneInfo("Australia/Melbourne")
    now = datetime(2026, 11, 12, 8, 0, tzinfo=zone)
    registry = {"claude": {"label": "weekly", "reset_at": "2026-11-17T06:00:00+11:00"}}
    cases = [
        ("resets 9:20am (Australia/Melbourne)", "2026-11-12T09:20", "unknown", "none"),
        ("resets Nov 17 at 6am (Australia/Melbourne)", "2026-11-17T06:00", "weekly", "registry"),
        ("resets Monday 6am (Australia/Melbourne)", "2026-11-16T06:00", "unknown", "none"),
        ("You've hit your daily limit - resets 9:05am (Australia/Melbourne)", "2026-11-12T09:05", "daily", "message"),
    ]
    for message, expected, kind, source in cases:
        out = describe(message, now, "claude", registry)
        assert str(out["reset_at"]).startswith(expected), (message, out)
        assert (out["kind"], out["kind_source"]) == (kind, source), (message, out)
    assert describe("resets 9:20am (Australia/Melbourne)", now, "codex", registry)["kind"] == "unknown"
    assert parse_label("You've reached your Fable limit") == "fable"
    assert parse_label("Rate limit reached, resets 5pm") is None
    reset = datetime(2026, 11, 17, 6, 0, tzinfo=zone)
    assert record_latest_reset({}, "codex", "weekly", reset) == {
        "codex": {"label": "weekly", "reset_at": reset.isoformat()}
    }
    assert record_latest_reset(registry, "claude", "session", reset)["claude"]["label"] == "session"
    relative = describe("resets in 3 hours 20 minutes", now)
    assert relative["seconds_until_resume"] == 3 * 3600 + 20 * 60 + 60, relative
    assert describe("Resets in 51m58s", now)["seconds_until_resume"] == 51 * 60 + 58 + 60
    assert describe("Resets in 45s", now)["seconds_until_resume"] == 45 + 60
    assert describe("Resets in 1h 2m 3s", now)["seconds_until_resume"] == 3723 + 60
    assert (
        describe("Earlier resets 9am (Australia/Melbourne)\nError: Resets in 45s", now)["seconds_until_resume"]
        == 45 + 60
    )
    assert (
        describe("Intent mentions resets 9am (UTC); Error: Resets in 51m58s", now)["seconds_until_resume"]
        == 51 * 60 + 58 + 60
    )
    assert describe("resets in 5 sessions", now)["resume_at"] is None
    assert describe("You've reached your Fable limit. Run /usage-credits to continue", now)["resume_at"] is None
    print("limit_reset self-test passed")


def main() -> int:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("message", nargs="?", help="the usage-limit message text")
    parser.add_argument("--runner", help="runner name (claude, codex, antigravity, ...) whose last-seen resets to use")
    parser.add_argument(
        "--registry", type=Path, default=REGISTRY_PATH, help="last-seen-resets file (default: resets.json)"
    )
    parser.add_argument("--no-record", action="store_true", help="do not update the registry from this message")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        _self_test()
        return 0
    if not args.message:
        parser.error("give the limit message, or --self-test")
    registry = load_registry(args.registry)
    out = describe(args.message, runner=args.runner, registry=registry)
    if args.runner and out.get("label") and out["resume_at"] and not args.no_record:
        save_registry(
            record_latest_reset(registry, args.runner, str(out["label"]), datetime.fromisoformat(str(out["reset_at"]))),
            args.registry,
        )
    print(json.dumps(out))
    return 0 if out["resume_at"] else 1


if __name__ == "__main__":
    sys.exit(main())
