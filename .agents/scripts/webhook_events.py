from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import queue
import secrets
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Generator, Sequence
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from types import FrameType
from typing import Any

import project_cards
from harness_shell import utc_stamp
from wait_for import redact
from webhook_receiver import Event, Receiver

REPOS = (
    "Holon-Agentic-Coder/holon-agentic-coder",
    "Holon-Agentic-Coder/holon-coherence",
    "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata",
)
PROGRAM = "pid"
EVENTS = "pull_request,check_suite"
CONNECTED = "Forwarding Webhook events"
REFUSED = "already exists"
PULL_CHANGES = ("opened", "reopened", "closed")
STATE = Path(".subagent") / "webhooks"
ANNOUNCEMENTS = Path(".subagent") / "pull-announcements"
FIRST_RETRY_SECONDS = 5.0
LAST_RETRY_SECONDS = 300.0
LONG_LIFE_SECONDS = 30.0
CONFIRM_SECONDS = 60.0
FAILURES = (RuntimeError, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError)

GhCall = Callable[[Sequence[str]], str]


@dataclass
class Forwarder:
    repo: str
    process: subprocess.Popen[str] | None = None
    hook: int | None = None
    connected_at: float | None = None
    before: list[int] = field(default_factory=list)
    started: str = ""
    retry: float = FIRST_RETRY_SECONDS
    start_at: float = field(default=0.0)


