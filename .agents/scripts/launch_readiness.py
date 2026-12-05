#!/usr/bin/env python3
from __future__ import annotations

import argparse
import fnmatch
import json
import re
import subprocess
import sys
from collections.abc import Iterable
from pathlib import Path

HARNESS_ROOT = Path(__file__).resolve().parents[2]
GITHUB_ORIGIN = re.compile(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$")
GENERATED_PREFIXES = ("plans/", "executions/", "holon-knowledge/")
NEW_FILE_SUFFIX = re.compile(r"\s*\([^)]*\)\s*$")
PLAN_BRANCH = re.compile(r"^I-(\d+)-(?P<slug>.+)/P-(\d+)-[^/]+/_$")
TOUCH_SET_HEADING = re.compile(r"^#+\s*touch set\s*$", re.IGNORECASE)
BULLET = re.compile(r"^\s*[-*+]\s+(?P<body>.+)$")
BACKTICKED = re.compile(r"^`([^`]+)`")
BOLD = re.compile(r"^\*\*([^*]+)\*\*")
GLOB_CHARACTERS = frozenset("*?[")
PR_LIMIT = "300"


class GhFailure(RuntimeError):
    pass


def generated(path: str) -> bool:
    return path.startswith(GENERATED_PREFIXES) or "ledger/" in path or path.endswith("ledger")


def clean_path(entry: str) -> str:
    path = NEW_FILE_SUFFIX.sub("", entry.strip().strip("`").strip())
    return path.removeprefix("./")


def kept(paths: Iterable[str]) -> set[str]:
    cleaned = (clean_path(path) for path in paths if isinstance(path, str))
    return {path for path in cleaned if path and not generated(path)}


def intent_files(intent: dict) -> set[str]:
    entries: list[str] = []
    for key in ("scope", "touch_set"):
        value = intent.get(key)
        if isinstance(value, list):
            entries.extend(value)
    return kept(entries)


def parse_touch_set(markdown: str) -> set[str]:
    paths: list[str] = []
    inside = fenced = False
    for line in markdown.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
            continue
        if fenced:
            continue
        if line.startswith("#"):
            inside = bool(TOUCH_SET_HEADING.match(line.strip()))
            continue
        bullet = BULLET.match(line) if inside else None
        if bullet:
            path = bullet_path(bullet.group("body").strip())
            if path:
                paths.append(path)
    return kept(paths)


def bullet_path(body: str) -> str | None:
    marked = BACKTICKED.match(body) or BOLD.match(body)
    candidate = (marked.group(1) if marked else body.split()[0]).strip("`*").rstrip(":,")
    looks_like_path = ("/" in candidate or "." in candidate) and " " not in candidate
    return candidate if looks_like_path else None


def run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)


def git(worktree: Path, *args: str) -> str | None:
    done = run(["git", "-C", str(worktree), *args])
    return done.stdout if done.returncode == 0 else None


def gh(*args: str) -> str:
    try:
        done = run(["gh", *args])
    except OSError as error:
        raise GhFailure(f"gh {' '.join(args)}: {error}") from error
    if done.returncode != 0:
        raise GhFailure(f"gh {' '.join(args)} exited {done.returncode}: {(done.stderr or done.stdout).strip()}")
    return done.stdout


def github_repo(worktree: Path) -> str | None:
    url = git(worktree, "remote", "get-url", "origin")
    match = GITHUB_ORIGIN.search(url.strip()) if url else None
    return match.group(1) if match else None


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


def names_slug(ref: str, slug: str) -> bool:
    return re.search(rf"(^|[-/]){re.escape(slug)}($|/)", ref) is not None


def pull_requests(repo: str) -> list[dict]:
    listed = gh(
        "pr", "list", "--repo", repo, "--state", "all", "--limit", PR_LIMIT, "--json", "number,headRefName,state"
    )
    try:
        return json.loads(listed)
    except ValueError as error:
        raise GhFailure(f"gh pr list returned unreadable JSON: {error}") from error


def pr_files(repo: str, number: int) -> set[str]:
    return kept(gh("pr", "diff", str(number), "--repo", repo, "--name-only").splitlines())


def latest_plan_branch(worktree: Path, slug: str) -> str | None:
    refs = git(worktree, "for-each-ref", "--format=%(refname:short)", "refs/heads/") or ""
    plans = []
    for ref in refs.split():
        match = PLAN_BRANCH.match(ref)
        if match and match.group("slug") == slug:
            plans.append((int(match.group(1)), int(match.group(3)), ref))
    return max(plans)[2] if plans else None


