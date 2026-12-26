from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest
import unblock_cards_and_pr
import unblock_cards_and_pr_facts as facts
import unblock_cards_and_pr_flows as flows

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
    def __init__(self, pulls: dict[str, list[dict[str, Any]]]) -> None:
        self.pulls = pulls
        self.calls: list[list[str]] = []

    def __call__(self, args: Sequence[str]) -> str:
        self.calls.append(list(args))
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
    return flows.Host(states, [], {}, {}, lambda pid: alive)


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