class WebhookEvents:
    def __init__(self, root: Path, repos: Sequence[str], gh: GhCall) -> None:
        self._folder = root / STATE
        self._announcements = root / ANNOUNCEMENTS
        self._gh = gh
        self._asked = tuple(repos)
        self._forwarders = {repo: Forwarder(repo) for repo in repos}
        self._signals: queue.Queue[tuple[str, str, str]] = queue.Queue()
        self._writing = threading.Lock()
        self._folder.mkdir(parents=True, exist_ok=True)
        self._announcements.mkdir(parents=True, exist_ok=True)
        self._receiver = Receiver(self._new_secret(), repos, self.deliver, self.say)

    def _new_secret(self) -> str:
        path = self._folder / "secret"
        path.unlink(missing_ok=True)
        secret = secrets.token_hex(32)
        with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as handle:
            handle.write(secret)
        return secret

    def say(self, text: str) -> None:
        print(f"{utc_stamp()} {text}", flush=True)

    def deliver(self, event: Event) -> None:
        with self._writing:
            with (self._folder / "events.jsonl").open("a", encoding="utf-8") as events:
                events.write(json.dumps({"at": utc_stamp(), **event}) + "\n")
            if event["event"] == "connected" or event["action"] in PULL_CHANGES:
                spare = self._folder / "announcement"
                spare.write_text("", encoding="utf-8")
                spare.replace(self._announcements / "webhook")

    def _hooks(self, repo: str) -> dict[int, dict[str, Any]]:
        listed = json.loads(self._gh(["api", f"repos/{repo}/hooks?per_page=100"]))
        return {hook["id"]: hook for hook in listed if hook["name"] == "cli"}

    def _remember(self) -> None:
        kept = [
            {
                "repo": one.repo,
                "hook": one.hook,
                "pid": one.process.pid if one.process else None,
                "connected": one.connected_at is not None,
                "before": one.before,
                "started": one.started,
            }
            for one in self._forwarders.values()
            if one.hook is not None or one.process is not None or one.started
        ]
        spare = self._folder / "hooks.json.new"
        spare.write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")
        spare.replace(self._folder / "hooks.json")

    def _left_over(self) -> list[dict[str, Any]]:
        path = self._folder / "hooks.json"
        try:
            kept = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []
            return [one for one in kept if {"repo", "hook", "pid"} <= one.keys()]
        except (OSError, ValueError, TypeError, AttributeError) as failure:
            self.say(f"ERROR: {path} could not be read, look at the repositories' webhooks by hand: {failure}")
            return []

    def _remove_hook(self, repo: str, hook: int) -> bool:
        try:
            if hook in self._hooks(repo):
                self._gh(["api", "--method", "DELETE", f"repos/{repo}/hooks/{hook}"])
                self.say(f"removed our webhook {hook} of {repo}")
        except FAILURES as failure:
            self.say(redact(f"ERROR: our webhook {hook} of {repo} could not be removed: {failure}"))
            return False
        return True

    def remove_left_over(self) -> None:
        for kept in self._left_over():
            if kept["pid"] and _is_forwarder(kept["pid"], kept["repo"]):
                _end_group(kept["pid"])
            one = self._forwarders.setdefault(kept["repo"], Forwarder(kept["repo"]))
            one.hook, one.before, one.started = kept["hook"], kept.get("before") or [], kept.get("started") or ""
            self._remove_ours(one)

    def _remove_ours(self, one: Forwarder) -> bool:
        # why: a hook that could not be removed stays remembered as ours, else the next start would take it for foreign
        if one.hook is not None:
            is_removed = self._remove_hook(one.repo, one.hook)
        else:
            is_removed = not one.started or self._remove_unconfirmed_hook(one.repo, one.before, one.started)
        if is_removed:
            one.hook, one.started = None, ""
        return is_removed

    def _remove_unconfirmed_hook(self, repo: str, before: Sequence[int], started: str) -> bool:
        # why: a hook that GitHub never confirmed is known only by its time; a later one belongs to somebody else
        try:
            began = datetime.fromisoformat(started)
            ages = {
                hook: (datetime.fromisoformat(found["created_at"]) - began).total_seconds()
                for hook, found in self._hooks(repo).items()
                if hook not in before
            }
        except FAILURES as failure:
            self.say(redact(f"ERROR: the webhooks of {repo} could not be read: {failure}"))
            return False
        return all([self._remove_hook(repo, hook) for hook, age in ages.items() if abs(age) <= CONFIRM_SECONDS])

    def _start(self, one: Forwarder) -> None:
        one.connected_at = None
        try:
            if not self._remove_ours(one):
                raise RuntimeError("its earlier webhook is still there")
            one.before, one.started = sorted(self._hooks(one.repo)), utc_stamp()
            command = ["gh", "webhook", "forward", f"--repo={one.repo}", f"--events={EVENTS}"]
            # why: the extension takes the secret only as an argument, so it is made anew at every start of this program
            command += [f"--url={self._receiver.url}", f"--secret={self._receiver.secret}"]
            one.process = subprocess.Popen(
                command,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                errors="replace",
                # why: gh runs the extension as a child of its own, and only the group reaches both
                start_new_session=True,
            )
            self._remember()
        except FAILURES as failure:
            self._signals.put((one.repo, "ended", redact(str(failure))))
            return
        threading.Thread(target=self._follow, args=(one.repo, one.process), daemon=True).start()

    def _follow(self, repo: str, process: subprocess.Popen[str]) -> None:
        def end_the_rest() -> None:
            # why: the extension keeps the output open when only gh ends, and the end would never be seen
            process.wait()
            _end_group(process.pid)

        threading.Thread(target=end_the_rest, daemon=True).start()
        last = ""
        for line in process.stdout or ():
            if line.startswith(CONNECTED):
                self._signals.put((repo, "connected", ""))
            elif line.strip() and not line.startswith(("Usage", " ", "Flags")):
                last = last or line.strip()[:200].replace(self._receiver.secret, "***")
        self._signals.put((repo, "ended", redact(f"exit code {process.wait()}: {last or 'no message'}")))

    def _connected(self, one: Forwarder) -> None:
        if one.hook is not None:
            self._remove_hook(one.repo, one.hook)
        for _ in range(10):
            new = {hook: found["active"] for hook, found in self._hooks(one.repo).items() if hook not in one.before}
            if any(new.values()):
                one.hook = next(hook for hook, active in new.items() if active)
                break
            time.sleep(1)
        else:
            raise RuntimeError("its webhook did not become active")
        one.connected_at = time.monotonic()
        self._remember()
        self.say(f"{one.repo}: webhook {one.hook} for {EVENTS} is active")
        self.deliver({"repo": one.repo, "event": "connected", "action": "", "number": None, "commit": None})

    def _ended(self, one: Forwarder, why: str) -> None:
        # why: only a forwarder that worked for a while may start again at once, else it would start in a tight loop
        lasted = one.connected_at is not None and time.monotonic() - one.connected_at >= LONG_LIFE_SECONDS
        wait = 0.0 if lasted else one.retry
        one.retry = FIRST_RETRY_SECONDS if lasted else min(one.retry * 2, LAST_RETRY_SECONDS)
        self.say(f"{one.repo}: the forwarder ended ({why}); it starts again in {wait:.0f} s")
        if one.hook is None and REFUSED in why:
            one.started = ""
        self._remove_ours(one)
        was_connected, one.connected_at = one.connected_at is not None, None
        one.process, one.start_at = None, time.monotonic() + wait
        self._remember()
        if was_connected:
            self.deliver({"repo": one.repo, "event": "disconnected", "action": "", "number": None, "commit": None})

    def _handle(self, repo: str, kind: str, detail: str) -> None:
        one = self._forwarders[repo]
        if kind == "ended":
            self._ended(one, detail)
            return
        try:
            self._connected(one)
        except FAILURES as failure:
            self.say(redact(f"ERROR: {repo}: {failure}; its forwarder is stopped"))
            if one.process is not None:
                _end_group(one.process.pid)

    def run(self) -> None:
        (self._folder / PROGRAM).write_text(f"{os.getpid()}\n", encoding="utf-8")
        threading.Thread(target=self._receiver.serve_forever, daemon=True).start()
        self.remove_left_over()
        while True:
            # why: a left-over hook of a repository nobody asked for is only removed, never forwarded again
            asked = [self._forwarders[repo] for repo in self._asked]
            for one in asked:
                if one.process is None and time.monotonic() >= one.start_at:
                    one.start_at = float("inf")
                    self._start(one)
            next_start = min(one.start_at for one in asked)
            try:
                left = max(0.0, next_start - time.monotonic())
                self._handle(*self._signals.get(timeout=left if left != float("inf") else None))
            except queue.Empty:
                continue

    def stop(self) -> None:
        for one in self._forwarders.values():
            one.connected_at = None
            if one.process is not None:
                _end_group(one.process.pid)
                one.process.wait()
                one.process = None
            self._remove_ours(one)
        self._remember()
        (self._folder / "secret").unlink(missing_ok=True)
        self._receiver.server_close()


