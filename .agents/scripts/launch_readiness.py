#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Iterable
from pathlib import Path

HARNESS_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HARNESS_ROOT / ".agents" / "skills" / "holon_flow" / "scripts"))

import intent_coverage  # noqa: E402
from launch_readiness_assumptions import assumption_schema_refusal  # noqa: E402
from launch_readiness_companions import companion_report  # noqa: E402
from launch_readiness_compatibility import compatibility_refusal  # noqa: E402
from launch_readiness_holders import (  # noqa: E402
    GITHUB_ORIGIN,
    PLAN_BRANCH,
    PR_LIMIT,
    GhFailure,
    diff_files,
    finished,
    flow_holdings,
    github_repo,
    holders,
    latest_plan_branch,
    names_slug,
    plan_touch_set,
    pr_files,
    pull_requests,
)
from launch_readiness_paths import (  # noqa: E402
    BACKTICKED,
    BOLD,
    BULLET,
    GENERATED_PREFIXES,
    GLOB_CHARACTERS,
    NEW_FILE_SUFFIX,
    TOUCH_SET_HEADING,
    bullet_path,
    clean_path,
    format_overlaps,
    generated,
    intent_files,
    kept,
    matches,
    overlaps,
    parse_touch_set,
)
from launch_readiness_prototype_report import prototype_report  # noqa: E402
from launch_readiness_ratchets import (  # noqa: E402
    WHOLE_TREE_RATCHETS_PATH,
    RatchetConfigInvalid,
    held_ratchet_collisions,
    load_whole_tree_ratchets,
    ratchet_collisions,
    ratchet_entries,
    read_whole_tree_ratchets,
    unparseable_ratchets,
)
from launch_readiness_reserved import reserved_refusals  # noqa: E402

__all__ = [
    "GENERATED_PREFIXES",
    "NEW_FILE_SUFFIX",
    "TOUCH_SET_HEADING",
    "BULLET",
    "BACKTICKED",
    "BOLD",
    "GLOB_CHARACTERS",
    "generated",
    "clean_path",
    "kept",
    "intent_files",
    "parse_touch_set",
    "bullet_path",
    "matches",
    "overlaps",
    "format_overlaps",
    "GITHUB_ORIGIN",
    "PLAN_BRANCH",
    "PR_LIMIT",
    "GhFailure",
    "github_repo",
    "names_slug",
    "pull_requests",
    "pr_files",
    "latest_plan_branch",
    "plan_touch_set",
    "diff_files",
    "flow_holdings",
    "finished",
    "holders",
    "WHOLE_TREE_RATCHETS_PATH",
    "RatchetConfigInvalid",
    "ratchet_entries",
    "read_whole_tree_ratchets",
    "load_whole_tree_ratchets",
    "held_ratchet_collisions",
    "unparseable_ratchets",
    "ratchet_collisions",
    "assumption_schema_refusal",
    "companion_report",
]


def resolve_repo(repo: str, root: Path = HARNESS_ROOT) -> tuple[Path | None, str | None]:
    given = Path(repo) if Path(repo).is_absolute() else root / repo
    if given.is_dir():
        local = given
    elif repo.count("/") == 1 and not repo.startswith("apps/"):
        local = root / "apps" / repo.split("/")[1]
        return (local if local.is_dir() else None), repo
    else:
        return None, None
    for candidate in (local / "main", local):
        name = github_repo(candidate) if candidate.is_dir() else None
        if name:
            return local, name
    return local, None


