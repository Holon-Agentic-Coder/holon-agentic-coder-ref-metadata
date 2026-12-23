from __future__ import annotations

import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from ecosystem_audit_aspects import ASPECT_TITLES
from ecosystem_audit_thresholds import (
    ASPECT_8_FORMULA_CHANGED_ON,
    ASPECT_8_LEGACY_FIELD,
    legacy_error_handling_score,
    repo_aliases,
    repo_label,
    score_repo_aspects,
)

REPORT_NAME_RE = re.compile(r"^ecosystem-audit-report-(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z)\.md$")
SCORE_CELL_RE = re.compile(r"^\s*\*{0,2}(\d+(?:\.\d+)?)\*{0,2}")


def latest_previous_report(docs_dir: Path, current_generated_at: str) -> Path | None:
    if not docs_dir.is_dir():
        return None
    stamp_key = current_generated_at.replace(":", "-")
    found = [
        (m.group(1), p)
        for p in sorted(docs_dir.glob("ecosystem-audit-report-*.md"))
        if (m := REPORT_NAME_RE.match(p.name)) and m.group(1) < stamp_key
    ]
    return max(found, key=lambda item: item[0])[1] if found else None


def _match_header_repo(header: str) -> str | None:
    low = header.strip().lower()
    base = low.split(" (", 1)[0].strip()
    return base or None


def _lookup_prev(mapping: Mapping[str, Any], repo_name: str) -> Any:
    for alias in repo_aliases(repo_name):
        if alias in mapping:
            return mapping[alias]
    return None


def _record_row(
    cells: list[str],
    cols: Mapping[int, str],
    scores: dict[str, dict[int, float]],
    means: dict[str, float],
) -> None:
    is_mean = "mean" in cells[1].lower()
    if not cells[0].isdigit() and not is_mean:
        return
    for idx, repo in cols.items():
        if idx < len(cells) and (m := SCORE_CELL_RE.match(cells[idx])):
            value = float(m.group(1))
            if is_mean:
                means[repo] = value
            else:
                scores.setdefault(repo, {})[int(cells[0])] = value


def parse_previous_scores(markdown: str) -> tuple[dict[str, dict[int, float]], dict[str, float]]:
    scores: dict[str, dict[int, float]] = {}
    means: dict[str, float] = {}
    cols: dict[int, str] = {}
    for line in markdown.splitlines():
        if not line.startswith("|"):
            cols = {} if cols and not line.strip() else cols
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 3 and cells[0] == "#" and cells[1].lower().startswith("aspect"):
            cols = {i: r for i, c in enumerate(cells[2:], start=2) if (r := _match_header_repo(c))}
        elif cols and len(cells) >= 3:
            _record_row(cells, cols, scores, means)
    return scores, means


def delta_label(current: float, previous: float | None, precision: int = 1) -> str:
    if previous is None:
        return f"{current:.{precision}f} (new)"
    diff = round(current - previous, precision)
    if abs(diff) < 10 ** (-precision):
        return f"{current:.{precision}f} (=)"
    sign = "+" if diff > 0 else ""
    return f"{current:.{precision}f} ({sign}{diff:.{precision}f})"


def _aspect_8_formula_note(repos: list[Mapping[str, Any]]) -> str:
    legacy = ", ".join(
        f"{repo_label(r['name'])} {legacy_error_handling_score((r.get('codebase') or {}).get('src') or {}):.1f}"
        for r in repos
    )
    return (
        f"- Aspect 8 formula changed {ASPECT_8_FORMULA_CHANGED_ON}: it scores unlogged broad except handlers "
        "(0.5 each) instead of the broad_except count, so its earlier scores and the means that include them are "
        f"not directly comparable. Former formula (`{ASPECT_8_LEGACY_FIELD}`): {legacy}."
    )


def render_scorecard_section(
    report: Mapping[str, Any],
    prev_report: Path | None,
    prev_scores: Mapping[str, Mapping[int, float]],
    prev_means: Mapping[str, float],
) -> tuple[list[str], dict[str, tuple[float, float | None]]]:
    repos = report.get("repos") or []
    if not repos:
        return [], {}
    prev_label = f"vs {prev_report.name}" if prev_report else "no prior report"
    header = "| # | Aspect | " + " | ".join(f"{repo_label(r['name'])} ({prev_label})" for r in repos) + " |"
    sep = "| --- | --- | " + " | ".join("---" for _ in repos) + " |"
    lines = ["## Deterministic 12-Aspect Scorecard", "", header, sep]
    computed = {str(r["name"]): score_repo_aspects(r) for r in repos}
    for idx, title in enumerate(ASPECT_TITLES, start=1):
        cells = [
            delta_label(
                computed[str(r["name"])][idx - 1],
                (_lookup_prev(prev_scores, str(r["name"])) or {}).get(idx),
                1,
            )
            for r in repos
        ]
        lines.append(f"| {idx} | {title.split('. ', 1)[-1]} | " + " | ".join(cells) + " |")
    means = {
        str(r["name"]): (
            round(sum(computed[str(r["name"])]) / len(ASPECT_TITLES), 2),
            _lookup_prev(prev_means, str(r["name"])),
        )
        for r in repos
    }
    mean_cells = [f"**{delta_label(c, p, 2)}**" for c, p in means.values()]
    lines.append("| | **Mean (12 aspects)** | " + " | ".join(mean_cells) + " |")
    lines.extend(["", _aspect_8_formula_note(repos)])
    return lines, means
