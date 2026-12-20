#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Sequence
from dataclasses import asdict, dataclass

import check_board_invariants
import project_cards

REPOS = ("holon-agentic-coder", "holon-coherence")
IN_REVIEW_STATUS = "In review"
LINK_RE = re.compile(
    r"\b(closes|close|closed|fixes|fixed|resolves|resolved|refs|ref)\s+(?:[\w.-]+/[\w.-]+)?#(\d+)", re.I
)
CLOSING_KEYWORDS = frozenset({"closes", "close", "closed", "fixes", "fixed", "resolves", "resolved"})
HEADING_RE = re.compile(r"^#{1,6}\s+(.*?)\s*$")
BULLET_RE = re.compile(r"^\s*[-*]\s+(?!\[[ xX]\])\S")
PARTIAL_RE = re.compile(r"\bPartial:\s*\d+ of \d+ (?:acceptance criteria|boxes) met")
PR_FIELDS = "number,url,body,isDraft,mergeable,mergeStateStatus"


@dataclass(frozen=True)
class Violation:
    pr: str
    issue: str
    detail: str

    def __str__(self) -> str:
        return f"ready-pr-in-review: {self.pr}: {self.issue}: {self.detail}"


def linked_issues(body: str) -> dict[int, bool]:
    links: dict[int, bool] = {}
    for keyword, number in LINK_RE.findall(body or ""):
        closing = keyword.lower() in CLOSING_KEYWORDS
        links[int(number)] = links.get(int(number), False) or closing
    return links


def is_ready_to_merge(pr: dict) -> bool:
    return not pr.get("isDraft") and pr.get("mergeable") == "MERGEABLE" and pr.get("mergeStateStatus") == "CLEAN"


def ready_pulls(gh: project_cards.GhRunner, repo: str) -> list[dict]:
    raw = gh(["pr", "list", "--repo", f"{project_cards.DEFAULT_OWNER}/{repo}", "--state", "open", "--json", PR_FIELDS])
    return [pr for pr in json.loads(raw or "[]") if is_ready_to_merge(pr)]


def pull_request_section(body: str) -> str | None:
    lines: list[str] = []
    inside = False
    for line in (body or "").splitlines():
        heading = HEADING_RE.match(line)
        if heading is not None:
            if inside:
                break
            inside = heading.group(1).strip().lower() == "pull request"
            continue
        if inside:
            lines.append(line)
    return "\n".join(lines) if inside or lines else None


def reason_lines(section: str) -> int:
    return sum(1 for line in section.splitlines() if BULLET_RE.match(line))


def violations_for(
    repo: str, pr: dict, cards: dict[str, check_board_invariants.BoardCard], bodies: dict[str, str]
) -> list[Violation]:
    found: list[Violation] = []
    where = f"{repo}!{pr['number']}"
    for number, closing in sorted(linked_issues(str(pr.get("body") or "")).items()):
        ref = f"{repo}#{number}"
        card = cards.get(ref)
        if card is not None and card.child_refs:
            continue
        if card is None or card.status != IN_REVIEW_STATUS:
            found.append(Violation(where, ref, f"card is '{card.status if card else 'missing'}', not In review"))
        section = pull_request_section(bodies.get(ref, ""))
        if section is None or str(pr["url"]) not in section:
            found.append(Violation(where, ref, f"issue body lacks a '## Pull request' section naming {pr['url']}"))
            continue
        unticked = card.unticked_acceptance + card.unticked_comment_boxes if card is not None else 0
        if closing and not unticked:
            continue
        if not PARTIAL_RE.search(section):
            found.append(Violation(where, ref, "partial PR lacks a 'Partial: N of M acceptance criteria met' line"))
        elif reason_lines(section) < unticked:
            found.append(
                Violation(where, ref, f"fewer than {unticked} reason line(s) for unmet acceptance criterion/criteria")
            )
    return found


def issue_bodies(gh: project_cards.GhRunner, repo: str, pr: dict) -> dict[str, str]:
    bodies: dict[str, str] = {}
    for number in linked_issues(str(pr.get("body") or "")):
        raw = gh(["issue", "view", str(number), "--repo", f"{project_cards.DEFAULT_OWNER}/{repo}", "--json", "body"])
        bodies[f"{repo}#{number}"] = str(json.loads(raw or "{}").get("body") or "")
    return bodies


def check(gh: project_cards.GhRunner, repos: Sequence[str] = REPOS) -> list[Violation]:
    cards = {card.ref: card for card in check_board_invariants.fetch_cards(gh)}
    return [
        found
        for repo in repos
        for pr in ready_pulls(gh, repo)
        for found in violations_for(repo, pr, cards, issue_bodies(gh, repo, pr))
    ]


def main(argv: list[str] | None = None, gh: project_cards.GhRunner = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Read-only check that ready-to-merge PRs have their card In review.")
    parser.add_argument("--json", action="store_true", help="print violations as JSON")
    args = parser.parse_args(argv)
    found = check(gh)
    if args.json:
        print(json.dumps([asdict(violation) for violation in found], indent=2))
    else:
        for violation in found:
            print(violation)
        print(f"{len(found)} ready-PR violation(s)")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main())
