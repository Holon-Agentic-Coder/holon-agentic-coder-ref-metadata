from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Collection, Mapping, Sequence
from pathlib import Path

from intent_coverage_ledger import (
    half_coverage_refusal,
    issue_ledger,
    record_pr_merge,
    sibling_intent_exists,
    sibling_intent_ref,
    write_coverage_record,
)
from intent_coverage_ledger import issue_closure_refusal as _ledger_closure_refusal
from intent_coverage_reasons import (
    DEFAULT_PR_REPO,
    PR_REASON,
    followup_exclusion_result,
    followup_kind,
    pr_number_for_exclusion,
    pr_repo_for_exclusion,
)
from intent_coverage_text import (
    ACCEPTANCE_SECTIONS,
    COMMIT_SHA,
    EXPLICIT_MATCH_THRESHOLD,
    FULL_SUITE_KEY,
    FULL_SUITE_SHAPE,
    HARNESS_ROOT,
    INTENT_ACCEPTANCE_FIELDS,
    LIST_ITEM,
    MATCH_THRESHOLD,
    MIN_EXPLICIT_SHARED_TOKENS,
    RESERVED_COVERAGE_KEYS,
    SECTION_HEADING,
    SECTION_LIST,
    STOPWORDS,
    TABLE_SEPARATOR,
    acceptance_items,
    all_coverage_paths,
    code_spans_present,
    coverage_file,
    coverage_path,
    exclusions,
    explicit_mapping,
    explicit_match_score,
    full_suite_problems,
    full_suite_refusal,
    has_acceptance_section,
    has_coverage_files,
    intent_items,
    is_count,
    is_section_heading,
    issue_acceptance_markdown,
    issue_comment_bodies,
    similarity,
    stem,
    target_coverage_path,
    ticked_acceptance_items,
    tokens,
)


