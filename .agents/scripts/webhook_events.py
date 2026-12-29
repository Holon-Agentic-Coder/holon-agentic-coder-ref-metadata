from __future__ import annotations

import argparse
import json
import os
import queue
import secrets
import signal
import subprocess
import sys
import threading
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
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
PULL_CHANGES = ("opened", "reopened", "closed")
STATE = Path(".subagent") / "webhooks"
ANNOUNCEMENTS = Path(".subagent") / "pull-announcements"
FIRST_RETRY_SECONDS = 5.0
LAST_RETRY_SECONDS = 900.0
FAILURES = (RuntimeError, ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError)

GhCall = Callable[[Sequence[str]], str]


@dataclass
class Forwarder:
    repo: str
    process: subprocess.Popen[str] | None = None
    hook: int | None = None
    was_connected: bool = False
    retry: float = FIRST_RETRY_SECONDS
    start_at: float = field(default=0.0)


class WebhookEvents:
    def __init__(self, root: Path, repos: Sequence[str], gh: GhCall) -> None:
        self._folder = root / STATE
        self._announcements = root / ANNOUNCEMENTS
        self._gh = gh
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

    def _hooks(self, repo: str) -> dict[int, bool]:
        listed = json.loads(self._gh(["api", f"repos/{repo}/hooks?per_page=100"]))
        return {hook["id"]: hook["active"] for hook in listed if hook["name"] == "cli"}

    def _remember(self) -> None:
        kept = [
            {"repo": one.repo, "hook": one.hook, "pid": one.process.pid if one.process else None}
            for one in self._forwarders.values()
            if one.hook is not None or one.process is not None
        ]
        (self._folder / "hooks.json").write_text(json.dumps(kept, indent=2) + "\n", encoding="utf-8")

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
        path = self._folder / "hooks.json"
        for kept in json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []:
            if kept["pid"] and _is_forwarder(kept["pid"], kept["repo"]):
                os.kill(kept["pid"], signal.SIGTERM)
            if kept["hook"] is not None:
                self._remove_hook(kept["repo"], kept["hook"])

    def _start(self, one: Forwarder) -> None:
        one.was_connected = False
        try:
            before = set(self._hooks(one.repo))
            command = ["gh", "webhook", "forward", f"--repo={one.repo}", f"--events={EVENTS}"]
            # why: the extension takes the secret only as an argument, so it is made anew at every start of this program
            command += [f"--url={self._receiver.url}", f"--secret={self._receiver.secret}"]
            one.process = subprocess.Popen(
                command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
            )
        except FAILURES as failure:
            self._signals.put((one.repo, "ended", redact(str(failure))))
            return
        threading.Thread(target=self._follow, args=(one.repo, one.process, before), daemon=True).start()

    def _follow(self, repo: str, process: subprocess.Popen[str], before: set[int]) -> None:
        last = ""
        for line in process.stdout or ():
            if line.startswith(CONNECTED):
                self._signals.put((repo, "connected", json.dumps(sorted(before))))
            elif line.strip() and not line.startswith(("Usage", " ", "Flags")):
                last = last or line.strip()[:200].replace(self._receiver.secret, "***")
        self._signals.put((repo, "ended", redact(f"exit code {process.wait()}: {last or 'no message'}")))

    def _connected(self, one: Forwarder, before: set[int]) -> None:
        if one.hook is not None:
            self._remove_hook(one.repo, one.hook)
        for _ in range(10):
            new = {hook: active for hook, active in self._hooks(one.repo).items() if hook not in before}
            if any(new.values()):
                one.hook = next(hook for hook, active in new.items() if active)
                break
            time.sleep(1)
        else:
            raise RuntimeError("its webhook did not become active")
        one.was_connected, one.retry = True, FIRST_RETRY_SECONDS
        self._remember()
        self.say(f"{one.repo}: webhook {one.hook} for {EVENTS} is active")
        self.deliver({"repo": one.repo, "event": "connected", "action": "", "number": None, "commit": None})

    def _ended(self, one: Forwarder, why: str) -> None:
        wait = 0.0 if one.was_connected else one.retry
        one.retry = FIRST_RETRY_SECONDS if one.was_connected else min(one.retry * 2, LAST_RETRY_SECONDS)
        self.say(f"{one.repo}: the forwarder ended ({why}); it starts again in {wait:.0f} s")
        if one.hook is not None and self._remove_hook(one.repo, one.hook):
            one.hook = None
        was_connected, one.was_connected = one.was_connected, False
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
            self._connected(one, set(json.loads(detail)))
        except FAILURES as failure:
            self.say(redact(f"ERROR: {repo}: {failure}; its forwarder is stopped"))
            if one.process is not None:
                one.process.terminate()

    def run(self) -> None:
        (self._folder / PROGRAM).write_text(f"{os.getpid()}\n", encoding="utf-8")
        threading.Thread(target=self._receiver.serve_forever, daemon=True).start()
        self.remove_left_over()
        while True:
            for one in self._forwarders.values():
                if one.process is None and time.monotonic() >= one.start_at:
                    one.start_at = float("inf")
                    self._start(one)
            next_start = min(one.start_at for one in self._forwarders.values())
            try:
                left = max(0.0, next_start - time.monotonic())
                self._handle(*self._signals.get(timeout=left if left != float("inf") else None))
            except queue.Empty:
                continue

    def stop(self) -> None:
        for one in self._forwarders.values():
            if one.process is not None:
                one.process.terminate()
                one.process.wait()
                one.process = None
            if one.hook is not None and self._remove_hook(one.repo, one.hook):
                one.hook = None
        self._remember()
        (self._folder / "secret").unlink(missing_ok=True)
        self._receiver.server_close()


def _is_forwarder(pid: int, repo: str) -> bool:
    shown = subprocess.run(["ps", "-o", "command=", "-p", str(pid)], capture_output=True, text=True, check=False)
    return "webhook forward" in shown.stdout and repo in shown.stdout


def _stop(number: int, _frame: FrameType | None) -> None:
    signal.signal(number, signal.SIG_IGN)
    raise SystemExit(128 + number)


def main(argv: Sequence[str] | None = None, gh: GhCall = project_cards.run_gh) -> int:
    parser = argparse.ArgumentParser(description="Forward GitHub webhooks to a local event file; ends with its hooks.")
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--repo", action="append", dest="repos")
    parser.add_argument("--remove", action="store_true", help="Only remove webhooks that a killed run left behind.")
    args: Any = parser.parse_args(argv)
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
