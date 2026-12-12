#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import timestamps  # noqa: E402
from timestamps import BeanEntry, LineTimes  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
BEANS = REPO / ".beans"
PREFIX = "holon-agentic-coder-ref-metadata"
NAME = re.compile(rf"^{PREFIX}-(\d{{4}})--[a-z0-9][a-z0-9-]*\.md$")
STATUSES = {"draft", "todo", "in-progress", "completed", "scrapped"}
REQUIRED = ("title", "status", "created_at", "updated_at")
STAMPS = ("created_at", "updated_at")
LAYOUT_STATUSES = {"todo", "in-progress"}
# why: beans written before the layout check (ids below 0761) keep their older section names and order
LAYOUT_FROM = 761
SECTION_ORDER = ("Notes", "Acceptance", "Resolution")
HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
FENCE = re.compile(r"^\s*(```|~~~)")
ACCEPTANCE_ITEM = re.compile(r"^(?:[-*]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(\S.*)$")
NOTE_LIKE_ITEM = re.compile(r"^\**(?:\d{4}-\d{2}-\d{2}|(?:re)?launch(?:ed)?\b|resumed\b|progress\b|status\b)", re.I)


def parse_frontmatter(text: str) -> dict[str, Any] | None:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    fields, positions, heading_id, key = dict[str, Any](), dict[str, int](), None, None
    for n, line in enumerate(lines[1:], 2):
        if line.strip() == "---":
            return {"fields": fields, "positions": positions, "heading_id": heading_id}
        if line.startswith("# "):
            heading_id = line[2:].strip()
        elif line.startswith("  - ") and key:
            fields[key].append(line[4:].strip().strip('"'))
        elif ":" in line and not line.startswith(" "):
            key, _, value = line.partition(":")
            value = value.strip().strip('"')
            fields[key] = [] if value == "" else value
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


def layout_problems(number: int, status: str | None, text: str) -> list[str]:
    if status not in LAYOUT_STATUSES:
        return []
    found = sections(text)
    problems = nesting_problems(found)
    for section in (s for s in found if s["level"] == 2 and is_acceptance(s["title"])):
        problems += acceptance_body_problems(section)
    if number >= LAYOUT_FROM:
        problems += required_section_problems(found)
    return problems


def bean_files(beans_dir: Path) -> list[Path]:
    return sorted(p for p in beans_dir.glob("*.md") if p.name.startswith(PREFIX))


def line_times_for(repo, rel, latest, first, dirty, shallow, introduced_merged=frozenset()) -> LineTimes | None:
    if shallow:
        return None
    if rel in dirty or rel not in latest or latest[rel] >= timestamps.STRICT_FROM:
        introduced = None if rel in introduced_merged else first.get(rel)
        return {"times": timestamps.blame_times(repo, rel), "introduced": introduced}
    return None


def stamp_problems(key, raw, position, now, line_times, late_write_exempt=False) -> tuple[list[str], datetime | None]:
    value = timestamps.parse_strict(raw) or timestamps.parse_lenient(raw)
    strict = value is None or value >= timestamps.STRICT_FROM
    written = introduced = None
    times = line_times["times"] if line_times else None
    if line_times and times and position - 1 < len(times):
        written, introduced = times[position - 1], line_times["introduced"]
    found = timestamps.stamp_problems(
        key, raw, now, written_at=written, strict=strict, introduced_at=introduced, late_write_exempt=late_write_exempt
    )
    return found, value


def check_bean(path: Path, text: str, now: datetime, line_times: LineTimes | None) -> list[str]:
    problems = []
    name = path.name
    match = NAME.match(name)
    if not match:
        return [f"{name}: file name must be {PREFIX}-NNNN--slug.md"]
    exempt = int(match.group(1)) in BULK_SQUASH_EXEMPT
    parsed = parse_frontmatter(text)
    if parsed is None:
        return [f"{name}: missing frontmatter"]
    fields = parsed["fields"]
    if parsed["heading_id"] and parsed["heading_id"] != f"{PREFIX}-{match.group(1)}":
        problems.append(f"{name}: frontmatter id {parsed['heading_id']} does not match file name")
    for key in REQUIRED:
        if key not in fields:
            problems.append(f"{name}: missing {key}")
    if fields.get("status") not in STATUSES:
        problems.append(f"{name}: invalid status {fields.get('status')!r}")
    problems += _stamp_field_problems(name, parsed, now, line_times, exempt)
    problems += [f"{name}: {p}" for p in layout_problems(int(match.group(1)), fields.get("status"), text)]
    return problems


def _stamp_field_problems(name: str, parsed: dict, now: datetime, line_times, exempt: bool = False) -> list[str]:
    fields = parsed["fields"]
    problems: list[str] = []
    values: dict[str, datetime | None] = {}
    for key in STAMPS:
        if key not in fields:
            continue
        found, values[key] = stamp_problems(key, fields[key], parsed["positions"][key], now, line_times, exempt)
        problems += [f"{name}: {p}" for p in found]
    created, updated = values.get("created_at"), values.get("updated_at")
    if created and updated and updated < created:
        problems.append(f"{name}: updated_at precedes created_at")
    return problems


def bean_id(name: str) -> int | None:
    match = NAME.match(name)
    return int(match.group(1)) if match else None


def reserved_clashes(ids, reserved, changed) -> list[str]:
    problems = []
    for name in reserved:
        number = bean_id(name)
        committing = [other for other in ids.get(number, []) if changed is None or other in changed]
        if committing:
            problems.append(f"duplicate bean id {number:04d}: {sorted([*committing, name])}")
    return problems


