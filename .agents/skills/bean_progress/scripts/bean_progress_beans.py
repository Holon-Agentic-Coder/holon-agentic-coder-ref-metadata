from __future__ import annotations

import contextlib
import json
import re
from pathlib import Path
from typing import Any

from bean_progress_models import BEAN_FILE_RE, INTENT_FILE_RE, BeanRecord, IntentMapping


def _strip_paired_quotes(text: str) -> str:
    if len(text) >= 2 and (
        (text.startswith('"') and text.endswith('"')) or (text.startswith("'") and text.endswith("'"))
    ):
        return text[1:-1]
    return text


FRONTMATTER_KEY_RE = re.compile(r"^([A-Za-z0-9_]+):\s*(.*)$")


FRONTMATTER_ITEM_RE = re.compile(r"^\s+-\s*(.*)$")


def _frontmatter_block(lines: list[str]) -> list[str]:
    block: list[str] = []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        block.append(line)
    return block


def _is_continuation(line: str) -> bool:
    return bool(line.strip()) and line[0].isspace()


def _continuation_value(block: list[str]) -> str | list[str]:
    list_items: list[str] = []
    folded_parts: list[str] = []
    is_list = False
    for line in block:
        item_match = FRONTMATTER_ITEM_RE.match(line)
        if item_match:
            is_list = True
            item_val = _strip_paired_quotes(item_match.group(1).strip())
            if item_val:
                list_items.append(item_val)
        elif not is_list:
            folded_parts.append(line.strip())
    if is_list:
        return list_items
    return _strip_paired_quotes(" ".join(folded_parts)) if folded_parts else ""


def parse_frontmatter(content: str) -> dict[str, Any]:
    lines = content.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}

    fm_lines = _frontmatter_block(lines)
    result: dict[str, Any] = {}
    i = 0
    while i < len(fm_lines):
        key_match = FRONTMATTER_KEY_RE.match(fm_lines[i])
        i += 1
        if not key_match:
            continue
        rest = key_match.group(2).strip()
        if rest:
            result[key_match.group(1)] = _strip_paired_quotes(rest)
            continue
        j = i
        while j < len(fm_lines) and _is_continuation(fm_lines[j]):
            j += 1
        result[key_match.group(1)] = _continuation_value(fm_lines[i:j])
        i = j

    return result


def scan_beans(beans_dir: Path) -> dict[str, BeanRecord]:
    beans: dict[str, BeanRecord] = {}
    if not beans_dir.is_dir():
        return beans

    for entry in sorted(beans_dir.iterdir()):
        match = BEAN_FILE_RE.match(entry.name)
        if not match or not entry.is_file():
            continue
        bean_num, slug = match.group(1), match.group(2)
        try:
            content = entry.read_text(encoding="utf-8")
        except OSError:
            continue

        fm = parse_frontmatter(content)
        raw_tags = fm.get("tags")
        tags = raw_tags if isinstance(raw_tags, list) else []
        raw_blocked = fm.get("blocked_by")
        blocked_by = raw_blocked if isinstance(raw_blocked, list) else []

        beans[bean_num] = BeanRecord(
            bean_num=bean_num,
            slug=slug,
            title=str(fm.get("title") or slug.replace("-", " ")),
            status=str(fm.get("status") or "todo").strip().lower(),
            priority=str(fm.get("priority") or "normal").strip().lower(),
            bean_type=str(fm.get("type") or "task").strip().lower(),
            tags=tags,
            blocked_by=blocked_by,
            path=entry,
        )
    return beans


def scan_intents(todo_dir: Path) -> list[IntentMapping]:
    intents: list[IntentMapping] = []
    if not todo_dir.is_dir():
        return intents

    for entry in sorted(todo_dir.iterdir()):
        match = INTENT_FILE_RE.match(entry.name)
        if not match or not entry.is_file():
            continue
        bean_nums = re.findall(r"\d{4}", match.group(1))
        slug = match.group(2)
        with contextlib.suppress(OSError, ValueError):
            data = json.loads(entry.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("slug"), str) and data["slug"]:
                slug = data["slug"]
        intents.append(IntentMapping(path=entry, slug=slug, bean_nums=bean_nums, file_slug=match.group(2)))
    return intents


def _infer_target_from_bean(bean: BeanRecord) -> str:
    tags = set(bean.tags)
    if "dev-env" in tags:
        return "dev-env"
    if "holon-coherence" in tags or "coherence" in tags:
        return "Coherence"
    if "holon-agentic-coder" in tags:
        return "HAC"
    if "harness" in tags or "beans" in tags or "skill" in tags:
        return "harness"
    return "HAC"
