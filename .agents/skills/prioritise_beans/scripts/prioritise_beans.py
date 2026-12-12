#!/usr/bin/env python3
from __future__ import annotations

import argparse
import glob
import os
import re
import sys
from typing import Any

from prioritise_beans_data import EXECUTIVE_SUMMARY_NARRATIVE as EXECUTIVE_SUMMARY_NARRATIVE
from prioritise_beans_data import EXECUTIVE_SUMMARY_UPDATE as EXECUTIVE_SUMMARY_UPDATE
from prioritise_beans_data import MILESTONES_HEADING as MILESTONES_HEADING
from prioritise_beans_data import NEXT_EXECUTION_SEQUENCE as NEXT_EXECUTION_SEQUENCE
from prioritise_beans_data import OUT_OF_AUDIT_SCOPE, OVERRIDES
from prioritise_beans_document import generate_triage_document


def _append_continuation(res: dict[str, Any], current_key: str, cont: str) -> str | None:
    if not cont or cont.startswith("- "):
        return None
    prev = res[current_key]
    res[current_key] = f"{prev} {cont}" if prev else cont
    return current_key


def _store_key_line(res: dict[str, Any], line: str) -> str | None:
    if not line or line.startswith("#"):
        return None
    m = re.match(r"^([a-zA-Z0-9_-]+):\s*(.*?)\s*$", line)
    if not m:
        return None
    key, val = m.group(1), m.group(2)
    res[key] = val
    return key


