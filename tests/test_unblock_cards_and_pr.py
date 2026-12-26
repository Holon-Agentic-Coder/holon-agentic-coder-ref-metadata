from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import unblock_cards_and_pr
import unblock_cards_and_pr_facts as facts
import unblock_cards_and_pr_flows as flows
import unblock_cards_and_pr_wrappers as wrappers
from flow_progress_models import ProcessInfo

HARNESS = "holon-agentic-coder-ref-metadata"
HAC = "holon-agentic-coder"
PULL_URL = f"https://github.com/Holon-Agentic-Coder/{HAC}/pull/90"
HEAD = "I-1-slow-halt/P-2-X/E-3-X/_"


def _item(
    repository: str,
    number: int,
    status: str,
    *,
    priority: str = "P1",
    body: str = "",
    blocked_by: Sequence[tuple[str, int]] = (),
) -> dict[str, Any]:
    return {
        "fieldValueByName": {"name": status},
        "priority": {"name": priority},
        "content": {
            "number": number,
            "title": f"card {number}",
            "state": "OPEN",
            "body": body,
            "repository": {"name": repository},
            "blockedBy": {"nodes": [{"number": n, "state": "OPEN", "repository": {"name": r}} for r, n in blocked_by]},
        },
    }


BLOCKED_BODY = """## Blocked

- Waits for hac#2 (~~hac#9~~ cleared) before it can run.
- ~~Waits for hac#3.~~ cleared 2026-01-01T00:00:00Z.
- **Cleared:**

<details><summary>Earlier</summary>

Waits for hac#4.

</details>
"""

PAGES = [
    [_item(HARNESS, 5, "Blocked", priority="P2", body="## Blocked\n\nThe maintainer has to decide.\n")],
    [
        _item(HAC, 1, "Blocked", priority="P0", body=BLOCKED_BODY, blocked_by=[(HAC, 2)]),
        _item(HAC, 2, "In progress"),
    ],
]

PULL_PAYLOAD = {
    "number": 90,
    "title": "slow halt",
    "url": PULL_URL,
    "headRefName": HEAD,
    "isDraft": True,
    "mergeable": "MERGEABLE",
    "mergeStateStatus": "BLOCKED",
    "statusCheckRollup": [{"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "FAILURE"}],
    "body": "Closes #2",
}


class RecordedGh:
    def __init__(self, pulls: dict[str, list[dict[str, Any]]], unresolved: int = 0) -> None:
        self.pulls = pulls
        self.unresolved = unresolved
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str]) -> str:
        self.calls.append(list(args))
        if args[:2] == ["api", "graphql"] and any("reviewThreads" in argument for argument in args):
            threads = [{"isResolved": False}] * self.unresolved
            return json.dumps({"data": {"repository": {"pullRequest": {"reviewThreads": {"nodes": threads}}}}})
        if args[:2] == ["api", "graphql"]:
            page = 1 if "after=next" in args else 0
            info = {"hasNextPage": page == 0, "endCursor": "next"}
            return json.dumps({"data": {"node": {"items": {"pageInfo": info, "nodes": PAGES[page]}}}})
        repository = args[args.index("--repo") + 1].split("/")[1]
        if args[:2] == ["pr", "list"]:
            return json.dumps([{"number": pull["number"]} for pull in self.pulls.get(repository, [])])
        assert args[:2] == ["pr", "view"]
        return json.dumps(next(pull for pull in self.pulls[repository] if str(pull["number"]) == args[2]))


def _host(states: list[dict[str, Any]], *, alive: bool) -> flows.Host:
    return flows.Host(states or [{"slug": "unrelated"}], [], {}, {}, lambda pid: alive)


def _state(log_path: Path, status: str) -> dict[str, Any]:
    return {
        "slug": "slow-halt",
        "status": status,
        "pid": 7,
        "pr_url": PULL_URL,
        "current_stage": "review",
        "agent": "claude-agent",
        "model": "model-x",
        "log_path": str(log_path),
    }


