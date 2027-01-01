import json
import os
from dataclasses import replace
from datetime import timedelta
from pathlib import Path

import linked_objects
import pytest
import shared_board
import slot_guard
import timestamps

CARD = slot_guard.Card("title", "")
REF = "holon-agentic-coder#1"


RUNNING = slot_guard.Run("demo", REF, True, True, timedelta(hours=1), "", 1.0)


def texts(found: list[slot_guard.Finding]) -> list[str]:
    return [finding.text for finding in found]


def test_a_card_without_a_live_flow_is_reported_with_its_exit_reason() -> None:
    found = slot_guard.findings({REF: CARD}, [replace(RUNNING, live=False, reason="exit 2, refused")], 1)
    assert texts(found)[1:] == [f"{REF}: In progress, NOT RUNNING (demo): exit 2, refused"]
    assert texts(slot_guard.findings({REF: CARD}, [], 1))[1].endswith("no flow found: title")


def test_free_places_and_a_live_flow_without_an_in_progress_card_are_reported() -> None:
    assert texts(slot_guard.findings({}, [RUNNING], 3)) == [
        "free places: 1 running, 0 waiting, of 3",
        f"{REF}: running (demo), but the card is not In progress",
    ]
    assert slot_guard.findings({REF: CARD}, [RUNNING], 1) == []


def test_a_wrapper_that_never_reached_a_stage_has_not_started() -> None:
    assert "did not start" in texts(slot_guard.findings({REF: CARD}, [replace(RUNNING, started=False)], 1))[-1]
    young = replace(RUNNING, started=False, age=timedelta(minutes=9))
    assert [f.key for f in slot_guard.findings({REF: CARD}, [young], 1)] == ["free places"]


def test_a_failed_board_read_is_an_alarm() -> None:
    found = slot_guard.findings("RuntimeError: rate limited", [RUNNING], 1)
    assert texts(found) == ["board: could not be read, so no card is checked: RuntimeError: rate limited"]
    assert "NOBODY WORKS ON IT" in slot_guard.render(found)


def test_a_card_that_names_why_it_waits_is_listed_apart() -> None:
    body = "## Blocked\n\n- **Waits for:** the review of PR 5\n"
    card = slot_guard.Card("title", slot_guard.waits_for(body))
    shown = slot_guard.render(slot_guard.findings({REF: card}, [], 0))
    assert shown.startswith("WAITS FOR A KNOWN REASON:")
    assert "waits for the review of PR 5" in shown
    assert slot_guard.waits_for("~~Waits for: a red base~~") == ""
    assert slot_guard.waits_for("It waits for nothing") == ""


def test_an_alarm_repeats_after_twenty_minutes_and_a_known_reason_never_alarms(tmp_path: Path) -> None:
    state = tmp_path / "state.json"
    found = [slot_guard.Finding("a", "a: idle"), slot_guard.Finding("b", "b: waits", known_reason=True)]
    assert slot_guard.fresh_findings(state, found, 0) == found[:1]
    assert slot_guard.fresh_findings(state, found, 1199) == []
    assert slot_guard.fresh_findings(state, found, 1200) == found[:1]


def test_a_changing_running_count_is_no_new_alarm_and_a_new_stopped_card_is(tmp_path: Path) -> None:
    state = tmp_path / "state.json"

    def alarms(running: int, at: float, **cards: slot_guard.Card) -> list[str]:
        runs = [replace(RUNNING, slug=f"s{n}", issue=f"holon-agentic-coder#{10 + n}") for n in range(running)]
        on_board = {run.issue: CARD for run in runs} | {f"holon-agentic-coder#{key[1:]}": c for key, c in cards.items()}
        found = slot_guard.findings(on_board, runs, 8)
        return [finding.key for finding in slot_guard.fresh_findings(state, found, at)]

    assert alarms(7, 0) == ["free places"]
    assert alarms(6, 60) == []
    assert alarms(8, 90) == []
    assert alarms(7, 120) == []
    assert alarms(7, 180, c99=CARD) == ["holon-agentic-coder#99"]


def test_a_place_left_free_for_a_named_reason_is_no_alarm(tmp_path: Path) -> None:
    waiting_card = slot_guard.Card("title", "the review of PR 5")
    found = slot_guard.findings({REF: waiting_card}, [], 1)
    assert all(finding.known_reason for finding in found)
    assert slot_guard.fresh_findings(tmp_path / "state.json", found, 0) == []


