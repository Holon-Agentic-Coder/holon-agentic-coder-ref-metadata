from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import issue_ref
import pytest
import slot_keeper
import slot_keeper_lifecycle
import slot_keeper_queue
from fake_project_gh import FakeProjectGh
from github_issue_fakes import fake_issue_states

NOW = datetime(2026, 12, 17, 9, 0, 0, tzinfo=UTC)
REPO = "holon-agentic-coder-ref-metadata"
ISSUE = f"{REPO}#7"
ITEM = f"ITEM_{REPO}_7"


@pytest.fixture(autouse=True)
def offline_github(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_issue_states(monkeypatch, {})
    monkeypatch.setattr(slot_keeper_queue.flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)


def _environment(root: Path, gh: FakeProjectGh, launches: list[list[str]]) -> slot_keeper.Environment:
    return slot_keeper.Environment(
        root=root,
        process_lines=list,
        open_pr_files=dict,
        launch=lambda argv, _cwd, _log: launches.append(argv),
        now=lambda: NOW,
        model="m",
        open_pr_heads=dict,
        merged_pr_heads=dict,
        run_command=lambda argv, _cwd: (1, "", "offline"),
        card_gh=gh,
    )


def _gh() -> FakeProjectGh:
    gh = FakeProjectGh()
    gh.add_issue(REPO, 7)
    return gh


def _write_state(root: Path, state: dict[str, object]) -> None:
    path = root / ".subagent" / "flow_card-flow_state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"slug": "card-flow", "pid": 1, "issue": ISSUE, **state}), encoding="utf-8")


def test_launch_claims_card_for_this_host(tmp_path: Path) -> None:
    gh = _gh()
    environment = _environment(tmp_path, gh, [])
    assert (
        slot_keeper_lifecycle.claim_launched_card(environment, slot_keeper.Entry(issue=ISSUE, intent_path="x")) is None
    )
    values = gh.field_values[ITEM]
    assert values["Status"] == "In progress"
    assert values["Lease Until"] == "2026-12-17T21:00:00Z"
    assert values["Host"]


def test_claim_is_skipped_without_card_gh(tmp_path: Path) -> None:
    environment = _environment(tmp_path, _gh(), [])
    environment.card_gh = None
    assert (
        slot_keeper_lifecycle.claim_launched_card(environment, slot_keeper.Entry(issue=ISSUE, intent_path="x")) is None
    )


def test_completed_flow_with_pr_moves_card_to_in_review(tmp_path: Path) -> None:
    gh = _gh()
    _write_state(tmp_path, {"status": "completed", "exit_code": 0, "pr_number": 5})
    slot_keeper_lifecycle.process_exited_flows(_environment(tmp_path, gh, []))
    assert gh.field_values[ITEM]["Status"] == "In review"


def test_halted_flow_moves_card_to_blocked_with_comment(tmp_path: Path) -> None:
    gh = _gh()
    _write_state(tmp_path, {"status": "halted", "exit_code": 2})
    slot_keeper_lifecycle.process_exited_flows(_environment(tmp_path, gh, []))
    assert gh.field_values[ITEM]["Status"] == "Blocked"
    assert gh.comments


def test_card_failure_is_reported_not_raised(tmp_path: Path) -> None:
    gh = _gh()
    gh.fail_on = "graphql"
    _write_state(tmp_path, {"status": "halted", "exit_code": 2})
    actions = slot_keeper_lifecycle.process_exited_flows(_environment(tmp_path, gh, []))
    assert any("card update" in error for error in actions[0].errors)
    assert issue_ref.issue_key(ISSUE)
