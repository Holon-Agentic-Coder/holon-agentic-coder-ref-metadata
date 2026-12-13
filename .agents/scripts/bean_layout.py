#!/usr/bin/env python3
from __future__ import annotations

import re
from typing import Any

LAYOUT_STATUSES = {"todo", "in-progress"}
SECTION_ORDER = ("Notes", "Acceptance", "Resolution")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
ACCEPTANCE_ITEM = re.compile(r"^(?:[-*]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(\S.*)$")
NOTE_LIKE_ITEM = re.compile(r"^\**(?:\d{4}-\d{2}-\d{2}|(?:re)?launch(?:ed)?\b|resumed\b|progress\b|status\b)", re.I)


def _strip_quotes(raw: str) -> tuple[str, bool]:
    if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in ('"', "'"):
        return raw[1:-1], True
    if len(raw) >= 1 and raw[0] in ('"', "'"):
        return raw, True
    return raw, False


def _assign_scalar(fields: dict[str, Any], quoted: set[str], key: str, raw: str, allow_empty_list: bool) -> None:
    unquoted, was_quoted = _strip_quotes(raw.strip())
    if was_quoted:
        quoted.add(key)
        fields[key] = unquoted
    else:
        fields[key] = [] if allow_empty_list and unquoted == "" else unquoted


def _flush_continuation(fields: dict[str, Any], quoted: set[str], key: str | None, continuation: list[str]) -> None:
    if key and continuation:
        _assign_scalar(fields, quoted, key, " ".join(continuation), allow_empty_list=False)
        continuation.clear()


def parse_frontmatter(text: str) -> dict[str, Any] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields, positions, quoted = dict[str, Any](), dict[str, int](), set[str]()
    heading_id, key, continuation = None, None, list[str]()
    for n, line in enumerate(lines[1:], 2):
        if line.strip() == "---":
            _flush_continuation(fields, quoted, key, continuation)
            return {"fields": fields, "positions": positions, "heading_id": heading_id, "quoted": quoted}
        if line.startswith("# "):
            _flush_continuation(fields, quoted, key, continuation)
            heading_id = line[2:].strip()
            continue
        if line.startswith("  - ") and key:
            continuation.clear()
            fields.setdefault(key, []).append(line[4:].strip().strip('"'))
            continue
        if line.startswith((" ", "\t")) and key and (fields.get(key) == [] or continuation):
            continuation.append(line.strip())
            continue
        if ":" in line and not line.startswith(" "):
            _flush_continuation(fields, quoted, key, continuation)
            key, _, value = line.partition(":")
            _assign_scalar(fields, quoted, key, value, allow_empty_list=True)
            positions[key] = n
    return None


def body_lines(text: str) -> list[tuple[int, str]]:
    lines = text.splitlines()
    closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), len(lines) - 1)
    return list(enumerate(lines[closing + 1 :], closing + 2))


def sections(text: str) -> list[dict[str, Any]]:
    found, fenced = [], False
    current: dict[str, Any] | None = None
    for n, line in body_lines(text):
        if FENCE.match(line):
            fenced = not fenced
        heading = None if fenced else HEADING.match(line)
        if heading:
            current = {"line": n, "level": len(heading.group(1)), "title": heading.group(2), "body": []}
            found.append(current)
        elif current is not None:
            current["body"].append((n, line))
    return found


def is_acceptance(title: str) -> bool:
    return title.lower().startswith("acceptance")


def acceptance_items(section: dict[str, Any]) -> list[str]:
    return [item.group(1) for _, line in section["body"] if (item := ACCEPTANCE_ITEM.match(line))]


def acceptance_body_problems(section: dict[str, Any]) -> list[str]:
    after_item = False
    for n, line in section["body"]:
        if not line.strip():
            continue
        item = ACCEPTANCE_ITEM.match(line)
        if item and NOTE_LIKE_ITEM.match(item.group(1)):
            return [f"line {n}: a dated or launch/progress note sits under Acceptance; add it with stamp.py note"]
        if item:
            after_item = True
        elif not (after_item and line.startswith((" ", "\t"))):
            return [f"line {n}: Acceptance holds a line that is not a list item; notes go under ## Notes"]
    return []


def nesting_problems(found: list[dict[str, Any]]) -> list[str]:
    problems, inside = [], False
    for section in found:
        acceptance = is_acceptance(section["title"])
        if acceptance and section["level"] != 2:
            problems.append(f"line {section['line']}: '{section['title']}' must be a top-level '## Acceptance' heading")
        if section["level"] <= 2:
            inside = acceptance and section["level"] == 2
        elif inside:
            problems.append(f"line {section['line']}: heading '{section['title']}' sits inside the acceptance section")
    return problems


def required_section_problems(found: list[dict[str, Any]]) -> list[str]:
    top = [section["title"] for section in found if section["level"] == 2]
    missing = [name for name in SECTION_ORDER if name not in top]
    if missing:
        return [f"missing top-level section(s): {', '.join('## ' + name for name in missing)}"]
    positions = [top.index(name) for name in SECTION_ORDER]
    if positions != sorted(positions):
        return ["top-level sections must run ## Notes, ## Acceptance, ## Resolution in that order"]
    acceptance = next(section for section in found if section["level"] == 2 and section["title"] == "Acceptance")
    return [] if acceptance_items(acceptance) else ["## Acceptance lists no items"]


def layout_problems(number: int, status: str | None, text: str, layout_from: int = 761) -> list[str]:
    if status not in LAYOUT_STATUSES:
        return []
    found = sections(text)
    problems = nesting_problems(found)
    for section in (s for s in found if s["level"] == 2 and is_acceptance(s["title"])):
        problems += acceptance_body_problems(section)
    if number >= layout_from:
        problems += required_section_problems(found)
    return problems
