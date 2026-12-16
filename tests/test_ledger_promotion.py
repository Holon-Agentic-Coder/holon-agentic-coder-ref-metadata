from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path

import ledger_promotion
import pytest

REPO = "Holon-Agentic-Coder/holon-agentic-coder"
TRACKED = "holon-knowledge/ledger/plans.jsonl\0holon-knowledge/ledger/pending/plans/I-1.jsonl\0"
PROMOTE_RESULT = {
    "root_intents": 12,
    "every": 10,
    "forced": False,
    "threshold_met": True,
    "appended": {"plans": 3},
    "deleted": ["holon-knowledge/ledger/pending/plans/I-1.jsonl"],
    "held": ["holon-knowledge/ledger/pending/plans/I-2.jsonl"],
}


class Runner:
    def __init__(self, responses: dict[str, tuple[int, str, str]] | None = None) -> None:
        self.responses = responses or {}
        self.calls: list[str] = []

    def __call__(self, argv: Sequence[str], _cwd: Path) -> tuple[int, str, str]:
        joined = " ".join(argv)
        self.calls.append(joined)
        for key, result in self.responses.items():
            if key in joined:
                return result
        return 0, "", ""

    def ran(self, needle: str) -> bool:
        return any(needle in call for call in self.calls)


def _root(tmp_path: Path) -> Path:
    (tmp_path / "apps" / "holon-agentic-coder").mkdir(parents=True)
    return tmp_path


def _happy(**overrides: tuple[int, str, str]) -> Runner:
    responses = {
        "gh pr list": (0, "feature-branch\n", ""),
        "ls-tree": (0, "holon-knowledge/ledger/pending/plans/I-1.jsonl\n", ""),
        "ledger promote": (0, json.dumps(PROMOTE_RESULT) + "\n", ""),
        "diff --no-renames": (0, TRACKED, ""),
        "ls-files --others": (0, "", ""),
        "gh pr create": (0, "https://github.com/x/y/pull/9\n", ""),
    }
    responses.update(overrides)
    return Runner(responses)


def test_promotes_ledger_paths_to_a_stamped_branch_and_opens_a_pull_request(tmp_path: Path) -> None:
    runner = _happy()
    outcome = ledger_promotion.promote_repo(
        _root(tmp_path), REPO, apply=True, runner=runner, stamp="2026-12-17T01-02-03Z"
    )
    assert outcome.status == "promoted"
    assert outcome.branch == "holon-ledger-promote/2026-12-17T01-02-03Z"
    assert outcome.pr_url == "https://github.com/x/y/pull/9"
    assert outcome.appended == {"plans": 3}
    assert outcome.held == ["holon-knowledge/ledger/pending/plans/I-2.jsonl"]
    assert runner.ran("worktree add --detach")
    assert runner.ran("git add -- holon-knowledge/ledger")
    assert runner.ran("git push origin HEAD:refs/heads/holon-ledger-promote/2026-12-17T01-02-03Z")
    assert runner.ran("worktree remove --force")


def test_never_pushes_to_main_merges_or_enables_auto_merge(tmp_path: Path) -> None:
    runner = _happy()
    ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner, stamp="s")
    joined = "\n".join(runner.calls)
    assert "refs/heads/main " not in joined + " "
    assert "pr merge" not in joined
    assert "--auto" not in joined
    assert "--no-verify" not in joined
    assert "git add -A" not in joined
    assert "git stash" not in joined


def test_an_open_promotion_pull_request_skips_before_any_worktree_is_made(tmp_path: Path) -> None:
    runner = _happy(**{"gh pr list": (0, "feature\nholon-ledger-promote/old\n", "")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.status == "skipped"
    assert "holon-ledger-promote/old" in outcome.detail
    assert not runner.ran("worktree add")
    assert not runner.ran("push")


def test_no_pending_fragments_skips_without_a_worktree(tmp_path: Path) -> None:
    runner = _happy(**{"ls-tree": (0, "holon-knowledge/ledger/pending/README.md\n", "")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.status == "skipped"
    assert not runner.ran("worktree add")


def test_a_change_outside_the_ledger_fails_closed_and_still_removes_the_worktree(tmp_path: Path) -> None:
    runner = _happy(**{"diff --no-renames": (0, "holon-knowledge/ledger/plans.jsonl\0src/app.py\0", "")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.failed
    assert "src/app.py" in outcome.detail
    assert not runner.ran("push")
    assert not runner.ran("gh pr create")
    assert runner.ran("worktree remove --force")


def test_an_untracked_file_outside_the_ledger_is_listed_with_the_tracked_changes() -> None:
    paths = ledger_promotion.changed_paths("holon-knowledge/ledger/a.jsonl\0src/old.py\0", "docs/new.md\0")
    assert paths == ["holon-knowledge/ledger/a.jsonl", "src/old.py", "docs/new.md"]
    assert ledger_promotion.paths_outside_ledger(paths) == ["src/old.py", "docs/new.md"]


def test_a_path_outside_the_ledger_is_detected_from_its_old_name_after_a_rename(tmp_path: Path) -> None:
    runner = _happy(**{"diff --no-renames": (0, "src/old.py\0holon-knowledge/ledger/new.jsonl\0", "")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.failed
    assert "src/old.py" in outcome.detail


def test_dry_run_reports_what_would_be_promoted_and_publishes_nothing(tmp_path: Path) -> None:
    runner = _happy()
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=False, runner=runner)
    assert outcome.status == "would-promote"
    assert outcome.appended == {"plans": 3}
    for forbidden in ("git commit", "push", "gh pr create", "switch -c"):
        assert not runner.ran(forbidden)
    assert runner.ran("worktree remove --force")


def test_below_threshold_leaves_the_checkout_unchanged_and_skips(tmp_path: Path) -> None:
    below = dict(PROMOTE_RESULT, threshold_met=False, appended={}, deleted=[], held=[], root_intents=3)
    runner = _happy(**{"ledger promote": (0, json.dumps(below), ""), "diff --no-renames": (0, "", "")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.status == "skipped"
    assert "3/10" in outcome.detail
    assert not runner.ran("push")


def test_force_is_passed_through_to_holon_ledger_promote(tmp_path: Path) -> None:
    runner = _happy()
    ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=False, force=True, runner=runner)
    assert runner.ran("ledger promote --json --target-worktree")
    assert runner.ran("--force")


def test_a_failing_promote_command_fails_the_run_without_publishing(tmp_path: Path) -> None:
    runner = _happy(**{"ledger promote": (1, "", "snapshot changed")})
    outcome = ledger_promotion.promote_repo(_root(tmp_path), REPO, apply=True, runner=runner)
    assert outcome.failed
    assert not runner.ran("push")
    assert runner.ran("worktree remove --force")


def test_main_exit_code_is_nonzero_when_any_target_fails(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    runner = _happy(**{"ls-files --others": (0, "elsewhere.txt\0", "")})
    code = ledger_promotion.main(["--root", str(_root(tmp_path)), "--repo", REPO, "--dry-run"], runner=runner)
    assert code == 1
    assert "LEDGER PROMOTION" in capsys.readouterr().out
