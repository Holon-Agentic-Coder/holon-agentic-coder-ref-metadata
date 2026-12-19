from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from intent_coverage_text import RESERVED_COVERAGE_KEYS, item_key

COMMENT_BOX_ITEM = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+\[[ xX]\]\s*(.*\S)\s*$")


def comment_box_items(comments: Iterable[str] | None) -> list[str]:
    return [
        match.group(1)
        for comment in comments or ()
        for match in (COMMENT_BOX_ITEM.match(line) for line in comment.splitlines())
        if match
    ]


def _full_text_for(prefix_key: str, item_by_key: Mapping[str, str]) -> str | None:
    wanted = item_key(prefix_key)
    owners = [text for key, text in item_by_key.items() if len(key) > len(wanted) and key.startswith(wanted)]
    return owners[0] if len(owners) == 1 else None


def expand_prefix_keys(record: Mapping[str, object], items: Iterable[str]) -> tuple[dict[str, object], int]:
    item_by_key = {item_key(item): item for item in items}
    known = set(item_by_key)
    expanded = dict(record)
    count = 0
    for key, value in record.items():
        if key in RESERVED_COVERAGE_KEYS or not isinstance(value, str) or item_key(key) in known:
            continue
        full = _full_text_for(key, item_by_key)
        if full is not None and full not in expanded:
            expanded[full] = value
            count += 1
    excluded = record.get("excluded")
    if isinstance(excluded, dict):
        wide = dict(excluded)
        for key, entry in excluded.items():
            if item_key(str(key)) in known:
                continue
            full = _full_text_for(str(key), item_by_key)
            if full is not None and full not in wide:
                wide[full] = entry
                count += 1
        expanded["excluded"] = wide
    return expanded, count