def _collect(host: flows.Host, *, ready: bool = False) -> facts.Report:
    return facts.collect(RecordedGh({HAC: [PULL_PAYLOAD]}), host, lambda ref, payload: ready)


def test_blocked_cards_come_from_every_page_highest_priority_first() -> None:
    report = _collect(_host([], alive=False))

    assert [card.ref for card in report.cards] == [f"{HAC}#1", f"{HARNESS}#5"]
    blocker = report.cards[0].blockers[0]
    assert (blocker.ref, blocker.column, blocker.pull_requests) == (f"{HAC}#2", "In progress", (PULL_URL,))


def test_struck_and_collapsed_history_is_left_out_of_the_blocked_lines() -> None:
    report = _collect(_host([], alive=False))

    assert report.cards[0].blocked_lines == ("Waits for hac#2 ( cleared) before it can run.",)


def test_a_stopped_flow_reports_its_last_halt_line(tmp_path: Path) -> None:
    log = tmp_path / "flow.log"
    log.write_text(
        "[t1] Error: the review halted\n[t2] Reusing flow worktree /a/flow-slow-halt\n"
        "[t3] Holon flow exited with non-zero code 1.\n",
        encoding="utf-8",
    )

    pull = _collect(_host([_state(log, "failed")], alive=False)).pull_requests[0]

    assert pull.flow is not None
    assert (pull.flow.live, pull.flow.halt_line) == (False, "[t1] Error: the review halted")
    assert (pull.ci, pull.draft, pull.cards) == ("0/1 pass, 1 fail", True, (f"{HAC}#2 (In progress)",))


@pytest.mark.parametrize(("alive", "live"), [(True, True), (False, False)])
def test_a_running_state_is_live_only_while_its_process_is(tmp_path: Path, alive: bool, live: bool) -> None:
    pull = _collect(_host([_state(tmp_path / "none.log", "running")], alive=alive)).pull_requests[0]

    assert pull.flow is not None
    assert pull.flow.live is live


def test_mismatches_name_a_card_without_a_blocker_and_an_idle_pull_request() -> None:
    found = {(mismatch.ref, mismatch.detail) for mismatch in _collect(_host([], alive=False)).mismatches}

    assert (
        f"{HARNESS}#5",
        "in Blocked with no open 'blocked by' issue; the '## Blocked' text is the only cause",
    ) in found
    assert (f"{HAC}#90", "no live flow and waits for nothing") in found


def test_a_pull_request_ready_to_merge_is_not_idle() -> None:
    mismatches = _collect(_host([], alive=False), ready=True).mismatches

    assert f"{HAC}#90" not in {mismatch.ref for mismatch in mismatches}


def test_a_card_and_its_pull_request_naming_different_blockers_is_marked() -> None:
    body = "Closes #1\n<!-- dependencies:start -->\nBlocked by: hac#77\n<!-- dependencies:end -->"
    gh = RecordedGh({HAC: [{**PULL_PAYLOAD, "body": body}]})

    report = facts.collect(gh, _host([], alive=False), lambda ref, payload: False)

    details = [mismatch.detail for mismatch in report.mismatches if mismatch.ref == f"{HAC}#1"]
    assert f"PR {HAC}#90 does not name {HAC}#2 under 'Blocked by:'" in details
    assert report.pull_requests[0].open_dependencies == (f"{HAC}#2", f"{HAC}#77")


def test_only_read_commands_reach_github() -> None:
    gh = RecordedGh({HAC: [PULL_PAYLOAD]})

    facts.collect(gh, _host([], alive=False), lambda ref, payload: False)

    assert {tuple(call[:2]) for call in gh.calls} == {("api", "graphql"), ("pr", "list"), ("pr", "view")}
    assert not any("mutation" in argument for call in gh.calls for argument in call)


