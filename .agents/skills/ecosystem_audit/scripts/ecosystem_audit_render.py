#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import harness_bootstrap
import bean_layout
import check_beans
import stamp
from ecosystem_audit_aspects import ASPECT_TITLES, build_aspect_summary
from ecosystem_audit_report import render_markdown, timestamped_report_filename
from ecosystem_audit_thresholds import (
    CATEGORY_KEYWORDS,
    REPO_ALIASES,
    ThresholdFinding,
    extract_threshold_findings,
    score_repo_aspects,
)

ROOT = harness_bootstrap.ROOT
REPORT_NAME_RE = re.compile(r"^ecosystem-audit-report-(\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z)\.md$")
SCORE_CELL_RE = re.compile(r"^\s*\*{0,2}(\d+(?:\.\d+)?)\*{0,2}")


@dataclass(frozen=True)
class OpenBean:
    bean_id: str
    title: str
    tags: tuple[str, ...]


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
    for name, aliases in REPO_ALIASES.items():
        if any(low == a or low.startswith((f"{a} ", f"{a}(")) for a in aliases):
            return name
    return low.split(" (", 1)[0].strip() or None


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
        if len(cells) >= 4 and cells[0] == "#" and cells[1].lower().startswith("aspect"):
            cols = {i: r for i, c in enumerate(cells[2:], start=2) if (r := _match_header_repo(c))}
        elif cols and len(cells) >= 3:
            _record_row(cells, cols, scores, means)
    return scores, means


def _delta_label(current: float, previous: float | None, precision: int = 1) -> str:
    if previous is None:
        return f"{current:.{precision}f} (new)"
    diff = round(current - previous, precision)
    if abs(diff) < 10 ** (-precision):
        return f"{current:.{precision}f} (=)"
    sign = "+" if diff > 0 else ""
    return f"{current:.{precision}f} ({sign}{diff:.{precision}f})"


def _short_repo(name: str) -> str:
    return {"holon-agentic-coder": "HAC", "holon-coherence": "COH", "holon-agentic-coder-ref-metadata": "Harness"}.get(
        name, name
    )


def load_open_beans(beans_dir: Path) -> list[OpenBean]:
    if not beans_dir.is_dir():
        return []
    found: list[OpenBean] = []
    for path in sorted(beans_dir.glob("*.md")):
        parsed = bean_layout.parse_frontmatter(path.read_text(encoding="utf-8"))
        if parsed and parsed["fields"].get("status") in check_beans.ACTIVE_STATUSES:
            fields = parsed["fields"]
            raw_tags = fields.get("tags") or []
            tags = tuple(str(t).lower() for t in raw_tags) if isinstance(raw_tags, list) else ()
            found.append(OpenBean(path.stem.split("--", 1)[0].rsplit("-", 1)[-1], str(fields.get("title") or ""), tags))
    return found


def find_matching_open_bean(finding: ThresholdFinding, open_beans: Sequence[OpenBean]) -> OpenBean | None:
    target = " ".join(finding.title.lower().split())
    repo_key = "holon-agentic-coder-ref-metadata" if finding.repo == "harness" else finding.repo
    aliases = REPO_ALIASES.get(repo_key, (finding.repo.lower(),))
    keywords = CATEGORY_KEYWORDS[finding.category]
    for bean in open_beans:
        if " ".join(bean.title.lower().split()) == target:
            return bean
        haystack = f"{bean.title.lower()} {' '.join(bean.tags)}"
        if any(a in haystack for a in aliases) and any(k in haystack for k in keywords):
            return bean
    return None


def _file_bean_subprocess(root: Path, finding: ThresholdFinding) -> Path:
    cmd = [
        sys.executable,
        str(root / ".agents" / "scripts" / "new_bean.py"),
        finding.title,
        "--type",
        finding.bean_type,
        "--priority",
        finding.priority,
    ]
    for tag in finding.tags:
        cmd.extend(["--tag", tag])
    return Path(subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.strip())


def deduplicate_and_file_beans(
    findings: Sequence[ThresholdFinding],
    beans_dir: Path,
    root: Path,
    *,
    dry_run: bool = False,
    bean_filer: Callable[[Path, ThresholdFinding], Path] | None = None,
) -> tuple[list[tuple[ThresholdFinding, str]], list[tuple[ThresholdFinding, Path]]]:
    open_beans = load_open_beans(beans_dir)
    deduped: list[tuple[ThresholdFinding, str]] = []
    filed: list[tuple[ThresholdFinding, Path]] = []
    filer = bean_filer or _file_bean_subprocess
    for finding in findings:
        if match := find_matching_open_bean(finding, open_beans):
            deduped.append((finding, match.bean_id))
            continue
        created = beans_dir / "DRY-RUN" if dry_run else filer(root, finding)
        bid = "DRY" if dry_run else created.stem.split("--", 1)[0].rsplit("-", 1)[-1]
        filed.append((finding, created))
        open_beans.append(OpenBean(bid, finding.title, finding.tags))
    return deduped, filed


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
    header = "| # | Aspect | " + " | ".join(f"{_short_repo(r['name'])} ({prev_label})" for r in repos) + " |"
    sep = "| --- | --- | " + " | ".join("---" for _ in repos) + " |"
    lines = ["", "## Deterministic 12-Aspect Scorecard", "", header, sep]
    computed = {str(r["name"]): score_repo_aspects(r) for r in repos}
    for idx, title in enumerate(ASPECT_TITLES, start=1):
        cells = [
            _delta_label(computed[str(r["name"])][idx - 1], prev_scores.get(str(r["name"]), {}).get(idx), 1)
            for r in repos
        ]
        lines.append(f"| {idx} | {title.split('. ', 1)[-1]} | " + " | ".join(cells) + " |")
    means = {
        str(r["name"]): (round(sum(computed[str(r["name"])]) / len(ASPECT_TITLES), 2), prev_means.get(str(r["name"])))
        for r in repos
    }
    mean_cells = [f"**{_delta_label(c, p, 2)}**" for c, p in means.values()]
    lines.append("| | **Mean (12 aspects)** | " + " | ".join(mean_cells) + " |")
    return lines, means