def _is_quoted(val: str) -> bool:
    return len(val) >= 2 and (
        (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'"))
    )


def parse_frontmatter(content: str) -> dict[str, Any]:
    parts = content.split("---")
    if len(parts) < 3:
        return {}
    fm_text = parts[1]
    res: dict[str, Any] = {}
    current_key: str | None = None
    for raw_line in fm_text.splitlines():
        if raw_line[:1] in (" ", "\t") and current_key is not None:
            current_key = _append_continuation(res, current_key, raw_line.strip())
            continue
        current_key = _store_key_line(res, raw_line.strip())
    for key, val in list(res.items()):
        if _is_quoted(val):
            res[key] = val[1:-1]
    return res


_PRIORITY_LEVELS = {"critical": "P0", "high": "P1", "normal": "P1", "medium": "P1", "low": "P2", "minor": "P2"}
_DOMAIN_RULES: tuple[tuple[tuple[str, ...], str, str, str], ...] = (
    (("holon-flow", "sandbox_executor"), "Flow / Architecture", "High", "M"),
    (("metrics", "telemetry"), "CLI / Telemetry", "Medium", "M"),
    (("makefile", "build"), "Build / DevEx", "Medium", "M"),
    (("license",), "Legal / Governance", "Medium", "S"),
    (("spelling",), "Standards / Style", "Low", "S"),
    (("audit",), "Architecture / Quality", "High", "L"),
    (("skill",), "Skills / Tooling", "Medium", "M"),
    (("ledger", "executions.jsonl"), "Ledger / Observability", "High", "M"),
)


def _classify_domain(content_lower: str) -> tuple[str, str, str]:
    for keywords, domain, impact, sizing in _DOMAIN_RULES:
        if any(keyword in content_lower for keyword in keywords):
            return domain, impact, sizing
    return "General", "Medium", "M"


def _summary_notes(content: str) -> str:
    summary_m = re.search(r"## Summary\s*\n+([^\n#]+)", content)
    if not summary_m:
        summary_m = re.search(r"## Context\s*\n+([^\n#]+)", content)
    if not summary_m:
        return ""
    notes = summary_m.group(1).strip()
    if len(notes) > 130:
        notes = notes[:127].rsplit(" ", 1)[0] + "..."
    return notes


def extract_bean_metadata(filepath: str) -> dict[str, Any] | None:
    basename = os.path.basename(filepath)
    if basename == "template.md" or not basename.endswith(".md"):
        return None

    m = re.search(r"(\d{4})--", basename)
    if not m:
        return None
    bean_num = m.group(1)

    with open(filepath, encoding="utf-8") as f:
        content = f.read()

    fm = parse_frontmatter(content)
    status = fm.get("status", "todo").lower()
    priority = fm.get("priority", "normal").lower()
    title = fm.get("title", "")

    priority_level = _PRIORITY_LEVELS.get(priority, "P1")
    domain, impact, sizing = _classify_domain(content.lower())
    notes = _summary_notes(content)

    return {
        "bean_num": bean_num,
        "title": title,
        "status": status,
        "priority_raw": priority,
        "priority_level": priority_level,
        "impact": impact,
        "sizing": sizing,
        "domain": domain,
        "notes": notes,
        "filepath": filepath,
    }


def read_previous_checkpoint(output_path: str) -> str | None:
    try:
        with open(output_path, encoding="utf-8") as f:
            head = f.read(4096)
    except OSError:
        return None
    m = re.search(r"\*\*Last Updated:\*\*\s*(\d{4}-\d{2}-\d{2})", head)
    return m.group(1) if m else None


def _display_override(bean_num: str) -> dict[str, Any] | None:
    if bean_num in OUT_OF_AUDIT_SCOPE:
        return OUT_OF_AUDIT_SCOPE[bean_num]
    if bean_num in OVERRIDES:
        return OVERRIDES[bean_num]
    return None


def _apply_display_fields(b: dict[str, Any]) -> None:
    ov = _display_override(b["bean_num"])
    if ov is None:
        b["priority_display"] = f"**{b['priority_level']}**"
        return
    b["title"] = ov.get("title", b["title"])
    b["priority_display"] = ov["priority"]
    b["impact"] = ov["impact"]
    b["sizing"] = ov["sizing"]
    b["domain"] = ov["domain"]
    b["notes"] = ov["notes"]


def scan_beans(beans_dir: str) -> tuple[list[dict[str, Any]], dict[str, int]]:
    files = sorted(glob.glob(os.path.join(beans_dir, "holon-agentic-coder-ref-metadata-*.md")))
    total_tracked = 0
    completed_count = 0
    scrapped_count = 0
    in_progress_count = 0
    draft_count = 0
    active_beans: list[dict[str, Any]] = []

    for fpath in files:
        b = extract_bean_metadata(fpath)
        if not b:
            continue
        total_tracked += 1
        status = b["status"]
        if status in ("completed", "done"):
            completed_count += 1
            continue
        if status == "scrapped":
            scrapped_count += 1
            continue
        if status == "in-progress":
            in_progress_count += 1
        elif status == "draft":
            draft_count += 1
        _apply_display_fields(b)
        active_beans.append(b)

    override_order = {bnum: i for i, bnum in enumerate(OVERRIDES)}
    out_of_scope_order = {bnum: i for i, bnum in enumerate(OUT_OF_AUDIT_SCOPE)}
    priority_order = {"**P0**": 0, "**P1**": 1, "**P2**": 2, "**P3**": 3}

    def _sort_bucket(bean_num: str) -> int:
        if bean_num in out_of_scope_order:
            return 2
        if bean_num in override_order:
            return 0
        return 1

    active_beans.sort(
        key=lambda x: (
            _sort_bucket(x["bean_num"]),
            override_order.get(x["bean_num"], out_of_scope_order.get(x["bean_num"], 0)),
            priority_order.get(x["priority_display"], 9),
            -int(x["bean_num"]),
        )
    )

    stats = {
        "total_tracked": total_tracked,
        "completed": completed_count,
        "scrapped": scrapped_count,
        "active": len(active_beans),
        "in_progress": in_progress_count,
        "draft": draft_count,
    }
    return active_beans, stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Triage and prioritise beans across the Holon ecosystem.")
    parser.add_argument("--beans-dir", default=".beans", help="Path to .beans/ directory")
    parser.add_argument("--output", help="Explicit output file path")
    parser.add_argument("--dry-run", action="store_true", help="Print output to stdout without writing to disk")
    args = parser.parse_args()

    active_beans, stats = scan_beans(args.beans_dir)

    output_path = args.output or os.path.join(args.beans_dir, "bean-triage-prioritisation.md")
    previous_checkpoint = read_previous_checkpoint(output_path)
    doc = generate_triage_document(active_beans, stats, previous_checkpoint=previous_checkpoint)

    if args.dry_run:
        print(doc)
        return 0

    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(doc)

    if previous_checkpoint:
        print(f"Previous triage checkpoint: {previous_checkpoint}")
    print(f"✅ Generated triage document with {len(active_beans)} active beans at: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
