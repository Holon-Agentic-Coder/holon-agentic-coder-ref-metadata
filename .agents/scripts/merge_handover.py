#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import harness_root_guard
import local_changes
import merge_watch_state
import project_cards
from harness_shell import utc_stamp
from merge_queue_watcher_post import MergedPull

QUEUE = "merges_to_handle.json"
WAITING, TAKEN, DONE = "waiting", "taken", "done"
TAKE_WITHIN = timedelta(minutes=2)
DONE_WITHIN = timedelta(minutes=30)
KEPT_DONE = 500

Section = dict[str, dict[str, Any]]


@dataclass(frozen=True)
class Late:
    ref: str
    at: str
    detail: str


def queue_path(state_dir: Path) -> Path:
    return state_dir / QUEUE


def _section(found: Any) -> Section:
    return {
        ref: entry if isinstance(entry, dict) else {"damaged": repr(entry)[:80]} for ref, entry in dict(found).items()
    }


def read(path: Path) -> dict[str, Section]:
    if not path.exists():
        return {WAITING: {}, TAKEN: {}, DONE: {}}
    try:
        found: Any = json.loads(path.read_text(encoding="utf-8"))
        return {name: _section(found[name]) for name in (WAITING, TAKEN, DONE)}
    except (OSError, ValueError, KeyError, TypeError) as failure:
        raise RuntimeError(f"unreadable queue of merges {path}: {failure!r}") from failure


def _write(path: Path, queue: dict[str, Section]) -> None:
    if refusal := harness_root_guard.real_workspace_refusal("merge_handover", "queue", path):
        raise RuntimeError(refusal)
    spare = path.with_name(f".{path.name}.tmp")
    spare.write_text(json.dumps(queue, indent=1) + "\n", encoding="utf-8")
    spare.replace(path)


def put(path: Path, repo: str, merges: Sequence[MergedPull]) -> None:
    if not merges:
        return
    try:
        with merge_watch_state.locked(path):
            queue = read(path)
            # why: a merge whose cleanup failed is reported again, and one already handled must not come back
            known = {ref for section in queue.values() for ref in section}
            new = {
                f"{repo}#{pr.number}": {"at": utc_stamp(), "merged_at": pr.merged_at, "commit": pr.merge_commit}
                for pr in merges
                if f"{repo}#{pr.number}" not in known
            }
            if new:
                _write(path, {**queue, WAITING: {**queue[WAITING], **new}})
    except OSError as failure:
        # why: the watcher goes on after a RuntimeError and tries the merge again
        raise RuntimeError(f"the queue of merges could not be written: {failure}") from failure


def _move(path: Path, start: str, end: str, wanted: Sequence[str] | None, **note: str) -> Section:
    with merge_watch_state.locked(path):
        queue = read(path)
        moved = {ref: {**entry, **note} for ref, entry in queue[start].items() if wanted is None or ref in wanted}
        if moved:
            queue[start] = {ref: entry for ref, entry in queue[start].items() if ref not in moved}
            queue[end] = {**queue[end], **moved}
            queue[DONE] = dict(list(queue[DONE].items())[-KEPT_DONE:])
            _write(path, queue)
    return moved


def take(path: Path, wanted: Sequence[str] | None, by: str) -> Section:
    return _move(path, WAITING, TAKEN, wanted, by=by, taken_at=utc_stamp())


def done(path: Path, wanted: Sequence[str]) -> Section:
    return _move(path, TAKEN, DONE, wanted, done_at=utc_stamp())


def put_back(path: Path, wanted: Sequence[str]) -> Section:
    return _move(path, TAKEN, WAITING, wanted, at=utc_stamp())


def _late(ref: str, entry: Mapping[str, Any], since: str, limit: timedelta, now: datetime, detail: str) -> Late | None:
    at = entry.get(since)
    try:
        is_late = now - datetime.fromisoformat(at) >= limit if isinstance(at, str) else None
    except (ValueError, TypeError):
        is_late = None
    if is_late is None:
        return Late(ref, "", f"damaged entry, its time {since} is {at!r}; {detail}")
    return Late(ref, str(at), detail) if is_late else None


def overdue(path: Path, now: datetime) -> list[Late]:
    queue = read(path)
    found = [
        _late(
            ref,
            entry,
            "at",
            TAKE_WITHIN,
            now,
            f"merged at {entry.get('merged_at')}, and nobody took it: merge_handover.py --take {ref} --by NAME",
        )
        for ref, entry in queue[WAITING].items()
    ]
    found += [
        _late(
            ref,
            entry,
            "taken_at",
            DONE_WITHIN,
            now,
            f"taken by {entry.get('by')} and not reported done: merge_handover.py --done {ref}, or --put-back {ref}",
        )
        for ref, entry in queue[TAKEN].items()
    ]
    return [late for late in found if late]


def wait(path: Path, say: Callable[[str], None]) -> Section:
    path.parent.mkdir(parents=True, exist_ok=True)
    # why: the watch starts before the first read, so an entry between the two is not missed
    changes = local_changes.watch([], [path.parent], say)
    try:
        while not (waiting := read(path)[WAITING]):
            changes.wait(None)
        return waiting
    finally:
        changes.close()


def full_ref(text: str) -> str:
    ref = project_cards.parse_issue_ref(text)
    return f"{ref.owner}/{ref.repo}#{ref.number}"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Merged pull requests that wait for their post-merge steps.")
    parser.add_argument(
        "--repo-root", type=Path, default=Path(__file__).resolve().parents[2], help="A worktree stands for its root."
    )
    does = parser.add_mutually_exclusive_group(required=True)
    does.add_argument("--list", action="store_true", help="Show the entries that are waiting or taken, not the done.")
    does.add_argument("--wait", action="store_true", help="End as soon as an entry waits, at once if one does already.")
    does.add_argument("--take", type=full_ref, nargs="+", metavar="REPO#N", help="Take these entries; needs --by.")
    does.add_argument("--take-all", action="store_true", help="Take every waiting entry; needs --by.")
    does.add_argument("--done", type=full_ref, nargs="+", metavar="REPO#N", help="Their post-merge steps are done.")
    does.add_argument("--put-back", type=full_ref, nargs="+", metavar="REPO#N", help="Let somebody else take them.")
    parser.add_argument("--by", help="Name of the handler.")
    return parser


def _do(path: Path, args: argparse.Namespace) -> Section:
    if args.take or args.take_all:
        return take(path, args.take, args.by)
    if args.done:
        return done(path, args.done)
    if args.put_back:
        return put_back(path, args.put_back)
    if args.wait:
        return wait(path, lambda text: print(text, file=sys.stderr, flush=True))
    queue = read(path)
    return {**queue[WAITING], **queue[TAKEN]}


def main(argv: Sequence[str] | None = None) -> int:
    parser = _parser()
    args = parser.parse_args(argv)
    if (args.take or args.take_all) and not args.by:
        parser.error("--take and --take-all need --by")
    path = queue_path(harness_root_guard.root_checkout(args.repo_root) / ".subagent")
    found = _do(path, args)
    for ref, entry in found.items():
        print(json.dumps({"pull": ref, **entry}), flush=True)
    wanted = args.take or args.done or args.put_back or []
    if not found and not wanted:
        print(f"nothing in the queue {path}", file=sys.stderr)
    missing = [ref for ref in wanted if ref not in found]
    for ref in missing:
        print(f"not {'waiting' if args.take else 'taken'}, so nothing changed: {ref}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
