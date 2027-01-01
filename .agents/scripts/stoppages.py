#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import harness_bootstrap  # noqa: F401
import flow_registry
import hand_worktrees
import issue_ref
import merge_handover
import merge_queue_watcher
import project_cards
import slot_guard
import stoppages_github as github
import timestamps
from harness_root_guard import root_checkout
from stoppages_flows import (
    SIGNALS,
    Flows,
    Stoppage,
    ended_since,
    faulty_starts,
    hung,
    is_running,
    pull_of,
    read_flows,
    refused_starts,
    row_of,
    run_end,
    stamp,
)

HANDLED_FOR = timedelta(minutes=30)
TAKEN = "stoppages_taken.json"
FOREIGN = "stoppages_foreign.json"
BOARD = "board"
MERGE_WATCHER = "merge-watcher"
MERGE_UNTAKEN = "merge-untaken"
OUR_RUNTIMES = frozenset({"claude-code", "antigravity", "pi", "slot-keeper"})
FOREIGN_ANCESTOR = "hermes"
WRAPPER = "run_holon_flow.py"


@dataclass
class Listing:
    stoppages: list[Stoppage] = field(default_factory=list)
    taken: list[Stoppage] = field(default_factory=list)
    held: list[Stoppage] = field(default_factory=list)
    waiting: list[Stoppage] = field(default_factory=list)
    faulty_starts: list[Stoppage] = field(default_factory=list)


def full_ref(card: str) -> str:
    if card in (BOARD, MERGE_WATCHER, MERGE_UNTAKEN):
        return card
    return hand_worktrees.full_card(card)


def process_table() -> str:
    return subprocess.run(["ps", "-axo", "pid=,ppid=,command="], capture_output=True, text=True, check=True).stdout


def ancestors(table: str, pid: str) -> list[tuple[str, str]]:
    rows = {parts[0]: parts[1:] for line in table.splitlines() if len(parts := line.split(None, 2)) == 3}
    found: list[tuple[str, str]] = []
    while pid in rows and len(found) < len(rows):
        parent, command = rows[pid]
        found.append((pid, command))
        pid = parent
    return found


def is_foreign_process(table: str, pid: str) -> bool:
    # why: only the program and its script count, or a shell command that merely mentions the name would match
    programs = (path for _, command in ancestors(table, pid) for path in command.split()[:2])
    return any(FOREIGN_ANCESTOR in Path(path).parts or f".{FOREIGN_ANCESTOR}" in Path(path).parts for path in programs)


def _claim_card(claim: Mapping[str, Any]) -> str | None:
    card = claim.get("issue")
    if not card:
        return None
    resolved = issue_ref.resolve_issue_ref(card, claim.get("intent_path"), claim.get("worktree"))
    if not resolved:
        return None
    try:
        return full_ref(resolved)
    except ValueError:
        return None


def foreign_cards(state_dir: Path, table: str) -> set[str]:
    path = state_dir / FOREIGN
    with github.locked(path):
        known = set(github.read_json(path, []))
        found = set(known)
        for claim_file in sorted((state_dir / "flows").glob("*.json")):
            claim = flow_registry._read_claim(claim_file)
            # why: one damaged entry must not hide every other stoppage; the engine guard names it
            if not isinstance(claim, dict):
                continue
            pid, card = str(claim.get("pid")), _claim_card(claim)
            if not card or not any(WRAPPER in command for _, command in ancestors(table, pid)[:1]):
                continue
            foreign = claim.get("runtime") not in OUR_RUNTIMES or is_foreign_process(table, pid)
            (found.add if foreign else found.discard)(card)
        if found != known:
            github.write_json(path, sorted(found))
    return found


def _stopped_after_the_note(end: Stoppage, wait: github.Wait) -> bool:
    if end.kind == "no-flow" or wait.state not in ("open", "held"):
        return False
    # why: a blocker noted before the last run did not hold that run back, so it does not explain why it stopped
    return end.at > wait.noted_at if wait.noted_at else end.kind == "killed" and wait.state == "open"


def _held_by_hand(flows: Flows, card: Mapping[str, Any], ref: str) -> Stoppage | None:
    if ref in flows.runs or ref in flows.ends or card["column"] != slot_guard.IN_PROGRESS:
        return None
    noted = github.read_json(flows.root / ".subagent" / TAKEN, {}).get(ref, {}).get("worktree", "")
    worktree = hand_worktrees.holder(flows.root, ref, noted, flows.now)
    detail = f"no flow, but its worktree changed within 60 min: {card['title']}"
    return Stoppage(ref, "by-hand", card["since"], detail, worktree) if worktree else None


