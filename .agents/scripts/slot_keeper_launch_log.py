from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Protocol

LAUNCH_LOG_NAME = "launch-log.jsonl"
DECISIONS = ("launched", "refused", "waiting")
REFUSAL_PREFIXES = ("check:", "fulfilled:")


class PickedEntry(Protocol):
    @property
    def issue(self) -> str:
        raise NotImplementedError

    @property
    def intent_path(self) -> str:
        raise NotImplementedError


@dataclass(frozen=True)
class LaunchPick:
    issue: str
    intent_path: str
    decision: str
    blocker: str | None
    timestamp: str


def launch_log_path(root: Path) -> Path:
    return root / ".subagent" / LAUNCH_LOG_NAME


def decision_for_hold(reason: str) -> str:
    return "refused" if reason.startswith(REFUSAL_PREFIXES) else "waiting"


def append_picks(path: Path, picks: Iterable[LaunchPick]) -> None:
    rows = [json.dumps(asdict(pick), sort_keys=True) for pick in picks]
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as log:
        log.write("\n".join(rows) + "\n")


def read_picks(path: Path) -> list[LaunchPick]:
    if not path.exists():
        return []
    picks: list[LaunchPick] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            row = json.loads(line)
            picks.append(
                LaunchPick(
                    issue=str(row["issue"]),
                    intent_path=str(row["intent_path"]),
                    decision=str(row["decision"]),
                    blocker=row.get("blocker"),
                    timestamp=str(row["timestamp"]),
                )
            )
        except (ValueError, KeyError, TypeError):
            continue
    return picks


def latest_by_issue(picks: Iterable[LaunchPick]) -> dict[str, LaunchPick]:
    return {pick.issue: pick for pick in picks}


def last_refusal_by_issue(picks: Iterable[LaunchPick]) -> dict[str, LaunchPick]:
    return {pick.issue: pick for pick in picks if pick.decision == "refused"}


class PickRecording:
    timestamp: str
    launched: list[str]
    held: list[tuple[str, str]]
    dropped: list[tuple[str, str]]
    picks: list[LaunchPick]

    def record(self, entry: PickedEntry, decision: str, blocker: str | None) -> None:
        self.picks.append(LaunchPick(entry.issue, entry.intent_path, decision, blocker, self.timestamp))

    def drop(self, entry: PickedEntry, reason: str) -> None:
        self.dropped.append((entry.issue, reason))
        self.record(entry, "refused", reason)

    def hold(self, entry: PickedEntry, reason: str) -> None:
        self.held.append((entry.issue, reason))
        self.record(entry, decision_for_hold(reason), reason)

    def launch(self, entry: PickedEntry) -> None:
        self.launched.append(entry.issue)
        self.record(entry, "launched", None)
