#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import sys
import time
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from event_watcher_github import GhRunner, GitHubClient, GitHubError, Response, parse_include_output, run_gh  # noqa: E402
from event_watcher_log import (  # noqa: E402
    DEFAULT_KEEP,
    DEFAULT_MAX_BYTES,
    FAILED_CONCLUSIONS,
    check_runs_path,
    event_id,
    load_json,
    read_events,
    rotate_if_needed,
    rotated_paths_oldest_first,
    summarise_check_runs,
    write_json_atomic,
)
from wait_for import redact  # noqa: E402

__all__ = [
    "CLI_DESCRIPTION",
    "DEFAULT_DIR",
    "DEFAULT_KEEP",
    "DEFAULT_MAX_BYTES",
    "DEFAULT_REPOS",
    "FAILED_CONCLUSIONS",
    "GhRunner",
    "GitHubClient",
    "GitHubError",
    "Response",
    "Watcher",
    "build_parser",
    "check_runs_path",
    "consume",
    "default_events_dir",
    "event_id",
    "load_json",
    "main",
    "now_iso",
    "parse_include_output",
    "read_events",
    "rotate_if_needed",
    "rotated_paths_oldest_first",
    "run_gh",
    "summarise_check_runs",
    "write_json_atomic",
]


CLI_DESCRIPTION = """\
Persistent GitHub event watcher for the harness (Bean 0182).

The watcher only detects and records; it never acts. It polls the open pull requests of the managed repositories with
conditional requests (``If-None-Match`` / ETag, which GitHub does not count against the rate limit when nothing
changed) and appends one JSON line per change to an append-only event log, ``.subagent/events.jsonl`` by default.

Event types: ``head_moved``, ``ci_pending``, ``ci_passed``, ``ci_failed``, ``review_posted``, ``pr_merged``,
``pr_closed``. Every event carries ``seq`` (monotonic, survives rotation), ``id`` (a stable dedupe key), ``type``,
``repo``, ``pr``, ``sha``, ``time`` and ``detail``.

Subcommands:

``watch``    poll forever (or ``--max-cycles N``) and append events. The first successful read of each repository is a
             silent baseline, so starting the watcher never floods the log with history, and a failed first read
             (auth, network) does not consume the baseline.
``consume``  print the events after the consumer's cursor and advance it (``--peek`` leaves the cursor alone), so a
             session that starts later processes the backlog exactly once.

Rules mapping events to harness actions live in ``.agents/watcher/README.md``. Every byte this script writes goes
through ``wait_for.redact``.
"""
DEFAULT_REPOS: tuple[str, ...] = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
)


def default_events_dir(script: Path) -> Path:
    parents = script.resolve().parents
    return parents[2] / ".subagent" if len(parents) > 2 else Path(".subagent")


DEFAULT_DIR = default_events_dir(Path(__file__))


def now_iso() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