def pr_merged(number: int, repo: str = DEFAULT_PR_REPO) -> bool | None:
    try:
        result = subprocess.run(
            ["gh", "pr", "view", str(number), "--repo", repo, "--json", "state"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode == 0:
        return json.loads(result.stdout).get("state") == "MERGED"
    if "could not resolve" in result.stderr.lower() or "no pull requests found" in result.stderr.lower():
        return False
    return None


def _exclusion_problem(
    item: str, entry: Mapping[str, object], root: Path, strict: bool, comments: list[str] | None = None
) -> tuple[str | None, str | None]:
    reason = str(entry.get("reason") or "").strip()
    if not reason:
        return "exclusion has no reason", None
    if (number := pr_number_for_exclusion(entry)) is not None:
        merged = pr_merged(number, pr_repo_for_exclusion(entry))
        if merged is False:
            return f"PR #{number} is not merged", None
        if merged is None:
            return None, f"WARNING: could not verify PR #{number} offline; excluded {item} -- {reason}"
        return None, f"excluded (PR #{number} merged): {item} -- {reason}"
    if (kind := followup_kind(entry)) is not None:
        return followup_exclusion_result(item, entry, kind, comments)
    if sibling := sibling_intent_ref(entry):
        if not sibling_intent_exists(sibling, root):
            return f"sibling intent {sibling} does not exist", None
        return None, f"excluded (sibling intent {sibling}): {item} -- {reason}"
    if not strict and reason.lower().startswith("out of scope:") and len(reason) > len("out of scope:") + 1:
        return None, f"excluded (out of scope): {item} -- {reason}"
    return (
        "reason must be an existing sibling intent, 'delivered by PR #N' (or hac#N, coh#N, meta#N), "
        "'needs maintainer decision: <what>', 'post-merge measurement: <what>' or 'out of scope: <why>'"
    ), None


def excluded_refusals(
    excluded: Mapping[str, Mapping[str, object]],
    root: Path = HARNESS_ROOT,
    strict: bool = False,
    comments: list[str] | None = None,
) -> tuple[dict[str, str], list[str]]:
    invalid: dict[str, str] = {}
    notes: list[str] = []
    for item, entry in excluded.items():
        error, note = _exclusion_problem(item, entry, root, strict, comments)
        if error is not None:
            invalid[item] = error
        elif note is not None:
            notes.append(note)
    return invalid, notes


def match_details(
    acceptance_list: list[str], intent_list: list[str], mapping: Mapping[str, str], excluded: Collection[str] = ()
) -> tuple[dict[str, tuple[str, float]], list[str]]:
    matched: dict[str, tuple[str, float]] = {}
    missing: list[str] = []
    for item in acceptance_list:
        if item in excluded:
            continue
        mapped = mapping.get(item)
        if mapped is not None and mapped in intent_list and (score := explicit_match_score(item, mapped)) is not None:
            matched[item] = (mapped, score)
            continue
        fuzzy = [
            (similarity(item, candidate), candidate)
            for candidate in intent_list
            if code_spans_present(item, candidate) and similarity(item, candidate) >= MATCH_THRESHOLD
        ]
        if fuzzy:
            best_score, best_candidate = max(fuzzy, key=lambda pair: pair[0])
            matched[item] = (best_candidate, best_score)
            continue
        missing.append(item)
    return matched, missing


def uncovered_items(
    acceptance_list: list[str], intent_list: list[str], mapping: Mapping[str, str], excluded: Collection[str] = ()
) -> list[str]:
    return match_details(acceptance_list, intent_list, mapping, excluded)[1]


def coverage_refusal(
    intent: Mapping[str, object], issue: str | None, root: Path = HARNESS_ROOT, *, strict_exclusions: bool = False
) -> str | None:
    if not issue or not str(issue).strip():
        return "--issue is required on launch and resume."
    markdown = issue_acceptance_markdown(issue)
    if markdown is None:
        return f"Issue {issue} could not be read from GitHub, so its acceptance items cannot be checked."
    if not has_acceptance_section(markdown):
        return f"Issue {issue}: issue has no acceptance section ({SECTION_LIST})."
    all_items = acceptance_items(markdown)
    if not all_items:
        return f"Issue {issue} lists no acceptance items in its acceptance section."
    comments = issue_comment_bodies(issue)
    ticked = set(ticked_acceptance_items(all_items, markdown, comments))
    acceptance_list = [item for item in all_items if item not in ticked]
    if not acceptance_list:
        return f"Issue {issue}: every acceptance box is already ticked, so nothing remains for an intent to deliver."
    slug = str(intent.get("slug") or "")
    coverage_name = f"todo/{coverage_path(issue, root, slug).name}"
    raw_exclusions = exclusions(issue, root, slug)
    invalid, notes = excluded_refusals(raw_exclusions, root=root, strict=strict_exclusions, comments=comments)
    for note in notes:
        print(note, file=sys.stderr)
    if invalid:
        bad = [f"  - {item}: {why}" for item, why in invalid.items()]
        return f"Invalid exclusions in {coverage_name}:\n" + "\n".join(bad)
    matched, missing = match_details(
        acceptance_list, intent_items(intent), explicit_mapping(issue, root, slug), raw_exclusions
    )
    if missing:
        listing = "\n".join(f"  - {item}" for item in missing)
        return (
            f"Intent does not cover {len(missing)} of {len(acceptance_list)} acceptance items of issue {issue}; "
            f"add each to the intent acceptance_criteria or map or exclude it in {coverage_name}:\n{listing}"
        )
    return half_coverage_refusal(issue, acceptance_list, len(matched), raw_exclusions, root)


def record_coverage(
    intent: Mapping[str, object],
    issue: str,
    root: Path = HARNESS_ROOT,
    *,
    intent_ref: str | None = None,
    pr_number: int | None = None,
) -> Path:
    markdown = issue_acceptance_markdown(issue)
    if markdown is None:
        raise FileNotFoundError(f"Issue {issue} could not be read from GitHub")
    slug = str(intent.get("slug") or "")
    acceptance_list = acceptance_items(markdown)
    raw_exclusions = exclusions(issue, root, slug)
    matched, _ = match_details(
        acceptance_list, intent_items(intent), explicit_mapping(issue, root, slug), raw_exclusions
    )
    dest = coverage_path(issue, root, slug)
    if not dest.is_file():
        dest = target_coverage_path(issue, root, slug)
    write_coverage_record(
        dest,
        matched,
        intent_ref=intent_ref,
        pr_number=pr_number,
        acceptance_list=acceptance_list,
        valid_excluded=raw_exclusions,
    )
    return dest


def issue_closure_refusal(issue: str, root: Path = HARNESS_ROOT, *, verify_gh: bool = False) -> str | None:
    markdown = issue_acceptance_markdown(issue)
    if markdown is None:
        return f"Issue {issue} could not be read from GitHub."
    acceptance_list = acceptance_items(markdown)
    return _ledger_closure_refusal(issue, acceptance_list, root, pr_check=pr_merged if verify_gh else None)


def recheck_issue_against_diff(issue: str, diff_text: str, root: Path = HARNESS_ROOT) -> tuple[list[str], list[str]]:
    markdown = issue_acceptance_markdown(issue)
    if markdown is None:
        return [], []
    acceptance_list = acceptance_items(markdown)
    passed = [
        item
        for item in acceptance_list
        if code_spans_present(item, diff_text) and explicit_match_score(item, diff_text) is not None
    ]
    gaps = [item for item in acceptance_list if item not in passed]
    return passed, gaps


def _cli_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify and record issue acceptance coverage.")
    parser.add_argument("--issue", help="Issue reference <repo>#<number> (required on launch and resume).")
    parser.add_argument("--intent", type=Path, help="Intent JSON path.")
    parser.add_argument("--resume", action="store_true", help="Validate coverage on resume as well as launch.")
    parser.add_argument("--write", action="store_true", help="Write/update coverage scores and ledger in todo/.")
    parser.add_argument("--strict-exclusions", action="store_true", help="Refuse exclusions without sibling or PR.")
    parser.add_argument("--check-closure", action="store_true", help="Verify every issue item has a merged PR.")
    parser.add_argument("--pr", type=int, help="Merged PR number to record on covered items.")
    parser.add_argument("--slug", default="", help="Flow slug for PR merge ledger updates.")
    parser.add_argument("--root", type=Path, default=HARNESS_ROOT)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = _cli_parser().parse_args(argv)
    if not args.issue or not str(args.issue).strip():
        print("--issue is required on launch and resume.", file=sys.stderr)
        return 2
    root = args.root.resolve()
    if args.check_closure:
        if args.pr is not None:
            record_pr_merge(args.issue, args.pr, root, slug=args.slug)
        if refusal := issue_closure_refusal(args.issue, root):
            print(refusal, file=sys.stderr)
            return 2
        return 0
    if args.intent is None:
        print("--intent is required unless --check-closure is set.", file=sys.stderr)
        return 2
    intent = json.loads(args.intent.read_text(encoding="utf-8"))
    if refusal := coverage_refusal(intent, args.issue, root, strict_exclusions=args.strict_exclusions):
        print(refusal, file=sys.stderr)
        return 2
    if args.write:
        record_coverage(intent, args.issue, root, intent_ref=str(args.intent))
    return 0


__all__ = [
    "ACCEPTANCE_SECTIONS",
    "COMMIT_SHA",
    "DEFAULT_PR_REPO",
    "EXPLICIT_MATCH_THRESHOLD",
    "FULL_SUITE_KEY",
    "FULL_SUITE_SHAPE",
    "HARNESS_ROOT",
    "INTENT_ACCEPTANCE_FIELDS",
    "LIST_ITEM",
    "MATCH_THRESHOLD",
    "MIN_EXPLICIT_SHARED_TOKENS",
    "PR_REASON",
    "RESERVED_COVERAGE_KEYS",
    "SECTION_HEADING",
    "SECTION_LIST",
    "STOPWORDS",
    "TABLE_SEPARATOR",
    "all_coverage_paths",
    "issue_closure_refusal",
    "issue_acceptance_markdown",
    "issue_comment_bodies",
    "ticked_acceptance_items",
    "acceptance_items",
    "issue_ledger",
    "code_spans_present",
    "coverage_file",
    "coverage_path",
    "coverage_refusal",
    "excluded_refusals",
    "exclusions",
    "explicit_mapping",
    "explicit_match_score",
    "full_suite_problems",
    "full_suite_refusal",
    "has_acceptance_section",
    "has_coverage_files",
    "intent_items",
    "is_count",
    "is_section_heading",
    "main",
    "match_details",
    "pr_merged",
    "recheck_issue_against_diff",
    "record_coverage",
    "record_pr_merge",
    "similarity",
    "stem",
    "target_coverage_path",
    "tokens",
    "uncovered_items",
]

if __name__ == "__main__":
    sys.exit(main())
