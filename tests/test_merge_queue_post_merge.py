from __future__ import annotations

import json
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import merge_queue_post_merge
import merge_queue_watcher
import pytest

NOW = datetime(2026, 12, 13, 22, 0, 0, tzinfo=UTC)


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


def _write_bean(beans_dir: Path, bean_id: str, slug: str, *, status: str, acceptance_lines: list[str]) -> Path:
    beans_dir.mkdir(parents=True, exist_ok=True)
    path = beans_dir / f"holon-agentic-coder-ref-metadata-{bean_id}--{slug}.md"
    path.write_text(
        "\n".join(
            [
                "---",
                f"# holon-agentic-coder-ref-metadata-{bean_id}",
                f'title: "{slug}"',
                f"status: {status}",
                "type: task",
                "priority: high",
                "created_at: 2026-12-13T20:00:00Z",
                "updated_at: 2026-12-13T20:00:00Z",
                "---",
                "",
                "## Notes",
                "",
                "- 2026-12-13T20:00:00Z: initial note.",
                "",
                "## Acceptance",
                "",
                *acceptance_lines,
                "",
                "## Resolution",
                "",
            ]
        ),
        encoding="utf-8",
    )
    return path


def _write_intent(todo_dir: Path, bean_id: str, slug: str) -> Path:
    todo_dir.mkdir(parents=True, exist_ok=True)
    path = todo_dir / f"intent-{bean_id}-{slug}.json"
    path.write_text(json.dumps({"slug": slug, "goal": "test"}) + "\n", encoding="utf-8")
    return path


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


def test_apply_executes_full_deterministic_pipeline_and_closes_proven_beans(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path)
    hac_bean = _write_bean(
        tmp_path / ".beans", "0952", "hac-feat", status="in-progress", acceptance_lines=["- [x] Done"]
    )
    coh_bean = _write_bean(
        tmp_path / ".beans", "0953", "coh-feat", status="in-progress", acceptance_lines=["- [x] Done"]
    )
    _write_intent(tmp_path / "todo", "0952", "hac-feat")
    _write_intent(tmp_path / "todo", "0953", "coh-feat")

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
            "intent_coverage.py": (0, "", ""),
        }
    )

    rc = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once", "--apply"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        cmd_runner=runner,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ci=MAIN GREEN" in out
    assert "bean 0952: closed" in out
    assert "bean 0953: closed" in out
    assert "Delivered via PR #801 (`abc1234`" in hac_bean.read_text(encoding="utf-8")
    assert "Delivered via PR #181 (`def6543`" in coh_bean.read_text(encoding="utf-8")

    hac_end = next(
        i
        for i, cmd in enumerate(runner.calls)
        if "harness_commit.py" in " ".join(cmd) and "holon-agentic-coder" in " ".join(cmd)
    )
    hac_cmds = [" ".join(c) for c in runner.calls[: hac_end + 1]]
    expected_order = [
        "sync_main.py",
        "main_ci_check.py",
        "check_required_checks.py",
        "check_ty_pins.py",
        "install_holon.py --holon-only --no-sync",
        "intent_coverage.py --bean 0952 --check-closure --pr 801",
        "stamp.py status 0952 completed",
        "post_merge_prune.py",
        "prioritise_beans.py",
        "harness_commit.py",
    ]
    positions = [next(idx for idx, line in enumerate(hac_cmds) if needle in line) for needle in expected_order]
    assert positions == sorted(positions)
    assert "--no-sweep" in hac_cmds[positions[7]]

    coh_cmds = [" ".join(c) for c in runner.calls[hac_end + 1 :]]
    assert any("install_coherence.py --no-sync" in line for line in coh_cmds)
    assert any("stamp.py status 0953 completed" in line for line in coh_cmds)
    assert any(".beans/bean-triage-prioritisation.md" in line for line in coh_cmds if "harness_commit.py" in line)


