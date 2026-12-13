from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Any

from prioritise_beans_data import (
    EXECUTIVE_SUMMARY_NARRATIVE,
    EXECUTIVE_SUMMARY_UPDATE,
    MILESTONES,
    MILESTONES_HEADING,
    NEXT_EXECUTION_SEQUENCE,
    OUT_OF_AUDIT_SCOPE,
)
from prioritise_beans_live import build_recommendations, format_live_summary, format_parked_section

_AGE_CRITICAL_HIGH = frozenset({"critical", "high"})

MATRIX_HEADER: list[str] = [
    "---",
    "",
    "## Active Beans Triage and Prioritisation Matrix",
    "",
    "| Priority | Status | Impact | Sizing | Bean # | Title | Domain | Dependencies / Notes |",
    "| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :--- |",
]


def _summary_lead(previous_checkpoint: str | None, live_context: dict[str, Any] | None) -> list[str]:
    live_lines = format_live_summary(live_context) if live_context else []
    if live_lines:
        return [*EXECUTIVE_SUMMARY_NARRATIVE, *live_lines] if EXECUTIVE_SUMMARY_NARRATIVE else live_lines
    if EXECUTIVE_SUMMARY_NARRATIVE:
        return list(EXECUTIVE_SUMMARY_NARRATIVE)
    return [
        f"Since the previous triage checkpoint on {previous_checkpoint}, the Holon ecosystem has progressed "
        "through automated Holon flow cycles, multi-agent consensus review loops, and infrastructure hardening."
        if previous_checkpoint
        else (
            "As of this checkpoint, the Holon ecosystem has progressed through automated Holon flow cycles, "
            "multi-agent consensus review loops, and infrastructure hardening."
        )
    ]


def extract_frontmatter_tags(content: str) -> tuple[str, ...]:
    parts = content.split("---")
    if len(parts) < 3:
        return ()
    tags: list[str] = []
    in_tags = False
    for raw_line in parts[1].splitlines():
        stripped = raw_line.strip()
        if not in_tags:
            in_tags = stripped == "tags:"
            continue
        if stripped.startswith("- "):
            tags.append(stripped[2:].strip().strip("\"'").lower())
        elif stripped and not raw_line[:1].isspace():
            break
    return tuple(tags)


def _parse_iso_utc(raw: str) -> datetime | None:
    if not raw:
        return None
    cleaned = raw.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(cleaned)
    except ValueError:
        return None
    return parsed if parsed.tzinfo is not None else parsed.replace(tzinfo=UTC)


def _format_age(seconds: int) -> str:
    minutes = max(0, seconds) // 60
    hours, rem_mins = divmod(minutes, 60)
    days, rem_hours = divmod(hours, 24)
    if days > 0:
        return f"{days}d{rem_hours}h"
    if hours > 0:
        return f"{hours}h{rem_mins:02d}m"
    return f"{rem_mins}m"


def untouched_harness_beans_summary(
    active_beans: list[dict[str, Any]],
    out_of_scope_ids: set[str],
    now: datetime | None = None,
) -> str:
    current = now or datetime.now(UTC)
    aged: list[tuple[int, str, str]] = []
    for bean in active_beans:
        if bean.get("status") != "todo" or bean.get("priority_raw") not in _AGE_CRITICAL_HIGH:
            continue
        if bean.get("bean_num") in out_of_scope_ids or "harness" not in (bean.get("tags") or ()):
            continue
        stamp = _parse_iso_utc(str(bean.get("updated_at") or bean.get("created_at") or ""))
        if stamp is None:
            continue
        seconds = max(0, int((current - stamp).total_seconds()))
        aged.append((seconds, str(bean["bean_num"]), _format_age(seconds)))
    if not aged:
        return "none"
    aged.sort(key=lambda item: (-item[0], item[1]))
    preview = ", ".join(f"{num} ({age})" for _, num, age in aged[:8])
    suffix = ", ..." if len(aged) > 8 else ""
    return f"{len(aged)} (oldest {aged[0][2]}: {preview}{suffix})"


