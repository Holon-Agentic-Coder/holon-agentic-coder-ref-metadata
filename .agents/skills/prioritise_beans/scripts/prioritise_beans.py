#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import glob
import os
import re
import subprocess
import sys
import tempfile
from collections.abc import Generator
from pathlib import Path
from typing import Any

import harness_lock
from prioritise_beans_data import EXECUTIVE_SUMMARY_NARRATIVE as EXECUTIVE_SUMMARY_NARRATIVE
from prioritise_beans_data import EXECUTIVE_SUMMARY_UPDATE as EXECUTIVE_SUMMARY_UPDATE
from prioritise_beans_data import MILESTONES_HEADING as MILESTONES_HEADING
from prioritise_beans_data import NEXT_EXECUTION_SEQUENCE as NEXT_EXECUTION_SEQUENCE
from prioritise_beans_data import OUT_OF_AUDIT_SCOPE, OVERRIDES
from prioritise_beans_document import extract_frontmatter_tags, generate_triage_document
from prioritise_beans_live import (
    build_recommendations,
    collect_live_context,
    scrub_stale_override_notes,
    validate_narrative_references,
)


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
        "tags": extract_frontmatter_tags(content),
        "created_at": fm.get("created_at", ""),
        "updated_at": fm.get("updated_at", ""),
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
    b["summary_notes"] = b.get("notes", "")
    ov = _display_override(b["bean_num"])
    if ov is None:
        b["priority_display"] = f"**{b['priority_level']}**"
        b["from_override"] = False
        return
    b["title"] = ov.get("title", b["title"])
    b["priority_display"] = ov["priority"]
    b["impact"] = ov["impact"]
    b["sizing"] = ov["sizing"]
    b["domain"] = ov["domain"]
    b["notes"] = ov["notes"]
    b["from_override"] = True


def scan_beans_with_statuses(beans_dir: str) -> tuple[list[dict[str, Any]], dict[str, int], dict[str, str]]:
    files = sorted(glob.glob(os.path.join(beans_dir, "holon-agentic-coder-ref-metadata-*.md")))
    total_tracked = 0
    completed_count = 0
    scrapped_count = 0
    in_progress_count = 0
    draft_count = 0
    active_beans: list[dict[str, Any]] = []
    statuses: dict[str, str] = {}

    for fpath in files:
        b = extract_bean_metadata(fpath)
        if not b:
            continue
        total_tracked += 1
        status = b["status"]
        statuses[b["bean_num"]] = status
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
    return active_beans, stats, statuses


def scan_beans(beans_dir: str) -> tuple[list[dict[str, Any]], dict[str, int]]:
    active_beans, stats, _ = scan_beans_with_statuses(beans_dir)
    return active_beans, stats


@contextlib.contextmanager
def _triage_write_lock(output_path: Path) -> Generator[None]:
    parent = output_path.parent
    parent.mkdir(parents=True, exist_ok=True)
    try:
        with harness_lock.exclusive_lock(parent, "triage-matrix.lock", harness_lock.LOCK_TIMEOUT_SECONDS):
            yield
            return
    except (subprocess.CalledProcessError, OSError):
        with harness_lock.exclusive_file_lock(output_path.with_suffix(".lock"), harness_lock.LOCK_TIMEOUT_SECONDS):
            yield


def _write_atomic(output_path: Path, content: str) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=".triage-", suffix=".md.tmp", dir=output_path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
        os.replace(tmp_name, output_path)
    except BaseException:
        with contextlib.suppress(FileNotFoundError):
            os.remove(tmp_name)
        raise


def _annotate_parked_beans(active_beans: list[dict[str, Any]], parked_flows: list[dict[str, str]]) -> None:
    by_bean: dict[str, list[str]] = {}
    for flow in parked_flows:
        label = f"parked `{flow['slug']}` (blocked by {flow['blocked_by']})"
        for raw_id in str(flow.get("beans") or "").split(","):
            bnum = raw_id.strip()
            if bnum and bnum != "—":
                by_bean.setdefault(bnum, []).append(label)
    for bean in active_beans:
        tags = by_bean.get(bean["bean_num"])
        if not tags:
            continue
        suffix = "; ".join(tags)
        bean["notes"] = f"{bean['notes']}; {suffix}" if bean.get("notes") else suffix


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Triage and prioritise beans across the Holon ecosystem.")
    parser.add_argument("--beans-dir", default=".beans", help="Path to .beans/ directory")
    parser.add_argument("--output", help="Explicit output file path")
    parser.add_argument("--dry-run", action="store_true", help="Print output to stdout without writing to disk")
    parser.add_argument("--no-gh", action="store_true", help="Skip querying GitHub PRs via gh CLI")
    args = parser.parse_args(argv)

    beans_dir = Path(args.beans_dir).resolve()
    repo_root = beans_dir.parent
    active_beans, stats, statuses = scan_beans_with_statuses(str(beans_dir))
    live_context = collect_live_context(repo_root, no_gh=args.no_gh)
    open_prs = live_context.get("open_prs")
    open_pr_nums = (
        {int(pr["number"]) for prs in open_prs.values() for pr in prs} if isinstance(open_prs, dict) else None
    )
    summary_notes = {b["bean_num"]: str(b.get("summary_notes") or "") for b in active_beans}
    scrub_stale_override_notes(active_beans, open_pr_nums, summary_notes)
    _annotate_parked_beans(active_beans, live_context.get("parked_flows") or [])

    recs = build_recommendations(active_beans, set(OUT_OF_AUDIT_SCOPE))
    stale_errors = validate_narrative_references(
        statuses,
        open_pr_numbers=open_pr_nums,
        narrative_lines=EXECUTIVE_SUMMARY_NARRATIVE,
        next_sequence_lines=NEXT_EXECUTION_SEQUENCE,
        recommended_lines=recs,
    )
    if stale_errors:
        for err in stale_errors:
            print(f"ERROR: stale triage narrative reference: {err}", file=sys.stderr)
        return 1

    output_path = Path(args.output) if args.output else beans_dir / "bean-triage-prioritisation.md"
    previous_checkpoint = read_previous_checkpoint(str(output_path))
    doc = generate_triage_document(
        active_beans,
        stats,
        previous_checkpoint=previous_checkpoint,
        live_context=live_context,
    )

    if args.dry_run:
        print(doc)
        return 0

    with _triage_write_lock(output_path):
        _write_atomic(output_path, doc)

    if previous_checkpoint:
        print(f"Previous triage checkpoint: {previous_checkpoint}")
    print(f"✅ Generated triage document with {len(active_beans)} active beans at: {output_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
