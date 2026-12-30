#!/usr/bin/env python3
from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import subprocess
import sys
import time
from collections.abc import Callable, Generator, Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from http.client import HTTPException
from pathlib import Path
from typing import Any

import notify_ntfy
import project_cards
import stoppages
import stoppages_github as github
import timestamps
import wake_line
import wake_screen
from limit_reset import describe
from loaded_code import LoadedCode, keep_errors, loaded_files
from stoppages_flows import stamp
from wake_process import Process, Run, run_command

FOLDER = Path.home() / ".holon" / "limit-watch"
STATE, LOG, LOCK, OFF = "wake.json", "wake.log", "wake-loop.lock", "wake.off"
INTERVAL_SECONDS = 30
REPEAT = timedelta(minutes=5)
LET_ITS_HANDLER_ACT = timedelta(minutes=3)
GONE_FOR = timedelta(minutes=5)
SETTLE_SECONDS = 1.0
ALERT_TITLE = "Main conversation is gone"
ALERT_TEXT = "The main Claude Code conversation has ended, so nobody picks up stopped work. Please start it again."
HEADLESS_FLAGS = frozenset({"-p", "--print"})
CONVERSATION_PROGRAMS = frozenset({"claude", "claude.exe"})
PANE_FORMAT = "#{pane_tty} #{pane_dead} #{pane_in_mode} #{pane_synchronized}"
UNTOUCHED_PANE = ["0", "0", "0"]
# why: one unexpected answer of a tool must not end the loop, because nothing else would send the alert
CYCLE_FAILURES = (*github.FAILURES, HTTPException, LookupError, AttributeError)


@dataclass(frozen=True)
class Tools:
    run: Run = run_command
    gh: project_cards.GhRunner = github.read_github
    notify: Callable[..., bool] = notify_ntfy.notify
    now: Callable[[], datetime] = timestamps.utc_now
    sleep: Callable[[float], None] = time.sleep


def write_log(folder: Path, tools: Tools, text: str) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / LOG).open("a", encoding="utf-8") as log:
        log.write(f"{stamp(tools.now())} {text}\n")


@contextlib.contextmanager
def state_of(folder: Path) -> Generator[dict[str, Any]]:
    path = folder / STATE
    with github.locked(path):
        state = github.read_json(path, {})
        yield state
        github.write_json(path, state)


def process(tools: Tools, pid: int) -> Process | None:
    done = tools.run(["ps", "-p", str(pid), "-o", "lstart=,tty=,stat="])
    fields = done.stdout.split()
    if len(fields) < 7:
        if done.returncode == 0 or done.stderr.strip():
            raise RuntimeError(f"ps gave no usable answer for the conversation: exit {done.returncode}")
        return None
    status = fields[6]
    return None if status.startswith("Z") else Process(" ".join(fields[:5]), fields[5], "+" in status)


def is_alive(tools: Tools, conversation: Mapping[str, Any]) -> bool:
    found = process(tools, conversation["pid"])
    return found is not None and found.started == conversation["started"]


def is_same(one: Mapping[str, Any], other: Mapping[str, Any]) -> bool:
    return (one["pid"], one["started"]) == (other["pid"], other["started"])


def _claude_ancestor(tools: Tools, pid: int) -> tuple[int, list[str]] | None:
    table = tools.run(["ps", "-axo", "pid=,ppid=,command="]).stdout
    if stoppages.is_foreign_process(table, str(pid)):
        return None
    for found, command in stoppages.ancestors(table, str(pid)):
        words = command.split()
        if Path(words[0]).name in CONVERSATION_PROGRAMS:
            return int(found), words
    return None


def own_conversation(tools: Tools, environment: Mapping[str, str], pid: int) -> dict[str, Any] | None:
    found = _claude_ancestor(tools, pid)
    if found is None or environment.get("CLAUDE_CODE_ENTRYPOINT", "cli") != "cli" or HEADLESS_FLAGS & set(found[1]):
        return None
    claude = process(tools, found[0])
    if claude is None or claude.tty.startswith("?"):
        return None
    return {
        "pid": found[0],
        "started": claude.started,
        "pane": environment.get("TMUX_PANE", "") if environment.get("TMUX") else "",
        "socket": environment.get("TMUX", "").split(",")[0],
        "recorded_at": stamp(tools.now()),
    }


def record_start(
    folder: Path, tools: Tools, environment: Mapping[str, str], payload: Mapping[str, Any], pid: int
) -> bool:
    if not (Path(environment.get("CLAUDE_PROJECT_DIR", "")) / ".git").is_dir():
        return False
    conversation = own_conversation(tools, environment, pid)
    if conversation is None:
        return False
    with state_of(folder) as state:
        known = state.get("conversation")
        if known and not is_same(known, conversation) and is_alive(tools, known):
            write_log(folder, tools, "a second conversation started; the recorded one still lives and is kept")
            return True
        if not known or not is_same(known, conversation):
            state.pop("loss", None)
        if payload.get("source") == "compact":
            state.pop("error", None)
        state["conversation"] = conversation
    write_log(folder, tools, "the main conversation is recorded")
    return True


