import importlib.util
import json
import re
from pathlib import Path

import check_audit_log
import pytest

_p = Path(__file__).resolve().parents[1] / ".agents" / "scripts" / "stamp.py"
_s = importlib.util.spec_from_file_location("stamp", _p)
assert _s is not None and _s.loader is not None
stamp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(stamp)

STRICT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
ROW = {"failure": "f", "my_part": "m", "cost": "c", "rule": "r"}


def test_current_stamp_is_strict_utc() -> None:
    assert STRICT.match(stamp.current_stamp())


def test_now_command_prints_strict_stamp(capsys: pytest.CaptureFixture[str]) -> None:
    assert stamp.main(["now"]) == 0
    assert STRICT.match(capsys.readouterr().out.strip())


def test_ledger_append_takes_next_id_and_passes_the_ledger_checker(tmp_path: Path) -> None:
    ledger = tmp_path / "full.jsonl"
    seed = {
        **ROW,
        "id": "CF-0001",
        "created_at": "2026-11-26T22:36:23Z",
        "session_date": "2026-11-26",
        "category": "brief",
        "refs": [],
    }
    ledger.write_text(json.dumps(seed) + "\n")
    row = stamp.append_ledger_row("brief", ROW, ["holon-agentic-coder-ref-metadata#579"], ledger=ledger)
    assert row["id"] == "CF-0002"
    assert stamp.check_failure_ledger.check_lines(ledger.read_text().splitlines()) == []


def test_ledger_append_uses_highest_id_not_line_count(tmp_path: Path) -> None:
    rows = [{"id": "CF-0003"}, {"id": "CF-0001"}]
    assert stamp.next_failure_id(rows) == "CF-0004"


def test_unknown_category_is_refused_and_ledger_untouched(tmp_path: Path) -> None:
    ledger = tmp_path / "l.jsonl"
    ledger.write_text("")
    with pytest.raises(SystemExit):
        stamp.append_ledger_row("made-up", ROW, [], ledger=ledger)
    assert ledger.read_text() == ""


def test_empty_field_is_refused() -> None:
    with pytest.raises(SystemExit):
        stamp.ledger_row([], "brief", {**ROW, "rule": " "}, [], "2026-11-27T00:00:00Z")


def test_ledger_append_accepts_git_safety(tmp_path: Path) -> None:
    ledger = tmp_path / "l.jsonl"
    ledger.write_text("")
    row = stamp.append_ledger_row("git-safety", ROW, [], ledger=ledger)
    assert row["category"] == "git-safety"
    assert stamp.check_failure_ledger.check_lines(ledger.read_text().splitlines()) == []


def test_audit_entry_prepends_clock_stamped_heading_and_passes_check_audits(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    audits = tmp_path / "self-improvement-audits.md"
    audits.write_text("# Audits\n\n## Entries\n\n### 2026-11-26T21:10:00Z — Older\n\n- old\n", encoding="utf-8")
    monkeypatch.setattr(stamp, "AUDITS", audits)
    assert stamp.main(["audit-entry", "Fifth-Merge  Audit", "--bullet", "- **Trigger:** merge 5."]) == 0
    written_stamp = capsys.readouterr().out.strip()
    assert STRICT.match(written_stamp)
    text = audits.read_text(encoding="utf-8")
    assert text.startswith("# Audits\n\n## Entries\n\n### ")
    expected = f"### {written_stamp} — Fifth-Merge Audit\n\n- **Trigger:** merge 5.\n\n### 2026-11-26T21:10:00Z — Older"
    assert expected in text
    assert check_audit_log.audit_timestamp_problems(text, stamp.timestamps.utc_now()) == []


def test_audit_entry_into_empty_entries_and_error_cases(tmp_path: Path) -> None:
    audits = tmp_path / "self-improvement-audits.md"
    audits.write_text("# Audits\n\n## Entries\n", encoding="utf-8")
    written = stamp.append_audit_entry("Session-Start Audit", "2026-12-13T14:00:00Z", audits=audits)
    assert written == "2026-12-13T14:00:00Z"
    assert (
        audits.read_text(encoding="utf-8")
        == "# Audits\n\n## Entries\n\n### 2026-12-13T14:00:00Z — Session-Start Audit\n"
    )
    with pytest.raises(SystemExit, match="empty audit title"):
        stamp.append_audit_entry("   ", "2026-12-13T14:00:00Z", audits=audits)
    missing = tmp_path / "no-entries.md"
    missing.write_text("# Audits\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no '## Entries'"):
        stamp.append_audit_entry("Title", "2026-12-13T14:00:00Z", audits=missing)


def test_the_retired_per_file_subcommands_are_refused(capsys: pytest.CaptureFixture[str]) -> None:
    for command in ("touch", "created", "status", "note"):
        with pytest.raises(SystemExit):
            stamp.main([command, "1"])
    capsys.readouterr()


def test_timestamp_failure_messages_name_stamp_helper() -> None:
    now = stamp.timestamps.utc_now()
    problems = stamp.timestamps.stamp_problems("updated_at", "2026-01-01T00:00:00.123Z", now)
    assert problems and all(".agents/scripts/stamp.py" in p for p in problems)
