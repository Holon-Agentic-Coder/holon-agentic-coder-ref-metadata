from __future__ import annotations

import json
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import board_dependencies
import slow_flows

RULE_SINCE = datetime.fromisoformat("2026-12-26T13:56:54Z")
ORDERED_STOP = 143
PENDING_BASE = "CI still pending"
RUNS = Path(".subagent") / "flow_runs.jsonl"
DIAGNOSED = Path(".subagent") / "flow_stops_diagnosed.json"
HEADER = re.compile(r"===== (?:LAUNCH|RESUME) run_holon_flow.py pid=(\d+)")
ISSUE = re.compile(r"--issue[ =]'?(?:[\w.-]+/)?([\w.-]+#\d+)")
FLOW_STOP = re.compile(r"^\W*Flow stop\b")
BUG_CARD = re.compile(
    r"^\W*Bug card:[^\n]*?(?:github\.com/[\w.-]+/(?P<url_repo>[\w.-]+)/issues/(?P<url_number>\d+)"
    r"|\b(?P<repo>[\w.-]+)#(?P<number>\d+))",
    re.MULTILINE,
)


@dataclass(frozen=True)
class Stop:
    slug: str
    card: str
    ended: datetime
    exit_code: int

    @property
    def key(self) -> str:
        return f"{self.card or self.slug} {self.ended.isoformat()}"

    def mark(self) -> str:
        where = self.card or f"{self.slug} (no card in its log)"
        return f"{where}: stopped, not diagnosed ({self.slug}, exit {self.exit_code}, {self.ended:%Y-%m-%dT%H:%M:%SZ})"


def run_log(root: Path, slug: str, pid: str) -> tuple[str, str]:
    log = root / "todo" / f"flow-{slug}.log"
    text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
    headers = list(HEADER.finditer(text))
    mine = [index for index, header in enumerate(headers) if header[1] == pid]
    segment = ""
    if mine:
        end = headers[mine[-1] + 1].start() if mine[-1] + 1 < len(headers) else len(text)
        segment = text[headers[mine[-1]].start() : end]
    issue = ISSUE.search(segment) or ISSUE.search(text)
    return segment, issue[1] if issue else ""


def _stop_of(root: Path, row: dict[str, Any]) -> Stop | None:
    exit_code = row.get("exit_code")
    if exit_code in (0, None, ORDERED_STOP) or not row.get("end"):
        return None
    ended = datetime.fromisoformat(str(row["end"]))
    if ended <= RULE_SINCE:
        return None
    slug = str(row.get("slug") or "")
    segment, card = run_log(root, slug, str(row.get("pid")))
    return None if PENDING_BASE in segment else Stop(slug, card, ended, int(exit_code))


def latest_stops(root: Path) -> list[Stop]:
    ledger = root / RUNS
    if not ledger.is_file():
        return []
    lines = ledger.read_text(encoding="utf-8").splitlines()
    stops = (_stop_of(root, json.loads(line)) for line in lines if line.strip())
    latest: dict[str, Stop] = {}
    for stop in sorted((stop for stop in stops if stop), key=lambda stop: stop.ended):
        latest[stop.card or stop.slug] = stop
    return list(latest.values())


def _issue_exists(gh: slow_flows.GhRunner, link: re.Match[str]) -> bool:
    repository = link["url_repo"] or board_dependencies.ALIASES.get(link["repo"], link["repo"])
    full = f"{board_dependencies.OWNER}/{repository}"
    try:
        gh(["issue", "view", link["url_number"] or link["number"], "--repo", full, "--json", "number"])
    except RuntimeError:
        return False
    return True


def is_diagnosed(gh: slow_flows.GhRunner, stop: Stop) -> bool:
    if not stop.card:
        return False
    for comment in slow_flows.card_comments(gh, stop.card):
        body = comment.get("body") or ""
        if not FLOW_STOP.search(body) or datetime.fromisoformat(comment["createdAt"]) <= stop.ended:
            continue
        link = BUG_CARD.search(body)
        if link and _issue_exists(gh, link):
            return True
    return False


def undiagnosed(root: Path, gh: slow_flows.GhRunner) -> list[Stop]:
    cache = root / DIAGNOSED
    known: Sequence[str] = json.loads(cache.read_text(encoding="utf-8")) if cache.is_file() else []
    stops = latest_stops(root)
    found = [stop for stop in stops if stop.key not in known and not is_diagnosed(gh, stop)]
    done = [stop.key for stop in stops if stop not in found]
    if done:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(done), encoding="utf-8")
    return found
