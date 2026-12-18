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
import project_cards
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
from project_cards import GhRunner

ROOT = harness_bootstrap.ROOT
DRY_RUN_REF = "DRY-RUN"
ISSUE_LIST_LIMIT = "200"
ISSUE_FIELDS = "number,title,labels"
TARGET_REPOS: dict[str, str] = json.loads((ROOT / ".agents" / "target_repos.json").read_text(encoding="utf-8"))
PRIORITY_LABELS = {"critical": "P0", "high": "P1", "medium": "P2", "normal": "P2", "low": "P3"}
__all__ = [
    "REPORT_NAME_RE",
    "SCORE_CELL_RE",
    "latest_previous_report",
    "parse_previous_scores",
    "render_scorecard_section",
]


@dataclass(frozen=True)
class OpenIssue:
    ref: str
    title: str
    labels: tuple[str, ...]


def _priority(finding: ThresholdFinding) -> str:
    return PRIORITY_LABELS.get(finding.priority, "P2")


def github_repo(name: str) -> str:
    return TARGET_REPOS.get(name.strip().lower(), TARGET_REPOS["harness"])


def load_open_issues(gh: GhRunner, findings: Sequence[ThresholdFinding]) -> list[OpenIssue]:
    found: list[OpenIssue] = []
    for repo in dict.fromkeys(github_repo(f.repo) for f in findings):
        raw = gh(
            ["issue", "list", "--repo", repo, "--state", "open", "--limit", ISSUE_LIST_LIMIT, "--json", ISSUE_FIELDS]
        )

        name = repo.rsplit("/", 1)[-1]
        for item in json.loads(raw or "[]"):
            labels = tuple(str(label.get("name", "")).lower() for label in item.get("labels") or [])
            found.append(OpenIssue(f"{name}#{item['number']}", str(item.get("title") or ""), labels))
    return found


def find_matching_open_issue(finding: ThresholdFinding, open_issues: Sequence[OpenIssue]) -> OpenIssue | None:
    target = " ".join(finding.title.lower().split())
    aliases = repo_aliases(finding.repo)
    keywords = CATEGORY_KEYWORDS[finding.category]
    for issue in open_issues:
        if " ".join(issue.title.lower().split()) == target:
            return issue
        haystack = f"{issue.title.lower()} {' '.join(issue.labels)}"
        if any(a in haystack for a in aliases) and any(k in haystack for k in keywords):
            return issue
    return None


def _issue_body(finding: ThresholdFinding) -> str:
    return (
        f"Deterministic threshold finding from the ecosystem audit (`{finding.key}`): {finding.detail}.\n\n"
        "## Acceptance\n\n"
        f"- [ ] The `{finding.category}` threshold no longer fires for `{finding.repo}` in the next audit snapshot.\n"
    )


def file_threshold_issue(gh: GhRunner, finding: ThresholdFinding) -> str:
    labels = ["bug" if finding.issue_type == "bug" else "enhancement", f"priority:{_priority(finding)}"]
    ref, _ = project_cards.create_ready_card(
        gh, github_repo(finding.repo), finding.title, _issue_body(finding), labels, _priority(finding)
    )
    return str(ref)


def deduplicate_and_file_issues(
    findings: Sequence[ThresholdFinding],
    *,
    dry_run: bool = False,
    gh: GhRunner = project_cards.run_gh,
    issue_filer: Callable[[ThresholdFinding], str] | None = None,
) -> tuple[list[tuple[ThresholdFinding, str]], list[tuple[ThresholdFinding, str]]]:
    open_issues = load_open_issues(gh, findings) if findings else []
    deduped: list[tuple[ThresholdFinding, str]] = []
    filed: list[tuple[ThresholdFinding, str]] = []
    filer = issue_filer or (lambda finding: file_threshold_issue(gh, finding))
    for finding in findings:
        if match := find_matching_open_issue(finding, open_issues):
            deduped.append((finding, match.ref))
            continue
        ref = DRY_RUN_REF if dry_run else filer(finding)
        filed.append((finding, ref))
        open_issues.append(OpenIssue(ref, finding.title, finding.tags))
    return deduped, filed