def _end_group(pid: int) -> None:
    with contextlib.suppress(ProcessLookupError, PermissionError):
        os.killpg(pid, signal.SIGTERM)


@contextlib.contextmanager
def only_one(folder: Path) -> Generator[None]:
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / "lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as failure:
            raise SystemExit("the webhook program runs already; stop it first") from failure
        yield


def _is_forwarder(group: int, repo: str) -> bool:
    # why: the extension can outlive the gh that led the group
    shown = subprocess.run(
        ["ps", "-axo", "pgid=,command="], capture_output=True, text=True, errors="replace", check=False
    ).stdout
    return any(
        line.split(None, 1)[0] == str(group) and "webhook" in line and f"--repo={repo} " in line
        for line in shown.splitlines()
        if line.strip()
    )


def _stop(number: int, _frame: FrameType | None) -> None:
    signal.signal(number, signal.SIG_IGN)
    raise SystemExit(128 + number)


def main(argv: Sequence[str] | None = None, gh: GhCall = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Forward GitHub webhooks to a local event file; ends with its hooks.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--repo", action="append", dest="repos")
    parser.add_argument("--remove", action="store_true", help="Only remove webhooks that a killed run left behind.")
    args: Any = parser.parse_args(argv)
    with only_one(args.repo_root / STATE):
        return _forward(args, gh)


def _forward(args: Any, gh: GhCall) -> int:
    events = WebhookEvents(args.repo_root, args.repos or REPOS, gh)
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, _stop)
    reason = "an unexpected error"
    try:
        if args.remove:
            events.remove_left_over()
            reason = "done"
            return 0
        events.run()
    except (KeyboardInterrupt, SystemExit) as stop:
        reason = f"stopped from outside ({stop})"
        raise
    finally:
        events.stop()
        events.say(f"WEBHOOK EVENTS ENDED: {reason}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
