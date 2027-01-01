import fcntl
import json
import os
import re
import subprocess
import sys
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import engine_in_use
import launch_readiness
import launch_readiness_gates
import pytest
import stoppages
import stoppages_flows
import stoppages_github
import timestamps

NOW = datetime(2026, 12, 29, 12, 0, tzinfo=UTC)
HAC = "holon-agentic-coder"
CARD = f"{HAC}#1"
WRAPPER = "python3 .agents/skills/holon_flow/scripts/run_holon_flow.py todo/i.json"


def at(minutes_ago: float) -> str:
    return (NOW - timedelta(minutes=minutes_ago)).strftime("%Y-%m-%dT%H:%M:%SZ")


class Harness:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.state_dir = root / ".subagent"
        self.now = NOW
        self.cards: dict[str, dict[str, Any]] = {}
        self.facts: dict[str, dict[str, Any]] = {}
        self.processes = ["1 0 /sbin/launchd"]
        self.board_reads = 0
        self.quota_reset = ""
        self.board_fails = False
        (root / "todo").mkdir()
        (self.state_dir / "flows").mkdir(parents=True)
        self.merge_watcher_polled(1)

    def merge_watcher_polled(self, minutes_ago: float) -> None:
        state = {"last_polled_at": at(minutes_ago), "repos": {}}
        (self.state_dir / "merge_queue_watcher_state.json").write_text(json.dumps(state))

    def card(self, ref: str = CARD, column: str = "In progress", body: str = "", **blocked_by: str) -> None:
        self.cards[ref] = {"column": column, "body": body, "blocked_by": blocked_by}

    def fact(self, ref: str, state: str = "OPEN", closed: float = 0, comments: Sequence[str] = (), **more: Any) -> None:
        nodes = [{"body": text, "createdAt": at(0)} for text in comments]
        self.facts[ref] = {
            "state": state,
            "closedAt": at(closed) if state != "OPEN" else None,
            "comments": {"nodes": nodes},
        } | more

    def flow(
        self,
        slug: str = "demo",
        card: str = CARD,
        pid: int = 4242,
        log: Sequence[str] = ("INFO: Entering stage: EXECUTE",),
        quiet: float = 5,
        live: bool = False,
        row: dict[str, Any] | None = None,
        parent: int = 1,
        runtime: str = "claude-code",
    ) -> None:
        path = self.root / "todo" / f"flow-{slug}.log"
        header = f"[{at(quiet + 60)}] ===== LAUNCH run_holon_flow.py pid={pid} w --issue '{card}' ====="
        path.write_text("\n".join([header, *(f"[{at(quiet)}] {line}" for line in log)]) + "\n")
        moment = (self.now - timedelta(minutes=quiet)).timestamp()
        os.utime(path, (moment, moment))
        if live:
            self.processes.append(f"{pid} {parent} {WRAPPER}")
            claim = {"slug": slug, "issue": card, "pid": pid, "runtime": runtime, "session": f"ppid:{parent}"}
            (self.state_dir / "flows" / f"{slug}.json").write_text(json.dumps(claim))
        if row is not None:
            full = {"slug": slug, "pid": pid, "end": at(quiet), "exit_code": 1, "status": "failed"}
            with (self.state_dir / "flow_runs.jsonl").open("a") as ledger:
                ledger.write(json.dumps({**full, "reached_stage": True, **row}) + "\n")

    def gh(self, args: Sequence[str]) -> str:
        query = args[3]
        assert args[:2] == ["api", "graphql"] and "mutation" not in query
        if query == f"query={stoppages_github.QUOTA_QUERY}":
            quota = {"remaining": 0 if self.quota_reset else 4000, "resetAt": self.quota_reset or at(-60)}
            return json.dumps({"data": {"rateLimit": quota}})
        if "items(first" in query:
            return self._board()
        found = re.findall(r'(r\d+): repository\([^)]*name: "([^"]+)"\) { issueOrPullRequest\(number: (\d+)', query)
        missing = [number for _, name, number in found if f"{name}#{number}" not in self.facts]
        if missing:
            raise RuntimeError("\n".join(f"Could not resolve to an issue with the number of {one}." for one in missing))
        return json.dumps(
            {"data": {alias: {"issueOrPullRequest": self.facts[f"{name}#{number}"]} for alias, name, number in found}}
        )

    def _board(self) -> str:
        self.board_reads += 1
        if self.board_fails and not self.quota_reset:
            raise RuntimeError("HTTP 502")
        if self.board_fails:
            raise RuntimeError("API rate limit exceeded")
        nodes = []
        for ref, card in self.cards.items():
            name, number = ref.split("#")
            blockers = [
                {"number": int(key[1:]), "state": state, "closedAt": at(20), "repository": {"name": HAC}}
                for key, state in card["blocked_by"].items()
            ]
            content = {"number": int(number), "title": "a title", "body": card["body"], "repository": {"name": name}}
            status = {"name": card["column"], "updatedAt": at(600)}
            nodes.append({"status": status, "content": content | {"blockedBy": {"nodes": blockers}}})
        page = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes}
        return json.dumps({"data": {"node": {"items": page}}})

    def listing(self) -> stoppages.Listing:
        return stoppages.collect(self.root, self.gh, "\n".join(self.processes), self.now)

    def stopped(self) -> dict[str, str]:
        return {stop.card: stop.kind for stop in self.listing().stoppages}


@pytest.fixture
def harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Harness:
    made = Harness(tmp_path)
    monkeypatch.setattr(timestamps, "utc_now", lambda: made.now)
    monkeypatch.setenv("HOLON_BASE_CI_PENDING_SECONDS", "2700")
    return made