class Watcher:
    def __init__(
        self,
        repos: Sequence[str],
        log_path: Path,
        state_path: Path,
        runner: GhRunner = run_gh,
        max_bytes: int = DEFAULT_MAX_BYTES,
        keep: int = DEFAULT_KEEP,
        clock: Callable[[], str] = now_iso,
    ) -> None:
        self.repos = list(repos)
        self.log_path = log_path
        self.state_path = state_path
        self.max_bytes = max_bytes
        self.keep = keep
        self.clock = clock
        self.state = load_json(state_path, {})
        self.state.setdefault("baselined", [])
        self.state.setdefault("next_seq", 1)
        self.state.setdefault("etags", {})
        self.state.setdefault("prs", {})
        self.client = GitHubClient(self.state["etags"], runner)
        self.emitted: list[dict] = []

    def emit(self, event_type: str, repo: str, pr: int, sha: str | None, detail: dict, key: str = "") -> None:
        if repo not in self.state["baselined"]:
            return  # why: the first read of a repository only records a baseline, so its existing PRs raise no events
        event = {
            "seq": self.state["next_seq"],
            "id": event_id(event_type, repo, pr, sha, key),
            "type": event_type,
            "repo": repo,
            "pr": pr,
            "sha": sha,
            "time": self.clock(),
            "detail": detail,
        }
        self.state["next_seq"] += 1
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        rotate_if_needed(self.log_path, self.max_bytes, self.keep)
        line = redact(json.dumps(event, sort_keys=True)) + "\n"
        with self.log_path.open("a", encoding="utf-8") as handle:
            fcntl.flock(handle, fcntl.LOCK_EX)
            handle.write(line)
            handle.flush()
            os.fsync(handle.fileno())
        self.emitted.append(event)

    def poll_once(self) -> list[dict]:
        self.emitted = []
        for repo in self.repos:
            try:
                self.poll_repo(repo)
            except GitHubError as exc:
                print(redact(f"{self.clock()} {repo}: {exc}"), file=sys.stderr, flush=True)
        write_json_atomic(self.state_path, self.state)
        return self.emitted

    def poll_repo(self, repo: str) -> None:
        known: dict[str, dict] = self.state["prs"].setdefault(repo, {})
        listing = self.client.get(f"repos/{repo}/pulls?state=open&per_page=100")
        if listing.status != 304 and isinstance(listing.body, list):
            open_now = {str(pr["number"]): pr["head"]["sha"] for pr in listing.body}
            for number in sorted(set(known) - set(open_now), key=int):
                self.handle_gone(repo, int(number), known.pop(number))
            for number, sha in open_now.items():
                entry = known.get(number)
                if entry is None:
                    known[number] = {"sha": sha, "ci": None, "reviews": []}
                    self.emit("head_moved", repo, int(number), sha, {"from": None, "to": sha}, key="opened")
                elif entry["sha"] != sha:
                    previous = entry["sha"]
                    self.state["etags"].pop(check_runs_path(repo, previous), None)
                    entry.update({"sha": sha, "ci": None})
                    self.emit("head_moved", repo, int(number), sha, {"from": previous, "to": sha})
        for number, entry in known.items():
            try:
                self.poll_ci(repo, int(number), entry)
                self.poll_reviews(repo, int(number), entry)
            except GitHubError as exc:
                # why: one unreadable PR must not hide the others; it is retried next cycle
                print(redact(f"{self.clock()} {repo}#{number}: {exc}"), file=sys.stderr, flush=True)
        if repo not in self.state["baselined"]:
            self.state["baselined"].append(repo)

    def handle_gone(self, repo: str, pr: int, entry: dict) -> None:
        response = self.client.get(f"repos/{repo}/pulls/{pr}", conditional=False)
        body = response.body if isinstance(response.body, dict) else {}
        sha = (body.get("head") or {}).get("sha") or entry.get("sha")
        if body.get("merged_at"):
            detail = {"merge_commit": body.get("merge_commit_sha"), "merged_at": body.get("merged_at")}
            self.emit("pr_merged", repo, pr, sha, detail)
        else:
            self.emit("pr_closed", repo, pr, sha, {"closed_at": body.get("closed_at")})
        stale = [p for p in self.state["etags"] if p.startswith(f"repos/{repo}/pulls/{pr}/")]
        stale.append(check_runs_path(repo, entry.get("sha")))
        for path in stale:
            self.state["etags"].pop(path, None)

    def poll_ci(self, repo: str, pr: int, entry: dict) -> None:
        sha = entry["sha"]
        response = self.client.get(check_runs_path(repo, sha))
        if response.status == 304:
            return
        state, failing = summarise_check_runs(response.body)
        if entry.get("ci") == state:
            return
        entry["ci"] = state
        detail = {"failing_jobs": failing} if failing else {}
        self.emit(state, repo, pr, sha, detail)

    def poll_reviews(self, repo: str, pr: int, entry: dict) -> None:
        response = self.client.get(f"repos/{repo}/pulls/{pr}/reviews?per_page=100")
        if response.status == 304 or not isinstance(response.body, list):
            return
        seen = set(entry.get("reviews", []))
        for review in response.body:
            review_id = review.get("id")
            if review_id is None or review_id in seen:
                continue
            seen.add(review_id)
            detail = {
                "review_id": review_id,
                "state": review.get("state"),
                "user": (review.get("user") or {}).get("login"),
                "url": review.get("html_url"),
            }
            self.emit("review_posted", repo, pr, review.get("commit_id"), detail, key=str(review_id))
        entry["reviews"] = sorted(seen)


def consume(log_path: Path, cursor_path: Path, peek: bool = False, keep: int = DEFAULT_KEEP) -> list[dict]:
    cursor = load_json(cursor_path, {"seq": 0}).get("seq", 0)
    events = [e for e in read_events(log_path, keep) if isinstance(e.get("seq"), int) and e["seq"] > cursor]
    events.sort(key=lambda e: e["seq"])
    if events and not peek:
        write_json_atomic(cursor_path, {"seq": events[-1]["seq"], "updated": now_iso()})
    return events


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dir", type=Path, default=Path(os.environ.get("HOLON_EVENTS_DIR", DEFAULT_DIR)))
    sub = parser.add_subparsers(dest="command", required=True)

    watch = sub.add_parser("watch", help="poll GitHub and append events")
    watch.add_argument("--repo", action="append", dest="repos", help="OWNER/REPO (repeatable; default: managed repos)")
    watch.add_argument("--interval", type=float, default=60.0, help="seconds between cycles (default 60)")
    watch.add_argument("--max-cycles", type=int, default=0, help="stop after N cycles (0 = forever)")
    watch.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES, help="rotate the log above this size")
    watch.add_argument("--keep", type=int, default=DEFAULT_KEEP, help="rotated generations to keep")

    cons = sub.add_parser("consume", help="print events after the cursor and advance it")
    cons.add_argument("--cursor", type=Path, help="cursor file (default <dir>/events.cursor.json)")
    cons.add_argument("--peek", action="store_true", help="do not advance the cursor")
    cons.add_argument("--keep", type=int, default=DEFAULT_KEEP)
    return parser


def main(
    argv: Sequence[str] | None = None, runner: GhRunner = run_gh, sleep: Callable[[float], None] = time.sleep
) -> int:
    args = build_parser().parse_args(argv)
    log_path = args.dir / "events.jsonl"
    if args.command == "consume":
        cursor = args.cursor or args.dir / "events.cursor.json"
        for event in consume(log_path, cursor, peek=args.peek, keep=args.keep):
            print(json.dumps(event, sort_keys=True))
        return 0

    watcher = Watcher(
        args.repos or DEFAULT_REPOS,
        log_path,
        args.dir / "events_watcher_state.json",
        runner=runner,
        max_bytes=args.max_bytes,
        keep=args.keep,
    )
    cycles = 0
    with contextlib.suppress(KeyboardInterrupt):
        while True:
            watcher.poll_once()
            cycles += 1
            if args.max_cycles and cycles >= args.max_cycles:
                break
            sleep(args.interval)
    return 0


if __name__ == "__main__":
    sys.exit(main())
