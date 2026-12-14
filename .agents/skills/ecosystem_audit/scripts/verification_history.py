from __future__ import annotations

import json
import re
from collections.abc import Iterable
from pathlib import Path
from typing import Any

REPORT_GLOB = "ecosystem-audit-report-*"
_TITLE = re.compile(r"^# Ecosystem Audit Report \((?P<at>[^)]+)\)", re.MULTILINE)
_SECTION = re.compile(r"^## 12-Aspect Signals: `(?P<repo>[^`]+)`", re.MULTILINE)
_FLAKE = re.compile(r"flake_rate=(?:(?P<value>[0-9.]+)(?: \((?P<flaky>\d+)/(?P<total>\d+)\))?|NOT_MEASURED)")
_LATENCY = re.compile(r"patch_to_verdict_seconds_median=(?:(?P<value>[0-9.]+)s?|NOT_MEASURED)")


def verification_rows_from_snapshot(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for repo in report.get("repos", []):
        ci = repo.get("agent_loop", {}).get("ci_verification") or {}
        flake_rate = ci.get("flake_rate")
        latency = ci.get("patch_to_verdict_seconds_median")
        rows.append(
            {
                "generated_at": report.get("generated_at"),
                "repo": repo.get("name"),
                "flake_rate": flake_rate if isinstance(flake_rate, int | float) else None,
                "flaky_runs": ci.get("flaky_runs") if isinstance(flake_rate, int | float) else None,
                "total_job_runs": ci.get("total_job_runs") if isinstance(flake_rate, int | float) else None,
                "patch_to_verdict_seconds_median": latency if isinstance(latency, int | float) else None,
            }
        )
    return rows


def verification_rows_from_markdown(text: str) -> list[dict[str, Any]]:
    title = _TITLE.search(text)
    if title is None:
        return []
    sections = list(_SECTION.finditer(text))
    rows: list[dict[str, Any]] = []
    for index, section in enumerate(sections):
        end = sections[index + 1].start() if index + 1 < len(sections) else len(text)
        flake_match = _FLAKE.search(text, section.end(), end)
        lat_match = _LATENCY.search(text, section.end(), end)
        if flake_match is None and lat_match is None:
            continue
        flake_val = float(flake_match.group("value")) if flake_match and flake_match.group("value") else None
        flaky_runs = int(flake_match.group("flaky")) if flake_match and flake_match.group("flaky") else None
        total_runs = int(flake_match.group("total")) if flake_match and flake_match.group("total") else None
        lat_val = float(lat_match.group("value")) if lat_match and lat_match.group("value") else None
        rows.append(
            {
                "generated_at": title.group("at"),
                "repo": section.group("repo"),
                "flake_rate": flake_val,
                "flaky_runs": flaky_runs,
                "total_job_runs": total_runs,
                "patch_to_verdict_seconds_median": lat_val,
            }
        )
    return rows


def _rows_from_file(path: Path) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            payload = json.loads(text)
            return verification_rows_from_snapshot(payload) if isinstance(payload, dict) else []
    except (OSError, ValueError):
        return []
    return verification_rows_from_markdown(text)


def _report_paths(report_dirs: list[Path], suffix: str) -> list[Path]:
    return [path for report_dir in report_dirs for path in sorted(report_dir.glob(f"{REPORT_GLOB}.{suffix}"))]


def collect_verification_history(
    report_dirs: Path | Iterable[Path], current: dict[str, Any] | None = None
) -> list[dict[str, Any]]:
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    directories = [report_dirs] if isinstance(report_dirs, Path) else list(dict.fromkeys(report_dirs))
    paths = _report_paths(directories, "md") + _report_paths(directories, "json")
    rows = [row for path in paths for row in _rows_from_file(path)]
    if current is not None:
        rows += verification_rows_from_snapshot(current)
    for row in rows:
        if row.get("generated_at") and row.get("repo"):
            by_key[(str(row["generated_at"]), str(row["repo"]))] = row
    return [by_key[key] for key in sorted(by_key)]


def format_flake_rate(flake_rate: Any, flaky_runs: Any = None, total_runs: Any = None) -> str:
    if not isinstance(flake_rate, int | float):
        return "NOT_MEASURED"
    if isinstance(flaky_runs, int) and isinstance(total_runs, int) and total_runs > 0:
        return f"{flake_rate} ({flaky_runs}/{total_runs})"
    return str(flake_rate)


def format_latency_seconds(latency: Any) -> str:
    if not isinstance(latency, int | float):
        return "NOT_MEASURED"
    return f"{latency}s"


def render_verification_history(rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return []
    lines = [
        "",
        "## Verification per Audit",
        "",
        "| Audit (UTC) | Repo | flake_rate | patch_to_verdict_seconds_median |",
        "| --- | --- | ---: | ---: |",
    ]
    for row in rows:
        flake_text = format_flake_rate(row.get("flake_rate"), row.get("flaky_runs"), row.get("total_job_runs"))
        lat_text = format_latency_seconds(row.get("patch_to_verdict_seconds_median"))
        lines.append(f"| {row['generated_at']} | {row['repo']} | {flake_text} | {lat_text} |")
    return lines