def render_findings_section(
    deduped: Sequence[tuple[ThresholdFinding, str]],
    filed: Sequence[tuple[ThresholdFinding, str]],
) -> list[str]:
    lines = ["", "## Threshold Findings", ""]
    if not deduped and not filed:
        return [*lines, "- None: no deterministic threshold triggers fired."]
    lines.extend(
        f"- Deduplicated against open issue `{ref}`: `{f.repo}` ({f.detail}) — {f.title}" for f, ref in deduped
    )
    lines.extend(f"- Filed `{ref}`: `{f.repo}` ({f.detail}) — {f.title}" for f, ref in filed)
    return lines


def _append_audit_log(root: Path, audits_path: Path, title: str, bullets: Sequence[str]) -> str:
    stamp_script = root / ".agents" / "scripts" / "stamp.py"
    if not stamp_script.is_file() or audits_path.resolve() != (root / "docs" / "self-improvement-audits.md").resolve():
        return stamp.append_audit_entry(title, stamp.current_stamp(), audits=audits_path, body=bullets)
    cmd = [sys.executable, str(stamp_script), "audit-entry", title]
    for bullet in bullets:
        cmd.extend(["--bullet", bullet])
    return subprocess.run(cmd, cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def _parse_args(argv: Sequence[str] | None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="0-LLM deterministic ecosystem audit report renderer and issue filer")
    p.add_argument("--snapshot", type=Path, required=True)
    for flag in ("--write-report", "--update-audit-log", "--file-issues", "--dry-run"):
        p.add_argument(flag, action="store_true")
    p.add_argument("--llm-synthesis", action="store_true")
    p.add_argument("--trigger", default="routine")
    p.add_argument("--root", type=Path, default=ROOT)
    for opt in ("--docs-dir", "--audits-file"):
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
    mode = "LLM synthesis requested explicitly" if args.llm_synthesis else "`0-LLM` deterministic renderer"
    bullets = [
        f"- **Trigger:** {args.trigger} ({mode}).",
        f"- **Architecture report:** [docs/{report_name}](../docs/{report_name}) ({summary}).",
        f"- **Threshold findings:** {filed_count} filed, {deduped_count} deduplicated against open issues.",
    ]
    (audit_appender or _append_audit_log)(
        root,
        audits_file,
        f"{args.trigger.title()} Audit ({'LLM synthesis' if args.llm_synthesis else '0-LLM'})",
        bullets,
    )


def main(
    argv: Sequence[str] | None = None,
    *,
    gh: GhRunner = project_cards.run_gh,
    issue_filer: Callable[[ThresholdFinding], str] | None = None,
    audit_appender: Callable[[Path, Path, str, Sequence[str]], str] | None = None,
) -> int:
    args = _parse_args(argv)
    root = args.root.resolve()
    docs_dir = args.docs_dir or (root / "docs")
    report = json.loads(args.snapshot.read_text(encoding="utf-8"))
    for repo in report.get("repos") or []:
        if "aspects" not in repo:
            repo["aspects"] = build_aspect_summary(repo)
    prev = latest_previous_report(docs_dir, str(report["generated_at"]))
    prev_scores, prev_means = parse_previous_scores(prev.read_text(encoding="utf-8")) if prev else ({}, {})
    deduped, filed = (
        deduplicate_and_file_issues(
            extract_threshold_findings(report), dry_run=args.dry_run, gh=gh, issue_filer=issue_filer
        )
        if args.file_issues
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
        audits_file = args.audits_file or (docs_dir / "self-improvement-audits.md")
        _record_audit(args, root, audits_file, report_name, means, len(filed), len(deduped), audit_appender)
    sys.stdout.write(full_md if not args.write_report or args.dry_run else f"{report_path}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
