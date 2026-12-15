from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path

import archive_old_project_done as archiver


def test_select_items_archives_only_old_unarchived_done_cards() -> None:
    now = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)
    items = [
        archiver.ProjectItemRecord("ITEM_RECENT_DONE", False, "Done", now, now),
        archiver.ProjectItemRecord("ITEM_OLD_OPEN", False, "Ready", now - timedelta(days=30), None),
        archiver.ProjectItemRecord("ITEM_OLD_DONE", False, "Done", now - timedelta(days=10), now - timedelta(days=10)),
        archiver.ProjectItemRecord("ITEM_NEW_DONE", False, "Done", now - timedelta(days=2), now - timedelta(days=2)),
        archiver.ProjectItemRecord(
            "ITEM_ALREADY_ARCHIVED", True, "Done", now - timedelta(days=30), now - timedelta(days=30)
        ),
    ]
    assert archiver.select_items_to_archive(items, days=7, now=now) == ["ITEM_OLD_DONE"]


def test_archive_stale_done_cards_batches_fetched_items_and_dry_run_archives_nothing() -> None:
    now = datetime(2026, 12, 14, 0, 0, tzinfo=UTC)
    old = now - timedelta(days=10)
    items = [archiver.ProjectItemRecord(f"ITEM_{i}", False, "Done", old, old) for i in range(5)]
    batches: list[list[str]] = []

    def archive(_project: str, chunk: list[str]) -> int:
        batches.append(chunk)
        return len(chunk)

    sleeps: list[float] = []

    def run(*, apply: bool = True, batch_size: int = 20) -> tuple[int, int]:
        return archiver.archive_stale_done_cards(
            days=7,
            apply=apply,
            batch_size=batch_size,
            now=now,
            fetch_fn=lambda _p: items,
            archive_fn=archive,
            sleep_fn=sleeps.append,
        )

    assert run(apply=False) == (5, 0)
    assert batches == []
    assert run(batch_size=2) == (5, 5)
    assert [len(b) for b in batches] == [2, 2, 1]
    assert len(sleeps) == 2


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
