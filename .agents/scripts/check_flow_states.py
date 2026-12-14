#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
)


class GhQueryError(RuntimeError):
    pass


OpenPrFetcher = Callable[[Sequence[str]], dict[str, list[dict[str, Any]]]]


def fetch_open_prs(repos: Sequence[str] = DEFAULT_REPOS) -> dict[str, list[dict[str, Any]]]:
    found: dict[str, list[dict[str, Any]]] = {}
    for repo in repos:
        try:
            res = subprocess.run(
                [
                    "gh",
                    "pr",
                    "list",
                    "--repo",
                    repo,
                    "--state",
                    "open",
                    "--limit",
                    "200",
                    "--json",
                    "number,headRefName,url,isDraft",
                ],
                capture_output=True,
                text=True,
                check=False,
                timeout=60,
            )
        except (OSError, subprocess.SubprocessError) as error:
            raise GhQueryError(f"gh pr list failed for {repo}: {error}") from error
        if res.returncode != 0:
            raise GhQueryError(f"gh pr list failed for {repo}: {res.stderr.strip()}")
        try:
            data = json.loads(res.stdout or "[]")
        except ValueError as error:
            raise GhQueryError(f"gh pr list returned invalid JSON for {repo}: {error}") from error
        found[repo] = [pr for pr in data if isinstance(pr, dict)] if isinstance(data, list) else []
    return found


def branch_matches_slug(head_ref: str, slug: str) -> bool:
    if not head_ref or not slug:
        return False
    if re.search(rf"(?:^|/)I-\d+-{re.escape(slug)}(?:/|$)", head_ref):
        return True
    return re.search(rf"(^|[-/]){re.escape(slug)}($|/)", head_ref) is not None


def _slug_from_state(path: Path, state: dict[str, Any]) -> str:
    raw = state.get("slug")
    if isinstance(raw, str) and raw.strip():
        return raw.strip()
    return path.name.removeprefix("flow_").removesuffix("_state.json")


def find_state_mismatches(state_dir: Path, open_prs_by_repo: dict[str, list[dict[str, Any]]]) -> list[str]:
    if not state_dir.is_dir():
        return []
    all_open = [(repo, pr) for repo, prs in open_prs_by_repo.items() for pr in prs]
    problems: list[str] = []
    for path in sorted(state_dir.glob("flow_*_state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as error:
            problems.append(f"{path.name}: unreadable state file ({error})")
            continue
        if not isinstance(state, dict) or state.get("status") == "superseded":
            continue
        if state.get("pr_number") is not None:
            continue
        slug = _slug_from_state(path, state)
        for repo, pr in all_open:
            head = str(pr.get("headRefName") or "")
            if branch_matches_slug(head, slug):
                problems.append(
                    f"{path.name}: pr_number is null while open PR #{pr['number']} exists in {repo} ({head})"
                )
    return problems


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Verify .subagent/flow_*_state.json against open GitHub PRs.")
    parser.add_argument("--state-dir", type=Path, default=ROOT / ".subagent")
    parser.add_argument("--repo", action="append", dest="repos", default=None)
    return parser


def main(argv: Sequence[str] | None = None, *, fetcher: OpenPrFetcher = fetch_open_prs) -> int:
    args = build_parser().parse_args(list(argv) if argv is not None else None)
    repos = tuple(args.repos) if args.repos else DEFAULT_REPOS
    try:
        open_prs = fetcher(repos)
    except GhQueryError as error:
        print(f"check_flow_states: {error}; failing closed", file=sys.stderr)
        return 2
    problems = find_state_mismatches(args.state_dir, open_prs)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    count = len(list(args.state_dir.glob("flow_*_state.json"))) if args.state_dir.is_dir() else 0
    print(f"FLOW STATES OK ({count} file(s) checked)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
