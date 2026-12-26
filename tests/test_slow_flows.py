import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import slow_flows
import slow_watch
import unblock_cards_and_pr as unblock
from flow_progress_limits import mark_limits as mark_rows
from flow_progress_models import InFlightRow
from flow_progress_time import time_note
from unblock_cards_and_pr_facts import FlowWithoutPullRequest, Report
from unblock_cards_and_pr_flows import Flow
from unblock_cards_and_pr_limits import Inspector, mark_limits

SLUG = "demo-flow"
OVER = "over the limit, no decision recorded"
STARTED = datetime(2026, 12, 26, 0, 0, tzinfo=UTC)


def at(hours: float) -> str:
    return (STARTED + timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%SZ")


def write_log(directory: Path, *events: tuple[float, str]) -> Path:
    path = directory / f"flow-{SLUG}.log"
    started = (0.0, f"Running: git checkout -B I-{int(STARTED.timestamp())}-{SLUG}/_")
    path.write_text("".join(f"[{at(hours)}] {line}\n" for hours, line in (started, *events)))
    return path


def comment(hours: float, body: str) -> dict[str, str]:
    return {"createdAt": at(hours), "body": body}


def decision(hours: float) -> dict[str, str]:
    return comment(hours, "Flow inspection\nCause: slow reviewers. Action: let it finish, the change is small.")


def gh_with(*comments: dict[str, str]) -> slow_flows.GhRunner:
    return lambda _args: json.dumps({"comments": list(comments)})


def note(tmp_path: Path, hours: float, *comments: dict[str, str]) -> str:
    path = write_log(tmp_path)
    now = STARTED + timedelta(hours=hours)
    return slow_flows.slow_note(
        gh_with(*comments), SLUG, str(path), ["holon-agentic-coder#1"], now, tmp_path / "register.jsonl"
    )


def test_a_flow_inside_the_limit_is_not_marked(tmp_path: Path) -> None:
    assert note(tmp_path, 3.9) == ""


def test_a_flow_over_the_limit_without_a_note_is_marked(tmp_path: Path) -> None:
    assert note(tmp_path, 4.1).startswith(OVER)


def test_a_dated_note_covers_the_next_four_hours(tmp_path: Path) -> None:
    assert note(tmp_path, 7.9, decision(4)) == ""
    assert note(tmp_path, 8.1, decision(4)).startswith(OVER)


def test_an_older_flow_note_or_another_comment_does_not_count(tmp_path: Path) -> None:
    other = comment(4, "We should do a flow inspection soon")
    incomplete = comment(4, "Flow inspection\nCause: unknown")
    assert note(tmp_path, 5, decision(-1), other, incomplete).startswith(OVER)


def test_a_log_without_the_flow_start_or_no_log_is_not_marked(tmp_path: Path) -> None:
    assert slow_flows.first_start("I-1798240454-other/_", SLUG) is None
    assert slow_flows.slow_note(gh_with(), SLUG, str(tmp_path / "absent.log"), [], STARTED, tmp_path / "r") == ""


def test_the_time_of_a_flow_is_split_by_what_it_was_doing(tmp_path: Path) -> None:
    write_log(
        tmp_path,
        (0, "===== LAUNCH run_holon_flow.py pid=1"),
        (0, "--> [Flow Engine] Entering stage: EXECUTE"),
        (1, "--> [Flow Engine] Entering stage: REVIEW"),
        (1, "Executing: docker run --name holon-demo-review-loop-1 img"),
        (2, "review-loop container exited"),
        (2, "Executing: docker run --name holon-demo-review-loop-2 img --resolve x"),
        (4, "review-loop container exited"),
        (4, "step start: tests"),
        (4.5, "Test evidence for head"),
        (4.5, "[Review Loop] Tracking 3 CI check(s)"),
        (5, "CI wait done"),
        (5, "Holon flow exited with code 1"),
    )
    note_text = time_note(tmp_path, SLUG, STARTED + timedelta(hours=8), live=False)
    assert note_text == (
        "time spent: writing code 1.0 h, writing fixes 2.0 h, reviewers 1.0 h, tests on this host 0.5 h, "
        "waiting for CI 0.5 h, stopped 3.0 h"
    )


def test_flow_progress_marks_an_unfinished_row_and_leaves_a_ready_one(tmp_path: Path) -> None:
    write_log(tmp_path)
    rows = [
        InFlightRow(["1"], "HAC", "t", "Stage 4 (Review)", "", "", "—", 1, slug=SLUG),
        InFlightRow(["1"], "HAC", "t", "Stage 4 (Review)", "", "", "—", 1, slug=SLUG, mergeable_now=True),
    ]
    mark_rows(rows, gh_with(), tmp_path, STARTED + timedelta(hours=5))
    assert rows[0].notes.startswith(OVER)
    assert "time spent: stopped 5.0 h" in rows[0].notes
    assert rows[1].notes == "—"


def test_unblock_cards_and_pr_shows_the_mark_on_the_flow(tmp_path: Path) -> None:
    flow = Flow(SLUG, True, "review", "a", "m", "running", "", str(write_log(tmp_path)), 1)
    report = Report((), (), (), flows_without_pull_request=(FlowWithoutPullRequest("holon-agentic-coder#1", flow),))
    marked = mark_limits(report, Inspector(gh_with(), tmp_path / "r"), STARTED + timedelta(hours=5))
    assert OVER in unblock.render_report(marked)
    covered = mark_limits(report, Inspector(gh_with(decision(4)), tmp_path / "r"), STARTED + timedelta(hours=5))
    assert OVER not in unblock.render_report(covered)


def events(*found: tuple[float, str]) -> list[tuple[datetime, str]]:
    started = (0.0, f"git checkout -B I-{int(STARTED.timestamp())}-{SLUG}/_")
    return [(STARTED + timedelta(hours=hours), line) for hours, line in (started, *found)]


def signs(hours: float, *found: tuple[float, str], code: float | None = None, live: bool = False) -> tuple[str, ...]:
    written = None if code is None else STARTED + timedelta(hours=code)
    slow = slow_watch.slow_signs(SLUG, events(*found), written, STARTED + timedelta(hours=hours), live)
    return slow.signs if slow else ()


def test_each_slow_sign_puts_a_flow_on_the_register() -> None:
    review = (0.1, "--> [Flow Engine] Entering stage: REVIEW")
    stop = "Holon flow exited with non-zero code 1"
    red = "CI wait ended: 2 failed"
    assert signs(4) == (slow_flows.OVER_LIMIT,)
    assert signs(2, review) == ("60 min in review without new code",)
    assert signs(2, review, code=1.5) == ()
    assert signs(1, (0.2, stop), (0.3, stop)) == ("stopped twice",)
    assert signs(0.7, (0.1, "working"), live=True) == ("no log line for 30 min",)
    assert signs(0.7, (0.1, "working")) == ()
    assert signs(1, (0.1, red), (0.2, red), (0.3, red)) == ("CI red three times",)
    assert signs(1, (0.1, "CI wait ended: 0 failed")) == ()


def test_the_register_only_grows_and_gets_one_row_per_new_sign(tmp_path: Path) -> None:
    register = tmp_path / "ledger" / "slow-flows.jsonl"
    first = slow_watch.SlowFlow(SLUG, 1.0, "REVIEW", ("stopped twice",))
    assert len(slow_watch.record(register, [first])) == 1
    written = register.read_text()
    assert slow_watch.record(register, [first]) == []
    second = slow_watch.SlowFlow(SLUG, 4.0, "REVIEW", ("stopped twice", slow_flows.OVER_LIMIT))
    assert len(slow_watch.record(register, [second])) == 1
    assert register.read_text().startswith(written)
    assert [row["at"][-1] for row in slow_flows.register_rows(register)] == ["Z", "Z"]


def test_a_flow_on_the_register_without_a_recorded_cause_is_marked(tmp_path: Path) -> None:
    write_log(tmp_path)
    register = tmp_path / "register.jsonl"
    register.write_text(json.dumps({"at": at(1), "flow": SLUG, "signs": ["stopped twice"]}) + "\n")

    def mark(*comments: dict[str, str]) -> str:
        log = str(tmp_path / f"flow-{SLUG}.log")
        now = STARTED + timedelta(hours=2)
        return slow_flows.slow_note(gh_with(*comments), SLUG, log, ["holon-agentic-coder#1"], now, register)

    assert mark().startswith("slow flow, no recorded cause (stopped twice")
    assert mark(decision(1.5)) == ""
    assert mark(decision(0.5)).startswith("slow flow, no recorded cause")


def test_the_watcher_reads_unfinished_logs_and_leaves_completed_flows(tmp_path: Path) -> None:
    (tmp_path / "todo").mkdir()
    log = write_log(tmp_path / "todo")
    now = datetime.fromtimestamp(log.stat().st_mtime, UTC)
    assert [flow.flow for flow in slow_watch.snapshot(tmp_path, now, set())] == [SLUG]
    (tmp_path / ".subagent").mkdir()
    (tmp_path / ".subagent" / f"flow_{SLUG}_state.json").write_text(json.dumps({"status": "completed"}))
    assert slow_watch.snapshot(tmp_path, now, set()) == []
    (tmp_path / ".subagent" / f"flow_{SLUG}_state.json").unlink()
    write_log(tmp_path / "todo", (1, "Pipeline finished at the merge boundary: completed successfully."))
    assert slow_watch.snapshot(tmp_path, now, set()) == []


def checkout_with(root: Path, *flows: str) -> Path:
    register = root / slow_flows.REGISTER
    register.parent.mkdir(parents=True)
    register.write_text(
        "".join(json.dumps({"at": at(1), "flow": flow, "signs": ["stopped twice"]}) + "\n" for flow in flows)
    )
    return register


def slow(flow: str) -> slow_watch.SlowFlow:
    return slow_watch.SlowFlow(flow, 1.0, "REVIEW", ("stopped twice",))


def test_new_rows_go_to_the_live_file_and_readers_see_both(tmp_path: Path) -> None:
    register = checkout_with(tmp_path, "old")
    before = register.read_text()
    live = tmp_path / slow_flows.LIVE_REGISTER
    assert [row["flow"] for row in slow_watch.record(register, [slow("old"), slow("new")], live)] == ["new"]
    assert register.read_text() == before
    assert [row["flow"] for row in slow_flows.register_rows(register)] == ["old", "new"]
    assert slow_watch.record(register, [slow("new")], live) == []


def test_publish_adds_only_the_missing_rows_once(tmp_path: Path) -> None:
    source, checkout = tmp_path / "root", tmp_path / "worktree"
    register = checkout_with(source, "old", "older-untracked")
    target = checkout_with(checkout, "old")
    before = target.read_text()
    slow_watch.record(register, [slow("new")], source / slow_flows.LIVE_REGISTER)
    assert [row["flow"] for row in slow_watch.publish(source, checkout)] == ["older-untracked", "new"]
    assert target.read_text().startswith(before)
    assert slow_watch.publish(source, checkout) == []
    with pytest.raises(SystemExit):
        slow_watch.publish(source, source)