def launch_refusal(target_worktree: Path, intent: dict, skip_prs: Iterable[int] = ()) -> str | None:
    target = target_worktree.resolve()
    repo = github_repo(target)
    if repo is None:
        return None
    slug = str(intent.get("slug", ""))
    exclude = {slug, target.name.removeprefix("flow-") if target.name.startswith("flow-") else ""}
    try:
        held = holders(target.parent, repo, exclude, skip_prs)
    except GhFailure as error:
        return f"Refusing to launch: the overlap preflight could not read {repo} pull requests ({error})."
    files = intent_files(intent)
    found = overlaps(files, held)
    ratchet_local = target.parent if (target.parent / "main").is_dir() else target
    try:
        collisions = held_ratchet_collisions(files, held, ratchet_local)
    except RatchetConfigInvalid as error:
        return f"Refusing to launch: {unparseable_ratchets(error)}."
    if not found and not collisions:
        return None
    lines = [line for line in (format_overlaps(found), *collisions) if line]
    return (
        "Refusing to launch: the intent scope overlaps an open pull request or a local flow:\n"
        + "\n".join(lines)
        + "\nQueue the bean behind them, or rerun with --allow-overlap if the maintainer accepts the overlap."
    )


def prototype_path(slug: str, given: Path | None = None) -> Path | None:
    if given is not None:
        return given
    return HARNESS_ROOT / "todo" / f"prototype-{slug}.patch" if slug else None


def prototype_text(patch: Path | None) -> str | None:
    return patch.read_text(encoding="utf-8") if patch is not None and patch.is_file() else None


def reserved_path_refusal(target_worktree: Path, intent: dict) -> str | None:
    repo = github_repo(target_worktree.resolve())
    if repo is None:
        return None
    refusals = reserved_refusals(
        repo, intent_files(intent), prototype_text(prototype_path(str(intent.get("slug", ""))))
    )
    if not refusals:
        return None
    return "Refusing to launch: the intent touches maintainer-reserved paths:\n" + "\n".join(refusals)


def reserved_path_lines(args: argparse.Namespace, files: set[str], slug: str, repo: str) -> list[str]:
    lines = reserved_refusals(repo, files, prototype_text(prototype_path(slug, args.prototype)))
    for line in lines:
        print(line)
    return lines


def intent_schema_lines(args: argparse.Namespace) -> list[str]:
    if args.intent is None:
        return []
    intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
    checks = (compatibility_refusal, assumption_schema_refusal)
    lines = [line for check in checks if (line := check(intent)) is not None]
    for line in lines:
        print(line)
    return lines


def companion_lines(args: argparse.Namespace, local: Path | None) -> list[str]:
    if args.intent is None:
        return []
    repo_dir = (local / "main" if (local / "main").is_dir() else local) if local is not None else None
    intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
    surfaced, refusals = companion_report(
        intent,
        Path(args.intent),
        repo_dir,
        intent_check_json=args.intent_check_json,
        ack_excluded_companions=args.ack_excluded_companions,
    )
    for line in (*surfaced, *refusals):
        print(line)
    return refusals


def requested_files(args: argparse.Namespace) -> tuple[set[str], str | None]:
    if args.intent is None:
        return kept(args.files), None
    intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
    return intent_files(intent) | kept(args.files or []), intent.get("slug")


def bean_refusals(intent_path: Path, bean_id: str, root: Path = HARNESS_ROOT) -> list[str]:
    intent = json.loads(intent_path.read_text(encoding="utf-8"))
    checks = (
        ("intent-coverage", intent_coverage.coverage_refusal),
        ("full-suite", intent_coverage.full_suite_refusal),
    )
    return [f"Refused ({name}): {reason}" for name, check in checks if (reason := check(intent, bean_id, root))]


def _argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Launch-readiness checks for a new flow; the overlap check lists every file the flow shares with open pull "
            "requests or local flow worktrees."
        )
    )
    parser.add_argument("--repo", required=True, help="apps/holon-agentic-coder, apps/holon-coherence or owner/name.")
    parser.add_argument("--files", nargs="+", default=[], help="Files the flow will touch.")
    parser.add_argument("--intent", type=Path, help="Intent JSON whose scope (and touch_set) to check.")
    parser.add_argument("--exclude-slug", action="append", default=[], help="Flow slug to skip (repeatable).")
    parser.add_argument("--skip-pr", type=int, action="append", default=[], help="Pull request to skip (repeatable).")
    parser.add_argument(
        "--bean", help="Bean id: also run the wrapper's intent-coverage and full-suite checks on --intent."
    )
    parser.add_argument(
        "--prototype",
        type=Path,
        help="Prototype patch to check against the intent scope (default todo/prototype-<slug>.patch).",
    )
    parser.add_argument(
        "--base", help="Commit the prototype applies to (default the coverage file's full-suite base_sha)."
    )
    parser.add_argument(
        "--ack-excluded-companions",
        help="Justification for leaving flagged Proposed companions, split siblings, or symbol callers out of scope.",
    )
    parser.add_argument(
        "--intent-check-json", type=Path, help="Optional JSON output from holon intent-check --json."
    )
    return parser


