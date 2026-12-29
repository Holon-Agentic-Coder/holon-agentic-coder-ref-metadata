import json
import re
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parent.parent
SLEEP = re.compile(r"\b(?:sleep|sleep_fn)\(|\.(?:wait|control)\((?:\w+, \d+, )?(?!\)|None\)|\[|timeout=)[^)]")
KINDS = {"no", "after-failure", "timer"}


def sleeping_scripts(root: Path) -> set[str]:
    scripts = (path for path in (root / ".agents").rglob("*.py"))
    return {str(path.relative_to(root)) for path in scripts if SLEEP.search(path.read_text(encoding="utf-8"))}


def problems(root: Path, entries: list[dict[str, Any]]) -> list[str]:
    listed = {entry["file"]: entry for entry in entries}
    found = sleeping_scripts(root)
    unlisted = [f"{name} sleeps: wait for an event, or list it with the reason" for name in sorted(found - set(listed))]
    stale = [f"{name} no longer sleeps: take it off the list" for name in sorted(set(listed) - found)]
    bare = [
        f"{name} needs github and why" for name, one in listed.items() if one["github"] not in KINDS or not one["why"]
    ]
    return [*unlisted, *stale, *bare]


def test_each_script_that_sleeps_is_listed_with_the_reason_no_event_serves_it() -> None:
    entries = json.loads((ROOT / ".agents" / "timed-waits.json").read_text(encoding="utf-8"))
    assert problems(ROOT, entries) == []


@pytest.mark.parametrize(
    ("source", "entries", "problem"),
    [
        ("time.sleep(60)", [], "wait for an event"),
        ("done()", [{"file": ".agents/new.py", "github": "no", "why": "x"}], "no longer sleeps"),
        ("sleep(5)", [{"file": ".agents/new.py", "github": "no", "why": ""}], "needs github and why"),
    ],
)
def test_a_new_timer_a_stale_entry_and_a_missing_reason_fail(
    tmp_path: Path, source: str, entries: list[dict[str, Any]], problem: str
) -> None:
    (tmp_path / ".agents").mkdir()
    (tmp_path / ".agents" / "new.py").write_text(source)
    assert [problem in text for text in problems(tmp_path, entries)] == [True]
