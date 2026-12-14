from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import archive_old_project_done as archiver


def _write_bean(beans_dir: Path, bean_id: str, status: str, updated_at: str) -> None:
    content = (
        f"---\n# holon-agentic-coder-ref-metadata-{bean_id}\n"
        f'title: "bean {bean_id}"\n'
        f"status: {status}\n"
        f"updated_at: {updated_at}\n---\n"
    )
    (beans_dir / f"holon-agentic-coder-ref-metadata-{bean_id}--test.md").write_text(content, encoding="utf-8")


def test_select_items_archives_old_beans_and_old_native_done_only(tmp_path: Path) -> None:
    now = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)
    beans_dir = tmp_path / ".beans"
    beans_dir.mkdir()
    _write_bean(beans_dir, "0001", "completed", "2026-12-01T00:00:00Z")
    _write_bean(beans_dir, "0002", "completed", "2026-12-12T00:00:00Z")
    _write_bean(beans_dir, "0003", "todo", "2026-11-01T00:00:00Z")

    mapping_path = tmp_path / "map.json"
    mapping_path.write_text(
        json.dumps(
            {
                "0001": {"project_item_id": "ITEM_OLD_BEAN"},
                "0002": {"project_item_id": "ITEM_RECENT_BEAN"},
                "0003": {"project_item_id": "ITEM_OLD_OPEN_BEAN"},
            }
        ),
        encoding="utf-8",
    )

    old_bean_ids = archiver.collect_old_bean_item_ids(beans_dir, mapping_path, days=7, now=now)
    assert old_bean_ids == {"ITEM_OLD_BEAN"}

    items = [
        archiver.ProjectItemRecord("ITEM_OLD_BEAN", False, "Done", now, now),
        archiver.ProjectItemRecord("ITEM_RECENT_BEAN", False, "Done", now, now),
        archiver.ProjectItemRecord("ITEM_OLD_OPEN_BEAN", False, "Ready", now - timedelta(days=30), None),
        archiver.ProjectItemRecord(
            "ITEM_NATIVE_OLD_DONE", False, "Done", now - timedelta(days=10), now - timedelta(days=10)
        ),
        archiver.ProjectItemRecord(
            "ITEM_NATIVE_RECENT_DONE", False, "Done", now - timedelta(days=2), now - timedelta(days=2)
        ),
        archiver.ProjectItemRecord(
            "ITEM_ALREADY_ARCHIVED", True, "Done", now - timedelta(days=30), now - timedelta(days=30)
        ),
    ]
    selected = archiver.select_items_to_archive(items, old_bean_ids, days=7, now=now)
    assert selected == ["ITEM_OLD_BEAN", "ITEM_NATIVE_OLD_DONE"]


def test_maybe_archive_stale_done_respects_interval_and_fails_open(tmp_path: Path) -> None:
    calls: list[datetime] = []
    t0 = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)

    def fake_runner(**kwargs: object) -> tuple[int, int]:
        now_val = kwargs["now"]
        assert isinstance(now_val, datetime)
        calls.append(now_val)
        return 3, 3

    note1 = archiver.maybe_archive_stale_done(
        tmp_path, days=7, interval_seconds=1800, now_fn=lambda: t0, archive_runner=fake_runner
    )
    assert note1 == "ARCHIVE_DONE archived=3/3 (older than 7d)"
    assert len(calls) == 1

    note2 = archiver.maybe_archive_stale_done(
        tmp_path,
        days=7,
        interval_seconds=1800,
        now_fn=lambda: t0 + timedelta(seconds=600),
        archive_runner=fake_runner,
    )
    assert note2 is None
    assert len(calls) == 1

    note3 = archiver.maybe_archive_stale_done(
        tmp_path,
        days=7,
        interval_seconds=1800,
        now_fn=lambda: t0 + timedelta(seconds=1801),
        archive_runner=fake_runner,
    )
    assert note3 == "ARCHIVE_DONE archived=3/3 (older than 7d)"
    assert len(calls) == 2

    def boom(**_kwargs: object) -> tuple[int, int]:
        raise RuntimeError("rate limited")

    err_note = archiver.maybe_archive_stale_done(
        tmp_path,
        days=7,
        interval_seconds=0,
        now_fn=lambda: t0 + timedelta(seconds=4000),
        archive_runner=boom,
    )
    assert err_note == "ARCHIVE_DONE error: rate limited"
