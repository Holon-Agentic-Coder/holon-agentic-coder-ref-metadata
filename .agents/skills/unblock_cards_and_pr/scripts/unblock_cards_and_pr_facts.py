from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import asdict, dataclass
from typing import Any

import board_dependencies
import check_board_invariants
import project_cards
from board_dependencies import OWNER, REPOSITORIES, Graph, PullRequest
from check_board_invariants import BoardCard
from flow_progress_merge_ready import _calibration_added, _compare_files, is_merge_ready, summarize_checks
from unblock_cards_and_pr_flows import Flow, Host, flow_of

BLOCKED_STATUS = "Blocked"
PR_NUMBER_LIMIT = 1000
PR_FIELDS = (
    "number,title,url,headRefName,isDraft,mergeable,mergeStateStatus,statusCheckRollup,body,"
    "closingIssuesReferences,reviews,comments,headRefOid,baseRefOid,files,commits"
)
PRIORITY_RANK = {"p0": 0, "p1": 1, "p2": 2, "p3": 3}
UNRANKED = len(PRIORITY_RANK)
HISTORY_RE = re.compile(r"<details>.*?</details>", re.DOTALL)
STRUCK_RE = re.compile(r"~~.+?~~", re.DOTALL)
LABEL_ONLY_RE = re.compile(r"\*\*[^*]+:\*\*")


@dataclass(frozen=True)
class Blocker:
    ref: str
    column: str
    title: str
    pull_requests: tuple[str, ...]


@dataclass(frozen=True)
class BlockedCard:
    ref: str
    url: str
    priority: str
    title: str
    blockers: tuple[Blocker, ...]
    blocked_lines: tuple[str, ...]
    pull_requests: tuple[str, ...]


@dataclass(frozen=True)
class OpenPullRequest:
    ref: str
    url: str
    title: str
    cards: tuple[str, ...]
    priority: str
    draft: bool
    ci: str
    mergeable: str
    ready_to_merge: bool
    flow: Flow | None
    open_dependencies: tuple[str, ...]


@dataclass(frozen=True)
class Mismatch:
    ref: str
    detail: str


@dataclass(frozen=True)
class Report:
    cards: tuple[BlockedCard, ...]
    pull_requests: tuple[OpenPullRequest, ...]
    mismatches: tuple[Mismatch, ...]

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def web_url(ref: str, kind: str) -> str:
    repository, number = ref.split("#")
    return f"https://github.com/{OWNER}/{repository}/{kind}/{number}"


def priority_rank(priority: str) -> int:
    return PRIORITY_RANK.get(priority.strip().lower()[:2], UNRANKED)


def fetch_pull_request_payloads(gh: project_cards.GhRunner) -> dict[str, dict[str, Any]]:
    payloads = {}
    for repository in REPOSITORIES:
        full = f"{OWNER}/{repository}"
        listed = json.loads(
            gh(["pr", "list", "--repo", full, "--state", "open", "--limit", str(PR_NUMBER_LIMIT), "--json", "number"])
        )
        for node in listed:
            viewed = gh(["pr", "view", str(node["number"]), "--repo", full, "--json", PR_FIELDS])
            payloads[f"{repository}#{node['number']}"] = json.loads(viewed)
    return payloads


def _ready_to_merge(ref: str, payload: dict[str, Any]) -> bool:
    full = f"{OWNER}/{ref.split('#')[0]}"
    return is_merge_ready(
        payload,
        lambda base, head: _compare_files(full, base, head),
        lambda base, head: _calibration_added(full, base, head),
    )


def _live_lines(section: str) -> Iterator[str]:
    for block in board_dependencies.BLOCK_BOUNDARY.split(HISTORY_RE.sub("", section)):
        text = board_dependencies.LIST_MARKER.sub("", block).strip()
        # why: a block that opens struck is a cleared blocker, and what follows the strike only says when it cleared
        if text.startswith("~~"):
            continue
        line = " ".join(STRUCK_RE.sub("", text).split())
        if line and not LABEL_ONLY_RE.fullmatch(line):
            yield line


def _blocked_lines(card: BoardCard) -> tuple[str, ...]:
    return tuple(
        line for found in board_dependencies.BLOCKED_SECTION.finditer(card.body) for line in _live_lines(found.group(1))
    )


def _blocker(graph: Graph, ref: str) -> Blocker:
    card = graph.issues.get(ref)
    pulls = tuple(web_url(pull.ref, "pull") for pull in graph.pulls_of(ref))
    if not isinstance(card, BoardCard):
        return Blocker(ref, "not on the board", "", pulls)
    return Blocker(ref, card.status or "no column", card.title, pulls)