def _prototype_base(args: argparse.Namespace, slug: str) -> str:
    if args.base:
        return str(args.base)
    coverage = intent_coverage.coverage_file(args.bean, HARNESS_ROOT, slug) if args.bean else {}
    record = coverage.get(intent_coverage.FULL_SUITE_KEY)
    sha = record.get("base_sha") if isinstance(record, dict) else None
    return str(sha) if sha else "origin/main"


def prototype_refusals(args: argparse.Namespace, slug: str, local: Path | None, held: dict[str, set[str]]) -> list[str]:
    patch = args.prototype or HARNESS_ROOT / "todo" / f"prototype-{slug}.patch"
    refusals: list[str] = []
    warnings: list[str] = []
    if args.intent is None:
        return refusals
    if not patch.is_file():
        refusals = (
            [f"Refused (prototype): no prototype patch at {patch}; save the prototype diff there."] if args.bean else []
        )
    elif local is None:
        refusals = ["Refused (prototype): no local checkout of the target to read the prototype base from."]
    else:
        repo_dir = local / "main" if (local / "main").is_dir() else local
        intent = json.loads(args.intent.read_text(encoding="utf-8"))
        refusals, warnings = prototype_report(repo_dir, _prototype_base(args, slug), patch.read_text(), intent, held)
    for line in (*refusals, *warnings):
        print(line)
    return refusals


def _held_or_exit_code(
    local: Path | None, repo: str, args: argparse.Namespace, intent_slug: str | None
) -> dict[str, set[str]] | int:
    try:
        return holders(local, repo, [*args.exclude_slug, intent_slug or ""], args.skip_pr)
    except GhFailure as error:
        print(f"launch_readiness: {error}; failing closed", file=sys.stderr)
        return 2


def _report_overlap(files: set[str], held: dict[str, set[str]], local: Path | None, repo: str) -> int | None:
    found = overlaps(files, held)
    try:
        collisions = held_ratchet_collisions(files, held, local)
    except RatchetConfigInvalid as error:
        print(f"launch_readiness: {unparseable_ratchets(error)}; failing closed", file=sys.stderr)
        return 2
    if found or collisions:
        lines = [line for line in (format_overlaps(found), *collisions) if line]
        print(f"Overlap in {repo}:\n" + "\n".join(lines))
        return 1
    return None


def main(argv: list[str] | None = None) -> int:
    parser = _argument_parser()
    args = parser.parse_args(argv)
    if args.intent is None and not args.files:
        parser.error("give --files or --intent")
    if args.bean and args.intent is None:
        parser.error("--bean needs --intent")
    refusals = bean_refusals(args.intent, args.bean, HARNESS_ROOT) if args.bean else []
    for refusal in refusals:
        print(refusal)
    refusals += intent_schema_lines(args)
    files, intent_slug = requested_files(args)
    local, repo = resolve_repo(args.repo)
    if repo is None:
        print(f"launch_readiness: cannot resolve a GitHub repository for {args.repo}", file=sys.stderr)
        return 2
    refusals += reserved_path_lines(args, files, intent_slug or "", repo)
    refusals += companion_lines(args, local)
    held = _held_or_exit_code(local, repo, args, intent_slug)
    if isinstance(held, int):
        return held
    refusals += prototype_refusals(args, intent_slug or "", local, held)
    overlap_code = _report_overlap(files, held, local, repo)
    if overlap_code is not None:
        return overlap_code
    print(f"No overlap in {repo} for {len(files)} file(s).")
    return 1 if refusals else 0


if __name__ == "__main__":
    sys.exit(main())
