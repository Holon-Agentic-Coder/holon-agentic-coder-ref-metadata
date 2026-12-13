#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_beans  # noqa: E402
import check_failure_ledger  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LEGACY_LEDGER_MAX = 219
LEGACY_BEAN_MAX = 947
LEGACY_AUDIT_REPORT_MAX = "ecosystem-audit-report-2026-12-13T13-37-52Z.md"
PLACEHOLDER_VALUES = frozenset({"", "?", "tbd", "todo", "n/a"})
HAC_HOME_RE = re.compile(r"\bHAC\s+home\s*:\s*([^\n]+)", re.IGNORECASE)
HARNESS_CUE_RE = re.compile(
    r"\b(?:harness|slot_keeper|launch_readiness|run_holon_flow|bean_progress|prioritise_beans|"
    r"ecosystem_audit|post_merge_prune|main_ci_check|pr_readiness|merge_queue_watcher)\b",
    re.IGNORECASE,
)
AUDIT_FINDING_LINE = re.compile(r"^\s*(?:\d+\.|[-*])\s+\*\*(.+)")
TOP_HEADING = re.compile(r"^#{1,3}\s+(.*)$")


def is_valid_hac_home(value: object) -> bool:
    if not isinstance(value, str):
        return False
    cleaned = value.strip().strip("`").strip()
    return cleaned.lower() not in PLACEHOLDER_VALUES


def has_hac_home_text(text: str) -> bool:
    return any(is_valid_hac_home(match.group(1)) for match in HAC_HOME_RE.finditer(text))


def row_has_hac_home(row: dict[str, Any]) -> bool:
    if is_valid_hac_home(row.get("hac_home")):
        return True
    return has_hac_home_text(str(row.get("rule", "")))


def ledger_hac_home_problems(lines: Sequence[str], legacy_max: int = LEGACY_LEDGER_MAX) -> list[str]:
    problems: list[str] = []
    for n, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if not isinstance(obj, dict):
            continue
        cf_id = str(obj.get("id", ""))
        if check_failure_ledger.ledger_number(cf_id) <= legacy_max:
            continue
        if not row_has_hac_home(obj):
            problems.append(f"line {n}: {cf_id} names no HAC home (set 'hac_home' or 'HAC home: <target>' in rule)")
    return problems


def is_harness_finding_bean(name: str, text: str) -> bool:
    parsed = check_beans.parse_frontmatter(text)
    if parsed is None:
        return bool(HARNESS_CUE_RE.search(name))
    fields = parsed["fields"]
    tags = [str(tag).lower() for tag in (fields.get("tags") or [])]
    title = str(fields.get("title", ""))
    return "harness" in tags or bool(HARNESS_CUE_RE.search(title))


def bean_hac_home_problems(path: Path, text: str, legacy_max: int = LEGACY_BEAN_MAX) -> list[str]:
    number = check_beans.bean_id(path.name)
    if number is None or number <= legacy_max:
        return []
    parsed = check_beans.parse_frontmatter(text)
    if parsed is not None:
        if parsed["fields"].get("status") == "scrapped":
            return []
        if is_valid_hac_home(parsed["fields"].get("hac_home")):
            return []
    if not is_harness_finding_bean(path.name, text):
        return []
    if has_hac_home_text(text):
        return []
    return [f"{path.name}: harness finding names no HAC home (add 'HAC home: <target>')"]


def _audit_findings_blocks(text: str) -> list[tuple[int, str]]:
    blocks: list[tuple[int, str]] = []
    in_findings = False
    current_start: int | None = None
    current_lines: list[str] = []
    for lineno, line in enumerate(text.splitlines(), 1):
        heading = TOP_HEADING.match(line)
        if heading:
            if current_start is not None:
                blocks.append((current_start, "\n".join(current_lines)))
                current_start, current_lines = None, []
            title = heading.group(1).lower()
            in_findings = "finding" in title or "top gap" in title or "harness" in title
            continue
        if not in_findings:
            continue
        if AUDIT_FINDING_LINE.match(line):
            if current_start is not None:
                blocks.append((current_start, "\n".join(current_lines)))
            current_start, current_lines = lineno, [line]
        elif current_start is not None and line.strip():
            current_lines.append(line)
        elif current_start is not None and not line.strip():
            blocks.append((current_start, "\n".join(current_lines)))
            current_start, current_lines = None, []
    if current_start is not None:
        blocks.append((current_start, "\n".join(current_lines)))
    return blocks


def audit_report_hac_home_problems(path: Path, text: str, legacy_cutoff: str = LEGACY_AUDIT_REPORT_MAX) -> list[str]:
    if path.name <= legacy_cutoff:
        return []
    problems: list[str] = []
    for lineno, block in _audit_findings_blocks(text):
        first_line = block.splitlines()[0]
        if HARNESS_CUE_RE.search(first_line) and not has_hac_home_text(block):
            problems.append(f"{path.name}:{lineno}: harness audit finding names no HAC home (add 'HAC home: <target>')")
    return problems


def tree_problems(root: Path = ROOT) -> list[str]:
    problems: list[str] = []
    ledger = root / ".agents" / "ledger" / "coordinator-failures.jsonl"
    if ledger.is_file():
        problems += ledger_hac_home_problems(ledger.read_text(encoding="utf-8").splitlines())
    beans_dir = root / ".beans"
    if beans_dir.is_dir():
        for path in check_beans.bean_files(beans_dir):
            problems += bean_hac_home_problems(path, path.read_text(encoding="utf-8"))
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for path in sorted(docs_dir.glob("ecosystem-audit-report-*.md")):
            problems += audit_report_hac_home_problems(path, path.read_text(encoding="utf-8"))
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else ROOT
    problems = tree_problems(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