def _blocked_card(graph: Graph, card: BoardCard) -> BlockedCard:
    return BlockedCard(
        ref=card.ref,
        url=web_url(card.ref, "issues"),
        priority=card.priority,
        title=card.title,
        blockers=tuple(_blocker(graph, ref) for ref in card.blocked_by),
        blocked_lines=_blocked_lines(card),
        pull_requests=tuple(web_url(pull.ref, "pull") for pull in graph.pulls_of(card.ref)),
    )


def _is_open(graph: Graph, ref: str) -> bool:
    card = graph.issues.get(ref)
    return ref in graph.pulls or card is None or card.state == "OPEN"


def _cards_of(graph: Graph, ref: str, flow: Flow | None) -> tuple[BoardCard, ...]:
    linked = set(graph.links.get(ref) or ())
    if not linked and flow is not None and flow.intent_issue is not None:
        linked = {f"{ref.split('#')[0]}#{flow.intent_issue}"}
    return tuple(card for name in sorted(linked) if isinstance(card := graph.issues.get(name), BoardCard))


def _open_dependencies(graph: Graph, ref: str, body: str, cards: Sequence[BoardCard]) -> tuple[str, ...]:
    entries = board_dependencies.pull_request_entries(body, ref.split("#")[0], "Blocked by") or []
    named = {name for entry in entries for name in entry.names}
    named.update(name for card in cards for name in card.blocked_by)
    return tuple(sorted(name for name in named if name != ref and _is_open(graph, name)))


def _open_pull_request(
    graph: Graph,
    host: Host,
    ref: str,
    payload: dict[str, Any],
    ready: Callable[[str, dict[str, Any]], bool],
) -> OpenPullRequest:
    url = str(payload.get("url") or web_url(ref, "pull"))
    flow = flow_of(host, ref.split("#")[0], url, str(payload.get("headRefName") or ""))
    cards = _cards_of(graph, ref, flow)
    priorities = sorted((card.priority for card in cards if card.priority), key=priority_rank)
    merge_state = f"{payload.get('mergeable') or 'UNKNOWN'}/{payload.get('mergeStateStatus') or 'UNKNOWN'}"
    return OpenPullRequest(
        ref=ref,
        url=url,
        title=str(payload.get("title") or ""),
        cards=tuple(f"{card.ref} ({card.status or 'no column'})" for card in cards),
        priority=priorities[0] if priorities else "",
        draft=bool(payload.get("isDraft")),
        ci=summarize_checks(payload.get("statusCheckRollup")),
        mergeable=merge_state,
        ready_to_merge=ready(ref, payload),
        flow=flow,
        open_dependencies=_open_dependencies(graph, ref, str(payload.get("body") or ""), cards),
    )


def _card_mismatches(graph: Graph, blocked: Sequence[BlockedCard]) -> list[Mismatch]:
    found = []
    for card in blocked:
        if not card.blockers:
            cause = "the '## Blocked' text is the only cause" if card.blocked_lines else "no cause recorded"
            found.append(Mismatch(card.ref, f"in Blocked with no open 'blocked by' issue; {cause}"))
    for issue in graph.issues.values():
        if issue.state == "OPEN" and isinstance(issue, BoardCard):
            found.extend(Mismatch(issue.ref, detail) for detail in board_dependencies.pull_request_side(graph, issue))
    return found


def _idle_pull_requests(pulls: Sequence[OpenPullRequest]) -> list[Mismatch]:
    return [
        Mismatch(pull.ref, "no live flow and waits for nothing")
        for pull in pulls
        if not (pull.flow and pull.flow.live) and not pull.open_dependencies and not pull.ready_to_merge
    ]


def collect(
    gh: project_cards.GhRunner,
    host: Host,
    ready: Callable[[str, dict[str, Any]], bool] = _ready_to_merge,
) -> Report:
    cards = check_board_invariants.fetch_cards(gh)
    payloads = fetch_pull_request_payloads(gh)
    graph = Graph(
        cards,
        [
            PullRequest(ref, str(payload.get("body") or ""), board_dependencies.closing_refs(payload))
            for ref, payload in payloads.items()
        ],
    )
    blocked = sorted(
        (_blocked_card(graph, card) for card in cards if card.status == BLOCKED_STATUS),
        key=lambda card: (priority_rank(card.priority), card.ref),
    )
    pulls = sorted(
        (_open_pull_request(graph, host, ref, payload, ready) for ref, payload in payloads.items()),
        key=lambda pull: (priority_rank(pull.priority), pull.ref),
    )
    return Report(tuple(blocked), tuple(pulls), tuple(_card_mismatches(graph, blocked) + _idle_pull_requests(pulls)))
