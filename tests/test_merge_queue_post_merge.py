from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import engine_in_use
import merge_queue_post_merge
import merge_queue_watcher
import pytest
from fake_project_gh import FakeProjectGh

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def in_use(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    answers: list[list[str]] = []
    monkeypatch.setattr(engine_in_use, "reasons", lambda _root: answers.pop(0) if answers else [])
    return answers


def _page(nodes: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        "data": {
            "repository": {"mergeQueue": {"entries": {"totalCount": 0}}},
            "search": {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": nodes},
        }
    }


def _pr_node(number: int, merged_at: str, oid: str, head: str, title: str = "") -> dict[str, Any]:
    return {
        "number": number,
        "mergedAt": merged_at,
        "mergeCommit": {"oid": oid},
        "headRefName": head,
        "title": title or f"PR #{number}",
        "url": f"https://github.com/example/repo/pull/{number}",
    }


def _write_intent(todo_dir: Path, issue_number: int, slug: str) -> Path:
    todo_dir.mkdir(parents=True, exist_ok=True)
    path = todo_dir / f"intent-{issue_number}-{slug}.json"
    path.write_text(json.dumps({"slug": slug, "goal": "test", "issue_number": issue_number}) + "\n", encoding="utf-8")
    return path


DONE_BODY = "## Acceptance\n\n- [x] Done\n"


def _seed_state(state_path: Path, hac_pr: int = 800, coh_pr: int = 180) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(
        json.dumps(
            {
                "last_polled_at": "2026-12-13T21:00:00Z",
                "repos": {
                    "Holon-Agentic-Coder/holon-agentic-coder": {
                        "last_seen_merged_at": "2026-12-13T21:00:00Z",
                        "last_seen_prs": [hac_pr],
                    },
                    "Holon-Agentic-Coder/holon-coherence": {
                        "last_seen_merged_at": "2026-12-13T21:00:00Z",
                        "last_seen_prs": [coh_pr],
                    },
                },
            }
        ),
        encoding="utf-8",
    )


class RecordingRunner:
    def __init__(self, responses: dict[str, tuple[int, str, str]] | None = None) -> None:
        self.responses = responses or {}
        self.calls: list[list[str]] = []

    def __call__(self, argv: Sequence[str], _cwd: Path) -> tuple[int, str, str]:
        cmd = list(argv)
        self.calls.append(cmd)
        joined = " ".join(cmd)
        for key, result in self.responses.items():
            if key in joined:
                return result
        return 0, "", ""


def test_apply_executes_full_deterministic_pipeline_and_closes_proven_issues(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path)
    gh = FakeProjectGh()
    hac_item = gh.add_issue("holon-agentic-coder", 952, body=DONE_BODY)
    coh_item = gh.add_issue("holon-coherence", 953, body=DONE_BODY)
    _write_intent(tmp_path / "todo", 952, "hac-feat")
    _write_intent(tmp_path / "todo", 953, "coh-feat")

    pages = {
        "Holon-Agentic-Coder/holon-agentic-coder": [
            _page([_pr_node(801, "2026-12-13T21:30:00Z", "abc123456", "I-1-hac-feat/P-1/E-1/_")])
        ],
        "Holon-Agentic-Coder/holon-coherence": [
            _page([_pr_node(181, "2026-12-13T21:40:00Z", "def654321", "I-2-coh-feat/P-1/E-1/_")])
        ],
    }

    def fake_gh(args: Sequence[str]) -> str:
        text = " ".join(args)
        repo = (
            "Holon-Agentic-Coder/holon-agentic-coder"
            if "name=holon-agentic-coder" in text
            else "Holon-Agentic-Coder/holon-coherence"
        )
        return json.dumps(pages[repo][0])

    runner = RecordingRunner(
        {
            "main_ci_check.py": (0, "MAIN GREEN", ""),
            "check_required_checks.py": (0, "REQUIRED CHECKS OK", ""),
            "check_ty_pins.py": (0, "TY PIN OK", ""),
        }
    )

    rc = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once", "--apply"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        cmd_runner=runner,
        issue_gh=gh,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ci=MAIN GREEN" in out
    assert "issue holon-agentic-coder#952: closed" in out
    assert "issue holon-coherence#953: closed" in out
    assert gh.closed == [952, 953]
    assert gh.field_values[hac_item]["Status"] == "Done"
    assert gh.field_values[coh_item]["Status"] == "Done"
    delivered = "Delivered via PR #801 (`abc1234`, `I-1-hac-feat/P-1/E-1/_`); all acceptance items ticked."
    assert (952, delivered) in gh.comments

    hac_end = next(
        i
        for i, cmd in enumerate(runner.calls)
        if "post_merge_prune.py" in " ".join(cmd) and "holon-agentic-coder" in " ".join(cmd)
    )
    hac_cmds = [" ".join(c) for c in runner.calls[: hac_end + 1]]
    expected_order = [
        "main_ci_check.py",
        "sync_main.py",
        "install_holon.py --holon-only --no-sync",
        "check_required_checks.py",
        "check_ty_pins.py",
        "post_merge_prune.py",
    ]
    positions = [next(idx for idx, line in enumerate(hac_cmds) if needle in line) for needle in expected_order]
    assert positions == sorted(positions)
    assert positions[2] == positions[1] + 1
    assert "--no-sweep" in hac_cmds[positions[-1]]
    assert not any("stamp.py" in " ".join(c) or "harness_commit.py" in " ".join(c) for c in runner.calls)

    coh_cmds = [" ".join(c) for c in runner.calls[hac_end + 1 :]]
    assert any("install_coherence.py --no-sync" in line for line in coh_cmds)


def test_partial_acceptance_and_unidentified_prs_keep_issues_open_with_notes(tmp_path: Path) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder", 954, body="## Acceptance\n\n- [x] First\n- [ ] Second\n")
    _write_intent(tmp_path / "todo", 954, "multi-a")
    prs = [
        merge_queue_post_merge.MergedPull(810, "2026-12-13T21:10:00Z", "1111111aaaa", "I-1-multi-a/_"),
        merge_queue_post_merge.MergedPull(811, "2026-12-13T21:20:00Z", "2222222bbbb", "I-2-orphan/_"),
    ]
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", prs, cmd_runner=RecordingRunner(), issue_gh=gh
    )
    assert [(u.issue, u.action) for u in result.issue_updates] == [("holon-agentic-coder#954", "noted")]
    assert gh.closed == []
    assert (954, "PR #810 merged (1111111); 1 acceptance item(s) remain open.") in gh.comments
    assert any("PR #811 (I-2-orphan/_): no issue identified" in alert for alert in result.alerts)


def test_a_failing_issue_update_is_alerted_and_does_not_stop_the_batch(tmp_path: Path) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder", 955, body=DONE_BODY)
    gh.add_issue("holon-agentic-coder", 956, body=DONE_BODY)
    _write_intent(tmp_path / "todo", 955, "first")
    _write_intent(tmp_path / "todo", 956, "second")
    gh.fail_on = "issue close 955"
    prs = [
        merge_queue_post_merge.MergedPull(820, "2026-12-13T21:10:00Z", "1111111aaaa", "I-1-first/_"),
        merge_queue_post_merge.MergedPull(821, "2026-12-13T21:20:00Z", "2222222bbbb", "I-2-second/_"),
    ]
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", prs, cmd_runner=RecordingRunner(), issue_gh=gh
    )
    assert [(u.issue, u.action) for u in result.issue_updates] == [
        ("holon-agentic-coder#955", "failed"),
        ("holon-agentic-coder#956", "closed"),
    ]
    assert any("issue holon-agentic-coder#955 not updated after PR #820" in alert for alert in result.alerts)


