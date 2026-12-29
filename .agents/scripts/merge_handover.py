#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable, Sequence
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
WAITING, TAKEN = "waiting", "taken"
TAKE_WITHIN = timedelta(minutes=2)
KEPT_TAKEN = 500

Entry = dict[str, str]
Queue = dict[str, dict[str, Entry]]


def queue_path(state_dir: Path) -> Path:
    return state_dir / QUEUE


def read(path: Path) -> Queue:
    if not path.exists():
        return {WAITING: {}, TAKEN: {}}
    try:
        found: Any = json.loads(path.read_text(encoding="utf-8"))
        return {name: {str(ref): dict(entry) for ref, entry in found[name].items()} for name in (WAITING, TAKEN)}
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as failure:
        raise RuntimeError(f"unreadable queue of merges {path}: {failure!r}") from failure


def _write(path: Path, queue: Queue) -> None:
    if refusal := harness_root_guard.real_workspace_refusal("merge_handover", "queue", path):
        raise RuntimeError(refusal)
    spare = path.with_name(f".{path.name}.tmp")
    spare.write_text(json.dumps(queue, indent=1) + "\n", encoding="utf-8")
    spare.replace(path)


def put(path: Path, repo: str, merges: Sequence[MergedPull]) -> None:
    if not merges:
        return
    with merge_watch_state.locked(path):
        queue = read(path)
        # why: a merge whose cleanup failed is reported again, and a taken one must not come back
        new = {
            f"{repo}#{pr.number}": {"at": utc_stamp(), "merged_at": pr.merged_at, "commit": pr.merge_commit}
            for pr in merges
            if f"{repo}#{pr.number}" not in {**queue[WAITING], **queue[TAKEN]}
        }
        if new:
            _write(path, {**queue, WAITING: {**queue[WAITING], **new}})


def take(path: Path, wanted: Sequence[str], by: str) -> dict[str, Entry]:
    with merge_watch_state.locked(path):
        queue = read(path)
        refs = [ref for ref in queue[WAITING] if ref in wanted or not wanted]
        mine = {ref: queue[WAITING].pop(ref) for ref in refs}
        if mine:
            noted = {ref: {**entry, "by": by, "taken_at": utc_stamp()} for ref, entry in mine.items()}
            kept = list({**queue[TAKEN], **noted}.items())[-KEPT_TAKEN:]
            _write(path, {WAITING: queue[WAITING], TAKEN: dict(kept)})
    return mine


def overdue(path: Path, now: datetime) -> dict[str, Entry]:
    waiting = read(path)[WAITING]
    return {ref: entry for ref, entry in waiting.items() if now - datetime.fromisoformat(entry["at"]) >= TAKE_WITHIN}


def wait(path: Path, say: Callable[[str], None]) -> dict[str, Entry]:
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


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merged pull requests that wait for their post-merge steps.")
    parser.add_argument("--repo-root", type=Path, default=Path(__file__).resolve().parents[2])
    does = parser.add_mutually_exclusive_group(required=True)
    does.add_argument("--list", action="store_true", help="Show the entries that nobody has taken.")
    does.add_argument("--wait", action="store_true", help="End as soon as an entry waits, at once if one does already.")
    does.add_argument("--take", type=full_ref, nargs="+", metavar="REPO#N", help="Take these entries; needs --by.")
    does.add_argument("--take-all", action="store_true", help="Take every waiting entry; needs --by.")
    parser.add_argument("--by", help="Name of the handler.")
    args = parser.parse_args(argv)
    path = queue_path(args.repo_root / ".subagent")
    if args.take or args.take_all:
        if not args.by:
            parser.error("--take and --take-all need --by")
        found = take(path, args.take or [], args.by)
    else:
        found = wait(path, lambda text: print(text, file=sys.stderr, flush=True)) if args.wait else read(path)[WAITING]
    for ref, entry in found.items():
        print(json.dumps({"pull": ref, **entry}), flush=True)
    missing = [ref for ref in args.take or [] if ref not in found]
    for ref in missing:
        print(f"not waiting, so not taken: {ref}", file=sys.stderr)
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