def plan_touch_set(worktree: Path, slug: str) -> set[str] | None:
    branch = latest_plan_branch(worktree, slug)
    if branch is None:
        return None
    intent_dir, plan_name = branch.split("/")[0], branch.split("/")[1]
    plan_file = f"plans/{intent_dir}/{plan_name}.md"
    markdown = git(worktree, "show", f"{branch}:{plan_file}")
    touch_set = parse_touch_set(markdown) if markdown else set()
    return touch_set or None


def diff_files(worktree: Path) -> set[str]:
    base = git(worktree, "merge-base", "origin/main", "HEAD")
    if not base:
        return set()
    return kept((git(worktree, "diff", "--name-only", base.strip()) or "").splitlines())


def flow_holdings(worktree: Path) -> tuple[str, set[str]]:
    slug = worktree.name.removeprefix("flow-")
    touch_set = plan_touch_set(worktree, slug)
    if touch_set is not None:
        return "plan touch set", touch_set
    return "diff vs origin/main", diff_files(worktree)


def finished(slug: str, prs: list[dict]) -> bool:
    own = [pr for pr in prs if names_slug(pr.get("headRefName", ""), slug)]
    return bool(own) and all(pr.get("state") != "OPEN" for pr in own)


def holders(
    local: Path | None, repo: str, exclude_slugs: Iterable[str], skip_prs: Iterable[int] = ()
) -> dict[str, set[str]]:
    excluded = [slug for slug in exclude_slugs if slug]
    skipped = set(skip_prs)
    prs = pull_requests(repo)
    held: dict[str, set[str]] = {}
    for pr in prs:
        head = pr.get("headRefName", "")
        if pr.get("state") != "OPEN" or pr["number"] in skipped or any(names_slug(head, s) for s in excluded):
            continue
        held[f"PR #{pr['number']} ({head})"] = pr_files(repo, pr["number"])
    for worktree in sorted(local.glob("flow-*")) if local else []:
        slug = worktree.name.removeprefix("flow-")
        if not worktree.is_dir() or slug in excluded or finished(slug, prs):
            continue
        source, files = flow_holdings(worktree)
        held[f"flow {slug} ({source})"] = files
    return held


def matches(path: str, held: str) -> bool:
    if path == held:
        return True
    return bool(GLOB_CHARACTERS & set(held)) and fnmatch.fnmatch(path, held)


def overlaps(files: Iterable[str], held: dict[str, set[str]]) -> dict[str, list[str]]:
    found: dict[str, list[str]] = {}
    for path in sorted(kept(files)):
        owners = [label for label, paths in held.items() if any(matches(path, other) for other in paths)]
        if owners:
            found[path] = owners
    return found


def format_overlaps(found: dict[str, list[str]]) -> str:
    return "\n".join(f"  {path}: {', '.join(owners)}" for path, owners in found.items())


def launch_refusal(target_worktree: Path, intent: dict, skip_prs: Iterable[int] = ()) -> str | None:
    target = target_worktree.resolve()
    repo = github_repo(target)
    if repo is None:
        return None
    slug = str(intent.get("slug", ""))
    exclude = {slug, target.name.removeprefix("flow-") if target.name.startswith("flow-") else ""}
    try:
        found = overlaps(intent_files(intent), holders(target.parent, repo, exclude, skip_prs))
    except GhFailure as error:
        return f"Refusing to launch: the overlap preflight could not read {repo} pull requests ({error})."
    if not found:
        return None
    return (
        "Refusing to launch: the intent scope overlaps an open pull request or a local flow:\n"
        f"{format_overlaps(found)}\n"
        "Queue the bean behind them, or rerun with --allow-overlap if the maintainer accepts the overlap."
    )


def requested_files(args: argparse.Namespace) -> tuple[set[str], str | None]:
    if args.intent is None:
        return kept(args.files), None
    intent = json.loads(Path(args.intent).read_text(encoding="utf-8"))
    return intent_files(intent) | kept(args.files or []), intent.get("slug")


def main(argv: list[str] | None = None) -> int:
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
    args = parser.parse_args(argv)
    if args.intent is None and not args.files:
        parser.error("give --files or --intent")
    files, intent_slug = requested_files(args)
    local, repo = resolve_repo(args.repo)
    if repo is None:
        print(f"launch_readiness: cannot resolve a GitHub repository for {args.repo}", file=sys.stderr)
        return 2
    try:
        found = overlaps(files, holders(local, repo, [*args.exclude_slug, intent_slug or ""], args.skip_pr))
    except GhFailure as error:
        print(f"launch_readiness: {error}; failing closed", file=sys.stderr)
        return 2
    if found:
        print(f"Overlap in {repo}:\n{format_overlaps(found)}")
        return 1
    print(f"No overlap in {repo} for {len(files)} file(s).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