def test_main_red_alerts_and_keeps_issue_open_without_guessing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path)
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder", 956, body=DONE_BODY)
    _write_intent(tmp_path / "todo", 956, "red-pr")

    def fake_gh(args: Sequence[str]) -> str:
        if "name=holon-agentic-coder" in " ".join(args):
            return json.dumps(_page([_pr_node(812, "2026-12-13T21:30:00Z", "deadbeef1", "I-3-red-pr/_")]))
        return json.dumps(_page([]))

    red_msg = (
        "MAIN RED: Holon-Agentic-Coder/holon-agentic-coder `deadbeef` failing test; "
        "first red at PR #812; issue holon-agentic-coder#999\n"
        "HOLD LAUNCHES: Holon-Agentic-Coder/holon-agentic-coder until holon-agentic-coder#999 is fixed"
    )
    runner = RecordingRunner({"main_ci_check.py": (1, red_msg, "")})

    rc = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once", "--apply"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        cmd_runner=runner,
        issue_gh=gh,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ci=MAIN RED" in out
    assert "ALERT: MAIN RED:" in out
    assert "ALERT: HOLD LAUNCHES:" in out
    assert "issue holon-agentic-coder#956: noted" in out
    assert gh.closed == []
    assert any(number == 956 and "MAIN RED" in text for number, text in gh.comments)


def test_sync_main_failure_fails_closed_without_closing_or_advancing_cursor(tmp_path: Path) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path, hac_pr=800)
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder", 957, body=DONE_BODY)
    _write_intent(tmp_path / "todo", 957, "sync-fail")

    def fake_gh(args: Sequence[str]) -> str:
        if "name=holon-agentic-coder" in " ".join(args):
            return json.dumps(_page([_pr_node(815, "2026-12-13T21:30:00Z", "abc9999", "I-4-sync-fail/_")]))
        return json.dumps(_page([]))

    runner = RecordingRunner({"sync_main.py": (1, "", "dirty main worktree")})
    report, applied = merge_queue_watcher.poll_once(
        repos=("Holon-Agentic-Coder/holon-agentic-coder",),
        state_path=state_path,
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        apply_fn=lambda repo, prs: merge_queue_post_merge.apply_post_merge_batch(
            tmp_path, repo, prs, cmd_runner=runner, issue_gh=gh
        ),
    )
    assert report.errors
    assert applied[0].alerts == ["sync_main failed for Holon-Agentic-Coder/holon-agentic-coder: dirty main worktree"]
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["repos"]["Holon-Agentic-Coder/holon-agentic-coder"]["last_seen_prs"] == [800]
    assert [call[3].rsplit("/", 1)[-1] for call in runner.calls] == ["main_ci_check.py", "sync_main.py"]
    assert gh.closed == [] and gh.calls == []