def test_the_command_lists_a_flow_that_ended_with_an_error_with_card_kind_and_time(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    harness.card()
    harness.flow(row={})
    monkeypatch.setattr(stoppages, "process_table", lambda: "\n".join(harness.processes))
    assert stoppages.main(["--repo-root", str(harness.root), "--once", "--json"], gh=harness.gh) == 0
    (stop,) = json.loads(capsys.readouterr().out)["stoppages"]
    assert (stop["card"], stop["kind"], stop["at"]) == (CARD, "error", at(5))


def test_a_card_with_no_flow_at_all_is_listed_and_a_live_one_is_not(harness: Harness) -> None:
    harness.card()
    harness.card(f"{HAC}#2")
    harness.flow(card=f"{HAC}#2", live=True)
    assert harness.stopped() == {CARD: "no-flow"}


def test_a_resumed_live_flow_is_no_stoppage_whatever_its_stop_comment_says(harness: Harness) -> None:
    harness.card()
    harness.flow(pid=1111, row={}, quiet=50)
    harness.fact(CARD, comments=["Flow stop\n\nBug card: none, see the log"])
    harness.flow(pid=4242, live=True)
    assert harness.stopped() == {}


def test_an_ended_flow_older_than_the_log_reader_keeps_its_kind(harness: Harness) -> None:
    harness.now = NOW + timedelta(days=4)
    harness.merge_watcher_polled(-4 * 24 * 60)
    harness.card()
    harness.flow(row={"exit_code": 0, "status": "completed", "end": at(5)}, quiet=5)
    old = NOW.timestamp()
    os.utime(harness.root / "todo" / "flow-demo.log", (old, old))
    assert harness.stopped() == {}


HAC_2185_BODY = """## Blocked

Update 2026-12-27T08:50:29Z: PR hac#2223 merged (e6ecf9a8f), so its 6 files no longer block; a test merge of PR hac#2194
with that main is clean. Still held: ~~7 files by hac#2088 (PR hac#2112)~~ Cleared 2026-12-29T06:02:57Z: PR #2112
merged as 232b9e1c, and hac#2167. Merge order left: PR hac#2213, the small test change, then PR hac#2194.

Blocked since 2026-12-27T03:48:05Z. Blocker: the launch overlap check (hac#870): PR hac#2223 (6 files), ~~hac#2088
(3 files)~~ Cleared 2026-12-29T06:02:57Z: PR #2112 merged as 232b9e1c, hac#2167 (2 files); no test merge shows a
conflict. Unblocks: the maintainer's yes to one start with --allow-overlap; else the merges. Waits for: the maintainer's
answer on the overlap; else the merge of PR #2223 and ~~hac#2088~~ Cleared 2026-12-29T06:02:57Z: PR #2112 merged.

~~Blocked since 2026-12-26T13:47:04Z. Blocker: hac#2128 (PR hac#2177). Unblocks: merge or close of PR hac#2177, or a
maintainer yes to one start with --allow-overlap.~~ Cleared 2026-12-26T13:58:20Z: the maintainer allowed one start with
--allow-overlap for that file only; hac#2185 is running again.

Nothing open since 2026-12-26T08:24:24Z.

## Acceptance
"""


@pytest.mark.parametrize("column", ["In progress", "Blocked"])
def test_a_card_whose_blockers_are_all_merged_is_a_stoppage(harness: Harness, column: str) -> None:
    harness.card(f"{HAC}#2185", column, HAC_2185_BODY)
    harness.flow(card=f"{HAC}#2185", row={"exit_code": 2, "status": "parked_quota", "reached_stage": False}, quiet=600)
    harness.fact(f"{HAC}#870")
    harness.fact(f"{HAC}#2167", "CLOSED", closed=800)
    harness.fact(f"{HAC}#2112", "MERGED", closed=700)
    harness.fact(f"{HAC}#2223")
    assert harness.stopped() == {}
    assert [stop.kind for stop in harness.listing().waiting] == ["open"]
    harness.fact(f"{HAC}#2223", "MERGED", closed=30)
    harness.now += timedelta(minutes=5)
    harness.merge_watcher_polled(0)
    (stop,) = harness.listing().stoppages
    assert (stop.kind, stop.at) == ("unblocked", at(30))


def test_the_blocked_by_relation_of_github_counts_like_the_text(harness: Harness) -> None:
    harness.card(column="Blocked", n7="OPEN")
    harness.card(f"{HAC}#2", column="Blocked", n7="CLOSED")
    assert harness.stopped() == {f"{HAC}#2": "unblocked"}


def test_a_card_held_by_a_maintainer_decision_is_listed_apart_and_wakes_nobody(harness: Harness) -> None:
    body = "## Blocked\n\nWaits for the maintainer's decision on the budget.\n"
    harness.card(column="Blocked", body=body, n7="CLOSED")
    listing = harness.listing()
    assert listing.stoppages == []
    assert [(stop.card, stop.kind) for stop in listing.held] == [(CARD, "held")]


def test_a_dated_mention_of_the_maintainer_holds_nothing_and_a_nameless_block_is_a_stoppage(harness: Harness) -> None:
    harness.card(column="Blocked", body="## Blocked\n\nKept in the Blocked column (maintainer, 2026-12-23).\n")
    assert harness.stopped() == {CARD: "blocked"}


def test_a_blocker_number_that_does_not_exist_neither_blocks_nor_breaks_the_board(harness: Harness) -> None:
    harness.card(column="Blocked", body="## Blocked\n\nBlocked by hac#999999 and hac#7.\n")
    harness.fact(f"{HAC}#7", "CLOSED", closed=40)
    assert harness.stopped() == {CARD: "unblocked"}


def test_the_own_pull_request_of_a_card_is_not_its_blocker(harness: Harness) -> None:
    harness.card(column="Blocked", body="## Blocked\n\nBlocker: hac#7, the check fails on pull request #8.\n")
    harness.flow(row={"pr_url": f"https://github.com/Holon-Agentic-Coder/{HAC}/pull/8"})
    harness.fact(f"{HAC}#7", "CLOSED", closed=40)
    harness.fact(f"{HAC}#8")
    assert harness.stopped() == {CARD: "unblocked"}


LIMIT_WAIT = f"Usage limit: claude-agent is out of quota; waiting 5400s until {at(-30)} (HOLON_LIMIT_WAIT_MAX_SECONDS)"
STAGE = "INFO: Entering stage: EXECUTE"


def test_a_live_launcher_waiting_for_a_named_reset_is_no_stoppage_and_a_dead_one_is(harness: Harness) -> None:
    harness.card()
    harness.flow(log=(STAGE, LIMIT_WAIT), quiet=60, live=True)
    assert harness.stopped() == {}
    harness.processes.pop()
    assert harness.stopped() == {CARD: "killed"}


def test_a_credit_stop_with_no_reset_is_listed(harness: Harness) -> None:
    harness.card()
    harness.flow(row={"exit_code": 1, "status": "parked_quota"})
    assert harness.stopped() == {CARD: "limit"}


def test_a_live_flow_without_a_log_line_for_thirty_minutes_is_hung(harness: Harness) -> None:
    harness.card()
    harness.flow(live=True, quiet=29)
    assert harness.stopped() == {}
    harness.flow(live=True, quiet=31)
    (stop,) = harness.listing().stoppages
    assert (stop.kind, stop.at) == ("hung", at(31))


@pytest.mark.parametrize(
    "last_line",
    [
        "Base CI: Holon-Agentic-Coder/x main `e12190d8` CI is pending; waiting up to 2693 s more for a green main.",
        "Base CI gate: base main e1 is failed; waiting for the base to turn green, at most 3600 s more (X).",
        "Waiting for overlapping pull request(s) #5 to merge or close; polling every 60 s.",
        "INFO: Overlapping pull request #5 is still open.",
    ],
)
def test_a_logged_wait_for_the_base_or_an_overlap_is_not_hung(harness: Harness, last_line: str) -> None:
    harness.card()
    harness.flow(log=(STAGE, last_line), live=True, quiet=40)
    assert harness.stopped() == {}


def test_a_wait_that_is_long_over_is_hung(harness: Harness) -> None:
    harness.card()
    harness.flow(log=(STAGE, "[Review Loop] waiting up to 180s for CI checks to register."), live=True, quiet=40)
    assert harness.stopped() == {CARD: "hung"}


def test_a_silent_coding_stage_that_writes_files_is_not_hung(harness: Harness) -> None:
    harness.card()
    harness.flow(live=True, quiet=120)
    written = harness.root / "apps" / HAC / "flow-demo" / "apps" / "module.py"
    written.parent.mkdir(parents=True)
    written.write_text("code")
    for minutes, expected in ((20, {}), (31, {CARD: "hung"})):
        moment = (NOW - timedelta(minutes=minutes)).timestamp()
        os.utime(written, (moment, moment))
        assert harness.stopped() == expected


def test_a_wrapper_waiting_for_the_ci_of_main_is_no_stoppage_and_another_stuck_step_is(harness: Harness) -> None:
    harness.card()
    harness.flow(log=("INFO: step start: preflight:base-ci",), live=True, quiet=20)
    assert harness.stopped() == {}
    harness.flow(log=("INFO: step start: preflight:quota",), live=True, quiet=20)
    assert harness.stopped() == {CARD: "hung"}


def test_a_stop_by_signal_needs_a_named_orderer(harness: Harness) -> None:
    harness.card()
    harness.flow(row={"exit_code": 143, "halt_kind": "signal"})
    harness.fact(CARD, comments=["Flow stop\n\nIt was stopped."])
    assert harness.stopped() == {CARD: "killed"}
    harness.fact(CARD, comments=["Flow stop\n\nOrdered by: maintainer"])
    harness.now += timedelta(minutes=5)
    harness.merge_watcher_polled(0)
    assert harness.stopped() == {}


def test_a_flow_killed_without_an_end_record_is_a_stoppage(harness: Harness) -> None:
    harness.card()
    harness.flow(pid=1111, row={}, quiet=300)
    harness.flow(pid=4242)
    assert harness.stopped() == {CARD: "killed"}


def test_a_launch_refused_before_the_first_stage_is_a_stoppage(harness: Harness) -> None:
    harness.card()
    harness.flow(log=("❌ Refusing launch: overlap",), row={"exit_code": 2, "reached_stage": False})
    (stop,) = harness.listing().stoppages
    assert stop.kind == "refused"
    assert "Refusing launch: overlap" in stop.detail


def test_a_merge_watcher_past_its_age_is_a_stoppage(harness: Harness) -> None:
    harness.merge_watcher_polled(9)
    assert harness.stopped() == {}
    harness.merge_watcher_polled(11)
    assert harness.stopped() == {stoppages.MERGE_WATCHER: "merge-watcher"}


PULL = {"pr_url": f"https://github.com/Holon-Agentic-Coder/{HAC}/pull/8"}
HEAD = "036685cc687ce92b314d6e17be46c342e502c1ae"
HOLD = f"**Hold cleared: do not merge yet** at head {HEAD}. The independent acceptance check is still open"


def test_a_merge_nobody_took_for_two_minutes_is_a_stoppage_without_asking_github(harness: Harness) -> None:
    harness.listing()
    entry = {"merged_at": at(3), "commit": "sha"}
    late, fresh = {**entry, "at": at(2)}, {**entry, "at": at(1.5)}
    path = harness.state_dir / "merges_to_handle.json"
    queue = {"waiting": {f"o/{HAC}#7": late, f"o/{HAC}#8": fresh}, "taken": {}, "done": {f"o/{HAC}#6": late}}
    path.write_text(json.dumps(queue))
    reads = harness.board_reads
    assert harness.stopped() == {f"{HAC}#7": stoppages.MERGE_UNTAKEN}
    assert harness.board_reads == reads
    path.write_text("{")
    assert harness.stopped() == {stoppages.MERGE_UNTAKEN: stoppages.MERGE_UNTAKEN}


def test_the_program_starts_without_the_packages_of_the_project() -> None:
    program = Path(stoppages.__file__)
    done = subprocess.run([sys.executable, "-S", str(program), "--help"], capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr


def test_a_postponed_merge_is_a_stoppage_only_when_no_flow_lives(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    answers = {"ps": "50 holon flow a.json\n", "docker": ""}
    monkeypatch.setattr(engine_in_use, "_output", lambda command: answers[command[0]])
    monkeypatch.setattr(Path, "home", lambda: harness.root)
    entry = {"at": at(300), "by": "a", "taken_at": at(299), "postponed_at": at(290)}
    queue: dict[str, Any] = {"waiting": {}, "taken": {f"o/{HAC}#7": entry}, "done": {}}
    path = harness.state_dir / "merges_to_handle.json"
    path.write_text(json.dumps(queue))
    assert harness.stopped() == {}
    answers |= {"ps": f"60 {WRAPPER}\n", "docker": "left-behind run1\n"}
    (harness.state_dir / "runs").mkdir()
    (harness.state_dir / "runs/run-a.json").write_text(json.dumps({"pid": 2**22 + 1, "run_id": "run1"}))
    assert harness.stopped() == {f"{HAC}#7": stoppages.MERGE_UNTAKEN}
    answers["docker"] = "unknown run3\n"
    assert harness.stopped() == {f"{HAC}#7": stoppages.MERGE_UNTAKEN}
    (harness.state_dir / "runs/run-b.json").write_text(json.dumps({"pid": os.getpid(), "run_id": "run2"}))
    answers["docker"] = "running run2\n"
    assert harness.stopped() == {}
    answers["docker"] = ""
    for damaged in ("{", "[]", json.dumps({"slug": "s", "pid": 2**22 + 1, "host": "elsewhere"})):
        (harness.state_dir / "flows/s.json").write_text(damaged)
        assert harness.stopped() == {f"{HAC}#7": stoppages.MERGE_UNTAKEN}
    (harness.state_dir / "flows/s.json").unlink()
    entry["postponed_at"] = "soon"
    path.write_text(json.dumps(queue))
    assert "damaged entry" in harness.listing().stoppages[0].detail


@pytest.mark.parametrize("entry", [{}, {"at": None}, {"at": "2026-12-29T10:00:00"}, {"at": "soon"}, "text", None, 5])
@pytest.mark.parametrize("place", ["waiting", "taken"])
def test_a_damaged_merge_entry_is_shown_as_damaged_beside_the_others(harness: Harness, place: str, entry: Any) -> None:
    damaged = {"taken_at": entry["at"]} if place == "taken" and isinstance(entry, dict) and entry else entry
    queue: dict[str, dict[str, Any]] = {"waiting": {f"o/{HAC}#7": {"at": at(5)}}, "taken": {}, "done": {}}
    queue[place][f"o/{HAC}#8"] = damaged
    (harness.state_dir / "merges_to_handle.json").write_text(json.dumps(queue))
    found = {stop.card: stop for stop in harness.listing().stoppages}
    assert set(found) == {f"{HAC}#7", f"{HAC}#8"}
    assert "damaged entry" in found[f"{HAC}#8"].detail


def test_a_finished_flow_waits_for_its_checker_and_then_for_its_merge(harness: Harness) -> None:
    harness.card()
    harness.flow(row={"exit_code": 0, "status": "awaiting_independent_check", **PULL})
    harness.fact(f"{HAC}#8", comments=[HOLD], headRefOid=HEAD)
    assert harness.stopped() == {CARD: "independent-check"}
    assert stoppages.take(harness.root, CARD, "checker", harness.now) == ""
    assert harness.stopped() == {}
    harness.now += timedelta(minutes=31)
    harness.merge_watcher_polled(-31)
    assert harness.stopped() == {CARD: "independent-check"}
    harness.fact(f"{HAC}#8", comments=[f"Ready to merge: head {HEAD} is independently verified."], headRefOid="f" * 40)
    harness.now += timedelta(minutes=5)
    assert harness.stopped() == {CARD: "independent-check"}
    harness.fact(f"{HAC}#8", comments=[f"Ready to merge: head {HEAD} is independently verified."], headRefOid=HEAD)
    harness.now += timedelta(minutes=5)
    assert harness.stopped() == {}


def test_a_refused_start_of_a_merged_card_is_listed_apart_until_it_is_diagnosed(harness: Harness) -> None:
    slugs = {2161: "a", 2166: "b", 2128: "c", 2169: "d"}
    merged: Any = {"closedByPullRequestsReferences": {"nodes": [{"merged": True}]}}
    for number, slug in slugs.items():
        end = {"end": "2026-12-27T15:18:06Z", "exit_code": 2, "reached_stage": False}
        harness.flow(slug, f"{HAC}#{number}", pid=number, log=("❌ Refused",), row=end)
        harness.fact(f"{HAC}#{number}", "CLOSED", closed=4000, **merged)
    listing = harness.listing()
    assert listing.stoppages == []
    assert {stop.card for stop in listing.faulty_starts} == {f"{HAC}#{number}" for number in slugs}
    harness.fact(f"{HAC}#2161", "CLOSED", closed=4000, comments=["Flow stop\n\nCause: meta#612"], **merged)
    harness.now += timedelta(minutes=5)
    assert {stop.card for stop in harness.listing().faulty_starts} == {f"{HAC}#{n}" for n in (2166, 2128, 2169)}


def test_a_refused_start_of_a_card_closed_without_a_merge_is_not_listed(harness: Harness) -> None:
    harness.flow(row={"exit_code": 2, "reached_stage": False})
    harness.fact(CARD, "CLOSED", closed=4000)
    assert harness.listing() == stoppages.Listing()


def test_two_stops_at_once_are_two_entries(harness: Harness) -> None:
    for number in (1, 2):
        harness.card(f"{HAC}#{number}")
        harness.flow(f"s{number}", f"{HAC}#{number}", pid=number + 100, row={})
    assert harness.stopped() == {f"{HAC}#1": "error", f"{HAC}#2": "error"}


def test_a_taken_stop_wakes_nobody_until_the_record_expires_and_a_second_taker_is_refused(
    harness: Harness, capsys: pytest.CaptureFixture[str]
) -> None:
    harness.card()
    harness.flow(row={})
    command = ["--repo-root", str(harness.root), "--take", "hac#1", "--by"]
    assert stoppages.main([*command, "driver"]) == 0
    assert harness.stopped() == {}
    assert [stop.handler for stop in harness.listing().taken] == ["driver"]
    harness.now += timedelta(minutes=29)
    harness.merge_watcher_polled(-29)
    assert stoppages.main([*command, "other"]) == 1
    assert "taken by driver" in capsys.readouterr().out
    assert stoppages.main([*command, "driver"]) == 0
    harness.now += timedelta(minutes=29)
    harness.merge_watcher_polled(-58)
    assert harness.stopped() == {}
    harness.now += timedelta(minutes=1)
    (stop,) = harness.listing().stoppages
    assert stop.detail.startswith("handler driver expired")
    assert stoppages.main([*command, "other"]) == 0


def test_a_new_stop_is_not_covered_by_the_handler_of_the_one_before(harness: Harness) -> None:
    harness.card()
    harness.flow(row={}, quiet=20)
    stoppages.take(harness.root, CARD, "driver", NOW - timedelta(minutes=10))
    assert harness.stopped() == {}
    harness.flow(pid=5555, row={}, quiet=2)
    assert harness.stopped() == {CARD: "error"}


def test_the_board_is_read_once_in_five_minutes(harness: Harness) -> None:
    harness.card()
    harness.listing()
    harness.now += timedelta(minutes=4, seconds=59)
    harness.listing()
    assert harness.board_reads == 1
    harness.now += timedelta(seconds=1)
    harness.listing()
    assert harness.board_reads == 2


def test_a_failed_board_read_is_a_stoppage_and_not_an_empty_list(harness: Harness) -> None:
    harness.card()
    harness.board_fails = True
    (stop,) = harness.listing().stoppages
    assert (stop.card, stop.at) == (stoppages.BOARD, at(0))
    assert "HTTP 502" in stop.detail
    harness.now += timedelta(minutes=6)
    harness.merge_watcher_polled(-6)
    assert harness.listing().stoppages[0].at == at(0)


def test_flows_of_another_session_are_never_ours_also_after_they_ended(harness: Harness) -> None:
    for number in (1, 2):
        harness.card(f"{HAC}#{number}")
    harness.processes += [
        "50 1 /Users/x/.hermes/hermes-agent/venv/bin/python /Users/x/.hermes/hermes-agent/hermes",
        "51 50 /bin/bash -lic run the flow",
    ]
    harness.flow("theirs", f"{HAC}#1", pid=100, live=True, parent=51, quiet=60)
    harness.flow("theirs-too", f"{HAC}#2", pid=101, live=True, runtime="codex", quiet=60)
    assert harness.stopped() == {}
    del harness.processes[1:]
    harness.flow("theirs", f"{HAC}#1", pid=100, row={})
    harness.flow("theirs-too", f"{HAC}#2", pid=101, row={})
    assert harness.stopped() == {}
    harness.flow("ours", f"{HAC}#1", pid=102, live=True)
    assert harness.stopped() == {}
    harness.processes.pop()
    harness.flow("ours", f"{HAC}#1", pid=102, row={})
    assert harness.stopped() == {f"{HAC}#1": "error"}


@pytest.mark.parametrize("runtime", ["claude-code", "antigravity", "pi", "slot-keeper"])
def test_our_runtimes_are_not_marked_foreign(harness: Harness, runtime: str) -> None:
    harness.card(CARD)
    harness.flow("ours", CARD, pid=102, live=True, runtime=runtime, quiet=60)
    assert stoppages.foreign_cards(harness.root / ".subagent", "\n".join(harness.processes)) == set()
    harness.processes.pop()
    harness.flow("ours", CARD, pid=102, row={})
    assert harness.stopped() == {CARD: "error"}


def test_foreign_cards_handles_bare_numeric_and_malformed_issues(harness: Harness) -> None:
    state_dir = harness.root / ".subagent"
    flows_dir = state_dir / "flows"
    flows_dir.mkdir(parents=True, exist_ok=True)
    stoppages_github.write_json(state_dir / stoppages.FOREIGN, [f"{HAC}#1971"])
    claims = [
        ("agy-intent", 201, "antigravity", "1971", "todo/intent-hac-1971-demo.json", None),
        ("codex-wt", 202, "codex", "1972", None, "/repo/apps/holon-coherence/flow-demo"),
        ("agy-bare", 203, "antigravity", "1973", None, None),
        ("bad-ref", 204, "codex", "not-a-valid-ref", None, None),
    ]
    for slug, pid, runtime, issue, intent_path, worktree in claims:
        harness.processes.append(f"{pid} 1 python3 run_holon_flow.py")
        payload = {"pid": pid, "runtime": runtime, "issue": issue, "intent_path": intent_path, "worktree": worktree}
        stoppages_github.write_json(flows_dir / f"{slug}.json", payload)
    assert stoppages.foreign_cards(state_dir, "\n".join(harness.processes)) == {"holon-coherence#1972"}


def test_a_card_can_be_marked_as_belonging_to_another_session(harness: Harness) -> None:
    harness.card()
    assert harness.stopped() == {CARD: "no-flow"}
    assert stoppages.main(["--repo-root", str(harness.root), "--foreign", "hac#1"]) == 0
    assert harness.stopped() == {}


def test_a_command_that_only_mentions_the_other_session_is_ours(harness: Harness) -> None:
    table = "50 1 /bin/zsh -c cat /Users/x/.hermes/notes\n51 50 python3 launch_readiness.py"
    assert not stoppages.is_foreign_process(table, "51")


def test_a_linked_worktree_reads_the_state_of_the_root_checkout(tmp_path: Path) -> None:
    worktree = tmp_path / ".subagent" / "mine"
    worktree.mkdir(parents=True)
    (worktree / ".git").write_text(f"gitdir: {tmp_path}/.git/worktrees/mine\n")
    assert stoppages.root_checkout(worktree) == tmp_path
    assert stoppages.root_checkout(tmp_path) == tmp_path


def launch(tmp_path: Path, issue: str | None, name: str = "intent-1-x.json") -> list[str]:
    return launch_readiness_gates.stoppage_refusals(issue, tmp_path / name, tmp_path)


def test_a_launch_of_another_card_is_refused_while_a_stoppage_is_untaken(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    harness.card()
    harness.flow(row={})
    monkeypatch.setattr(launch_readiness_gates, "stoppage_listing", lambda root: harness.listing())
    (refusal,) = launch(tmp_path, f"{HAC}#2")
    assert refusal.startswith(f"Refused (stoppage-first): nobody handles {CARD} (error)")
    assert launch(tmp_path, None, "no-card.json")
    assert launch(tmp_path, CARD) == []
    assert launch(tmp_path, None, f"intent-{HAC}-1-x.json") == []
    assert launch_readiness_gates.stoppage_refusals(CARD, None, tmp_path) == []

    monkeypatch.setattr(launch_readiness, "issue_refusals", lambda *args, **kwargs: [])
    intent = tmp_path / "intent.json"
    intent.write_text("{}")
    parser = launch_readiness._argument_parser()
    for issue, refused in ((f"{HAC}#2", True), (CARD, False)):
        args = parser.parse_args(["--repo", "a/b", "--intent", str(intent), "--issue", issue])
        assert any("stoppage-first" in line for line in launch_readiness._initial_refusals(args)) is refused
        assert ("stoppage-first" in capsys.readouterr().out) is refused

    stoppages.take(harness.root, CARD, "driver", harness.now)
    assert launch(tmp_path, f"{HAC}#2") == []


def test_a_refused_start_of_a_merged_card_blocks_no_launch(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    harness.flow(row={"exit_code": 2, "reached_stage": False})
    harness.fact(CARD, "CLOSED", closed=4000, closedByPullRequestsReferences={"nodes": [{"merged": True}]})
    monkeypatch.setattr(launch_readiness_gates, "stoppage_listing", lambda root: harness.listing())
    assert len(harness.listing().faulty_starts) == 1
    assert launch(tmp_path, f"{HAC}#2") == []


def test_a_blocker_not_looked_up_yet_counts_as_open() -> None:
    card = {"body": "## Blocked\n\nBlocked by hac#7.\n", "blocked_by": {}}
    assert stoppages_github.wait_of(CARD, card, {}, "", at(0)).state == "open"


def test_a_struck_out_blocker_no_longer_blocks(harness: Harness) -> None:
    harness.card(column="Blocked", body="## Blocked\n\nBlocked by hac#7 and ~~hac#8~~.\n")
    harness.fact(f"{HAC}#7", "CLOSED", closed=40)
    harness.fact(f"{HAC}#8")
    assert harness.stopped() == {CARD: "unblocked"}


REFUSED = {"exit_code": 2, "reached_stage": False}


def test_a_run_that_stopped_after_the_blocker_was_noted_is_not_explained_by_it(harness: Harness) -> None:
    harness.card(body=f"## Blocked\n\nBlocked by hac#7 since {at(30)}.\n")
    harness.fact(f"{HAC}#7")
    harness.flow(row={}, quiet=40)
    assert harness.stopped() == {}
    harness.flow(row={}, quiet=20)
    assert harness.stopped() == {CARD: "error"}
    harness.card(body=f"## Blocked\n\nBlocked by hac#7 since {at(30)} until {at(-9000)}.\n")
    harness.now += timedelta(minutes=5)
    harness.merge_watcher_polled(0)
    assert harness.stopped() == {CARD: "error"}
    harness.card(body=f"## Blocked\n\nBlocked by hac#7 since {at(30)}. Update {at(10)}: stopped again.\n")
    harness.now += timedelta(minutes=5)
    harness.merge_watcher_polled(0)
    assert harness.stopped() == {}


def test_a_killed_flow_is_a_stoppage_beside_an_undated_open_blocker(harness: Harness) -> None:
    harness.card(n7="OPEN")
    harness.flow(row=REFUSED)
    assert harness.stopped() == {}
    harness.flow(row={"exit_code": 143, "halt_kind": "signal"})
    assert harness.stopped() == {CARD: "killed"}


@pytest.mark.parametrize(
    ("text", "kind"),
    [
        ("Blocked by hac#7. Waits for the maintainer's decision on the budget.", "held"),
        ("Blocked by hac#7. Unblocks: the maintainer's yes, or its merge.", "cleared"),
        ("Blocked by hac#7. Waits for: the maintainer's answer; else the merge.", "cleared"),
        ("~~Blocked by hac#7.~~ Cleared 2026-12-26T13:58:20Z: the maintainer allowed one start.", "none"),
        ("Blocker: the gate (hac#9): hac#7 (PR hac#8).", "cleared"),
        ("Blocked by the gate (hac#9).", "open"),
        (f"Blocked by [the fix](https://github.com/Holon-Agentic-Coder/{HAC}/issues/8) and hac#7.", "open"),
        ("Blocked by hac#7 (and hac#8).", "open"),
        ("~~Blocked by hac#7.~~ Cleared 2026-12-26T13:58:20Z: merged. Still blocked by hac#8.", "open"),
        ("Blocked by hac#7.\n\n- Unblocked by: hac#7 landing, or the maintainer merging #382", "cleared"),
        ("Blocked by hac#7.\n\nUnblocks: its merge, or a yes of the maintainer.", "cleared"),
        ("Blocked by hac#7.\n\nUpdate 2026-12-26T13:58:20Z: the maintainer allowed one start; it ran.", "cleared"),
        (
            "1. Blocked by hac#7\n2. ~~hac#6~~ Cleared 2026-12-26T13:58:20Z: the maintainer allowed one start.",
            "cleared",
        ),
        ("Blocked by hac#7. Waits for the maintainer to decide on the budget; nobody else can.", "held"),
        ("Blocked by hac#7. Unblocks: the maintainer's yes or no.", "held"),
        ("Blocked by hac#7 until the maintainer merges it.", "cleared"),
        (
            "What unblocks it: the maintainer decides whether to (a) close or (b) split.",
            "held",
        ),
        ("Waits for the maintainer to decide between the fix or the merge.", "held"),
        ("Waits for: the maintainer's decision whether A or B", "held"),
        (
            "Blocked by the maintainer's decision on the budget since 2026-12-29T08:00:00Z: the limit is reached.",
            "held",
        ),
        ("Blocked by maintainer decision since 2026-12-29T08:00:00Z: which budget. Unblocks: the answer.", "held"),
        ("Unblocked by: the maintainer's yes", "held"),
        ("Blocked by hac#9\nBlocked by the maintainer's decision on hac#7", "held"),
        ("Blocked by: nothing, hac#9 is unrelated.", "none"),
        ("Blocked by the maintainer's answer on the budget.", "held"),
        (
            "Blocked by hac#9 since 2026-12-29T08:00:00Z: x.\nBlocked by the maintainer's decision on hac#7.",
            "held",
        ),
        ("Blocked by hac#9: a file. Blocked by the maintainer's decision on hac#7.", "held"),
        ("Blocked by hac#9. It is not blocked by a maintainer decision.", "open"),
        ("Blocked by the maintainer's decision on hac#7 since 2026-12-29T08:00:00Z: see hac#9.", "held"),
        ("- Blocked by the maintainer's decision on PR hac#9 since 2026-12-29T08:00:00Z.\n- Blocked by hac#9.", "held"),
        ("Blocked by the maintainer's decision on splitting or closing the card.", "held"),
        ("~~Blocked by the maintainer's decision on hac#7.~~ Cleared 2026-12-29T08:00:00Z: yes.", "none"),
        ("Blocked by hac#7 since 2026-12-29T08:00:00Z: same file. Also blocked by hac#9 since then.", "open"),
        ("Blocked by hac#7 since 2026-12-29T08:00:00Z: same file.\nBlocked by hac#9: another file.", "open"),
        ("Unblocks: the maintainer's yes after it lands, or the answer in chat.", "held"),
        ("Blocked by hac#7.\n\nType: one-off repair, maintainer-approved, because commits need it.", "cleared"),
        ("Blocked by hac#7 (PR hac#8) since 2026-12-29T08:00:00Z: both change flow.py, see hac#9.", "cleared"),
        ("Blocked by the gate since 2026-12-29T08:00:00Z: hac#9 is not merged.", "open"),
        ("Blocked by hac#7.\n\n~~hac#6~~ Cleared 2026-12-26T13:58:20Z: the maintainer needs no wait.", "cleared"),
    ],
)
def test_the_blocked_text_names_a_decision_or_blockers(text: str, kind: str) -> None:
    closed, still_open = {"state": "CLOSED", "closed_at": at(9)}, {"state": "OPEN", "closed_at": ""}
    facts = {f"{HAC}#7": closed, f"{HAC}#8": still_open, f"{HAC}#9": still_open}
    card = {"body": f"## Blocked\n\n{text}\n", "blocked_by": {}}
    assert stoppages_github.wait_of(CARD, card, facts, "", at(0)).state == kind


@pytest.mark.parametrize("line", ["Ordered by:\nCause: out of memory", "Ordered by: nobody", "Ordered by: no order"])
def test_an_order_without_a_name_is_no_order(harness: Harness, line: str) -> None:
    harness.card()
    harness.flow(row={"exit_code": 143, "halt_kind": "signal"})
    harness.fact(CARD, comments=[f"Flow stop\n\n{line}"])
    assert harness.stopped() == {CARD: "killed"}


@pytest.mark.parametrize(
    ("text", "checked"),
    [
        (f"**Ready to merge**: head {HEAD}.\n\nIndependent check: an agent re-proved both and returned PASS.", True),
        (f"Ready to merge as a partial: head {HEAD} independently verified, 6 of 10 met", True),
        (f"Ready to merge: approved on head {HEAD}. The independent acceptance check is still open.", False),
        (f"Ready to merge: head {HEAD} is not yet independently verified.", False),
        (f"Ready to merge: head {HEAD}. The independent check has not passed.", False),
        (f"Ready to merge: head {HEAD}: independent check passed, CI green, not behind main.", True),
        (f"Ready to merge: head {HEAD}: gate passed, independent acceptance check 3 of 3 met.", True),
        (f"Ready to merge: head {HEAD}: independently verified, one is confirmed after the merge.", True),
        (f"Ready to merge: head {HEAD}: independent check passed, nothing pending, CI passed.", True),
        (f"Ready to merge: head {HEAD}. The independent check is open, CI passed.", False),
        (f"Ready to merge once the independent check has passed: {HEAD}", False),
        (f"Ready to merge: head {HEAD}. It will be independently verified next.", False),
        (f"Ready to merge: head {HEAD}. The independent check must pass first.", False),
        (f"Ready to merge: head {HEAD}. The independent check never passed.", False),
        (f"Not valid. Ready to merge: head {HEAD} independently verified", False),
    ],
)
def test_only_a_comment_that_says_the_head_is_checked_ends_the_wait(harness: Harness, text: str, checked: bool) -> None:
    harness.card()
    harness.flow(row={"exit_code": 0, "status": "awaiting_independent_check", **PULL})
    harness.fact(f"{HAC}#8", comments=[text], headRefOid=HEAD)
    assert harness.stopped() == ({} if checked else {CARD: "independent-check"})


def test_a_file_that_vanishes_while_the_worktree_is_read_does_not_stop_the_listing(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness.card()
    harness.flow(live=True, quiet=120)
    worktree = harness.root / "apps" / HAC / "flow-demo" / "apps"
    worktree.mkdir(parents=True)
    monkeypatch.setattr(stoppages_flows.os, "walk", lambda top: [(str(top), [], ["gone.py"])])
    assert harness.stopped() == {CARD: "hung"}


def test_background_tasks_of_the_agent_are_no_logged_wait(harness: Harness) -> None:
    harness.card()
    harness.flow(log=(STAGE, "root agent idle; waiting for 2 background task(s) to finish"), live=True, quiet=40)
    assert harness.stopped() == {CARD: "hung"}


def test_a_failed_read_keeps_the_cards_of_the_last_good_one(harness: Harness) -> None:
    harness.card()
    harness.flow(row={})
    harness.listing()
    harness.board_fails = True
    harness.now += timedelta(minutes=6)
    harness.merge_watcher_polled(-6)
    assert harness.stopped() == {CARD: "error", stoppages.BOARD: "board"}


def test_a_gh_call_that_never_returns_is_cut_off(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    gh = tmp_path / "gh"
    gh.write_text("#!/bin/sh\nexec sleep 30\n")
    gh.chmod(0o755)
    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
    monkeypatch.setattr(stoppages_github, "GH_SECONDS", 0.2)
    with pytest.raises(subprocess.TimeoutExpired):
        stoppages_github.read_github(["api"])
    gh.write_text("#!/bin/sh\necho 'rate limit' >&2\nexit 1\n")
    with pytest.raises(RuntimeError, match="rate limit"):
        stoppages_github.read_github(["api"])


def test_the_handler_of_one_stopped_card_may_resume_it_while_another_one_is_untaken(
    harness: Harness, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    for number in (1, 2):
        harness.card(f"{HAC}#{number}")
        harness.flow(f"s{number}", f"{HAC}#{number}", pid=number + 100, row={})
    monkeypatch.setattr(launch_readiness_gates, "stoppage_listing", lambda root: harness.listing())
    stoppages.take(harness.root, CARD, "driver", harness.now)
    assert launch(tmp_path, CARD) == []
    assert "nobody handles holon-agentic-coder#2 (error)" in launch(tmp_path, f"{HAC}#3")[0]


def test_an_unreadable_board_wakes_after_fifteen_minutes_without_a_good_read(harness: Harness) -> None:
    harness.card()
    harness.listing()
    harness.board_fails = True
    harness.now += timedelta(minutes=6)
    harness.merge_watcher_polled(-6)
    (stop,) = [found for found in harness.listing().stoppages if found.card == stoppages.BOARD]
    assert (stop.card, stop.at, stop.wakes_at) == (stoppages.BOARD, at(-6), at(-21))
    assert f"wakes nobody before {at(-21)}" in stop.detail


def test_a_used_up_quota_wakes_one_minute_after_its_reset_and_is_read_again_then(harness: Harness) -> None:
    harness.card()
    harness.board_fails = True
    harness.quota_reset = at(-2)
    assert harness.listing().stoppages[0].wakes_at == at(-3)
    harness.board_fails = False
    harness.now += timedelta(minutes=1)
    assert harness.listing().stoppages[0].card == stoppages.BOARD
    harness.now += timedelta(minutes=1)
    assert harness.stopped() == {CARD: "no-flow"}
    assert harness.board_reads == 2


def test_a_second_reset_time_does_not_move_the_deadline(harness: Harness) -> None:
    harness.board_fails = True
    harness.quota_reset = at(-2)
    harness.listing()
    harness.quota_reset = at(-62)
    harness.now += timedelta(minutes=6)
    harness.merge_watcher_polled(-6)
    assert harness.listing().stoppages[0].wakes_at == at(-3)


def test_an_unreadable_board_hides_no_stop_of_a_card_it_never_showed(harness: Harness) -> None:
    harness.card()
    harness.listing()
    harness.board_fails = True
    harness.now += timedelta(minutes=6)
    harness.merge_watcher_polled(-6)
    harness.flow(slug="new", card=f"{HAC}#2", row={"end": at(-5)}, quiet=-5)
    stops = {stop.card: stop for stop in harness.listing().stoppages}
    assert stops[f"{HAC}#2"].wakes_at == ""
    assert stops[stoppages.BOARD].wakes_at == at(-21)


def test_a_push_watcher_is_a_stoppage_by_its_process_and_not_by_the_age_of_its_look(harness: Harness) -> None:
    path = harness.state_dir / "merge_queue_watcher_state.json"
    alive = {"last_polled_at": at(500), "repos": {}, "watcher_pid": os.getpid()}
    with path.with_name(f".{path.name}.watcher.lock").open("w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        path.write_text(json.dumps(alive))
        assert harness.stopped() == {}
        path.write_text(json.dumps(alive | {"watcher_blind_since": at(4)}))
        assert [(stop.card, stop.at) for stop in harness.listing().stoppages] == [(stoppages.MERGE_WATCHER, at(4))]
        path.write_text(json.dumps(alive | {"watcher_ended_at": at(3)}))
        assert harness.listing().stoppages[0].at == at(3)
    path.write_text(json.dumps(alive))
    assert harness.stopped() == {stoppages.MERGE_WATCHER: "merge-watcher"}


def test_numbers_that_never_existed_cost_one_more_call_and_not_one_each(harness: Harness) -> None:
    asked: list[Sequence[str]] = []

    def gh(args: Sequence[str]) -> str:
        asked.append(args)
        return harness.gh(args)

    known = [f"{HAC}#{number}" for number in range(100, 120)]
    for ref in known:
        harness.fact(ref)
    missing = [f"{HAC}-ref-metadata#{number}" for number in range(200, 210)]
    facts = stoppages_github._read_facts(gh, [*missing, *known])
    assert [facts[ref]["state"] for ref in missing] == ["MISSING"] * 10
    assert {facts[ref]["state"] for ref in known} == {"OPEN"}
    assert len(asked) == 2


def test_the_same_number_missing_in_one_of_two_repositories_is_told_apart(harness: Harness) -> None:
    harness.fact(f"{HAC}#300")
    facts = stoppages_github._read_facts(harness.gh, [f"{HAC}-ref-metadata#300", f"{HAC}#300", CARD])
    assert facts[f"{HAC}#300"]["state"] == "OPEN"
    assert facts[f"{HAC}-ref-metadata#300"]["state"] == "MISSING"
