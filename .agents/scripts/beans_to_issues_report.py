from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from beans_to_issues_parse import REPOS


def render_dry_run(plan: dict, out: Path, mapping: dict) -> Path:
    out.mkdir(parents=True, exist_ok=True)
    for repo in REPOS:
        (out / "issues" / repo).mkdir(parents=True, exist_ok=True)
    for bid, iss in plan["issues"].items():
        payload = {**iss, "already_imported": bid in mapping}
        d = out / "issues" / iss["repo"].split("/")[1]
        (d / f"{bid}.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        (d / f"{bid}.md").write_text(iss["body"] + "\n", encoding="utf-8")
    (out / "labels.json").write_text(json.dumps(plan["labels"], indent=2, sort_keys=True) + "\n", encoding="utf-8")
    deps = {
        "blocked_by": [{"blocked": a, "blocker": b} for a, b in plan["blocked_by"]],
        "sub_issues": [{"parent": a, "child": b} for a, b in plan["sub_issues"]],
        "dropped": plan["dropped_edges"],
    }
    (out / "dependencies.json").write_text(json.dumps(deps, indent=2) + "\n", encoding="utf-8")
    (out / "not_migrated.json").write_text(json.dumps(plan["not_migrated"], indent=2) + "\n", encoding="utf-8")
    (out / "unmapped.json").write_text(json.dumps(plan["unmapped"], indent=2) + "\n", encoding="utf-8")
    (out / "report.md").write_text(render_report(plan, mapping), encoding="utf-8")
    return out / "report.md"


def render_report(plan: dict, mapping: dict) -> str:
    lines = _report_header(plan, mapping)
    for k, v in plan["fidelity"].items():
        lines.append(f"| {k} | {', '.join(f'{a}: {b}' for a, b in sorted(v.items())) or 'n/a'} |")
    lines += ["", "## Not migrated", "", "| Bean | Status | Reason | Title |", "| :-- | :-- | :-- | :-- |"]
    for n in plan["not_migrated"]:
        lines.append(f"| {n['id']} | {n['status']} | {n['reason']} | {n['title'][:80]} |")
    lines += ["", "## Could not be mapped", ""]
    lines += [f"- {u['bean']} {u['field']}: {u['issue']}" for u in plan["unmapped"]] or ["- none"]
    lines += ["", "## Dropped dependency and parent edges", ""]
    for e in plan["dropped_edges"]:
        lines.append("- " + ", ".join(f"{k}={v}" for k, v in e.items()))
    if not plan["dropped_edges"]:
        lines.append("- none")
    return "\n".join(lines) + "\n"


def _report_header(plan: dict, mapping: dict) -> list[str]:
    return [
        "# Beans to issues: dry run report",
        "",
        *_report_summary(plan, mapping),
        "",
        "## Per-field fidelity",
        "",
        "| Field | Outcome counts |",
        "| :-- | :-- |",
    ]


def _report_summary(plan: dict, mapping: dict) -> list[str]:
    per_repo = Counter(i["repo"].split("/")[1] for i in plan["issues"].values())
    basis = Counter(i["route_basis"] for i in plan["issues"].values())
    totals: Counter[str] = Counter()
    for i in plan["issues"].values():
        totals.update(i["ref_stats"])
    return [
        f"- Open beans scanned: {plan['open_total']}",
        f"- To migrate: {len(plan['issues'])} ({', '.join(f'{r}: {per_repo[r]}' for r in REPOS)})",
        f"- Routing basis: {dict(basis)}",
        f"- Not migrated: {len(plan['not_migrated'])}",
        f"- Already in the mapping file: {sum(1 for b in plan['issues'] if b in mapping)}",
        f"- Dependencies (blocked by): {len(plan['blocked_by'])}; sub-issue links: {len(plan['sub_issues'])}; "
        f"edges dropped: {len(plan['dropped_edges'])}",
        f"- Harness references: {totals['bean_ref_to_issue']} bean refs become #N, "
        f"{totals['bean_ref_dropped']} refs to unmigrated beans reworded, "
        f"{totals['path_removed']} harness paths removed",
        f"- Labels per repository: {', '.join(f'{r}: {len(plan["labels"][r])}' for r in REPOS)}",
    ]