def render_findings_section(
    deduped: Sequence[tuple[ThresholdFinding, str]],
    filed: Sequence[tuple[ThresholdFinding, Path]],
) -> list[str]:
    lines = ["", "## Threshold Findings", ""]
    if not deduped and not filed:
        return [*lines, "- None: no deterministic threshold triggers fired."]
    lines.extend(f"- Deduplicated against open bean `{bid}`: `{f.repo}` ({f.detail}) — {f.title}" for f, bid in deduped)
    lines.extend(f"- Filed `{p.name}`: `{f.repo}` ({f.detail}) — {f.title}" for f, p in filed)
    return lines


def _append_audit_log(root: Path, audits_path: Path, title: str, bullets: Sequence[str]) -> str:
    stamp_script = root / ".agents" / "scripts" / "stamp.py"
    if (
        not stamp_script.is_file()
        or audits_path.resolve() != (root / ".beans" / "self-improvement-audits.md").resolve()
    ):
        return stamp.append_audit_entry(title, stamp.current_stamp(), audits=audits_path, body=bullets)
    cmd = [sys.executable, str(stamp_script), "audit-entry", title]
    for bullet in bullets:
        cmd.extend(["--bullet", bullet])
    return subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="0-LLM deterministic ecosystem audit report renderer and bean filer")
    p.add_argument("--snapshot", type=Path, required=True)
    for flag in ("--write-report", "--update-audit-log", "--file-beans", "--dry-run"):
        p.add_argument(flag, action="store_true")
    p.add_argument("--trigger", default="routine")
    p.add_argument("--root", type=Path, default=ROOT)
    for opt in ("--docs-dir", "--beans-dir", "--audits-file"):
        p.add_argument(opt, type=Path, default=None)
    return p.parse_args(list(argv) if argv is not None else None)


def _record_audit(
    args: argparse.Namespace,
    root: Path,
    audits_file: Path,
    report_name: str,
    means: Mapping[str, tuple[float, float | None]],
    filed_count: int,
    deduped_count: int,
    audit_appender: Callable[[Path, Path, str, Sequence[str]], str] | None,
) -> None:
    summary = "; ".join(f"{_short_repo(k)} {_delta_label(c, pr, 2)}" for k, (c, pr) in means.items())
    bullets = [
        f"- **Trigger:** {args.trigger} (`0-LLM` deterministic renderer).",
        f"- **Architecture report:** [docs/{report_name}](../docs/{report_name}) ({summary}).",
        f"- **Threshold findings:** {filed_count} filed, {deduped_count} deduplicated against open beans.",
    ]
    (audit_appender or _append_audit_log)(root, audits_file, f"{args.trigger.title()} Audit (0-LLM)", bullets)


def main(
    argv: Sequence[str] | None = None,
    *,
    bean_filer: Callable[[Path, ThresholdFinding], Path] | None = None,
    audit_appender: Callable[[Path, Path, str, Sequence[str]], str] | None = None,
) -> int:
    args = _parse_args(argv)
    root = args.root.resolve()
    docs_dir = args.docs_dir or (root / "docs")
    beans_dir = args.beans_dir or (root / ".beans")
    report = json.loads(args.snapshot.read_text(encoding="utf-8"))
    for repo in report.get("repos") or []:
        if "aspects" not in repo:
            repo["aspects"] = build_aspect_summary(repo)
    prev = latest_previous_report(docs_dir, str(report["generated_at"]))
    prev_scores, prev_means = parse_previous_scores(prev.read_text(encoding="utf-8")) if prev else ({}, {})
    deduped, filed = (
        deduplicate_and_file_beans(
            extract_threshold_findings(report), beans_dir, root, dry_run=args.dry_run, bean_filer=bean_filer
        )
        if args.file_beans
        else ([], [])
    )
    scorecard, means = render_scorecard_section(report, prev, prev_scores, prev_means)
    full_md = (
        "\n".join([render_markdown(dict(report)).rstrip("\n"), *scorecard, *render_findings_section(deduped, filed)])
        + "\n"
    )
    report_name = timestamped_report_filename(str(report["generated_at"]))
    report_path = docs_dir / report_name
    if args.write_report and not args.dry_run:
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(full_md, encoding="utf-8")
    if args.update_audit_log and not args.dry_run:
        audits_file = args.audits_file or (beans_dir / "self-improvement-audits.md")
        _record_audit(args, root, audits_file, report_name, means, len(filed), len(deduped), audit_appender)
    sys.stdout.write(full_md if not args.write_report or args.dry_run else f"{report_path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
