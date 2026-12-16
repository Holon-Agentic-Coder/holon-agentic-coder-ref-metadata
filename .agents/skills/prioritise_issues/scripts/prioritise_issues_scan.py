from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any

import project_cards
from prioritise_issues_data import OUT_OF_AUDIT_SCOPE, OVERRIDES

REPOS = ("holon-agentic-coder", "holon-coherence", "holon-agentic-coder-ref-metadata")
PROJECT_NUMBER = "2"
ISSUE_LIMIT = "1000"
UNMET_LABEL = "unmet-acceptance"
PRIORITY_LABEL_RE = re.compile(r"^priority:(P[0-3])$")
BLOCKED_BY_RE = re.compile(r"blocked[ _-]by\s*:?\s*(?P<refs>[^\n]*)", re.IGNORECASE)
REF_RE = re.compile(r"(?:[\w.-]+/)?([\w.-]+#\d+)")
TOUCH_PATH_RE = re.compile(r"`([\w./-]+/[\w.-]+\.[A-Za-z0-9]+)`")
DEFAULT_PRIORITY = "P1"
DEFAULT_STATUS = "Ready"
DEFAULT_IMPACT = "Medium"
DEFAULT_SIZING = "M"
DEFAULT_DOMAIN = "General"
NO_CARD = "No card"


@dataclass
class TriageIssue:
    repo: str
    number: int
    title: str
    status: str
    priority: str
    card_priority: str = ""
    board_index: int = 0
    impact: str = DEFAULT_IMPACT
    sizing: str = DEFAULT_SIZING
    domain: str = DEFAULT_DOMAIN
    notes: str = ""
    unmet_acceptance: bool = False
    out_of_audit: bool = False
    has_override: bool = False
    item_id: str = ""
    blocked_by: tuple[str, ...] = ()
    touches: frozenset[str] = frozenset()
    lane: str = ""
    labels: tuple[str, ...] = field(default=())

    @property
    def ref(self) -> str:
        return f"{self.repo}#{self.number}"


def fetch_open_issues(gh: project_cards.GhRunner) -> list[dict[str, Any]]:
    issues: list[dict[str, Any]] = []
    for repo in REPOS:
        raw = gh(
            [
                "issue",
                "list",
                "--repo",
                f"{project_cards.DEFAULT_OWNER}/{repo}",
                "--state",
                "open",
                "--limit",
                ISSUE_LIMIT,
                "--json",
                "number,title,labels,body",
            ]
        )
        issues.extend({**issue, "repo": repo} for issue in json.loads(raw))
    return issues


def fetch_cards(gh: project_cards.GhRunner) -> dict[str, dict[str, str]]:
    raw = gh(
        ["project", "item-list", PROJECT_NUMBER, "--owner", project_cards.DEFAULT_OWNER, "--limit", ISSUE_LIMIT]
        + ["--format", "json"]
    )
    cards: dict[str, dict[str, str]] = {}
    for item in json.loads(raw).get("items", []):
        content = item.get("content") or {}
        repository = str(content.get("repository") or "").rpartition("/")[2]
        if not repository or "number" not in content:
            continue
        cards[f"{repository}#{content['number']}"] = {
            "item_id": str(item.get("id") or ""),
            "status": str(item.get("status") or ""),
            "priority": str(item.get("priority") or ""),
            "board_index": str(len(cards)),
        }
    return cards


def parse_blocked_by(body: str, own_ref: str) -> tuple[str, ...]:
    found: list[str] = []
    for match in BLOCKED_BY_RE.finditer(body):
        found.extend(REF_RE.findall(match.group("refs")))
    return tuple(dict.fromkeys(ref for ref in found if ref != own_ref))


def parse_touch_paths(body: str) -> frozenset[str]:
    return frozenset(TOUCH_PATH_RE.findall(body))


def label_priority(labels: tuple[str, ...]) -> str | None:
    for label in labels:
        match = PRIORITY_LABEL_RE.match(label)
        if match is not None:
            return match.group(1)
    return None


def apply_override(issue: TriageIssue) -> None:
    table = OUT_OF_AUDIT_SCOPE if issue.ref in OUT_OF_AUDIT_SCOPE else OVERRIDES
    override = table.get(issue.ref)
    if override is None:
        return
    issue.has_override = True
    issue.out_of_audit = table is OUT_OF_AUDIT_SCOPE
    issue.title = override.get("title", issue.title)
    issue.priority = override["priority"]
    issue.impact = override["impact"]
    issue.sizing = override["sizing"]
    issue.domain = override["domain"]
    issue.notes = override["notes"]


def build_issue(raw: dict[str, Any], card: dict[str, str] | None) -> TriageIssue:
    labels = tuple(str(label["name"]) for label in raw.get("labels", []))
    card = card or {}
    body = str(raw.get("body") or "")
    ref = f"{raw['repo']}#{raw['number']}"
    issue = TriageIssue(
        repo=raw["repo"],
        number=int(raw["number"]),
        title=str(raw["title"]),
        status=card.get("status") or (NO_CARD if card == {} else DEFAULT_STATUS),
        priority=label_priority(labels) or card.get("priority") or DEFAULT_PRIORITY,
        unmet_acceptance=UNMET_LABEL in labels,
        item_id=card.get("item_id", ""),
        card_priority=card.get("priority", ""),
        board_index=int(card.get("board_index", 0)),
        blocked_by=parse_blocked_by(body, ref),
        touches=parse_touch_paths(body),
        labels=labels,
    )
    apply_override(issue)
    return issue


def scan_issues(gh: project_cards.GhRunner) -> tuple[list[TriageIssue], dict[str, int]]:
    cards = fetch_cards(gh)
    open_issues = fetch_open_issues(gh)
    active: list[TriageIssue] = []
    done_open = 0
    for raw in open_issues:
        card = cards.get(f"{raw['repo']}#{raw['number']}")
        if card is not None and card["status"] == project_cards.DONE_STATUS:
            done_open += 1
            continue
        active.append(build_issue(raw, card))
    stats = {"open": len(open_issues), "active": len(active), "done_but_open": done_open}
    return active, stats
