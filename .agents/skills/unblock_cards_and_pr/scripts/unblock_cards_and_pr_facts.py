from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterator, Sequence
from dataclasses import asdict, dataclass, replace
from typing import Any

import board_dependencies
import check_board_invariants
import project_cards
from flow_progress_merge_ready import (
    _all_checks_succeeded,
    _calibration_added,
    _compare_files,
    is_merge_ready,
    summarize_checks,
)
from unblock_cards_and_pr_flows import Flow, Host, card_flow, flow_of

BLOCKED_STATUS = "Blocked"
HARNESS_REPOSITORY = "holon-agentic-coder-ref-metadata"
THREADS_QUERY = (
    'query($name: String!, $number: Int!) { repository(owner: "Holon-Agentic-Coder", name: $name) { '
    "pullRequest(number: $number) { reviewThreads(first: 100) { nodes { isResolved } } } } }"
)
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
    live_flow: Flow | None = None


@dataclass(frozen=True)
class BlockedCard:
    ref: str
    url: str
    priority: str
    title: str
    blockers: tuple[Blocker, ...]
    blocked_lines: tuple[str, ...]
    pull_requests: tuple[str, ...]
    live_flow: Flow | None = None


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
    unresolved_conversations: int = 0
    checks_pending: bool = False


@dataclass(frozen=True)
class FlowWithoutPullRequest:
    issue: str
    flow: Flow


@dataclass(frozen=True)
class Mismatch:
    ref: str
    detail: str


@dataclass(frozen=True)
class Report:
    cards: tuple[BlockedCard, ...]
    pull_requests: tuple[OpenPullRequest, ...]
    mismatches: tuple[Mismatch, ...]
    notes: tuple[str, ...] = ()
    flows_without_pull_request: tuple[FlowWithoutPullRequest, ...] = ()

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def web_url(ref: str, kind: str) -> str:
    repository, number = ref.split("#")
    return f"https://github.com/{board_dependencies.OWNER}/{repository}/{kind}/{number}"


def priority_rank(priority: str) -> int:
    return PRIORITY_RANK.get(priority.strip().lower()[:2], UNRANKED)


def fetch_pull_request_payloads(gh: project_cards.GhRunner) -> dict[str, dict[str, Any]]:
    payloads = {}
    for repository in board_dependencies.REPOSITORIES:
        full = f"{board_dependencies.OWNER}/{repository}"
        listed = json.loads(
            gh(["pr", "list", "--repo", full, "--state", "open", "--limit", str(PR_NUMBER_LIMIT), "--json", "number"])
        )
        for node in listed:
            viewed = gh(["pr", "view", str(node["number"]), "--repo", full, "--json", PR_FIELDS])
            payloads[f"{repository}#{node['number']}"] = json.loads(viewed)
    return payloads


def _is_harness(ref: str) -> bool:
    return ref.split("#")[0] == HARNESS_REPOSITORY


def unresolved_conversations(gh: project_cards.GhRunner, ref: str) -> int:
    if not _is_harness(ref):
        return 0
    repository, number = ref.split("#")
    data = project_cards.graphql(gh, THREADS_QUERY, name=repository, number=int(number))
    threads = data["repository"]["pullRequest"]["reviewThreads"]["nodes"]
    return sum(1 for thread in threads if not thread["isResolved"])


def _ready_to_merge(ref: str, payload: dict[str, Any]) -> bool:
    # why: a harness pull request has no flow, review consensus or calibration to wait for
    if _is_harness(ref):
        return (
            not payload.get("isDraft")
            and payload.get("mergeable") == "MERGEABLE"
            and _all_checks_succeeded(payload.get("statusCheckRollup"))
        )
    full = f"{board_dependencies.OWNER}/{ref.split('#')[0]}"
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


def _blocked_lines(card: check_board_invariants.BoardCard) -> tuple[str, ...]:
    return tuple(
        line for found in board_dependencies.BLOCKED_SECTION.finditer(card.body) for line in _live_lines(found.group(1))
    )


def _blocker(graph: board_dependencies.Graph, ref: str) -> Blocker:
    card = graph.issues.get(ref)
    pulls = tuple(web_url(pull.ref, "pull") for pull in graph.pulls_of(ref))
    if not isinstance(card, check_board_invariants.BoardCard):
        return Blocker(ref, "not on the board", "", pulls)
    return Blocker(ref, card.status or "no column", card.title, pulls)


def _blocked_card(graph: board_dependencies.Graph, card: check_board_invariants.BoardCard) -> BlockedCard:
    return BlockedCard(
        ref=card.ref,
        url=web_url(card.ref, "issues"),
        priority=card.priority,
        title=card.title,
        blockers=tuple(_blocker(graph, ref) for ref in card.blocked_by),
        blocked_lines=_blocked_lines(card),
        pull_requests=tuple(web_url(pull.ref, "pull") for pull in graph.pulls_of(card.ref)),
    )


def _is_open(graph: board_dependencies.Graph, ref: str) -> bool:
    card = graph.issues.get(ref)
    return ref in graph.pulls or card is None or card.state == "OPEN"