def test_markdown_and_json_output(monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    monkeypatch.setattr(unblock_cards_and_pr, "read_host", lambda root: _host([], alive=False))
    monkeypatch.setattr(facts, "_compare_files", lambda *args: None)
    gh = RecordedGh({HAC: [PULL_PAYLOAD]})

    assert unblock_cards_and_pr.main([], gh) == 0
    markdown = capsys.readouterr().out
    assert unblock_cards_and_pr.main(["--json"], gh) == 0
    payload = json.loads(capsys.readouterr().out)

    assert "## Blocked cards (2)" in markdown
    assert "### hac#90 [P1] slow halt" in markdown
    assert payload["pull_requests"][0]["ref"] == f"{HAC}#90"


def test_a_failed_github_read_is_reported_and_not_shown_as_empty(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def failing(args: Sequence[str]) -> str:
        raise RuntimeError("gh api exited 1")

    monkeypatch.setattr(unblock_cards_and_pr, "read_host", lambda root: _host([], alive=False))

    assert unblock_cards_and_pr.main([], failing) == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert "facts not collected" in captured.err


STARTED = datetime(2026, 1, 1, 12, 0, tzinfo=UTC)

WRAPPER_LOG = """[2026-01-01T11:00:00Z] INFO: step start: preflight
[2026-01-01T11:00:01Z] INFO: step start: preflight:quota
[2026-01-01T11:00:02Z] Quota step-down: claude-agent / a is out of quota; continuing on stale-model.
[2026-01-01T11:00:03Z] Error: the earlier attempt halted
[2026-01-01T12:00:00Z] INFO: step start: preflight
[2026-01-01T12:00:01Z] INFO: step start: preflight:quota
[2026-01-01T12:00:05Z] INFO: step end: preflight:quota (ok)
[2026-01-01T12:00:06Z] INFO: step start: preflight:base-ci
"""

STEP_DOWN = (
    "[2026-01-01T12:30:00Z] Quota step-down: claude-agent / model-x is out of quota (no reset time was named); "
    "continuing on model-y.\n"
    "  quoted: [t] Quota step-down: agent / m is out of quota; continuing on not-this-one.\n"
)


def _wrapper(log_path: Path, **changes: Any) -> wrappers.Wrapper:
    fields: dict[str, Any] = {
        "pid": 8,
        "started": STARTED,
        "slug": "slow-halt",
        "issue": f"Holon-Agentic-Coder/{HAC}#1",
        "agent": "claude-agent",
        "model": "model-new",
        "log_path": str(log_path),
    }
    return wrappers.Wrapper(**{**fields, **changes})


def _wrapper_host(states: list[dict[str, Any]], wrapper: wrappers.Wrapper) -> flows.Host:
    return flows.Host(states, [], {}, {}, lambda pid: False, [wrapper])


def test_a_live_wrapper_in_preflight_never_shows_the_previous_attempt(tmp_path: Path) -> None:
    log = tmp_path / "flow.log"
    log.write_text(WRAPPER_LOG, encoding="utf-8")

    report = _collect(_wrapper_host([_state(log, "failed")], _wrapper(log)))

    flow = report.pull_requests[0].flow
    assert flow is not None
    assert (flow.live, flow.status, flow.stage) == (True, "running", "preflight:base-ci")
    assert (flow.model, flow.halt_line) == ("model-new", "")
    assert f"{HAC}#90" not in {mismatch.ref for mismatch in report.mismatches}


def test_a_live_flow_without_a_pull_request_is_shown_on_its_card(tmp_path: Path) -> None:
    log = tmp_path / "flow.log"
    log.write_text(WRAPPER_LOG, encoding="utf-8")

    gh = RecordedGh({})
    report = facts.collect(gh, _wrapper_host([], _wrapper(log)), lambda ref, payload: False)

    flow = report.cards[0].live_flow
    assert flow is not None
    assert (report.cards[0].ref, flow.stage, flow.model) == (f"{HAC}#1", "preflight:base-ci", "model-new")


@pytest.mark.parametrize("status", ["running", "failed"])
def test_the_last_step_down_of_the_current_attempt_names_the_model(tmp_path: Path, status: str) -> None:
    log = tmp_path / "flow.log"
    log.write_text(WRAPPER_LOG + STEP_DOWN, encoding="utf-8")
    state = {**_state(log, status), "pid": 8}
    host = (
        _wrapper_host([state], _wrapper(log, model="model-x")) if status == "running" else _host([state], alive=False)
    )

    flow = _collect(host).pull_requests[0].flow

    assert flow is not None
    assert flow.model == "model-y"


def test_a_wrapper_process_is_read_with_its_slug_issue_and_start(tmp_path: Path) -> None:
    (tmp_path / "todo").mkdir()
    (tmp_path / "todo" / "intent-1.json").write_text(json.dumps({"slug": "slow-halt"}), encoding="utf-8")
    command = (
        "/x/.venv/bin/python3 /x/run_holon_flow.py todo/intent-1.json --issue holon-agentic-coder#1 "
        "--agent claude-agent --model model-new"
    )
    processes = [ProcessInfo(8, 1, "01:05", "S", command), ProcessInfo(9, 1, "00:01", "S", "vim run_notes.txt")]

    found = wrappers.read_wrappers(processes, tmp_path, STARTED)

    assert [(w.pid, w.slug, w.issue, w.model, w.started) for w in found] == [
        (8, "slow-halt", "holon-agentic-coder#1", "model-new", STARTED - timedelta(seconds=65))
    ]


def test_a_log_without_a_new_attempt_yields_the_starting_step() -> None:
    assert wrappers.attempt_text(WRAPPER_LOG, STARTED + timedelta(hours=1)) == ""
    assert wrappers.current_step("") == "starting"


HARNESS_PULL = {
    **PULL_PAYLOAD,
    "url": f"https://github.com/Holon-Agentic-Coder/{HARNESS}/pull/90",
    "isDraft": False,
    "mergeStateStatus": "BLOCKED",
    "statusCheckRollup": [{"__typename": "CheckRun", "status": "COMPLETED", "conclusion": "SUCCESS"}],
    "body": "",
}


@pytest.mark.parametrize(("unresolved", "ready"), [(0, True), (2, False)])
def test_a_harness_pull_request_is_ready_without_flow_or_calibration(unresolved: int, ready: bool) -> None:
    gh = RecordedGh({HARNESS: [HARNESS_PULL]}, unresolved)

    report = facts.collect(gh, _host([{"slug": "other"}], alive=False))

    assert report.pull_requests[0].ready_to_merge is ready
    details = [mismatch.detail for mismatch in report.mismatches if mismatch.ref == f"{HARNESS}#90"]
    assert details == ([] if ready else ["no live flow; 2 unresolved review conversations block the merge"])


def test_a_root_without_flow_state_says_so_and_lists_no_idle_pull_request() -> None:
    report = _collect(flows.Host([], [], {}, {}, lambda pid: False, state_dir="/elsewhere/.subagent"))

    assert report.notes[0].startswith("no flow state was found under /elsewhere/.subagent")
    assert f"{HAC}#90" not in {mismatch.ref for mismatch in report.mismatches}
    assert unblock_cards_and_pr.render_report(report).startswith("Note: no flow state was found under")


def test_a_live_flow_of_an_unblocked_card_without_a_pull_request_is_listed(tmp_path: Path) -> None:
    log = tmp_path / "flow.log"
    log.write_text(WRAPPER_LOG, encoding="utf-8")
    wrapper = _wrapper(log, issue=f"{HAC}#2")

    report = facts.collect(RecordedGh({}), _wrapper_host([], wrapper), lambda ref, payload: False)

    assert [(entry.issue, entry.flow.stage) for entry in report.flows_without_pull_request] == [
        (f"{HAC}#2", "preflight:base-ci")
    ]
    assert "- hac#2: slow-halt live; stage preflight:base-ci" in unblock_cards_and_pr.render_report(report)
