from __future__ import annotations

from flow_progress_models import InFlightRow
from flow_progress_timing import _escape_cell, _truncate


def _short_agent(agent: str) -> str:
    return agent.removesuffix("-agent")


def _short_model(model: str) -> str:
    return model.removeprefix("claude-")


def _format_issue_cell(issue_nums: list[str]) -> str:
    return ", ".join(f"#{n}" for n in issue_nums) if issue_nums else "—"


def _table(headers: list[str], body: list[list[str]]) -> list[str]:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(":" + "-" * max(len(h) - 1, 4) for h in headers) + " |",
    ]
    lines.extend("| " + " | ".join(_escape_cell(c) for c in cells) + " |" for cells in body)
    return lines


def render_wide_table(rows: list[InFlightRow]) -> str:
    headers = [
        "Issue #",
        "Target",
        "Title",
        "Agent",
        "Model",
        "Stage",
        "Time in Stage",
        "Live",
        "PR & CI",
        "Merge",
        "Total Time",
        "Last Activity",
        "Notes",
    ]
    body = [
        [
            _format_issue_cell(row.issue_nums),
            row.target,
            row.title,
            row.agent,
            row.model,
            row.stage,
            row.time_in_stage,
            _live_dot(row),
            row.pr_ci,
            _merge_dot(row),
            row.total_time,
            row.last_activity,
            row.notes_cell(),
        ]
        for row in rows
    ]
    return "\n".join(_table(headers, body))


def _live_dot(row: InFlightRow) -> str:
    return "🟢" if row.live else "🔴"


def _merge_dot(row: InFlightRow) -> str:
    return {"ready": "🟢", "merged": "🟡"}.get(row.merge_state, "🔴")


def render_markdown_table(rows: list[InFlightRow], *, wide: bool = False) -> str:
    if not rows:
        return "No flows are currently in flight."
    if wide:
        return render_wide_table(rows)

    headers = ["Issue #", "Target", "Title", "Agent", "Model", "Stage", "In Stage", "Live", "PR & CI", "Merge", "Total"]
    body: list[list[str]] = []
    details: list[str] = []
    cells = [_format_issue_cell(r.issue_nums) for r in rows]
    for row, issue_cell in zip(rows, cells, strict=True):
        body.append(
            [
                issue_cell,
                row.target,
                _truncate(row.title, 36),
                _short_agent(row.agent),
                _short_model(row.model),
                row.stage_compact or row.stage,
                row.time_in_stage,
                _live_dot(row),
                row.pr_ci,
                _merge_dot(row),
                row.total_time,
            ]
        )
        parts = [p for p in (row.last_activity, row.notes_cell()) if p and p != "—"]
        if parts:
            flow = f" `{row.slug}`" if row.slug and cells.count(issue_cell) > 1 else ""
            details.append(f"- **{issue_cell}**{flow}: " + " | ".join(parts))
    lines = _table(headers, body)
    if details:
        lines += ["", "**Last activity and notes**", "", *details]
    return "\n".join(lines)
