#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import harness_bootstrap
import bean_layout
import check_beans
import stamp
from ecosystem_audit_aspects import build_aspect_summary
from ecosystem_audit_report import render_markdown, timestamped_report_filename
from ecosystem_audit_scorecard import (
    REPORT_NAME_RE,
    SCORE_CELL_RE,
    delta_label,
    latest_previous_report,
    parse_previous_scores,
    render_scorecard_section,
)
from ecosystem_audit_thresholds import (
    CATEGORY_KEYWORDS,
    ThresholdFinding,
    extract_threshold_findings,
    repo_aliases,
    repo_label,
)

ROOT = harness_bootstrap.ROOT
__all__ = [
    "REPORT_NAME_RE",
    "SCORE_CELL_RE",
    "latest_previous_report",
    "parse_previous_scores",
    "render_scorecard_section",
]


@dataclass(frozen=True)
class OpenBean:
    bean_id: str
    title: str
    tags: tuple[str, ...]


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
    aliases = repo_aliases(finding.repo)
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
    summary = "; ".join(f"{repo_label(k)} {delta_label(c, pr, 2)}" for k, (c, pr) in means.items())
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
    _, means = render_scorecard_section(report, prev, prev_scores, prev_means)
    full_md = (
        "\n".join(
            [
                render_markdown(dict(report), prev_report=prev, prev_scores=prev_scores, prev_means=prev_means).rstrip(
                    "\n"
                ),
                *render_findings_section(deduped, filed),
            ]
        )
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
