from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

REPO = "Holon-Agentic-Coder/holon-coherence"
PROGRAM = """#!%s -I
import json, os, pathlib, sys, time
home = pathlib.Path(%r)
args = sys.argv[1:]
with (home / "calls.log").open("a") as log:
    log.write(json.dumps(args) + "\\n")
def answer(name):
    path = home / name
    reply = json.loads(path.read_text())
    if isinstance(reply, list):
        left = reply[1:] if len(reply) > 1 else reply
        path.write_text(json.dumps(left))
        reply = reply[0]
    sys.stdout.write(reply["out"])
    sys.stderr.write(reply.get("err", ""))
    sys.exit(reply.get("code", 0))
if args[:2] == ["event", "listen"]:
    number = args[args.index("--resource") + 1].rsplit("/", 1)[1]
    refusal = home / ("refuse-" + number)
    if refusal.exists():
        print(refusal.read_text(), file=sys.stderr)
        sys.exit(1)
    (home / ("pid-" + number)).write_text(str(os.getpid()))
    fault = home / ("fault-" + number)
    if fault.exists() and fault.read_text() == "hang":
        print("Could not create the subscription, retrying", file=sys.stderr, flush=True)
        time.sleep(600)
    print("Listening for events.", file=sys.stderr, flush=True)
    if fault.exists() and fault.read_text() == "dies":
        sys.exit(1)
    if fault.exists() and fault.read_text() == "expires":
        print("Subscription expired, creating it again.", file=sys.stderr, flush=True)
        print("Could not create the subscription, retrying: HTTP 502", file=sys.stderr, flush=True)
    elif fault.exists():
        sys.stdout.buffer.write(b"\\xff\\xfe\\n")
        sys.stdout.flush()
    event = home / ("event-" + number)
    cut = home / ("cut-" + number)
    for _ in range(600):
        if cut.exists():
            cut.unlink()
            print("Event stream failed, reconnecting: unexpected EOF", file=sys.stderr, flush=True)
            print("Listening for events.", file=sys.stderr, flush=True)
        if event.exists():
            times = int(event.read_text())
            event.unlink()
            for _ in range(times):
                print(json.dumps({"type": "com.github.pull_request.state.changed.v1"}), flush=True)
        time.sleep(0.05)
    sys.exit(8)
if args[:2] == ["pr", "checks"]:
    answer("checks.json")
if args[:2] == ["pr", "view"]:
    answer("view.json")
if args[0] == "api" and "state=open" in args[1]:
    answer("open.json")
answer("pull-" + args[1].rsplit("/", 1)[1] + ".json")
"""


def reply(out: object, code: int = 0, err: str = "") -> dict[str, Any]:
    return {"out": out if isinstance(out, str) else json.dumps(out), "code": code, "err": err}


class FakeEventGh:
    def __init__(self, folder: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.home = folder / "fake-gh"
        self.home.mkdir()
        program = self.home / "gh"
        program.write_text(PROGRAM % (sys.executable, str(self.home)))
        program.chmod(0o755)
        monkeypatch.setenv("PATH", f"{self.home}{os.pathsep}{os.environ['PATH']}")
        self.opens()

    def answers(self, name: str, *replies: dict[str, Any]) -> None:
        (self.home / name).write_text(json.dumps(list(replies)))

    def opens(self, *numbers: int) -> None:
        self.answers("open.json", reply([{"number": number} for number in numbers]))

    def pull(
        self, number: int, merged_at: str | None = None, state: str = "open", base: str = "main"
    ) -> dict[str, Any]:
        return reply(
            {
                "number": number,
                "state": "closed" if merged_at else state,
                "merged_at": merged_at,
                "merge_commit_sha": f"sha{number}" if merged_at else None,
                "base": {"ref": base},
                "head": {"ref": f"I-{number}-demo/_"},
                "title": f"PR {number}",
            }
        )

    def is_pull(self, number: int, *states: dict[str, Any]) -> None:
        self.answers(f"pull-{number}.json", *states)

    def event(self, number: int, times: int = 1) -> None:
        (self.home / f"event-{number}").write_text(str(times))

    def cut(self, number: int) -> None:
        (self.home / f"cut-{number}").touch()

    def refuse(self, number: int, text: str = "subscription limit reached") -> None:
        (self.home / f"refuse-{number}").write_text(text)

    def fault(self, number: int, kind: str) -> None:
        (self.home / f"fault-{number}").write_text(kind)

    def calls(self, *start: str) -> list[list[str]]:
        path = self.home / "calls.log"
        found = [json.loads(line) for line in path.read_text().splitlines()] if path.exists() else []
        return [args for args in found if args[: len(start)] == list(start)]


@pytest.fixture
def event_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> FakeEventGh:
    return FakeEventGh(tmp_path, monkeypatch)
