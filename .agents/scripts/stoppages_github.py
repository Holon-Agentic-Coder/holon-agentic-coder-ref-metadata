from __future__ import annotations

import contextlib
import fcntl
import json
import re
import subprocess
from collections.abc import Callable, Generator, Iterable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import board_dependencies
import project_cards
import slot_guard
from harness_shell import STAMP_FORMAT, failure_text, run_captured

COLUMNS = (slot_guard.IN_PROGRESS, "Blocked")
READ_EVERY = timedelta(minutes=5)
UNREAD_FOR = timedelta(minutes=15)
AFTER_RESET = timedelta(minutes=1)
QUOTA_QUERY = "{ rateLimit { remaining resetAt } }"
CACHE = "stoppages_board.json"
FAILURES = (RuntimeError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError)
FACTS_PER_CALL = 25
GH_SECONDS = 60
COMMENT_CHARS = 2500
MISSING = "MISSING"
NO_SUCH_ITEM = "Could not resolve to"
MISSING_NUMBER = re.compile(r"with the number of (\d+)")
NO_FACT: dict[str, Any] = {"state": "MISSING", "closed_at": "", "head": "", "merged": False, "comments": []}
BOARD_QUERY = (
    "query($id: ID!, $after: String) { node(id: $id) { ... on ProjectV2 { items(first: 100, after: $after) { "
    "pageInfo { hasNextPage endCursor } nodes { "
    'status: fieldValueByName(name: "Status") { ... on ProjectV2ItemFieldSingleSelectValue { name updatedAt } } '
    "content { ... on Issue { number title body repository { name } "
    "blockedBy(first: 50) { nodes { number state closedAt repository { name } } } } } } } } } }"
)
COMMENTS = "comments(last: 20) { nodes { body createdAt } }"
FACT_FIELDS = (
    "issueOrPullRequest(number: %s) { "
    "... on Issue { state closedAt " + COMMENTS + " "
    "closedByPullRequestsReferences(first: 10, includeClosedPrs: true) { nodes { merged } } } "
    "... on PullRequest { state closedAt headRefOid " + COMMENTS + " } }"
)
STRUCK = re.compile(r"~~.*?~~", re.DOTALL)
LINK_TARGET = re.compile(r"\]\(([^()]*)\)")
IN_BRACKETS = re.compile(r"\((?!\s*(?:and|also|plus)\b)[^()]*\)", re.IGNORECASE)
SENTENCE_END = re.compile(r"(?<=\.)\s+|\n\s*\n")
WAITING = re.compile(
    r"\b(?:blockers?|blocked|unblocks|waits?|waiting|awaits|awaiting|needs?|held|on hold|pending)\b|\bunblocked by:",
    re.IGNORECASE,
)
CLEARED = re.compile(r"\A\W*Cleared\b", re.IGNORECASE)
DECISION_ENTRY = re.compile(
    r"(?:^|\.\s)\W*(?:\d+\.\W*)?Blocked by:?\W*(?:(?:a|the) )?maintainer(?:'s)? decision\b",
    re.IGNORECASE | re.MULTILINE,
)
BLOCKED_BY = re.compile(r"\bblocked by\b", re.IGNORECASE)
CHOICE = re.compile(r"\b(?:whether|between)\b", re.IGNORECASE)
ALTERNATIVES = re.compile(r"\belse\b|\bor\b", re.IGNORECASE)
HAPPENS_ALONE = re.compile(
    r"\b(?:merges|merging|merged|land(?:s|ing|ed)|clos(?:es|ing|ure|ed)|(?:its|the|a) (?:merge|fix)"
    r"|(?:merge|close) of)\b",
    re.IGNORECASE,
)
STAMPS = re.compile(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ")
BLOCKER_PHRASE = re.compile(r"\b(?:blockers?|blocked (?:by|on)|waits? for)\b", re.IGNORECASE)
REASON = re.compile(r"\bsince\s+\d{4}-\d\d-\d\dT[\d:]+Z:", re.IGNORECASE)
END_OF_BLOCKERS = re.compile(r"\b(?:why|unblock(?:s|ed)?|original card)\b", re.IGNORECASE)
MAINTAINER_DECIDES = re.compile(
    r"(?<!by )(?<!by the )\bmaintainer\b(?!-)(?!,? ?(?:decision,? ?)?\d{4}-)(?!\))", re.IGNORECASE
)
Reader = Callable[[dict[str, Any]], Iterable[str]]


@dataclass(frozen=True)
class Wait:
    state: str
    detail: str = ""
    cleared_at: str = ""
    noted_at: str = ""


def read_github(args: Sequence[str]) -> str:
    # why: a gh call that never returns would hold the board lock and stop the loop, and with it the alert
    done = run_captured(["gh", *args], timeout=GH_SECONDS)
    if done.returncode != 0:
        raise RuntimeError(failure_text(done))
    return done.stdout


@contextlib.contextmanager
def locked(path: Path) -> Generator[None]:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.with_suffix(".lock").open("w") as handle:
        fcntl.flock(handle, fcntl.LOCK_EX)
        yield


def read_json(path: Path, empty: Any) -> Any:
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else empty


def write_json(path: Path, data: object) -> None:
    fresh = path.with_suffix(".tmp")
    fresh.write_text(json.dumps(data, indent=1), encoding="utf-8")
    fresh.replace(path)


def _read_cards(gh: project_cards.GhRunner) -> dict[str, Any]:
    cards: dict[str, Any] = {}
    cursor = ""
    while True:
        variables = {"id": project_cards.PROJECT_ID, **({"after": cursor} if cursor else {})}
        items = project_cards.graphql(gh, BOARD_QUERY, **variables)["node"]["items"]
        for node in items["nodes"]:
            content, status = node.get("content"), node.get("status") or {}
            if content and status.get("name") in COLUMNS:
                cards[f"{content['repository']['name']}#{content['number']}"] = {
                    "column": status["name"],
                    "since": status.get("updatedAt") or "",
                    "title": str(content["title"])[:70],
                    "body": content.get("body") or "",
                    "blocked_by": {
                        f"{blocker['repository']['name']}#{blocker['number']}": {
                            "state": blocker["state"],
                            "closed_at": blocker.get("closedAt") or "",
                        }
                        for blocker in (content.get("blockedBy") or {}).get("nodes") or []
                    },
                }
        if not items["pageInfo"]["hasNextPage"]:
            return cards
        cursor = items["pageInfo"]["endCursor"]


def _fact(item: dict[str, Any]) -> dict[str, Any]:
    pulls = (item.get("closedByPullRequestsReferences") or {}).get("nodes") or []
    return {
        "state": item["state"],
        "closed_at": item.get("closedAt") or "",
        "head": item.get("headRefOid") or "",
        "merged": any(pull["merged"] for pull in pulls),
        "comments": [
            {"at": comment["createdAt"], "body": comment["body"][:COMMENT_CHARS]}
            for comment in item["comments"]["nodes"]
        ],
    }


def _surely_missing(refs: list[str], failure: str) -> list[str]:
    # why: the answer names only the number, so the same number in two repositories is still asked for each of them
    missing = set(MISSING_NUMBER.findall(failure))
    numbers = [ref.split("#")[1] for ref in refs]
    return [ref for ref, number in zip(refs, numbers, strict=True) if number in missing and numbers.count(number) == 1]


def _read_facts(gh: project_cards.GhRunner, refs: list[str]) -> dict[str, Any]:
    fields = []
    for index, ref in enumerate(refs):
        name, number = ref.split("#")
        where = f'repository(owner: "{project_cards.DEFAULT_OWNER}", name: "{name}")'
        fields.append(f"r{index}: {where} {{ {FACT_FIELDS % number} }}")
    try:
        found = project_cards.graphql(gh, "query { " + " ".join(fields) + " }")
    except RuntimeError as failure:
        if NO_SUCH_ITEM not in str(failure):
            raise
        if len(refs) == 1:
            return {refs[0]: dict(NO_FACT)}
        facts = {ref: dict(NO_FACT) for ref in _surely_missing(refs, str(failure))}
        others = [ref for ref in refs if ref not in facts]
        for part in [others] if facts else [[ref] for ref in others]:
            facts |= _read_facts(gh, part) if part else {}
        return facts
    return {ref: _fact(found[f"r{index}"]["issueOrPullRequest"]) for index, ref in enumerate(refs)}


def _quota_reset(gh: project_cards.GhRunner) -> str:
    # why: gh api rate_limit reports free calls while GraphQL refuses them; only a GraphQL answer shows the real quota
    try:
        quota = project_cards.graphql(gh, QUOTA_QUERY)["rateLimit"]
        return str(quota["resetAt"]) if quota["remaining"] == 0 else ""
    except FAILURES:
        return ""


def _is_current(cached: dict[str, Any], now: datetime) -> bool:
    if not cached or abs(now - datetime.fromisoformat(cached["read_at"])) >= READ_EVERY:
        return False
    reset = cached.get("quota_reset") or ""
    return not (cached.get("error") and cached["read_at"] < reset <= now.strftime(STAMP_FORMAT))


def _failed_board(cached: dict[str, Any], failure: Exception, gh: project_cards.GhRunner, stamp: str) -> dict[str, str]:
    since = cached.get("failed_since") or stamp
    reset = cached.get("quota_reset") or _quota_reset(gh)
    wakes_at = datetime.fromisoformat(reset) + AFTER_RESET if reset else datetime.fromisoformat(since) + UNREAD_FOR
    return {
        "error": f"{type(failure).__name__}: {str(failure)[:200]}",
        "failed_since": since,
        "quota_reset": reset,
        "wakes_at": wakes_at.strftime(STAMP_FORMAT),
    }


def read_board(state_dir: Path, gh: project_cards.GhRunner, now: datetime, wanted: Reader) -> dict[str, Any]:
    path = state_dir / CACHE
    with locked(path):
        cached = read_json(path, {})
        if _is_current(cached, now):
            return cached
        stamp = now.strftime(STAMP_FORMAT)
        last_good = {"cards": cached.get("cards", {}), "facts": cached.get("facts", {})}
        good_at = cached.get("good_at") or ("" if cached.get("error") else cached.get("read_at", ""))
        board = {"read_at": stamp, "good_at": good_at, "error": "", "failed_since": "", "wakes_at": "", **last_good}
        try:
            cards = _read_cards(gh)
            refs = sorted(set(wanted(cards)))
            facts: dict[str, Any] = {}
            for start in range(0, len(refs), FACTS_PER_CALL):
                facts |= _read_facts(gh, refs[start : start + FACTS_PER_CALL])
            board |= {"cards": cards, "facts": facts, "good_at": stamp}
        except FAILURES as failure:
            board |= _failed_board(cached, failure, gh, stamp)
        write_json(path, board)
        return board


def _blocking_texts(body: str) -> list[str]:
    live = STRUCK.sub(" ", body)
    texts = [
        block
        for section in board_dependencies.BLOCKED_SECTION.finditer(live)
        for block in board_dependencies.BLOCK_BOUNDARY.split(section[1])
        if block.strip()
    ]
    waits_for = slot_guard.waits_for(body)
    return texts + ([f"Waits for {waits_for}"] if waits_for else [])


def _named_after(entry: str, repository: str) -> tuple[str, ...]:
    if board_dependencies.NOTHING.match(entry.lstrip(" :*")):
        return ()
    named = END_OF_BLOCKERS.split(entry)[0]
    blocker = REASON.split(named)[0]
    # why: a name in brackets or in the reason only explains the blocker, like the check that refused
    readings = (IN_BRACKETS.sub(" ", LINK_TARGET.sub(r"] \1 ", blocker)), blocker, named)
    return next((names for text in readings if (names := board_dependencies.references(text, repository))), ())


def _named(text: str, repository: str) -> tuple[str, ...]:
    return tuple(name for entry in BLOCKER_PHRASE.split(text)[1:] for name in _named_after(entry, repository))


def _has_another_way(sentence: str) -> bool:
    ways = ALTERNATIVES.split(CHOICE.split(sentence)[0])
    return any(HAPPENS_ALONE.search(way) and "maintainer" not in way.lower() for way in ways)


def _is_decision(text: str, repository: str) -> bool:
    return any(
        MAINTAINER_DECIDES.search(BLOCKED_BY.sub("blocked on", sentence))
        and WAITING.search(sentence)
        and not _has_another_way(sentence)
        for sentence in SENTENCE_END.split(text)
        if not CLEARED.match(sentence) and not _named(sentence, repository)
    )


def named_blockers(ref: str, body: str) -> set[str]:
    names = {name for text in _blocking_texts(body) for name in _named(text, ref.split("#")[0])}
    return {name for name in names - {ref} if name.split("#")[0] in board_dependencies.REPOSITORIES}


def _blocker_facts(ref: str, card: dict[str, Any], facts: dict[str, Any], own_pull: str) -> dict[str, Any]:
    # why: a blocker nobody has looked up yet counts as open, so a card is never called free on a guess
    unread = {"state": "OPEN", "closed_at": ""}
    in_text = named_blockers(ref, card["body"]) - {own_pull}
    named = {name: facts.get(name, unread) for name in in_text} | card["blocked_by"]
    return {name: fact for name, fact in named.items() if fact["state"] != MISSING}


def wait_of(ref: str, card: dict[str, Any], facts: dict[str, Any], own_pull: str, now: str) -> Wait:
    named = _blocker_facts(ref, card, facts, own_pull)
    texts, repository = _blocking_texts(card["body"]), ref.split("#")[0]
    noted_at = max((noted for noted in STAMPS.findall(" ".join(texts)) if noted <= now), default="")
    held = Wait("held", "held by the maintainer's decision", noted_at=noted_at)
    if any(DECISION_ENTRY.search(text) for text in texts):
        return held
    if still_open := sorted(name for name, fact in named.items() if fact["state"] == "OPEN"):
        return Wait("open", f"blocked by {', '.join(still_open)}", noted_at=noted_at)
    if any(_is_decision(text, repository) for text in texts):
        return held
    if named:
        closed_at = max(fact["closed_at"] for fact in named.values())
        return Wait("cleared", f"every blocker is closed: {', '.join(sorted(named))}", closed_at)
    waits_for = slot_guard.waits_for(card["body"])
    if waits_for and not board_dependencies.NOTHING.match(waits_for):
        return Wait("open", f"waits for {waits_for[:120]}", noted_at=noted_at)
    return Wait("none")
