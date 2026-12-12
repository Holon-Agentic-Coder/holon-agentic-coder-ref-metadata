from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def _load_table(name: str) -> Any:
    return json.loads(Path(__file__).with_name(name).read_text(encoding="utf-8"))


_NARRATIVE = _load_table("prioritise_beans_narrative.json")
_OVERRIDE_TABLES = _load_table("prioritise_beans_overrides.json")

EXECUTIVE_SUMMARY_NARRATIVE: list[str] = _NARRATIVE["executive_summary_narrative"]
EXECUTIVE_SUMMARY_UPDATE: list[str] = _NARRATIVE["executive_summary_update"]
MILESTONES_HEADING: str = _NARRATIVE["milestones_heading"]
MILESTONES: list[str] = _NARRATIVE["milestones"]
NEXT_EXECUTION_SEQUENCE: list[str] = _NARRATIVE["next_execution_sequence"]
OVERRIDES: dict[str, dict[str, str]] = _OVERRIDE_TABLES["overrides"]
OUT_OF_AUDIT_SCOPE: dict[str, dict[str, str]] = _OVERRIDE_TABLES["out_of_audit_scope"]