def silent_until(message: str, at: datetime) -> str:
    resume_at = describe(message, at)["resume_at"]
    return stamp(datetime.fromisoformat(str(resume_at))) if resume_at else ""


def record_failure(folder: Path, tools: Tools, payload: Mapping[str, Any], pid: int) -> None:
    found = _claude_ancestor(tools, pid)
    message = f"{payload.get('error_details') or ''}\n{payload.get('last_assistant_message') or ''}"
    with state_of(folder) as state:
        known = state.get("conversation")
        if not known or found is None or found[0] != known["pid"] or payload.get("agent_id"):
            return
        known_until = (state.get("error") or {}).get("until", "")
        # why: a later error without a reset time does not lift the limit before it
        until = silent_until(message, tools.now()) or (known_until if known_until > stamp(tools.now()) else "")
        state["error"] = {"at": stamp(tools.now()), "until": until}
    write_log(folder, tools, f"the conversation stopped with an error; silent until {until or 'no named reset'}")


def _tmux(tools: Tools, conversation: Mapping[str, Any], *arguments: str) -> str | None:
    done = tools.run(["tmux", "-S", conversation["socket"], *arguments])
    return done.stdout if done.returncode == 0 else None


def pane_problem(tools: Tools, conversation: Mapping[str, Any]) -> str:
    if not conversation["pane"]:
        return "the conversation is not under tmux"
    facts = (_tmux(tools, conversation, "display-message", "-p", "-t", conversation["pane"], PANE_FORMAT) or "").split()
    if len(facts) != 4:
        return "the pane is gone"
    claude = process(tools, conversation["pid"])
    if claude is None or claude.started != conversation["started"] or not facts[0].endswith(f"/{claude.tty}"):
        return "the pane runs something else"
    if not claude.foreground or facts[1:] != UNTOUCHED_PANE:
        return "the pane is not at the conversation (another program, copy mode or synchronised panes)"
    return ""


def _look(tools: Tools, conversation: Mapping[str, Any]) -> wake_screen.Screen:
    if problem := pane_problem(tools, conversation):
        return wake_screen.Screen(problem)
    shown = _tmux(tools, conversation, "capture-pane", "-p", "-e", "-t", conversation["pane"])
    return wake_screen.read_screen(shown.splitlines()) if shown is not None else wake_screen.Screen("the pane is gone")


def _send(tools: Tools, conversation: Mapping[str, Any], *keys: str) -> bool:
    return _tmux(tools, conversation, "send-keys", "-t", conversation["pane"], *keys) is not None


def type_line(folder: Path, tools: Tools, conversation: Mapping[str, Any], line: str) -> tuple[bool, str]:
    screen = _look(tools, conversation)
    if screen.problem == wake_screen.LIMIT_MENU:
        _send(tools, conversation, "Escape")
        tools.sleep(SETTLE_SECONDS)
        screen = _look(tools, conversation)
    if screen.problem:
        return False, f"nothing typed: {screen.problem}"
    last_typed = github.read_json(folder / STATE, {}).get("line", "")
    if screen.text and not wake_line.is_own_line(screen.text, last_typed):
        return False, "nothing typed: unsent text is in the input box"
    # why: an earlier line of ours can still be there without its Enter, and it may name other cards
    line = screen.text or line
    if not screen.text:
        with state_of(folder) as state:
            state["line"] = line
        _send(tools, conversation, "-l", "--", line)
        tools.sleep(SETTLE_SECONDS)
        screen = _look(tools, conversation)
    if screen.problem or not wake_screen.is_same_text(screen.text, line):
        return False, f"no Enter: {screen.problem or 'the input box does not hold exactly the line'}"
    if not _send(tools, conversation, "Enter"):
        return False, "no Enter: the pane is gone"
    return True, "typed the line"


def _due(state: Mapping[str, Any], name: str, now: datetime) -> bool:
    return not state.get(name) or now - datetime.fromisoformat(state[name]) >= REPEAT


def alert_loss(folder: Path, tools: Tools, conversation: Mapping[str, Any]) -> str:
    now = tools.now()
    with state_of(folder) as state:
        if not is_same(state["conversation"], conversation):
            return "a new conversation is recorded"
        loss = state.setdefault("loss", {"since": stamp(now)})
        if loss.get("alerted"):
            return "the conversation is gone; the alert was sent"
        if now - datetime.fromisoformat(loss["since"]) < GONE_FOR or not _due(loss, "tried", now):
            return "the conversation is gone; no alert is due yet"
        loss["tried"] = stamp(now)
    try:
        sent, why = tools.notify(ALERT_TITLE, ALERT_TEXT, priority="high"), "not sent"
    except CYCLE_FAILURES as failure:
        # why: the text of a network error can hold the address, and the topic is part of it
        sent, why = False, type(failure).__name__
    if not sent:
        return f"the conversation is gone; the alert failed ({why}) and is tried again"
    with state_of(folder) as state:
        if is_same(state["conversation"], conversation):
            state["loss"]["alerted"] = stamp(now)
    return "the conversation is gone; the alert is sent"


