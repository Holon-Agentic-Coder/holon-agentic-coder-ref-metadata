from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import local_changes
import project_cards
import webhook_events
from harness_shell import utc_stamp

GOOD = ("success", "skipped", "neutral")
LIMIT_SECONDS = 3600.0
SECOND_LOOK_SECONDS = 30.0
POLL_SECONDS = 60.0
FAILURES = (RuntimeError, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError)

GhCall = Callable[[Sequence[str]], str]


def say(text: str) -> None:
    print(f"{utc_stamp()} {text}", flush=True)


def check_runs(gh: GhCall, repo: str, commit: str) -> list[dict[str, Any]]:
    return json.loads(gh(["api", f"repos/{repo}/commits/{commit}/check-runs?per_page=100"]))["check_runs"]


class PushedEvents:
    def __init__(self, folder: Path, repo: str, commit: str) -> None:
        self._path = folder / "events.jsonl"
        self._hooks = folder / "hooks.json"
        self._pid_file = folder / webhook_events.PROGRAM
        self._repo = repo
        self._commit = commit
        self._read = self._path.stat().st_size if self._path.is_file() else 0

    def program(self) -> int | None:
        try:
            pid = int(self._pid_file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return None
        works = self._path.is_file() and local_changes.is_alive(pid) and self._is_connected()
        return pid if works else None

    def _is_connected(self) -> bool:
        try:
            forwarders = json.loads(self._hooks.read_text(encoding="utf-8"))
            ours = [one for one in forwarders if one["repo"] == self._repo]
        except (OSError, ValueError, KeyError, TypeError):
            return False
        # why: a program from before this field writes only forwarders that are connected
        return any(one.get("connected", one.get("hook") is not None) for one in ours)

    def _concerns(self, line: bytes) -> bool:
        try:
            event = json.loads(line)
            if event["repo"] != self._repo:
                return False
            return event["event"] == "connected" or (
                event["event"] == "check_suite" and event["commit"] == self._commit
            )
        except (ValueError, KeyError, TypeError) as failure:
            # why: an unreadable event could be the one waited for, so the checks are read once more
            say(f"an event could not be read: {type(failure).__name__}: {failure}")
            return True

    def _found(self) -> bool:
        with self._path.open("rb") as events:
            events.seek(self._read)
            lines = events.read().splitlines(keepends=True)
        whole = [line for line in lines if line.endswith(b"\n")]
        self._read += sum(map(len, whole))
        return any([self._concerns(line) for line in whole])

    def wait(self, seconds: float) -> bool:
        deadline = time.monotonic() + seconds
        while (left := deadline - time.monotonic()) > 0:
            pid = self.program()
            if pid is None:
                return False
            changes = local_changes.watch([pid], [self._path, self._hooks], say)
            try:
                if self._found():
                    return True
                changes.wait(left)
            finally:
                changes.close()
        return False


def wait_until_finished(gh: GhCall, repo: str, commit: str, pushed: PushedEvents, limit: float) -> list[dict[str, Any]]:
    deadline = time.monotonic() + limit
    second_look, told, runs, found_none = False, False, [], False
    while True:
        try:
            runs = check_runs(gh, repo, commit)
            # why: checks that are not registered yet get one more look, and then their event wakes this wait
            retry, found_none = not runs and not found_none, not runs
        except FAILURES as failure:
            say(f"ERROR: the checks could not be read: {failure}")
            retry = True
        if runs and not retry and all(run["status"] == "completed" for run in runs):
            return runs
        left = deadline - time.monotonic()
        if left <= 0:
            return runs
        if pushed.program() is None:
            if not told:
                say(f"the webhook program does not run or is cut off, asking each {POLL_SECONDS:.0f} s")
            told = True
            time.sleep(min(POLL_SECONDS, left))
            continue
        # why: the event of the last suite can be here before the list of checks shows it as finished
        soon = retry or second_look
        second_look = pushed.wait(min(left, SECOND_LOOK_SECONDS if soon else left))


def main(argv: Sequence[str] | None = None, gh: GhCall = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Wait until the checks of a commit on main have finished, by webhook.")
    parser.add_argument("commit")
    parser.add_argument("--repo", default=webhook_events.REPOS[0])
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--limit", type=float, default=LIMIT_SECONDS)
    args = parser.parse_args(argv)
    pushed = PushedEvents(args.repo_root / webhook_events.STATE, args.repo, args.commit)
    runs = wait_until_finished(gh, args.repo, args.commit, pushed, args.limit)
    waiting = [run for run in runs if run["status"] != "completed"]
    print(f"MAIN CI {args.commit} open={len(waiting) if runs else 'x'}")
    for run in runs:
        if run["conclusion"] not in GOOD:
            print("\t".join(str(run[key]) for key in ("name", "status", "conclusion", "html_url")))
    print("end", flush=True)
    return 0 if runs and not waiting else 1


if __name__ == "__main__":
    sys.exit(main())
