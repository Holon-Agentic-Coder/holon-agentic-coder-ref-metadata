import importlib.util
import json
import re
from pathlib import Path
from types import ModuleType

import pytest

_p = Path(__file__).resolve().parents[1] / ".agents" / "scripts" / "stamp.py"
_s = importlib.util.spec_from_file_location("stamp", _p)
assert _s is not None and _s.loader is not None
stamp = importlib.util.module_from_spec(_s)
_s.loader.exec_module(stamp)

STRICT = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
BEAN = (
    "---\n# holon-agentic-coder-ref-metadata-0900\ntitle: t\nstatus: todo\n"
    "created_at: 2026-01-01T00:00:00Z\nupdated_at: 2026-01-01T00:00:00.123Z\n---\n\nbody\n"
)
ROW = {"failure": "f", "my_part": "m", "cost": "c", "rule": "r"}


def updated_at(text: str) -> str:
    match = re.search(r"^updated_at: (.*)$", text, re.M)
    assert match is not None
    return match.group(1)


def test_current_stamp_is_strict_utc() -> None:
    assert STRICT.match(stamp.current_stamp())


def test_now_command_prints_strict_stamp(capsys: pytest.CaptureFixture[str]) -> None:
    assert stamp.main(["now"]) == 0
    assert STRICT.match(capsys.readouterr().out.strip())


