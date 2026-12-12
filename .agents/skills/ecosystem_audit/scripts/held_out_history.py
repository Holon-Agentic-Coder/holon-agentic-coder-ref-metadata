from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

REPORT_GLOB = "ecosystem-audit-report-*"
_TITLE = re.compile(r"^# Ecosystem Audit Report \((?P<at>[^)]+)\)", re.MULTILINE)
_SECTION = re.compile(r"^## 12-Aspect Signals: `(?P<repo>[^`]+)`", re.MULTILINE)
_PASS = re.compile(r"pass@1=(?:(?P<value>[0-9.]+) \((?P<passed>\d+)/(?P<total>\d+)\)|NOT_MEASURED)")
HISTORY_FIELDS = ("generated_at", "repo", "commit_sha", "status", "pass_at_1", "passed", "total")
BAR_WIDTH = 20


def rows_from_snapshot(report: dict[str, Any]) -> list[dict[str, Any]]:
    rows = []
    for repo in report.get("repos", []):
        held_out = repo.get("agent_loop", {}).get("held_out_benchmark", {})
        measured = held_out.get("status") == "MEASURED"
        rows.append(
            {
                "generated_at": report.get("generated_at"),
                "repo": repo.get("name"),
                "commit_sha": repo.get("commit_sha"),
                "status": "MEASURED" if measured else "NOT_MEASURED",
                "pass_at_1": held_out.get("pass_at_1") if measured else None,
                "passed": held_out.get("passed") if measured else None,
                "total": held_out.get("total") if measured else None,
            }
        )
    return rows


def rows_from_markdown(text: str) -> list[dict[str, Any]]:
    title = _TITLE.search(text)
    if title is None:
        return []
    sections = list(_SECTION.finditer(text))
    rows = []
    for index, section in enumerate(sections):
        end = sections[index + 1].start() if index + 1 < len(sections) else len(text)
        found = _PASS.search(text, section.end(), end)
        if found is None:
            continue
        measured = found.group("value") is not None
        rows.append(
            {
                "generated_at": title.group("at"),
                "repo": section.group("repo"),
                "commit_sha": None,
                "status": "MEASURED" if measured else "NOT_MEASURED",
                "pass_at_1": float(found.group("value")) if measured else None,
                "passed": int(found.group("passed")) if measured else None,
                "total": int(found.group("total")) if measured else None,
            }
        )
    return rows


def _rows_from_file(path: Path) -> list[dict[str, Any]]:
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            payload = json.loads(text)
            return rows_from_snapshot(payload) if isinstance(payload, dict) else []
    except (OSError, ValueError):
        return []
    return rows_from_markdown(text)


def _report_paths(report_dirs: list[Path], suffix: str) -> list[Path]:
    return [path for report_dir in report_dirs for path in sorted(report_dir.glob(f"{REPORT_GLOB}.{suffix}"))]


def collect_history(report_dirs: Path | Iterable[Path], current: dict[str, Any] | None = None) -> list[dict[str, Any]]:
    by_key: dict[tuple[str, str], dict[str, Any]] = {}
    directories = [report_dirs] if isinstance(report_dirs, Path) else list(dict.fromkeys(report_dirs))
    # why: a JSON snapshot is the measured record, so it is read last and replaces a Markdown row of the same audit
    paths = _report_paths(directories, "md") + _report_paths(directories, "json")
    snapshot_rows = [row for path in paths for row in _rows_from_file(path)]
    if current is not None:
        snapshot_rows += rows_from_snapshot(current)
    for row in snapshot_rows:
        if row["generated_at"] and row["repo"]:
            by_key[(row["generated_at"], row["repo"])] = row
    return [by_key[key] for key in sorted(by_key)]


def _bar(pass_at_1: float | None) -> str:
    if pass_at_1 is None:
        return "NOT_MEASURED"
    filled = round(max(0.0, min(1.0, pass_at_1)) * BAR_WIDTH)
    return "`" + "#" * filled + "." * (BAR_WIDTH - filled) + "`"


def render_history(rows: list[dict[str, Any]]) -> list[str]:
    if not rows:
        return []
    lines = [
        "",
        "## Held-out pass@1 per Audit",
        "",
        "| Audit (UTC) | Repo | pass@1 | Passed / Total | Plot (0 to 1) |",
        "| --- | --- | ---: | ---: | --- |",
    ]
    for row in rows:
        measured = row["status"] == "MEASURED"
        value = f"{row['pass_at_1']:.3f}" if measured else "NOT_MEASURED"
        counts = f"{row['passed']}/{row['total']}" if measured else "-"
        lines.append(f"| {row['generated_at']} | {row['repo']} | {value} | {counts} | {_bar(row['pass_at_1'])} |")
    return lines


def write_csv(rows: list[dict[str, Any]], stream: Any) -> None:
    writer = csv.DictWriter(stream, fieldnames=HISTORY_FIELDS, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({field: "" if row[field] is None else row[field] for field in HISTORY_FIELDS})


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Held-out pass@1 per audit, as CSV for plotting")
    parser.add_argument("report_dir", type=Path, nargs="+")
    args = parser.parse_args(argv)
    write_csv(collect_history(args.report_dir), sys.stdout)
    return 0


if __name__ == "__main__":
    sys.exit(main())
