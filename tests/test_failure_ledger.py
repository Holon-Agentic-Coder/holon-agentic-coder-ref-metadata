import importlib.util
import json
from datetime import UTC, datetime
from pathlib import Path

_p = Path(__file__).resolve().parents[1] / ".agents" / "scripts" / "check_failure_ledger.py"
_s = importlib.util.spec_from_file_location("check_failure_ledger", _p)
assert _s is not None and _s.loader is not None
m = importlib.util.module_from_spec(_s)
_s.loader.exec_module(m)


EVIDENCE_NOW = datetime(2026, 11, 26, 23, 7, 49, tzinfo=UTC)


def _entry(n: int, **kw: object) -> str:
    e: dict[str, object] = {k: "x" for k in m.REQUIRED}
    e.update(id=f"CF-{n:04d}", category="brief", refs=[], created_at="2026-11-26T22:36:23Z")
    e.update(kw)
    return json.dumps(e)


def test_real_ledger_is_valid() -> None:
    lines = [x for x in m.LEDGER.read_text().splitlines() if x.strip()]
    assert len(lines) >= 9
    assert m.check_lines(lines) == []


def test_detects_bad_json_missing_field_and_gap() -> None:
    assert m.check_lines(["{nope"])
    assert m.check_lines([json.dumps({"id": "CF-0001"})])
    assert m.check_lines([_entry(1), _entry(3)])
    assert m.check_lines([_entry(1, category="other")])


def test_duplicate_ids_are_refused() -> None:
    rows = [_entry(n) for n in range(1, 4)] + [_entry(20), _entry(21)]
    rows[3], rows[4] = _entry(2), _entry(3)
    assert any("duplicate id CF-0002" in e for e in m.check_lines(rows))


def _real_lines() -> list[str]:
    return [x for x in m.LEDGER.read_text().splitlines() if x.strip()]


def test_new_duplicate_id_still_fails_on_real_ledger() -> None:
    lines = _real_lines()
    last_stamp = json.loads(lines[-1])["created_at"]
    now = m.timestamps.parse_strict(last_stamp)
    row = json.loads(lines[0])
    row.update(id="CF-0028", created_at=last_stamp)
    errors = m.check_lines(lines + [json.dumps(row)], now=now)
    assert any("duplicate id CF-0028" in e for e in errors)


def test_next_row_continues_from_highest_id_on_real_ledger() -> None:
    lines = _real_lines()
    highest = max(m.ledger_number(json.loads(line)["id"]) for line in lines)
    last_stamp = json.loads(lines[-1])["created_at"]
    now = m.timestamps.parse_strict(last_stamp)
    row = json.loads(lines[0])
    row.update(id=f"CF-{highest + 1:04d}", created_at=last_stamp)
    assert m.check_lines(lines + [json.dumps(row)], now=now) == []
    row.update(id=f"CF-{highest + 3:04d}")
    assert any("not sequential" in e for e in m.check_lines(lines + [json.dumps(row)], now=now))


def test_append_only() -> None:
    head = [_entry(1), _entry(2)]
    assert m.check_append_only(head + [_entry(3)], head) == []
    assert m.check_append_only([_entry(1), _entry(2, rule="y")], head)
    assert m.check_append_only([_entry(1)], head)


def test_today_s_invented_ledger_times_fail_before_cleanup() -> None:
    before = [
        _entry(1, created_at="2026-11-27T00:00:00Z"),
        _entry(2, created_at="2026-11-27T00:00:00Z"),
        _entry(3, created_at="2026-11-26T22:36:23Z"),
    ]
    errors = m.check_lines(before, now=EVIDENCE_NOW)
    assert any("in the future" in e for e in errors)
    assert any("ordered" in e for e in errors)


def test_corrected_ledger_times_pass() -> None:
    after = [_entry(n, created_at="2026-11-26T22:36:23Z") for n in (1, 2, 3)]
    assert m.check_lines(after, now=EVIDENCE_NOW) == []


def test_row_after_its_commit_fails() -> None:
    commit = datetime(2026, 11, 26, 22, 0, 0, tzinfo=UTC)
    assert m.check_lines([_entry(1)], written_at=[commit], now=EVIDENCE_NOW)


def test_malformed_ledger_timestamp_fails() -> None:
    assert m.check_lines([_entry(1, created_at="2026-11-26T22:36Z")], now=EVIDENCE_NOW)


def test_append_only_allows_correcting_a_stamp_that_postdates_its_commit() -> None:
    commit = datetime(2026, 11, 26, 22, 54, 22, tzinfo=UTC)
    head = [_entry(1, created_at="2026-11-27T00:00:00Z")]
    fixed = [_entry(1, created_at="2026-11-26T22:36:23Z")]
    assert m.check_append_only(fixed, head, [commit]) == []
    assert m.check_append_only(fixed, head, None)
    valid_head = [_entry(1, created_at="2026-11-26T22:00:00Z")]
    assert m.check_append_only(fixed, valid_head, [commit])
    assert m.check_append_only([_entry(1, created_at="2026-11-26T22:36:23Z", rule="y")], head, [commit])


def test_halt_coverage_flags_uncovered_halt_and_passes_covered_and_quota() -> None:
    runs = [
        {"slug": "demo-halt", "status": "failed", "halt_kind": "failed", "end": "2026-12-13T16:10:00Z"},
        {"slug": "demo-quota", "status": "parked_quota", "halt_kind": "quota", "end": "2026-12-13T16:12:00Z"},
        {"slug": "demo-ok", "status": "completed", "halt_kind": None, "end": "2026-12-13T16:15:00Z"},
        {"slug": "old-halt", "status": "failed", "halt_kind": "failed", "end": "2026-12-13T15:00:00Z"},
    ]
    missing = m.check_halt_coverage(runs, [], since="2026-12-13T16:00:00Z")
    assert len(missing) == 1 and "demo-halt" in missing[0]

    stale_row = [{"id": "CF-0222", "created_at": "2026-12-13T16:05:00Z", "failure": "demo-halt", "refs": []}]
    assert len(m.check_halt_coverage(runs, stale_row, since="2026-12-13T16:00:00Z")) == 1

    valid_row = [{"id": "CF-0222", "created_at": "2026-12-13T16:11:00Z", "failure": "demo-halt halted", "refs": []}]
    assert m.check_halt_coverage(runs, valid_row, since="2026-12-13T16:00:00Z") == []