def write_flow(root: Path) -> None:
    (root / "todo").mkdir()
    (root / ".subagent").mkdir()
    stamp = (timestamps.utc_now() - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    (root / "todo" / "flow-demo.log").write_text(
        f"[{stamp}] ===== LAUNCH run_holon_flow.py pid=4242 wrapper todo/i.json --issue '{REF}' =====\n"
        f"[{stamp}] Refusing launch: overlap\n"
    )
    (root / ".subagent" / "flow_runs.jsonl").write_text(
        json.dumps({"pid": 4242, "exit_code": 2, "status": "failed", "halt_kind": "refused"}) + "\n"
    )


def test_a_stopped_flow_is_read_from_its_log_and_the_runs_ledger(tmp_path: Path) -> None:
    write_flow(tmp_path)
    (run,) = slot_guard.read_runs(tmp_path, set())
    assert (run.issue, run.live, run.started) == (REF, False, False)
    assert run.reason.startswith("exit 2, refused; ")
    assert run.reason.endswith("Refusing launch: overlap")
    os.utime(tmp_path / "todo" / "flow-demo.log", (0, 0))
    assert slot_guard.read_runs(tmp_path, set()) == []


def test_the_command_reports_an_unreadable_board_and_exits(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    def no_board(_args: object) -> str:
        raise RuntimeError("gh is down")

    monkeypatch.setenv("HOLON_FLOW_CAP", "2")
    assert slot_guard.main(["--repo-root", str(tmp_path), "--once"], gh=no_board) == 0
    shown = capsys.readouterr().out
    assert "0 running, 0 waiting, of 2" in shown
    assert "board: could not be read" in shown


def waiting(step: str, minutes: int) -> slot_guard.Run:
    return replace(RUNNING, started=False, open_step=step, step_age=timedelta(minutes=minutes))


def test_a_base_ci_wait_is_a_known_reason_until_its_limit(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("HOLON_BASE_CI_PENDING_SECONDS", "2700")
    monkeypatch.delenv("HOLON_BASE_CI_RED_WAIT_SECONDS", raising=False)
    free, wait = slot_guard.findings({REF: CARD}, [waiting("preflight:base-ci", 12)], 2)
    assert free.text == "free places: 0 running, 1 waiting, of 2"
    assert wait.known_reason
    assert wait.text == f"{REF}: wrapper of demo waits in preflight:base-ci for 12 min"
    state = tmp_path / "state.json"
    assert slot_guard.fresh_findings(state, [wait], 0) == []
    later = slot_guard.findings({REF: CARD}, [waiting("preflight:base-ci", 67)], 1)[-1]
    assert slot_guard.fresh_findings(state, [later], 1800) == []
    (over,) = [f for f in slot_guard.findings({REF: CARD}, [waiting("preflight:base-ci", 68)], 1) if f.key == REF]
    assert not over.known_reason
    assert "over the 4050 s limit" in over.text
    assert slot_guard.fresh_findings(state, [over], 4080) == [over]


def test_any_other_preflight_step_open_over_ten_minutes_is_an_alarm() -> None:
    assert [f.key for f in slot_guard.findings({REF: CARD}, [waiting("preflight:quota", 9)], 1)] == ["free places"]
    stuck = slot_guard.findings({REF: CARD}, [waiting("preflight:quota", 11)], 1)[-1]
    assert not stuck.known_reason
    assert stuck.text == f"{REF}: wrapper of demo is stuck in preflight:quota for 11 min"


def test_the_open_preflight_step_is_the_one_started_and_not_ended() -> None:
    log = (
        "[2026-12-26T13:29:00Z] INFO: step start: preflight:resume\n"
        "[2026-12-26T13:29:01Z] INFO: step end: preflight:resume (ok, 0.6 s, wall 0.6 s)\n"
        "[2026-12-26T13:29:05Z] INFO: step start: preflight:base-ci\n"
    )
    assert slot_guard.open_preflight_step(log)[0] == "preflight:base-ci"


def test_a_refusal_no_pattern_names_is_taken_from_the_last_failure_line(tmp_path: Path) -> None:
    refused = (
        "[2026-12-26T13:29:23Z] ❌ Refused (plan-tip-ancestry): plan tip "
        "'I-1798290487-hac-streamed-fixes-kept/P-1798290544-ANA-G4N/_' predates origin/main and the resume enters "
        "Stage 3; amend the intent and resume from Stage 1 on the same branch and PR with --amend-intent"
    )
    after = f"{refused}\n[2026-12-26T13:29:24Z] INFO: Released the host power assertion\n"
    assert slot_guard.exit_reason(tmp_path, "1", after).startswith(
        "[2026-12-26T13:29:23Z] ❌ Refused (plan-tip-ancestry)"
    )


@pytest.mark.parametrize("name", ["holon-agentic-coder", "holon-coherence"])
def test_an_object_with_a_second_link_is_an_alarm_that_names_the_repository_and_the_number(
    tmp_path: Path, name: str
) -> None:
    objects = tmp_path / "apps" / name / ".git" / "objects"
    for path in (objects / "ab" / "one", objects / "ab" / "two", objects / "pack" / "p.pack"):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("object")
    assert slot_guard.linked_object_findings(tmp_path) == []
    os.link(objects / "ab" / "one", tmp_path / "clone-one")
    os.link(objects / "pack" / "p.pack", tmp_path / "clone-pack")
    (finding,) = slot_guard.linked_object_findings(tmp_path)
    assert finding.text.startswith(f"{name}: 2 git objects have more than one link")
    assert not finding.known_reason


def test_the_command_reports_linked_objects(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    linked = tmp_path / "apps" / "holon-coherence" / ".git" / "objects" / "ab" / "one"
    linked.parent.mkdir(parents=True)
    linked.write_text("object")

    def no_board(_args: object) -> str:
        raise RuntimeError("gh is down")

    assert slot_guard.main(["--repo-root", str(tmp_path), "--once"], gh=no_board) == 0
    assert "more than one link" not in capsys.readouterr().out
    os.link(linked, tmp_path / "clone")
    assert slot_guard.main(["--repo-root", str(tmp_path), "--once"], gh=no_board) == 0
    assert "holon-coherence: 1 git objects have more than one link" in capsys.readouterr().out


def test_the_short_second_link_of_a_new_object_is_not_counted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    new_object = tmp_path / ".git" / "objects" / "ab" / "one"
    new_object.parent.mkdir(parents=True)
    new_object.write_text("object")
    temporary = tmp_path / "tmp_obj"
    os.link(new_object, temporary)
    has_a_second_link = linked_objects._has_a_second_link
    answers: list[bool] = []

    def look_then_git_finishes(path: str) -> bool:
        answers.append(has_a_second_link(path))
        temporary.unlink(missing_ok=True)
        return answers[-1]

    monkeypatch.setattr(linked_objects, "_has_a_second_link", look_then_git_finishes)
    assert linked_objects.count_linked_objects(tmp_path) == 0
    assert answers == [True, False]


def test_three_hand_fix_cards_without_a_flow_are_no_alarm_and_the_fourth_is() -> None:
    fix = slot_guard.Card("title", "", hand_fix=True)
    cards = {f"holon-agentic-coder#{number}": fix for number in range(2, 6)}
    found = slot_guard.findings(cards, [], 1)
    assert [f.key for f in found if not f.known_reason] == ["free places", "holon-agentic-coder#5"]
    assert len([f for f in found if "hand fix on top of the limit" in f.text]) == 3


def test_a_hand_fix_card_does_not_explain_a_free_place() -> None:
    fix = slot_guard.Card("title", "", hand_fix=True)
    found = slot_guard.findings({REF: fix}, [], 1)
    assert [(f.key, f.known_reason) for f in found] == [("free places", False), (REF, True)]


def test_a_run_carries_the_process_id_of_its_last_start(tmp_path: Path) -> None:
    write_flow(tmp_path)
    assert slot_guard.read_runs(tmp_path, set())[0].pid == "4242"


def board_file(root: Path, minutes_old: float, **more: object) -> None:
    now = timestamps.utc_now()
    read_at = (now - timedelta(minutes=minutes_old)).strftime("%Y-%m-%dT%H:%M:%SZ")
    card = {"column": "In progress", "title": "shared", "body": "", "since": "", "blocked_by": {}}
    board = {"read_at": read_at, "good_at": read_at, "error": "", "failed_since": "", "wakes_at": "", **more}
    path = root / shared_board.BOARD
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(board | {"cards": {REF: card, "holon-coherence#2": card | {"column": "Ready"}}}))


def no_board_read(args: object) -> str:
    raise RuntimeError(f"asked GitHub: {args}")


def test_a_fresh_shared_board_is_used_instead_of_a_second_read(tmp_path: Path) -> None:
    board_file(tmp_path, 1)
    shown = texts(slot_guard.look(tmp_path, no_board_read, 1))
    assert any("no flow found: shared" in text for text in shown)
    assert not any("could not be read" in text for text in shown)


@pytest.mark.parametrize("content", [None, "{", "[]", '{"read_at": "2026-12-29T00:00:00Z"}'])
def test_a_missing_broken_or_old_shared_board_is_not_used(tmp_path: Path, content: str | None) -> None:
    board_file(tmp_path, 7)
    if content is not None:
        (tmp_path / shared_board.BOARD).write_text(content)
    assert any("board: could not be read" in text for text in texts(slot_guard.look(tmp_path, no_board_read, 1)))


def test_an_unreadable_shared_board_alarms_only_after_its_deadline(tmp_path: Path) -> None:
    now = timestamps.utc_now()
    failed = {"error": "HTTP 502", "failed_since": (now - timedelta(minutes=2)).isoformat()}
    for minutes, is_known in ((5, True), (-5, False)):
        board_file(tmp_path, 1, **failed, wakes_at=(now + timedelta(minutes=minutes)).isoformat())
        (board,) = [found for found in slot_guard.look(tmp_path, no_board_read, 1) if found.key == "board"]
        assert board.known_reason is is_known


def test_a_flow_started_after_the_last_good_board_read_is_no_fault() -> None:
    assert [found.key for found in slot_guard.findings({}, [RUNNING], 1, is_read=False)] == []
    assert len(slot_guard.findings({}, [RUNNING], 1)) == 1


def test_a_green_draft_harness_pr_is_reported_under_nobody_works_on_it(tmp_path: Path) -> None:
    board_file(tmp_path, 1)
    pr_payload = json.dumps(
        {
            "data": {
                "repository": {
                    "pullRequests": {
                        "nodes": [
                            {
                                "number": 721,
                                "title": "docs(audit): self-improvement audit",
                                "isDraft": True,
                                "mergeable": "MERGEABLE",
                                "mergeStateStatus": "CLEAN",
                                "commits": {
                                    "nodes": [
                                        {
                                            "commit": {
                                                "statusCheckRollup": {
                                                    "contexts": {
                                                        "nodes": [
                                                            {
                                                                "__typename": "CheckRun",
                                                                "name": "hygiene",
                                                                "status": "COMPLETED",
                                                                "conclusion": "SUCCESS",
                                                            }
                                                        ]
                                                    }
                                                }
                                            }
                                        }
                                    ]
                                },
                                "reviewThreads": {"nodes": []},
                            },
                            {
                                "number": 722,
                                "title": "fix(ci): red check",
                                "isDraft": False,
                                "mergeable": "MERGEABLE",
                                "mergeStateStatus": "BLOCKED",
                                "commits": {
                                    "nodes": [
                                        {
                                            "commit": {
                                                "statusCheckRollup": {
                                                    "contexts": {
                                                        "nodes": [
                                                            {
                                                                "__typename": "CheckRun",
                                                                "name": "Analyze (python)",
                                                                "status": "COMPLETED",
                                                                "conclusion": "FAILURE",
                                                            }
                                                        ]
                                                    }
                                                }
                                            }
                                        }
                                    ]
                                },
                                "reviewThreads": {"nodes": [{"isResolved": False, "isOutdated": False}]},
                            },
                        ]
                    }
                }
            }
        }
    )

    def serve_prs(args: object) -> str:
        return pr_payload

    found = slot_guard.look(tmp_path, serve_prs, 1)
    (draft,) = [item for item in found if item.key == "harness draft meta#721"]
    assert draft.text == "meta#721: draft harness PR has green checks and no owner: docs(audit): self-improvement audit"
    assert not draft.known_reason
    (failing,) = [item for item in found if item.key == "harness failing ci meta#722"]
    assert failing.text == "meta#722: harness PR has failing CI (Analyze (python)): fix(ci): red check"
    (unresolved,) = [item for item in found if item.key == "harness unresolved review meta#722"]
    assert unresolved.text == "meta#722: harness PR has 1 unresolved review thread: fix(ci): red check"
    rendered = slot_guard.render([draft, failing, unresolved])
    assert rendered.startswith("NOBODY WORKS ON IT:")
    assert draft.text in rendered
    assert failing.text in rendered
    assert unresolved.text in rendered


def test_trial_exits_zero_without_running_look(monkeypatch: pytest.MonkeyPatch) -> None:
    def fail_look(*_args: object, **_kwargs: object) -> list[slot_guard.Finding]:
        raise AssertionError("look should not run on --trial")

    monkeypatch.setattr(slot_guard, "look", fail_look)
    assert slot_guard.main(["--trial"]) == 0
