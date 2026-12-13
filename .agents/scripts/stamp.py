#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_beans  # noqa: E402
import check_failure_ledger  # noqa: E402
import timestamps  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
BEANS = ROOT / ".beans"
AUDITS = BEANS / "self-improvement-audits.md"
ENTRIES_HEADING = "## Entries"
LEDGER = check_failure_ledger.LEDGER
STAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
LEDGER_FIELDS = ("failure", "my_part", "cost", "rule")


def current_stamp() -> str:
    return timestamps.utc_now().strftime(STAMP_FORMAT)


BEAN_REFERENCE = re.compile(r"^(?:.*/)?(?:holon-agentic-coder-ref-metadata-)?(\d{1,4})(?:--[a-z0-9-]*)?(?:\.md)?$")
NOTES_HEADING = "## Notes"
TOP_LEVEL_HEADING = re.compile(r"^#{1,2}\s")


def bean_number(bean_id: str) -> str:
    match = BEAN_REFERENCE.match(bean_id.strip())
    if not match:
        raise SystemExit(
            f"stamp: {bean_id!r} is not a bean id (0760, or holon-agentic-coder-ref-metadata-0760[--slug])"
        )
    return match.group(1).zfill(4)


def bean_file(bean_id: str, beans_dir: Path = BEANS) -> Path:
    matches = sorted(beans_dir.glob(f"*-{bean_number(bean_id)}--*.md"))
    if len(matches) != 1:
        raise SystemExit(f"stamp: expected exactly one bean file for {bean_id}, found {len(matches)}")
    return matches[0]


def set_frontmatter_stamp(path: Path, field: str, value: str) -> None:
    text = path.read_text(encoding="utf-8")
    lines = text.split("\n")
    if lines[0].strip() != "---":
        raise SystemExit(f"stamp: {path.name} has no frontmatter")
    closing = next((i for i in range(1, len(lines)) if lines[i].strip() == "---"), None)
    if closing is None:
        raise SystemExit(f"stamp: {path.name} frontmatter is not closed")
    pattern = re.compile(rf"^{field}:\s*.*$")
    for i in range(1, closing):
        if pattern.match(lines[i]):
            lines[i] = f"{field}: {value}"
            break
    else:
        lines.insert(closing, f"{field}: {value}")
    path.write_text("\n".join(lines), encoding="utf-8")


def set_status(path: Path, status: str, stamp: str) -> None:
    if status not in check_beans.STATUSES:
        raise SystemExit(f"stamp: unknown status {status!r}; allowed: {', '.join(sorted(check_beans.STATUSES))}")
    set_frontmatter_stamp(path, "status", status)
    set_frontmatter_stamp(path, "updated_at", stamp)


def note_insert_position(lines: list[str]) -> int | None:
    heading = next((i for i, line in enumerate(lines) if line.strip() == NOTES_HEADING), None)
    if heading is None:
        return None
    end = next((i for i in range(heading + 1, len(lines)) if TOP_LEVEL_HEADING.match(lines[i])), len(lines))
    while end > heading + 1 and not lines[end - 1].strip():
        end -= 1
    return end


def append_note(path: Path, text: str, stamp: str) -> None:
    note = " ".join(text.split())
    if not note:
        raise SystemExit("stamp: empty note")
    lines = path.read_text(encoding="utf-8").split("\n")
    position = note_insert_position(lines)
    if position is None:
        raise SystemExit(f"stamp: {path.name} has no '{NOTES_HEADING}' section")
    block = [f"- {stamp}: {note}"]
    if lines[position - 1].strip() == NOTES_HEADING:
        block.insert(0, "")
    if position < len(lines) and lines[position].strip():
        block.append("")
    lines[position:position] = block
    path.write_text("\n".join(lines), encoding="utf-8")
    set_frontmatter_stamp(path, "updated_at", stamp)


def append_audit_entry(title: str, stamp: str, audits: Path | None = None, body: Sequence[str] = ()) -> str:
    cleaned = " ".join(title.split())
    if not cleaned:
        raise SystemExit("stamp: empty audit title")
    target = AUDITS if audits is None else audits
    lines = target.read_text(encoding="utf-8").split("\n")
    heading = next((i for i, line in enumerate(lines) if line.strip() == ENTRIES_HEADING), None)
    if heading is None:
        raise SystemExit(f"stamp: {target.name} has no '{ENTRIES_HEADING}' section")
    first_entry = next((i for i in range(heading + 1, len(lines)) if lines[i].strip()), len(lines))
    body_lines = [line.rstrip() for line in body if line.strip()]
    block = ["", f"### {stamp} — {cleaned}"]
    if body_lines:
        block.extend(["", *body_lines])
    if first_entry < len(lines):
        block.append("")
    lines[heading + 1 : first_entry] = block
    target.write_text("\n".join(lines).rstrip("\n") + "\n", encoding="utf-8")
    return stamp


