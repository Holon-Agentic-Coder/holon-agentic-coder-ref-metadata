from __future__ import annotations

import json
import re
from collections.abc import Iterable, Iterator, Mapping, Sequence
from dataclasses import dataclass
from typing import Protocol

import project_cards

OWNER = "Holon-Agentic-Coder"
REPOSITORIES = ("holon-agentic-coder", "holon-coherence", "holon-agentic-coder-ref-metadata")
ALIASES = dict(zip(("hac", "coh", "meta"), REPOSITORIES, strict=True))
PR_LIST_LIMIT = 200
RULE = "dependencies-on-issue-and-pr"

GITHUB_URL = re.compile(rf"https://github\.com/{OWNER}/([\w.-]+?)/(?:issues|pull)/(\d+)")
REFERENCE = re.compile(r"(?<![\w/])([A-Za-z][\w.-]*)?#(\d+)")
BLOCK_BOUNDARY = re.compile(r"\n\s*\n|\n(?=\s*(?:[-*]|\d+\.)\s)")
BLOCKING_PHRASE = re.compile(r"\b(?:blocked (?:by|on)|waits? for|blocks(?=:))\b:?", re.IGNORECASE)
LIST_MARKER = re.compile(r"^\s*(?:[-*]|\d+\.)\s+")
END_OF_NAMES = re.compile(r":|\.\s|\.$|\bsince\b|\buntil\b")
NOTHING = re.compile(r"^\s*(?:nothing|none)\b", re.IGNORECASE)
BLOCKED_SECTION = re.compile(r"^## Blocked\s*$(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)
ISSUE_DEPENDENCIES = re.compile(r"^## Dependencies\s*$(.*?)(?=^## |^<!--|\Z)", re.MULTILINE | re.DOTALL)
PR_DEPENDENCIES = re.compile(r"<!-- dependencies:start -->(.*?)<!-- dependencies:end -->", re.DOTALL)
PR_LINE = re.compile(r"^(Blocked by|Blocks):(.*)$", re.MULTILINE)
CLOSING = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?):?\s+(\S*#\d+|https://\S+)", re.IGNORECASE)
REFERRING = re.compile(r"\bRefs:?\s+(\S*#\d+|https://\S+)", re.IGNORECASE)


class Card(Protocol):
    @property
    def ref(self) -> str: ...
    @property
    def state(self) -> str: ...
    @property
    def body(self) -> str: ...
    @property
    def blocked_by(self) -> tuple[str, ...]: ...
    @property
    def child_refs(self) -> tuple[str, ...]: ...
    @property
    def pull_request_urls(self) -> tuple[str, ...]: ...


@dataclass(frozen=True)
class Issue:
    ref: str
    state: str
    body: str = ""
    blocked_by: tuple[str, ...] = ()
    child_refs: tuple[str, ...] = ()
    pull_request_urls: tuple[str, ...] = ()


@dataclass(frozen=True)
class PullRequest:
    ref: str
    body: str = ""
    closing_refs: tuple[str, ...] = ()


@dataclass(frozen=True)
class Entry:
    names: frozenset[str]


def references(text: str, repository: str) -> tuple[str, ...]:
    short = GITHUB_URL.sub(lambda url: f" {url.group(1)}#{url.group(2)}", text)
    return tuple(
        dict.fromkeys(
            f"{ALIASES.get(name, name) if name else repository}#{number}" for name, number in REFERENCE.findall(short)
        )
    )


def live_blocks(section: str) -> Iterator[str]:
    for block in BLOCK_BOUNDARY.split(section):
        live = " ".join(LIST_MARKER.sub("", block).split("~~", 1)[0].split())
        if live:
            yield live


def named_after_phrase(block: str, repository: str, phrase_prefix: str) -> Iterator[Entry]:
    short = GITHUB_URL.sub(lambda url: f"{url.group(1)}#{url.group(2)}", block)
    for phrase in BLOCKING_PHRASE.finditer(short):
        if phrase.group().lower().startswith("blocks") != (phrase_prefix == "blocks"):
            continue
        names = END_OF_NAMES.split(short[phrase.end() :].strip(), maxsplit=1)[0]
        if not NOTHING.match(names):
            yield Entry(frozenset(references(names, repository)))


def section_entries(body: str, section: re.Pattern[str], repository: str, kind: str) -> list[Entry]:
    return [
        entry
        for found in section.finditer(body)
        for block in live_blocks(found.group(1))
        for entry in named_after_phrase(block, repository, kind)
    ]


def pull_request_entries(body: str, repository: str, label: str) -> list[Entry] | None:
    section = PR_DEPENDENCIES.search(body)
    if section is None:
        return None
    entries = []
    for name, rest in PR_LINE.findall(section.group(1)):
        live = rest.split("~~", 1)[0].strip()
        if name == label and live and not NOTHING.match(live):
            short = GITHUB_URL.sub(lambda url: f"{url.group(1)}#{url.group(2)}", live)
            entries.append(Entry(frozenset(references(END_OF_NAMES.split(short, maxsplit=1)[0], repository))))
    return entries


def linked_issues(pull: PullRequest, issues: Mapping[str, Card]) -> frozenset[str]:
    repository = pull.ref.split("#")[0]
    declared = set(pull.closing_refs)
    declared.update(ref for target in CLOSING.findall(pull.body) for ref in references(target, repository))
    if not declared:
        declared.update(
            ref
            for target in REFERRING.findall(pull.body)
            for ref in references(target, repository)
            if ref in issues and not issues[ref].child_refs
        )
    url = f"https://github.com/{OWNER}/{repository}/pull/{pull.ref.split('#')[1]}"
    declared.update(issue.ref for issue in issues.values() if url in issue.pull_request_urls)
    return frozenset(declared & issues.keys())


class Graph:
    def __init__(self, issues: Iterable[Card], pulls: Iterable[PullRequest]) -> None:
        self.issues = {issue.ref: issue for issue in issues}
        self.pulls = {pull.ref: pull for pull in pulls}
        self.links = {pull.ref: linked_issues(pull, self.issues) for pull in self.pulls.values()}

    def resolve(self, names: Iterable[str]) -> frozenset[str]:
        return frozenset(issue for name in names for issue in (self.links.get(name) or (name,)))

    def resolved_names(self, entries: Iterable[Entry]) -> frozenset[str]:
        return self.resolve(name for entry in entries for name in entry.names)

    def pulls_of(self, issue: str) -> list[PullRequest]:
        return [self.pulls[ref] for ref, linked in sorted(self.links.items()) if issue in linked]

    def blocked_entries(self, issue: Card) -> list[Entry]:
        return section_entries(issue.body, BLOCKED_SECTION, issue.ref.split("#")[0], "blocked")

    def blockers(self, issue: Card) -> frozenset[str]:
        return self.resolve(issue.blocked_by) | self.resolved_names(self.blocked_entries(issue)) - {issue.ref}

    def is_blocked(self, issue: Card) -> bool:
        return bool(issue.blocked_by) or has_live_blocked_entry(issue)


def has_live_blocked_entry(issue: Card) -> bool:
    return any(any(live_blocks(found.group(1))) for found in BLOCKED_SECTION.finditer(issue.body))


def issue_side(graph: Graph, issue: Card) -> Iterator[str]:
    entries = graph.blocked_entries(issue)
    related = graph.resolve(issue.blocked_by)
    if related and not has_live_blocked_entry(issue):
        yield f"GitHub says blocked by {sorted(related)} but the body has no live '## Blocked' entry"
    for name in sorted(graph.resolved_names(entries) - related - {issue.ref}):
        if name in graph.issues and graph.issues[name].state == "OPEN":
            yield f"'## Blocked' names {name} without a GitHub 'blocked by' relation"


def pull_request_side(graph: Graph, issue: Card) -> Iterator[str]:
    expected = graph.blockers(issue)
    for pull in graph.pulls_of(issue.ref):
        entries = pull_request_entries(pull.body, pull.ref.split("#")[0], "Blocked by")
        if entries is None:
            if graph.is_blocked(issue):
                yield f"PR {pull.ref} has no Dependencies section between the dependencies markers"
            continue
        named = graph.resolved_names(entries) - {issue.ref}
        if graph.is_blocked(issue) and not entries:
            yield f"PR {pull.ref} says it is blocked by nothing"
        for name in sorted(expected - named):
            yield f"PR {pull.ref} does not name {name} under 'Blocked by:'"
        for name in sorted(named - expected):
            yield f"PR {pull.ref} is 'Blocked by:' {name}, which the issue does not name"


def blocker_side(graph: Graph, issue: Card) -> Iterator[str]:
    for name in sorted(graph.blockers(issue)):
        blocker = graph.issues.get(name)
        if blocker is None or blocker.state != "OPEN":
            continue
        stated = section_entries(blocker.body, ISSUE_DEPENDENCIES, name.split("#")[0], "blocks")
        if issue.ref not in graph.resolved_names(stated):
            yield f"blocker {name} has no '## Dependencies' line 'Blocks:' naming {issue.ref}"
        for pull in graph.pulls_of(name):
            entries = pull_request_entries(pull.body, pull.ref.split("#")[0], "Blocks") or []
            if issue.ref not in graph.resolved_names(entries):
                yield f"blocker PR {pull.ref} does not name {issue.ref} under 'Blocks:'"


def stale_blocks(graph: Graph) -> Iterator[tuple[str, str]]:
    claims = [
        (issue.ref, issue.ref, section_entries(issue.body, ISSUE_DEPENDENCIES, issue.ref.split("#")[0], "blocks"))
        for issue in graph.issues.values()
        if issue.state == "OPEN"
    ]
    claims.extend(
        (pull.ref, own, pull_request_entries(pull.body, pull.ref.split("#")[0], "Blocks") or [])
        for pull in graph.pulls.values()
        for own in sorted(graph.links[pull.ref])
    )
    for claimant, own, entries in claims:
        for name in sorted(graph.resolved_names(entries)):
            blocked = graph.issues.get(name)
            if blocked is None or name == own:
                continue
            if blocked.state != "OPEN" or own not in graph.blockers(blocked):
                yield claimant, f"says it blocks {name}, which is not blocked by {own}"


def dependency_findings(issues: Sequence[Card], pulls: Sequence[PullRequest]) -> list[tuple[str, str]]:
    graph = Graph(issues, pulls)
    found = [
        (issue.ref, detail)
        for issue in graph.issues.values()
        if issue.state == "OPEN"
        for side in (issue_side, pull_request_side, blocker_side)
        for detail in side(graph, issue)
    ]
    found.extend(stale_blocks(graph))
    return list(dict.fromkeys(found))


def open_blockers(content: dict) -> tuple[str, ...]:
    nodes = (content.get("blockedBy") or {}).get("nodes") or []
    return tuple(
        f"{node['repository']['name']}#{node['number']}" for node in nodes if node and node.get("state") == "OPEN"
    )


def closing_refs(payload: dict) -> tuple[str, ...]:
    return tuple(
        f"{node['repository']['name']}#{node['number']}" for node in payload.get("closingIssuesReferences") or []
    )


def fetch_open_pull_requests(gh: project_cards.GhRunner) -> list[PullRequest]:
    pulls = []
    for repository in REPOSITORIES:
        output = gh(
            ["pr", "list", "--repo", f"{OWNER}/{repository}", "--state", "open", "--limit", str(PR_LIST_LIMIT)]
            + ["--json", "number,body,closingIssuesReferences"]
        )
        pulls.extend(
            PullRequest(f"{repository}#{node['number']}", str(node.get("body") or ""), closing_refs(node))
            for node in json.loads(output or "[]")
        )
    return pulls