def _reference_now(timestamp_str: str | None) -> datetime:
    if timestamp_str:
        match = re.fullmatch(r"(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) UTC", timestamp_str.strip())
        if match:
            return datetime.strptime(match.group(1), "%Y-%m-%d %H:%M:%S").replace(tzinfo=UTC)
    return datetime.now(UTC)


def generate_triage_document(
    active_beans: list[dict[str, Any]],
    stats: dict[str, int],
    timestamp_str: str | None = None,
    previous_checkpoint: str | None = None,
    live_context: dict[str, Any] | None = None,
    out_of_scope_ids: set[str] | None = None,
    now: datetime | None = None,
) -> str:
    total = stats["total_tracked"]
    completed = stats["completed"]
    scrapped = stats["scrapped"]
    active = stats["active"]
    in_progress = stats.get("in_progress", 0)
    draft = stats.get("draft", 0)
    todo = active - in_progress - draft

    completed_pct = (completed / total * 100) if total else 0
    scrapped_pct = (scrapped / total * 100) if total else 0
    active_pct = (active / total * 100) if total else 0

    ts = timestamp_str or datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S UTC")

    lines: list[str] = [
        "# Holon Ecosystem Bean Triage and Prioritisation Matrix",
        "",
        f"**Last Updated:** {ts}",
        "",
        "## Executive Summary",
        "",
        *_summary_lead(previous_checkpoint, live_context),
    ]
    scope_excluded = set(OUT_OF_AUDIT_SCOPE) if out_of_scope_ids is None else out_of_scope_ids
    untouched_summary = untouched_harness_beans_summary(
        active_beans, scope_excluded, now=now or _reference_now(timestamp_str)
    )
    lines.extend(
        [
            "",
            f"- **Total Tracked Beans**: {total} (excluding template)",
            f"- **Completed**: {completed} ({completed_pct:.1f}%)",
            f"- **Scrapped / Superseded**: {scrapped} ({scrapped_pct:.1f}%)",
            f"- **Active**: {active} ({active_pct:.1f}%), of which {in_progress} are in progress"
            + (f", {todo} are todo and {draft} are draft" if draft else f" and {todo} are todo"),
            f"- **Untouched critical/high harness beans**: {untouched_summary}",
        ]
    )
    if EXECUTIVE_SUMMARY_UPDATE:
        lines.append("")
        lines.extend(EXECUTIVE_SUMMARY_UPDATE)
    lines.extend(["", "---", "", MILESTONES_HEADING, ""])
    lines.extend(MILESTONES)
    lines.extend(MATRIX_HEADER)

    for b in active_beans:
        row = (
            f"| {b['priority_display']} | {b['status']} | {b['impact']} | {b['sizing']} "
            f"| {b['bean_num']} | {b['title']} | {b['domain']} | {b['notes']} |"
        )
        lines.append(row)

    if live_context and "parked_flows" in live_context:
        lines.extend(format_parked_section(live_context["parked_flows"]))

    lines.extend(
        [
            "",
            "---",
            "",
            "## Recommended Next Execution Sequence",
            "",
        ]
    )
    if not active_beans:
        total = stats.get("total_tracked", 0)
        lines.extend(
            [
                (
                    f"All tracked beans in the active backlog (Beans 0001 – {total:04d}) have been completed "
                    "across all managed repositories:"
                ),
                "",
                (
                    "- `holon-agentic-coder` and `holon-coherence`: the most recent flow pull requests have traversed "
                    "all 5 Holon flow stages (Stage 4 consensus APPROVED, Stage 5 calibration report included in the "
                    "PR diff); see the Key Milestones section above for the current PR numbers."
                ),
                (
                    f"- `holon-agentic-coder-ref-metadata`: All beans up to Bean {total:04d} are "
                    "finalised and marked completed."
                ),
                "",
                (
                    "The ecosystem backlog is empty and any open pull request awaits manual human maintainer review "
                    "and merge; agents never merge (AGENTS.md, PR Merging — Human-Only)."
                ),
                "",
            ]
        )
    else:
        recs = build_recommendations(active_beans, scope_excluded) or list(NEXT_EXECUTION_SEQUENCE)
        lines.extend(recs)
        lines.append("")

    return "\n".join(lines)