def ledger_rows(ledger: Path = LEDGER) -> list[dict[str, Any]]:
    return [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines() if line.strip()]


def next_failure_id(rows: Sequence[dict[str, Any]]) -> str:
    numbers = [int(row["id"].removeprefix("CF-")) for row in rows]
    return f"CF-{max(numbers, default=0) + 1:04d}"


def ledger_row(
    rows: Sequence[dict[str, Any]],
    category: str,
    fields: dict[str, str],
    refs: list[str],
    stamp: str,
    hac_home: str | None = None,
) -> dict[str, Any]:
    if category not in check_failure_ledger.CATEGORIES:
        allowed = ", ".join(sorted(check_failure_ledger.CATEGORIES))
        raise SystemExit(f"stamp: unknown category {category!r}; allowed: {allowed}")
    empty = [name for name in LEDGER_FIELDS if not fields[name].strip()]
    if empty:
        raise SystemExit(f"stamp: empty ledger fields: {empty}")
    row: dict[str, Any] = {
        "id": next_failure_id(rows),
        "created_at": stamp,
        "session_date": stamp[:10],
        "category": category,
        **fields,
        "refs": refs,
    }
    if hac_home is not None:
        cleaned = hac_home.strip()
        if not cleaned:
            raise SystemExit("stamp: empty --hac-home")
        row["hac_home"] = cleaned
    return row


def append_ledger_row(
    category: str,
    fields: dict[str, str],
    refs: list[str],
    ledger: Path = LEDGER,
    hac_home: str | None = None,
) -> dict[str, Any]:
    row = ledger_row(ledger_rows(ledger), category, fields, refs, current_stamp(), hac_home=hac_home)
    existing = ledger.read_text(encoding="utf-8")
    separator = "" if existing.endswith("\n") or not existing else "\n"
    with ledger.open("a", encoding="utf-8") as handle:
        handle.write(separator + json.dumps(row, ensure_ascii=False) + "\n")
    return row


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="stamp.py")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("now")
    touch = commands.add_parser("touch")
    touch.add_argument("bean_id")
    created = commands.add_parser("created")
    created.add_argument("bean_id")
    status = commands.add_parser("status")
    status.add_argument("bean_id")
    status.add_argument("status", choices=sorted(check_beans.STATUSES))
    note = commands.add_parser("note")
    note.add_argument("bean_id")
    note.add_argument("text")
    ledger = commands.add_parser("ledger-append")
    ledger.add_argument("category")
    for name in LEDGER_FIELDS:
        ledger.add_argument(f"--{name.replace('_', '-')}", dest=name, required=True)
    ledger.add_argument("--hac-home", dest="hac_home", default=None)
    ledger.add_argument("--ref", dest="refs", action="append", default=[])
    audit = commands.add_parser("audit-entry")
    audit.add_argument("title")
    audit.add_argument("--bullet", dest="bullets", action="append", default=[])
    return parser


def _run_now(args: argparse.Namespace) -> str:
    return current_stamp()


def _run_touch(args: argparse.Namespace) -> str:
    stamp = current_stamp()
    set_frontmatter_stamp(bean_file(args.bean_id), "updated_at", stamp)
    return stamp


def _run_created(args: argparse.Namespace) -> str:
    stamp = current_stamp()
    path = bean_file(args.bean_id)
    set_frontmatter_stamp(path, "created_at", stamp)
    set_frontmatter_stamp(path, "updated_at", stamp)
    return stamp


def _run_status(args: argparse.Namespace) -> str:
    stamp = current_stamp()
    set_status(bean_file(args.bean_id), args.status, stamp)
    return stamp


def _run_note(args: argparse.Namespace) -> str:
    stamp = current_stamp()
    append_note(bean_file(args.bean_id), args.text, stamp)
    return stamp


def _run_ledger_append(args: argparse.Namespace) -> str:
    fields = {name: getattr(args, name) for name in LEDGER_FIELDS}
    return append_ledger_row(args.category, fields, args.refs, hac_home=args.hac_home)["id"]


def _run_audit_entry(args: argparse.Namespace) -> str:
    return append_audit_entry(args.title, current_stamp(), body=args.bullets)


_COMMAND_RUNNERS = {
    "now": _run_now,
    "touch": _run_touch,
    "created": _run_created,
    "status": _run_status,
    "note": _run_note,
    "audit-entry": _run_audit_entry,
}


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    print(_COMMAND_RUNNERS.get(args.command, _run_ledger_append)(args))
    return 0


if __name__ == "__main__":
    sys.exit(main())
