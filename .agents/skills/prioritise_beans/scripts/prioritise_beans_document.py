from __future__ import annotations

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


def generate_triage_document(
    active_beans: list[dict[str, Any]],
    stats: dict[str, int],
    timestamp_str: str | None = None,
    previous_checkpoint: str | None = None,
    live_context: dict[str, Any] | None = None,
    out_of_scope_ids: set[str] | None = None,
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
    lines.extend(
        [
            "",
            f"- **Total Tracked Beans**: {total} (excluding template)",
            f"- **Completed**: {completed} ({completed_pct:.1f}%)",
            f"- **Scrapped / Superseded**: {scrapped} ({scrapped_pct:.1f}%)",
            f"- **Active**: {active} ({active_pct:.1f}%), of which {in_progress} are in progress"
            + (f", {todo} are todo and {draft} are draft" if draft else f" and {todo} are todo"),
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
        scope_excluded = set(OUT_OF_AUDIT_SCOPE) if out_of_scope_ids is None else out_of_scope_ids
        recs = build_recommendations(active_beans, scope_excluded) or list(NEXT_EXECUTION_SEQUENCE)
        lines.extend(recs)
        lines.append("")

    return "\n".join(lines)