def _place_card(listing: Listing, flows: Flows, board: Mapping[str, Any], ref: str) -> None:
    card, run = board["cards"][ref], flows.runs.get(ref)
    if run is not None and is_running(flows, run):
        if run.live and (stuck := hung(flows, ref, run)):
            listing.stoppages.append(stuck)
        return
    stopped, end = True, Stoppage(ref, "no-flow", card["since"], f"no flow found: {card['title']}")
    if run is not None:
        stopped, end = run_end(flows, board["facts"], ref, run)
    if not stopped:
        listing.waiting.append(end)
        return
    row = flows.ends.get(ref)
    wait = github.wait_of(ref, card, board["facts"], pull_of(row) if row else "", stamp(flows.now))
    if _stopped_after_the_note(end, wait):
        listing.stoppages.append(
            Stoppage(ref, end.kind, end.at, f"{end.detail}; stopped after its note: {wait.detail}")
        )
    elif end.kind == "independent-check" or (wait.state == "none" and card["column"] == slot_guard.IN_PROGRESS):
        listing.stoppages.append(end)
    elif wait.state == "none":
        listing.stoppages.append(Stoppage(ref, "blocked", max(card["since"], end.at), "Blocked, but names no blocker"))
    elif wait.state == "cleared":
        at = max(wait.cleared_at, end.at)
        listing.stoppages.append(Stoppage(ref, "unblocked", at, f"{wait.detail}; {end.detail}"))
    else:
        place = listing.held if wait.state == "held" else listing.waiting
        place.append(Stoppage(ref, wait.state, end.at, wait.detail))


def _wanted_facts(flows: Flows, refused: Iterable[str], cards: Mapping[str, Any]) -> Iterable[str]:
    yield from refused
    for ref, card in cards.items():
        yield from github.named_blockers(ref, card["body"])
        run = flows.runs.get(ref)
        row = row_of(flows, run) if run else None
        if row and row.get("exit_code") in SIGNALS:
            yield ref
        if row and (pull := pull_of(row)):
            yield pull


def _with_unread_cards(board: dict[str, Any], flows: Flows) -> dict[str, Any]:
    # why: a card started after the last good read is not in it, and its stop must still be seen
    since = board["good_at"] or board["failed_since"]
    unread = {
        ref: {"column": slot_guard.IN_PROGRESS, "since": "", "title": "card not read yet", "body": "", "blocked_by": {}}
        for ref in ended_since(flows, since, board["cards"])
    }
    return {**board, "cards": {**board["cards"], **unread}}


def _merge_watcher(state_dir: Path, now: datetime) -> list[Stoppage]:
    path = state_dir / "merge_queue_watcher_state.json"
    code, message = merge_queue_watcher.check_status(path, now_fn=lambda: now)
    if code == 0:
        return []
    since = re.search(r"(?:last polled|ended at|listener since) (\S+)", message)
    return [Stoppage(MERGE_WATCHER, MERGE_WATCHER, since[1] if since else "", message)]


def _untaken_merges(state_dir: Path, now: datetime) -> list[Stoppage]:
    try:
        late = merge_handover.overdue(merge_handover.queue_path(state_dir), now)
    except RuntimeError as failure:
        return [Stoppage(MERGE_UNTAKEN, MERGE_UNTAKEN, "", f"the queue of merges could not be read: {failure}")]
    return [Stoppage(one.ref.split("/")[-1], MERGE_UNTAKEN, one.at, one.detail) for one in late]


def _sort_out_taken(listing: Listing, state_dir: Path, now: datetime) -> None:
    taken = github.read_json(state_dir / TAKEN, {})
    found, listing.stoppages = listing.stoppages, []
    for stop in found:
        record = taken.get(stop.card)
        if record is None or record["at"] < stop.at:
            listing.stoppages.append(stop)
        elif now < datetime.fromisoformat(record["at"]) + HANDLED_FOR:
            listing.taken.append(Stoppage(stop.card, stop.kind, stop.at, stop.detail, record["by"]))
        else:
            detail = f"handler {record['by']} expired; {stop.detail}"
            listing.stoppages.append(Stoppage(stop.card, stop.kind, stop.at, detail, wakes_at=stop.wakes_at))