def test_touch_command_updates_only_updated_at(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0900--t.md"
    bean.write_text(BEAN)
    monkeypatch.setattr(stamp, "BEANS", tmp_path)
    original = stamp.bean_file
    monkeypatch.setattr(stamp, "bean_file", lambda bean_id: original(bean_id, tmp_path))
    stamp.main(["touch", "0900"])
    text = bean.read_text()
    assert "created_at: 2026-01-01T00:00:00Z" in text
    updated = updated_at(text)
    assert STRICT.match(updated)
    assert text.endswith("body\n")


def test_created_command_sets_both_stamps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0900--t.md"
    bean.write_text(BEAN)
    original = stamp.bean_file
    monkeypatch.setattr(stamp, "bean_file", lambda bean_id: original(bean_id, tmp_path))
    stamp.main(["created", "0900"])
    stamps = re.findall(r"^(?:created|updated)_at: (.*)$", bean.read_text(), re.M)
    assert len(stamps) == 2 and all(STRICT.match(s) for s in stamps)


def test_status_command_sets_status_and_updated_at(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0900--t.md"
    bean.write_text(BEAN)
    original = stamp.bean_file
    monkeypatch.setattr(stamp, "bean_file", lambda bean_id: original(bean_id, tmp_path))
    assert stamp.main(["status", "0900", "completed"]) == 0
    text = bean.read_text()
    assert re.search(r"^status: completed$", text, re.M)
    assert "status: todo" not in text
    assert "created_at: 2026-01-01T00:00:00Z" in text
    assert STRICT.match(updated_at(text))
    assert text.endswith("body\n")


def test_status_command_refuses_an_unknown_status(tmp_path: Path) -> None:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0900--t.md"
    bean.write_text(BEAN)
    with pytest.raises(SystemExit):
        stamp.main(["status", "0900", "done"])
    with pytest.raises(SystemExit):
        stamp.set_status(bean, "done", "2026-11-27T00:00:00Z")
    assert bean.read_text() == BEAN


def test_missing_stamp_field_is_added(tmp_path: Path) -> None:
    bean = tmp_path / "b.md"
    bean.write_text("---\ntitle: t\n---\nbody\n")
    stamp.set_frontmatter_stamp(bean, "updated_at", "2026-11-27T00:00:00Z")
    assert bean.read_text() == "---\ntitle: t\nupdated_at: 2026-11-27T00:00:00Z\n---\nbody\n"


def test_unknown_bean_is_refused(tmp_path: Path) -> None:
    with pytest.raises(SystemExit):
        stamp.bean_file("0999", tmp_path)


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
    row = stamp.append_ledger_row("brief", ROW, ["bean 0579"], ledger=ledger)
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


def test_bean_checker_accepts_a_touched_bean(tmp_path: Path) -> None:
    check_path = Path(__file__).resolve().parents[1] / ".agents" / "scripts" / "timestamps.py"
    spec = importlib.util.spec_from_file_location("timestamps_under_test", check_path)
    assert spec is not None and spec.loader is not None
    timestamps = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(timestamps)
    bean = tmp_path / "b.md"
    bean.write_text(BEAN)
    stamp.set_frontmatter_stamp(bean, "updated_at", stamp.current_stamp())
    value = updated_at(bean.read_text())
    assert timestamps.stamp_problems("updated_at", value, timestamps.utc_now()) == []
    assert timestamps.stamp_problems("updated_at", "2026-01-01T00:00:00.123Z", timestamps.utc_now())


def test_touch_finds_the_bean_when_other_slugs_mention_its_id(tmp_path: Path) -> None:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0153--remove-comments.md"
    bean.write_text(BEAN)
    (tmp_path / "holon-agentic-coder-ref-metadata-0604--starve-behind-0153-slices.md").write_text(BEAN)
    (tmp_path / "holon-agentic-coder-ref-metadata-0608--deleted-by-0153-slices.md").write_text(BEAN)
    assert stamp.bean_file("0153", tmp_path) == bean


def test_a_missing_bean_id_still_fails(tmp_path: Path) -> None:
    (tmp_path / "holon-agentic-coder-ref-metadata-0604--starve-behind-0153-slices.md").write_text(BEAN)
    with pytest.raises(SystemExit, match="found 0"):
        stamp.bean_file("0153", tmp_path)


NOTE_BEAN_HEAD = (
    "---\n# holon-agentic-coder-ref-metadata-0900\ntitle: t\nstatus: todo\n"
    "created_at: 2026-01-01T00:00:00Z\nupdated_at: 2026-01-01T00:00:00Z\n---\n\n"
)


def _note_bean(tmp_path: Path, body: str) -> Path:
    bean = tmp_path / "holon-agentic-coder-ref-metadata-0900--t.md"
    bean.write_text(NOTE_BEAN_HEAD + body)
    return bean


def _use_tmp_beans(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    original = stamp.bean_file
    monkeypatch.setattr(stamp, "bean_file", lambda bean_id: original(bean_id, tmp_path))


def test_note_into_empty_notes_followed_by_acceptance(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bean = _note_bean(tmp_path, "## Notes\n\n## Acceptance\n\n- a\n\n## Resolution\n")
    _use_tmp_beans(monkeypatch, tmp_path)
    stamp.main(["note", "0900", "launched  flow-x"])
    text = bean.read_text()
    note = re.search(r"^- (\S+): launched flow-x$", text, re.M)
    assert note and STRICT.match(note.group(1))
    assert updated_at(text) == note.group(1)
    assert f"## Notes\n\n- {note.group(1)}: launched flow-x\n\n## Acceptance\n\n- a\n" in text


def test_note_appends_after_existing_notes_and_passes_layout_check(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    bean = _note_bean(tmp_path, "## Notes\n\n- earlier\n\n## Acceptance\n\n- a\n\n## Resolution\n")
    _use_tmp_beans(monkeypatch, tmp_path)
    stamp.main(["note", "0900", "second"])
    text = bean.read_text()
    assert re.search(r"- earlier\n- \S+: second\n\n## Acceptance\n", text)
    check_beans = _load_check_beans()
    assert check_beans.layout_problems(900, "todo", text) == []


def test_note_when_notes_is_the_last_section(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    bean = _note_bean(tmp_path, "## Acceptance\n\n- a\n\n## Notes\n")
    _use_tmp_beans(monkeypatch, tmp_path)
    stamp.main(["note", "0900", "tail"])
    assert re.search(r"## Notes\n\n- \S+: tail$", bean.read_text())


def test_note_without_notes_section_is_refused(tmp_path: Path) -> None:
    bean = _note_bean(tmp_path, "## Acceptance\n\n- a\n")
    with pytest.raises(SystemExit, match="no '## Notes'"):
        stamp.append_note(bean, "x", "2026-12-05T00:00:00Z")


def test_empty_note_is_refused(tmp_path: Path) -> None:
    bean = _note_bean(tmp_path, "## Notes\n")
    with pytest.raises(SystemExit, match="empty note"):
        stamp.append_note(bean, "  ", "2026-12-05T00:00:00Z")


@pytest.mark.parametrize(
    "reference",
    [
        "0900",
        "900",
        "holon-agentic-coder-ref-metadata-0900",
        "holon-agentic-coder-ref-metadata-0900--t",
        "holon-agentic-coder-ref-metadata-0900--t.md",
        ".beans/holon-agentic-coder-ref-metadata-0900--t.md",
    ],
)
def test_bean_file_accepts_short_and_full_ids(tmp_path: Path, reference: str) -> None:
    bean = _note_bean(tmp_path, "## Notes\n")
    assert stamp.bean_file(reference, tmp_path) == bean


def test_bean_file_refuses_a_non_id(tmp_path: Path) -> None:
    with pytest.raises(SystemExit, match="not a bean id"):
        stamp.bean_file("bean-abc", tmp_path)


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
    check_beans = _load_check_beans()
    assert check_beans.check_audits(text, stamp.timestamps.utc_now()) == []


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


def test_timestamp_failure_messages_name_stamp_helper() -> None:
    now = stamp.timestamps.utc_now()
    problems = stamp.timestamps.stamp_problems("updated_at", "2026-01-01T00:00:00.123Z", now)
    assert problems and all(".agents/scripts/stamp.py" in p for p in problems)
    check_beans = _load_check_beans()
    bean_text = BEAN.replace("updated_at: 2026-01-01T00:00:00.123Z", "updated_at: 2025-01-01T00:00:00Z").replace(
        "created_at: 2026-01-01T00:00:00Z", 'created_at: "2026-01-01T00:00:00Z"'
    )
    bean_problems = check_beans.check_bean(Path("holon-agentic-coder-ref-metadata-0900--t.md"), bean_text, now, None)
    assert bean_problems and any(".agents/scripts/stamp.py" in p for p in bean_problems)


def _load_check_beans() -> ModuleType:
    path = Path(__file__).resolve().parents[1] / ".agents" / "scripts" / "check_beans.py"
    spec = importlib.util.spec_from_file_location("check_beans_for_stamp", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
