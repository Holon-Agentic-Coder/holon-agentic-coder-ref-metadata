from __future__ import annotations

import re
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import slow_flows

CATEGORIES = ("writing code", "writing fixes", "reviewers", "tests on this host", "waiting for CI", "stopped", "other")
RUN_ENDED = ("Refusing launch", "exited with non-zero", "Holon flow exited")
ACTIVITY_STARTS = (
    (re.compile(r"^Executing: docker run.*-review-loop-.*--resolve "), "writing fixes"),
    (re.compile(r"^Executing: docker run.*-review-loop-"), "reviewers"),
    (re.compile(r"step start: tests"), "tests on this host"),
    (re.compile(r"step start: preflight:base-ci|\[Review Loop\] Tracking.*CI check"), "waiting for CI"),
)
ACTIVITY_ENDS = re.compile(r"review-loop container exited|Test evidence for|step end: preflight:base-ci|CI wait")


class _Run:
    def __init__(self) -> None:
        self.up = False
        self.stage = ""
        self.activity = ""

    def category(self) -> str:
        if not self.up:
            return "stopped"
        if self.activity:
            return self.activity
        return "writing code" if self.stage == "EXECUTE" else "other"

    def read(self, line: str) -> None:
        if re.match(r"===== (?:LAUNCH|RESUME)", line):
            self.up, self.stage, self.activity = True, "", ""
        elif "Entering stage:" in line:
            self.up, self.stage, self.activity = True, line.split("Entering stage:")[1].split()[0], ""
        elif any(marker in line for marker in RUN_ENDED):
            self.up, self.activity = False, ""
        else:
            self._read_activity(line)

    def _read_activity(self, line: str) -> None:
        for pattern, name in ACTIVITY_STARTS:
            if pattern.search(line):
                self.activity = name
                return
        if ACTIVITY_ENDS.search(line):
            self.activity = ""


def time_spent(events: list[tuple[datetime, str]], started: datetime, now: datetime, live: bool) -> dict[str, float]:
    spent: defaultdict[str, float] = defaultdict(float)
    run = _Run()
    previous = started
    for moment, line in events:
        if moment > previous:
            spent[run.category()] += slow_flows.hours_between(previous, moment)
            previous = moment
        run.read(line)
    if now > previous:
        spent[run.category() if live else "stopped"] += slow_flows.hours_between(previous, now)
    return spent


def time_note(todo: Path, slug: str, now: datetime, live: bool) -> str:
    events = slow_flows.flow_events(todo, slug)
    started = slow_flows.first_start("\n".join(line for _, line in events), slug)
    if started is None:
        return ""
    spent = time_spent(events, started, now, live)
    parts = [f"{name} {spent[name]:.1f} h" for name in CATEGORIES if spent[name] >= 0.05]
    return f"time spent: {', '.join(parts)}" if parts else ""