def collect(root: Path, gh: project_cards.GhRunner, table: str, now: datetime) -> Listing:
    root = root_checkout(root)
    state_dir = root / ".subagent"
    foreign = foreign_cards(state_dir, table)
    flows = read_flows(root, table, now)
    board = github.read_board(
        state_dir, gh, now, lambda cards: _wanted_facts(flows, refused_starts(flows, cards), cards)
    )
    listing = Listing(stoppages=_merge_watcher(state_dir, now) + _untaken_merges(state_dir, now))
    if board["error"]:
        text = f"the board could not be read, so the cards are those of the last good read: {board['error']}"
        text = f"{text}; this alone wakes nobody before {board['wakes_at']}"
        listing.stoppages.append(Stoppage(BOARD, BOARD, board["failed_since"], text, wakes_at=board["wakes_at"]))
        board = _with_unread_cards(board, flows)
    ours = sorted(set(board["cards"]) - foreign)
    by_hand = {ref: stop for ref in ours if (stop := _held_by_hand(flows, board["cards"][ref], ref))}
    for ref in ours:
        if ref not in by_hand:
            _place_card(listing, flows, board, ref)
    refused = {card: row for card, row in refused_starts(flows, board["cards"]).items() if card not in foreign}
    listing.faulty_starts = faulty_starts(refused, board["facts"])
    _sort_out_taken(listing, state_dir, now)
    listing.taken += by_hand.values()
    return listing


def take(root: Path, card: str, by: str, now: datetime, worktree: Path | None = None) -> str:
    root = root_checkout(root).resolve()
    path = root / ".subagent" / TAKEN
    if worktree and not hand_worktrees.is_by_hand(root, worktree.resolve()):
        return f"Refused: {worktree} is no worktree for a change by hand (apps/<repository>/<name>, not main or flow-*)"
    with github.locked(path):
        taken = github.read_json(path, {})
        record = taken.get(card)
        if record and record["by"] != by and now < datetime.fromisoformat(record["at"]) + HANDLED_FOR:
            return f"Refused: {card} is taken by {record['by']} since {record['at']}"
        noted = str(worktree.resolve().relative_to(root)) if worktree else ""
        if not noted and record and record["by"] == by:
            noted = record.get("worktree", "")
        entry = {"by": by, "at": stamp(now)} | ({"worktree": noted} if noted else {})
        github.write_json(path, taken | {card: entry})
    return ""


def mark_foreign(root: Path, card: str) -> None:
    path = root_checkout(root) / ".subagent" / FOREIGN
    with github.locked(path):
        github.write_json(path, sorted({*github.read_json(path, []), card}))


def render(listing: Listing) -> str:
    lines = []
    for name, stops in vars(listing).items():
        for stop in stops:
            handler = f" (taken by {stop.handler})" if stop.handler else ""
            lines.append(f"{name}: {stop.card} [{stop.kind}] since {stop.at or 'unknown'}{handler}: {stop.detail}")
    return "\n".join(lines) or "nothing is stopped"


def main(argv: Sequence[str] | None = None, gh: project_cards.GhRunner = github.read_github) -> int:
    parser = argparse.ArgumentParser(description="List stopped work that nobody handles, and record who handles it.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--once", action="store_true", help="List what is stopped now (the default).")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--take", type=full_ref, metavar="CARD", help="Handle CARD for 30 minutes; repeat to renew.")
    parser.add_argument("--by", help="Name of the handler for --take.")
    parser.add_argument(
        "--worktree", type=Path, help="With --take: the change by hand is made here; it holds while files change."
    )
    parser.add_argument("--foreign", type=full_ref, metavar="CARD", help="CARD belongs to another session.")
    args = parser.parse_args(argv)
    if args.foreign:
        mark_foreign(args.repo_root, args.foreign)
        return 0
    if args.take:
        if not args.by:
            parser.error("--take needs --by")
        refusal = take(args.repo_root, args.take, args.by, timestamps.utc_now(), args.worktree)
        print(refusal or f"{args.take} is taken by {args.by} for 30 minutes")
        return 1 if refusal else 0
    listing = collect(args.repo_root, gh, process_table(), timestamps.utc_now())
    print(json.dumps(asdict(listing), indent=1) if args.json else render(listing))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