def test_apply_runs_the_ledger_promotion_step_per_target_and_alerts_on_failure(tmp_path: Path) -> None:
    runner = RecordingRunner(
        {
            "main_ci_check.py": (0, "MAIN GREEN", ""),
            "ledger_promotion.py": (1, "LEDGER PROMOTION x: failed; promotion changed paths outside", ""),
        }
    )
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path,
        "Holon-Agentic-Coder/holon-coherence",
        [],
        cmd_runner=runner,
        issue_gh=FakeProjectGh(),
    )
    promotion_calls = [call for call in runner.calls if "ledger_promotion.py" in " ".join(call)]
    assert len(promotion_calls) == 1
    assert "--dry-run" not in promotion_calls[0]
    assert "ledger_promotion:exit-1" in result.steps
    assert any(alert.startswith("LEDGER PROMOTION") for alert in result.alerts)


def test_ledger_promotion_prs_are_skipped_and_the_rest_of_the_batch_is_pruned_and_closed(tmp_path: Path) -> None:
    gh = FakeProjectGh()
    gh.add_issue("holon-agentic-coder", 957, body=DONE_BODY)
    _write_intent(tmp_path / "todo", 957, "flow-a")
    prs = [
        merge_queue_post_merge.MergedPull(
            830, "2026-12-13T21:10:00Z", "1111111aaaa", "holon-ledger-promote/2026-12-13T21-00-00Z"
        ),
        merge_queue_post_merge.MergedPull(831, "2026-12-13T21:20:00Z", "2222222bbbb", "I-1-flow-a/_"),
    ]
    runner = RecordingRunner()
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", prs, cmd_runner=runner, issue_gh=gh
    )
    prune_calls = [" ".join(call) for call in runner.calls if "post_merge_prune.py" in " ".join(call)]
    assert len(prune_calls) == 1
    assert "--pr 831" in prune_calls[0] and "--pr 830" not in prune_calls[0]
    assert [(u.issue, u.action) for u in result.issue_updates] == [("holon-agentic-coder#957", "closed")]
    assert not any("no issue identified" in alert for alert in result.alerts)
    assert [step for step in result.steps if step.startswith("ledger_promotion_prs:")] == [
        "ledger_promotion_prs:#830:ledger promotion, nothing to prune"
    ]


def test_a_batch_of_only_ledger_promotion_prs_runs_no_prune_and_no_alert(tmp_path: Path) -> None:
    prs = [
        merge_queue_post_merge.MergedPull(840, "2026-12-13T21:10:00Z", "1111111aaaa", "holon-ledger-promote/x"),
    ]
    runner = RecordingRunner()
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", prs, cmd_runner=runner, issue_gh=FakeProjectGh()
    )
    assert not any("post_merge_prune.py" in " ".join(call) for call in runner.calls)
    assert result.alerts == []
    assert result.pruned is False


@pytest.mark.parametrize(("answers", "ran"), [([["flow x"]], []), ([[], ["flow x"]], ["main_ci_check.py"])])
def test_a_live_flow_postpones_the_fast_forward_and_everything_after_it(
    tmp_path: Path, in_use: list[list[str]], answers: list[list[str]], ran: list[str]
) -> None:
    in_use.extend(answers)
    gh, runner = FakeProjectGh(), RecordingRunner()
    pull = merge_queue_watcher.MergedPull(816, "2026-12-13T21:30:00Z", "abc9999", "I-4-late/_")
    applied = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", [pull], cmd_runner=runner, issue_gh=gh
    )
    assert applied.prune_exit_code == merge_queue_post_merge.POSTPONED_EXIT
    assert "POSTPONED" in applied.alerts[0] and "flow x" in applied.alerts[0]
    assert [call[3].rsplit("/", 1)[-1] for call in runner.calls] == ran
    assert gh.calls == []


def test_an_issue_whose_merge_was_handled_is_not_written_again(tmp_path: Path) -> None:
    gh, runner = FakeProjectGh(), RecordingRunner()
    gh.add_issue("holon-agentic-coder", 958, body="## Acceptance\n\n- [ ] Open\n")
    _write_intent(tmp_path / "todo", 958, "handled")
    pull = merge_queue_watcher.MergedPull(817, "2026-12-13T21:30:00Z", "abc9999", "I-4-handled/_")
    merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", [pull], cmd_runner=runner, issue_gh=gh, handled={817}
    )
    assert gh.comments == []
    assert any("install_holon.py" in " ".join(call) for call in runner.calls)