def _is_ripe(stop: stoppages.Stoppage, now: datetime) -> bool:
    if stop.wakes_at and now < datetime.fromisoformat(stop.wakes_at):
        return False
    # why: a merge is listed only after its two minutes for a handler
    if not stop.at or stop.kind == stoppages.MERGE_UNTAKEN:
        return True
    return now - datetime.fromisoformat(stop.at) >= LET_ITS_HANDLER_ACT


def wake(root: Path, folder: Path, tools: Tools, state: Mapping[str, Any]) -> str:
    now = tools.now()
    table = tools.run(["ps", "-axo", "pid=,ppid=,command="]).stdout
    untaken = stoppages.collect(root, tools.gh, table, now).stoppages
    named = wake_line.names_of(untaken)
    if not any(_is_ripe(stop, now) for stop in untaken):
        return f"nothing to type: {len(untaken)} new stoppage(s)" + (f": {named}" if named else "")
    until = (state.get("error") or {}).get("until")
    if until and now < datetime.fromisoformat(until):
        return f"nothing typed: the limit lasts until {until}"
    if not _due(state, "typed", now):
        return f"nothing typed: the line was typed less than 5 minutes ago; untaken: {named}"
    typed, decision = type_line(folder, tools, state["conversation"], wake_line.line_for(untaken))
    if typed:
        with state_of(folder) as fresh:
            fresh["typed"] = stamp(now)
    return f"{len(untaken)} untaken: {named}: {decision}"


def cycle(root: Path, folder: Path, tools: Tools) -> str:
    if (folder / OFF).exists():
        return f"switched off by {OFF}"
    state = github.read_json(folder / STATE, {})
    conversation = state.get("conversation")
    if not conversation:
        return "no main conversation is recorded"
    if not is_alive(tools, conversation):
        return alert_loss(folder, tools, conversation)
    if state.get("loss"):
        with state_of(folder) as fresh:
            fresh.pop("loss", None)
    return wake(root, folder, tools, state)


def _run_rounds(root: Path, folder: Path, tools: Tools, rounds: int | None, code: LoadedCode | None) -> None:
    while rounds is None or rounds > 0:
        try:
            decision = cycle(root, folder, tools)
        except CYCLE_FAILURES as failure:
            decision = f"this round failed: {type(failure).__name__}: {str(failure)[:200]}"
        write_log(folder, tools, decision)
        rounds = None if rounds is None else rounds - 1
        tools.sleep(INTERVAL_SECONDS)
        if code:
            code.renew(lambda text: write_log(folder, tools, text))


def loop(root: Path, folder: Path, tools: Tools, rounds: int | None = None, code: LoadedCode | None = None) -> int:
    folder.mkdir(parents=True, exist_ok=True)
    with (folder / LOCK).open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            return 0
        try:
            _run_rounds(root, folder, tools, rounds, code)
        except (Exception, SystemExit) as failure:
            # why: the loop has no terminal, so without this line it would end unseen
            write_log(folder, tools, f"the loop ends: {type(failure).__name__}: {str(failure)[:200]}")
            raise
    return 0


def loop_command() -> list[str]:
    return [sys.executable, str(Path(__file__).resolve()), "--loop"]


def detach(command: Sequence[str], root: Path) -> int:
    quiet = subprocess.DEVNULL
    return subprocess.Popen(command, cwd=root, stdin=quiet, stdout=quiet, stderr=quiet, start_new_session=True).pid


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wake the main conversation while stopped work has no handler.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--session-start", action="store_true", help="SessionStart hook: record it, start the loop.")
    mode.add_argument("--stop-failure", action="store_true", help="StopFailure hook: record a limit or API error.")
    mode.add_argument("--loop", action="store_true", help="Run the one loop of this machine.")
    parser.add_argument("--trial", action="store_true", help="With --loop: load everything, then end.")
    args = parser.parse_args(argv)
    root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[2])
    tools = Tools()
    if args.loop:
        code = LoadedCode(loaded_files(Path(__file__).resolve().parents[1]), loop_command())
        if args.trial:
            return 0
        keep_errors(FOLDER / LOG)
        return loop(root, FOLDER, tools, code=code)
    payload = json.loads(sys.stdin.read() or "{}")
    if args.stop_failure:
        record_failure(FOLDER, tools, payload, os.getppid())
    elif record_start(FOLDER, tools, os.environ, payload, os.getppid()):
        detach(loop_command(), root)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
