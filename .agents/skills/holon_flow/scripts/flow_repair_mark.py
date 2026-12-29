from __future__ import annotations

import json
from collections.abc import Mapping
from pathlib import Path


def checkpoint_allows_repair(checkpoint: Path | None) -> bool:
    if checkpoint is None:
        return False
    try:
        data = json.loads(checkpoint.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    recorded = [holder.get("intent_data") for holder in (data, data.get("context")) if isinstance(holder, dict)]
    return any(isinstance(intent, dict) and intent.get("repairs_base") is True for intent in recorded)


def unproven_repair_refusal(
    intent_data: Mapping[str, object], checkpoint: Path | None, repairs_issue: str | None
) -> str | None:
    if repairs_issue is not None or intent_data.get("repairs_base") is not True or checkpoint_allows_repair(checkpoint):
        return None
    # why: the engine copies the mark into the checkpoint, where it lets every later resume skip the base check
    return (
        "Refusing to start: the intent declares repairs_base, but no launch was allowed to repair the base. Pass "
        "--repairs-base <issue> naming the open critical issue for the red base, or drop repairs_base from the intent."
    )
