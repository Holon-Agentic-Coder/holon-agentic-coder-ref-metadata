from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SLOT_TABLE = Path(__file__).resolve().parents[1] / ".agents" / "slot-table.json"
ROW_FIELDS = {"slot_id", "agent", "model", "runner_class", "env_var_names", "enabled"}


def load_rows() -> list[dict[str, Any]]:
    return json.loads(SLOT_TABLE.read_text(encoding="utf-8"))


def test_slot_table_rows_are_accepted_by_watch_slots() -> None:
    rows = load_rows()

    assert len({row["slot_id"] for row in rows}) == len(rows)
    for row in rows:
        assert set(row) == ROW_FIELDS
        assert re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", str(row["slot_id"]))
        assert all(re.fullmatch(r"[A-Z_][A-Z0-9_]*", name) for name in row["env_var_names"])


def test_slot_table_holds_eight_antigravity_slots_on_neon() -> None:
    rows = load_rows()

    assert [row["slot_id"] for row in rows] == [f"agy-{number}" for number in range(1, 9)]
    assert {(row["agent"], row["model"], row["runner_class"], row["enabled"]) for row in rows} == {
        ("antigravity-agent", "gemini-4-neon", "hosted", True)
    }


def test_every_slot_passes_the_limit_wait_on_to_its_flow() -> None:
    # why: a slot hands a flow only the variables its row names, and a flow without this one parks after an hour
    assert all("HOLON_LIMIT_WAIT_MAX_SECONDS" in row["env_var_names"] for row in load_rows())
