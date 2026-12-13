import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "run_247" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import limit_reset  # noqa: E402


@pytest.mark.parametrize(
    ("message", "delta"),
    [
        (
            "RESOURCE_EXHAUSTED (code 429): Individual quota reached. Resets in 51m58s.",
            timedelta(minutes=51, seconds=58),
        ),
        ("Resets in 45s", timedelta(seconds=45)),
        ("Resets in 1h 2m 3s", timedelta(hours=1, minutes=2, seconds=3)),
        ("resets in 2 hrs, 30 sec", timedelta(hours=2, seconds=30)),
        ("resets in 1 hour and 5 seconds", timedelta(hours=1, seconds=5)),
    ],
)
def test_relative_reset_parses_seconds(message: str, delta: timedelta) -> None:
    now = datetime(2026, 11, 12, 8, 0, tzinfo=ZoneInfo("Australia/Melbourne"))
    assert limit_reset.parse_reset(message, now) == now + delta


def test_relative_reset_rejects_non_unit_words() -> None:
    now = datetime(2026, 11, 12, 8, 0, tzinfo=ZoneInfo("UTC"))
    assert limit_reset.parse_reset("resets in 5 sessions", now) is None
    assert limit_reset.parse_reset("resets in a while", now) is None


def test_parse_reset_prefers_the_last_valid_match() -> None:
    now = datetime(2026, 11, 12, 8, 0, tzinfo=ZoneInfo("UTC"))
    multiline = "Intent prose: resets 11am (UTC)\nAttempt 1: resets in 2h\nLatest error: Resets in 45s"
    assert limit_reset.parse_reset(multiline, now) == now + timedelta(seconds=45)
    same_line = "Earlier resets 11am (UTC); Latest Resets in 51m58s"
    assert limit_reset.parse_reset(same_line, now) == now + timedelta(minutes=51, seconds=58)
    trailing_noise = "Error: Resets in 45s\nNote: resets in a while"
    assert limit_reset.parse_reset(trailing_noise, now) == now + timedelta(seconds=45)


def test_limit_reset_self_test_exits_zero() -> None:
    done = subprocess.run(
        [sys.executable, str(SCRIPTS / "limit_reset.py"), "--self-test"], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stderr
    assert "passed" in done.stdout