def check_collection(entries: list[BeanEntry], now: datetime, changed=None, reserved=()) -> list[str]:
    problems = []
    for path, text, line_times in entries:
        if changed is None or path.name in changed:
            problems += check_bean(path, text, now, line_times)
    ids: dict[int, list[str]] = {}
    for path, _, _ in entries:
        number = bean_id(path.name)
        if number is not None:
            ids.setdefault(number, []).append(path.name)
    problems += [f"duplicate bean id {number:04d}: {names}" for number, names in ids.items() if len(names) > 1]
    problems += reserved_clashes(ids, reserved, changed)
    allocated = set(ids) | {number for name in reserved if (number := bean_id(name)) is not None}
    problems += _missing_id_problems(ids, allocated)
    known = {f"{PREFIX}-{n:04d}" for n in allocated}
    for path, text, _ in entries:
        if changed is None or path.name in changed:
            problems += _dangling_blocker_problems(path.name, text, known)
    return problems


def _missing_id_problems(ids: dict[int, list[str]], allocated: set[int]) -> list[str]:
    if not ids:
        return []
    missing = sorted(set(range(1, max(ids) + 1)) - allocated)
    return [f"bean id {n:04d} is missing (ids must be sequential)" for n in missing if n not in KNOWN_GAPS]


def _dangling_blocker_problems(name: str, text: str, known: set[str]) -> list[str]:
    parsed = parse_frontmatter(text)
    refs = (parsed["fields"].get("blocked_by") if parsed else None) or []
    qualified = (ref if ref.startswith(PREFIX) else f"{PREFIX}-{ref}" for ref in refs)
    return [f"{name}: blocked_by {ref} does not exist" for ref in qualified if ref not in known]


KNOWN_GAPS = {456, 457, 553, 554, 555}

# why: beans 0552-0623 were batched into harness commit 0507140 (2026-11-28) with true 2026-11-26/27 stamps;
# why: the 24h write-proximity rule cannot be met retroactively without falsifying those stamps.
# why: beans 0640-0939: squash d1e253d (2026-12-12T04:25:41Z) rebatched the 933-commit lineage, rewriting blame.
BULK_SQUASH_EXEMPT = frozenset(range(552, 624)) | frozenset(range(640, 940))


def load(repo: Path = REPO) -> list[BeanEntry]:
    beans_dir = repo / ".beans"
    shallow = timestamps.is_shallow(repo)
    latest, first, introduced_merged = timestamps.commit_times(repo)
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", ".beans"], cwd=repo, capture_output=True, text=True
    ).stdout.splitlines()
    dirty = {line[3:].strip() for line in status}

    def row(path: Path) -> BeanEntry:
        rel = f".beans/{path.name}"
        return path, path.read_text(), line_times_for(repo, rel, latest, first, dirty, shallow, introduced_merged)

    return [row(path) for path in bean_files(beans_dir)]


AUDITS = BEANS / "self-improvement-audits.md"
AUDIT_HEADING = re.compile(r"^### (\d{4}-\d{2}-\d{2}T[0-9:]+Z)\b")


def check_audits(text: str, now: datetime, written_at: list[datetime] | None = None) -> list[str]:
    problems = []
    previous = None
    for n, line in enumerate(text.splitlines(), 1):
        match = AUDIT_HEADING.match(line)
        if not match:
            continue
        value = timestamps.parse_strict(match.group(1))
        strict = value is None or value >= timestamps.STRICT_FROM
        written = written_at[n - 1] if written_at and n - 1 < len(written_at) else None
        problems += [
            f"self-improvement-audits.md line {n}: {p}"
            for p in timestamps.stamp_problems("entry", match.group(1), now, written_at=written, strict=strict)
        ]
        if strict and value and previous and value > previous:
            problems.append(
                f"self-improvement-audits.md line {n}: entry {match.group(1)} is newer than the entry above it"
            )
        previous = value or previous
    return problems


def load_audits(repo: Path = REPO) -> tuple[str, list[datetime] | None]:
    audits = repo / ".beans" / "self-improvement-audits.md"
    written = None if timestamps.is_shallow(repo) else timestamps.blame_times(repo, ".beans/self-improvement-audits.md")
    return audits.read_text(), written


OPEN_TASK_FLOORS = REPO / ".agents" / "held_out_open_task_floors.json"
CLOSED_STATUSES = {"completed", "scrapped"}


def bean_statuses(entries: list[BeanEntry]) -> dict[int, str | None]:
    statuses = {}
    for path, text, _ in entries:
        number = bean_id(path.name)
        parsed = parse_frontmatter(text)
        if number is not None and parsed:
            statuses[number] = parsed["fields"].get("status")
    return statuses


def floor_bean_problems(floors: dict, statuses: dict[int, str | None], name: str = OPEN_TASK_FLOORS.name) -> list[str]:
    problems = []
    for repository, entry in floors.items():
        reference = str(entry.get("bean", "")).strip() if isinstance(entry, dict) else ""
        if not reference.isdigit():
            problems.append(f"{name}: {repository} names no bean id")
            continue
        status = statuses.get(int(reference))
        if status is None:
            problems.append(f"{name}: {repository} names bean {reference}, which does not exist")
        elif status in CLOSED_STATUSES:
            problems.append(f"{name}: {repository} names bean {reference}, which is {status}; point it at an open bean")
    return problems


def load_open_task_floors(path: Path = OPEN_TASK_FLOORS) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def main() -> int:
    now = timestamps.utc_now()
    audit_text, audit_written = load_audits()
    entries = load()
    problems = check_collection(entries, now) + check_audits(audit_text, now, audit_written)
    problems += floor_bean_problems(load_open_task_floors(), bean_statuses(entries))
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
