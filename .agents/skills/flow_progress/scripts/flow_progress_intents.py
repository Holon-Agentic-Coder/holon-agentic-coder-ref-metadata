from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path

from flow_progress_models import GOAL_ISSUE_RE, INTENT_FILE_RE, IntentMapping
from flow_progress_project import normalize_issue_num


def _infer_repo_from_intent(slug: str, data: dict[str, object]) -> str:
    url = str(data.get("issue_url") or "").lower()
    if "/holon-coherence/" in url:
        return "Coherence"
    if "/holon-agentic-coder/" in url:
        return "HAC"
    if "/holon-agentic-coder-ref-metadata/" in url:
        return "harness"
    for prefix, name in (("coh-", "Coherence"), ("hac-", "HAC"), ("dev-env-", "dev-env"), ("harness-", "harness")):
        if slug.startswith(prefix):
            return name
    return ""


def _append_issue_nums(nums: list[str], raw_values: Iterable[object]) -> None:
    for item in raw_values:
        if (norm := normalize_issue_num(item)) is not None and norm not in nums:
            nums.append(norm)


def _issue_nums_from_intent(raw_prefix: str, data: dict[str, object]) -> list[str]:
    nums: list[str] = []
    _append_issue_nums(nums, [data.get("issue_number")])
    if isinstance(raw_list := data.get("issue_numbers"), list):
        _append_issue_nums(nums, raw_list)
    if nums:
        return nums
    for field in (data.get("goal"), data.get("rationale")):
        if isinstance(field, str):
            _append_issue_nums(nums, GOAL_ISSUE_RE.findall(field))
    if not nums:
        _append_issue_nums(nums, re.findall(r"\d+", raw_prefix))
    return nums


def _read_intent_json(entry: Path) -> dict[str, object]:
    try:
        data = json.loads(entry.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def scan_intents(todo_dir: Path) -> list[IntentMapping]:
    intents: list[IntentMapping] = []
    if not todo_dir.is_dir():
        return intents

    for entry in sorted(todo_dir.iterdir()):
        match = INTENT_FILE_RE.match(entry.name)
        if not match or not entry.is_file():
            continue
        data = _read_intent_json(entry)
        file_slug = match.group(2)
        raw_slug = data.get("slug")
        slug = raw_slug.strip() if isinstance(raw_slug, str) and raw_slug.strip() else file_slug
        intents.append(
            IntentMapping(
                path=entry,
                slug=slug,
                issue_nums=_issue_nums_from_intent(match.group(1), data),
                file_slug=file_slug,
                repo_name=_infer_repo_from_intent(slug, data),
            )
        )
    return intents