def test_multi_slice_and_unproven_coverage_preserve_bean_with_clock_note(tmp_path: Path) -> None:
    partial_bean = _write_bean(
        tmp_path / ".beans",
        "0954",
        "multi-a",
        status="in-progress",
        acceptance_lines=["- [x] First", "- [ ] Second"],
    )
    unproven_bean = _write_bean(
        tmp_path / ".beans",
        "0955",
        "multi-b",
        status="in-progress",
        acceptance_lines=["- [x] First"],
    )
    _write_intent(tmp_path / "todo", "0954", "multi-a")
    (tmp_path / "todo" / "intent-coverage-0955-multi-b.json").write_text("{}\n", encoding="utf-8")

    runner = RecordingRunner(
        {
            "intent_coverage.py --bean 0954": (0, "", ""),
            "intent_coverage.py --bean 0955": (2, "", "Bean 0955 cannot close: 1 item open"),
        }
    )
    prs = [
        merge_queue_post_merge.MergedPull(810, "2026-12-13T21:10:00Z", "1111111aaaa", "I-1-multi-a/_"),
        merge_queue_post_merge.MergedPull(811, "2026-12-13T21:20:00Z", "2222222bbbb", "I-2-multi-b/_"),
    ]
    result = merge_queue_post_merge.apply_post_merge_batch(
        tmp_path, "Holon-Agentic-Coder/holon-agentic-coder", prs, cmd_runner=runner
    )
    assert [(u.bean_id, u.action) for u in result.bean_updates] == [("0954", "noted"), ("0955", "noted")]
    assert "status: in-progress" in partial_bean.read_text(encoding="utf-8")
    assert "status: in-progress" in unproven_bean.read_text(encoding="utf-8")
    cmds = [" ".join(c) for c in runner.calls]
    assert not any("stamp.py status" in c for c in cmds)
    assert any("stamp.py note 0954" in c and "1 acceptance item(s) remain open" in c for c in cmds)
    assert any("stamp.py note 0955" in c and "closure unverified" in c for c in cmds)
    assert any("bean 0955 kept open after PR #811" in alert for alert in result.alerts)


def test_main_red_alerts_and_keeps_bean_open_without_guessing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path)
    bean = _write_bean(tmp_path / ".beans", "0956", "red-pr", status="in-progress", acceptance_lines=["- [x] Done"])
    crit = _write_bean(tmp_path / ".beans", "0999", "main-red", status="todo", acceptance_lines=["- [ ] Fix"])
    _write_intent(tmp_path / "todo", "0956", "red-pr")

    def fake_gh(args: Sequence[str]) -> str:
        if "name=holon-agentic-coder" in " ".join(args):
            return json.dumps(_page([_pr_node(812, "2026-12-13T21:30:00Z", "deadbeef1", "I-3-red-pr/_")]))
        return json.dumps(_page([]))

    red_msg = (
        f"MAIN RED: Holon-Agentic-Coder/holon-agentic-coder `deadbeef` failing test; "
        f"first red at PR #812; bean {crit.name}\n"
        f"HOLD LAUNCHES: Holon-Agentic-Coder/holon-agentic-coder until {crit.name} is fixed"
    )
    runner = RecordingRunner(
        {
            "main_ci_check.py": (1, red_msg, ""),
            "intent_coverage.py": (0, "", ""),
        }
    )

    rc = merge_queue_watcher.main(
        ["--root", str(tmp_path), "--once", "--apply"],
        gh_call=fake_gh,
        now_fn=lambda: NOW,
        cmd_runner=runner,
    )
    assert rc == 0
    out = capsys.readouterr().out
    assert "ci=MAIN RED" in out
    assert "ALERT: MAIN RED:" in out
    assert "ALERT: HOLD LAUNCHES:" in out
    assert "bean 0956: noted" in out
    assert "status: in-progress" in bean.read_text(encoding="utf-8")
    cmds = [" ".join(c) for c in runner.calls]
    assert not any("stamp.py status 0956 completed" in c for c in cmds)
    assert any("stamp.py note 0956" in c and "MAIN RED" in c for c in cmds)
    commit_cmd = next(c for c in cmds if "harness_commit.py" in c)
    assert crit.name in commit_cmd
    assert bean.name in commit_cmd


def test_sync_main_failure_fails_closed_without_closing_or_advancing_cursor(tmp_path: Path) -> None:
    state_path = tmp_path / ".subagent" / "merge_queue_watcher_state.json"
    _seed_state(state_path, hac_pr=800)
    _write_bean(tmp_path / ".beans", "0957", "sync-fail", status="in-progress", acceptance_lines=["- [x] Done"])
    _write_intent(tmp_path / "todo", "0957", "sync-fail")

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
            tmp_path, repo, prs, cmd_runner=runner
        ),
    )
    assert report.errors
    assert applied[0].alerts == ["sync_main failed for Holon-Agentic-Coder/holon-agentic-coder: dirty main worktree"]
    saved = json.loads(state_path.read_text(encoding="utf-8"))
    assert saved["repos"]["Holon-Agentic-Coder/holon-agentic-coder"]["last_seen_prs"] == [800]
    assert len(runner.calls) == 1
