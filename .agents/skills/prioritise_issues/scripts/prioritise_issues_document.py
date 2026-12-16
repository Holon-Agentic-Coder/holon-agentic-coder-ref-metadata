from __future__ import annotations

from collections import Counter

import prioritise_issues_data as data
from prioritise_issues_rank import open_blockers
from prioritise_issues_scan import TriageIssue

MATRIX_HEADER = (
    "## Active Issues Triage and Prioritisation Matrix",
    "",
    "| Priority | Status | Impact | Sizing | Issue | Title | Domain | Dependencies / Notes |",
    "| :--- | :--- | :---: | :---: | :--- | :--- | :--- | :--- |",
)
CELL_PIPE = "\\|"


def _cell(text: str) -> str:
    return text.replace("|", CELL_PIPE).replace("\n", " ")


def notes_cell(issue: TriageIssue, open_refs: set[str]) -> str:
    parts: list[str] = []
    if issue.unmet_acceptance:
        parts.append("unmet-acceptance first")
    blockers = open_blockers(issue, open_refs)
    if blockers:
        parts.append("blocked by " + ", ".join(blockers))
    if issue.lane:
        parts.append(f"overlap lane {issue.lane}")
    if issue.notes:
        parts.append(issue.notes)
    return "; ".join(parts)


def matrix_row(issue: TriageIssue, open_refs: set[str]) -> str:
    cells = (
        f"**{issue.priority}**",
        issue.status,
        issue.impact,
        issue.sizing,
        issue.ref,
        issue.title,
        issue.domain,
        notes_cell(issue, open_refs),
    )
    return "| " + " | ".join(_cell(cell) for cell in cells) + " |"


def summary_lines(ordered: list[TriageIssue], stats: dict[str, int]) -> list[str]:
    by_status = Counter(issue.status for issue in ordered)
    lines = [
        f"- **Open issues tracked**: {stats['open']} across holon-agentic-coder, holon-coherence and "
        "holon-agentic-coder-ref-metadata",
        f"- **Excluded (card in Done)**: {stats['done_but_open']}",
        f"- **Active**: {stats['active']}, of which {sum(1 for i in ordered if i.unmet_acceptance)} unmet-acceptance",
    ]
    lines.extend(f"- **{status}**: {count}" for status, count in sorted(by_status.items()))
    return lines


def generate_triage_document(ordered: list[TriageIssue], stats: dict[str, int], timestamp: str) -> str:
    open_refs = {issue.ref for issue in ordered}
    lines = [
        "# Holon Ecosystem Issue Triage and Prioritisation Matrix",
        "",
        f"**Last Updated:** {timestamp}",
        "",
        "## Executive Summary",
        "",
        *data.NARRATIVE_LEAD,
        "",
        *summary_lines(ordered, stats),
        "",
        "---",
        "",
        *MATRIX_HEADER,
        *(matrix_row(issue, open_refs) for issue in ordered),
        "",
        "---",
        "",
        "## Recommended Next Execution Sequence",
        "",
        *(data.NEXT_EXECUTION_SEQUENCE or ["No recorded sequence."]),
        "",
    ]
    return "\n".join(lines)