def _cards_of(
    graph: board_dependencies.Graph, ref: str, flow: Flow | None
) -> tuple[check_board_invariants.BoardCard, ...]:
    linked = set(graph.links.get(ref) or ())
    if not linked and flow is not None and flow.intent_issue is not None:
        linked = {f"{ref.split('#')[0]}#{flow.intent_issue}"}
    return tuple(
        card for name in sorted(linked) if isinstance(card := graph.issues.get(name), check_board_invariants.BoardCard)
    )


def _open_dependencies(
    graph: board_dependencies.Graph, ref: str, body: str, cards: Sequence[check_board_invariants.BoardCard]
) -> tuple[str, ...]:
    entries = board_dependencies.pull_request_entries(body, ref.split("#")[0], "Blocked by") or []
    named = {name for entry in entries for name in entry.names}
    named.update(name for card in cards for name in card.blocked_by)
    return tuple(sorted(name for name in named if name != ref and _is_open(graph, name)))


def _open_pull_request(
    graph: board_dependencies.Graph,
    host: Host,
    ref: str,
    payload: dict[str, Any],
    ready: Callable[[str, dict[str, Any]], bool],
    unresolved: int,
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
        ready_to_merge=ready(ref, payload) and not unresolved,
        flow=flow,
        open_dependencies=_open_dependencies(graph, ref, str(payload.get("body") or ""), cards),
        unresolved_conversations=unresolved,
        checks_pending="running" in summarize_checks(payload.get("statusCheckRollup")),
    )


def _card_mismatches(graph: board_dependencies.Graph, blocked: Sequence[BlockedCard]) -> list[Mismatch]:
    found = []
    for card in blocked:
        if not card.blockers:
            cause = "the '## Blocked' text is the only cause" if card.blocked_lines else "no cause recorded"
            found.append(Mismatch(card.ref, f"in Blocked with no open 'blocked by' issue; {cause}"))
    for issue in graph.issues.values():
        if issue.state == "OPEN" and isinstance(issue, check_board_invariants.BoardCard):
            found.extend(Mismatch(issue.ref, detail) for detail in board_dependencies.pull_request_side(graph, issue))
    return found


def _waits_for_something(pull: OpenPullRequest) -> bool:
    if pull.open_dependencies or pull.ready_to_merge or (pull.flow and pull.flow.live):
        return True
    return _is_harness(pull.ref) and pull.checks_pending and not pull.unresolved_conversations


def _idle_detail(pull: OpenPullRequest) -> str:
    if pull.unresolved_conversations:
        return f"no live flow; {pull.unresolved_conversations} unresolved review conversations block the merge"
    return "no live flow and waits for nothing"


def _idle_pull_requests(pulls: Sequence[OpenPullRequest]) -> list[Mismatch]:
    return [Mismatch(pull.ref, _idle_detail(pull)) for pull in pulls if not _waits_for_something(pull)]


def _with_live_flows(host: Host, card: BlockedCard) -> BlockedCard:
    blockers = tuple(replace(blocker, live_flow=_live_flow(host, blocker.ref)) for blocker in card.blockers)
    return replace(card, blockers=blockers, live_flow=_live_flow(host, card.ref))


def _live_flow(host: Host, ref: str) -> Flow | None:
    return card_flow(host, f"{board_dependencies.OWNER}/{ref}") or card_flow(host, ref)


def _no_flow_state_note(host: Host) -> tuple[str, ...]:
    if host.states:
        return ()
    return (
        f"no flow state was found under {host.state_dir or 'this root'}; pull requests without a flow are not "
        "listed as mismatches; rerun with --repo-root on the harness root checkout",
    )


def _flows_without_pull_request(host: Host, pulls: Sequence[OpenPullRequest]) -> list[FlowWithoutPullRequest]:
    shown = {pull.flow.slug for pull in pulls if pull.flow}
    issues = sorted({wrapper.issue for wrapper in host.wrappers if wrapper.issue and wrapper.slug not in shown})
    found = [(issue, card_flow(host, issue)) for issue in issues]
    return [FlowWithoutPullRequest(issue.split("/")[-1], flow) for issue, flow in found if flow]


def collect(
    gh: project_cards.GhRunner,
    host: Host,
    ready: Callable[[str, dict[str, Any]], bool] = _ready_to_merge,
) -> Report:
    cards = check_board_invariants.fetch_cards(gh)
    payloads = fetch_pull_request_payloads(gh)
    graph = board_dependencies.Graph(
        cards,
        [
            board_dependencies.PullRequest(
                ref, str(payload.get("body") or ""), board_dependencies.closing_refs(payload)
            )
            for ref, payload in payloads.items()
        ],
    )
    blocked = sorted(
        (_with_live_flows(host, _blocked_card(graph, card)) for card in cards if card.status == BLOCKED_STATUS),
        key=lambda card: (priority_rank(card.priority), card.ref),
    )
    pulls = sorted(
        (
            _open_pull_request(graph, host, ref, payload, ready, unresolved_conversations(gh, ref))
            for ref, payload in payloads.items()
        ),
        key=lambda pull: (priority_rank(pull.priority), pull.ref),
    )
    notes = _no_flow_state_note(host)
    idle = [] if notes else _idle_pull_requests(pulls)
    mismatches = tuple(_card_mismatches(graph, blocked) + idle)
    without = tuple(_flows_without_pull_request(host, pulls))
    return Report(tuple(blocked), tuple(pulls), mismatches, notes, without)
