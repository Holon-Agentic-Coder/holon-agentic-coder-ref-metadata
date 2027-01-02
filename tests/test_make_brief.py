import re
from pathlib import Path
from typing import Any, Never

import make_brief
import pytest

REPO = "Holon-Agentic-Coder/holon-agentic-coder"
HEAD = "I-1796846907-hac-agent-turn-watches-tree/P-1796846939-CLA-CO5.5/E-1796847117-CLA-CO5.5/_"
CLOCK = re.compile(r"^Built at: \d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$", re.MULTILINE)


def pr(state: str = "OPEN", **fields: Any) -> dict[str, Any]:
    return {"number": 735, "title": "t", "url": "u", "headRefName": HEAD, "state": state, **fields}


def serve(payload: dict[str, Any]) -> make_brief.View:
    def view(repo: str, number: str) -> dict[str, Any]:
        assert (repo, number) == (REPO, "735")
        return payload

    return view


def run(argv: list[str], payload: dict[str, Any], capsys: pytest.CaptureFixture[str]) -> tuple[int, str, str]:
    code = make_brief.main(argv, view=serve(payload))
    captured = capsys.readouterr()
    return code, captured.out, captured.err


def test_a_merged_pr_yields_a_post_merge_brief_with_the_head_slug_worktree_preamble_and_clock(
    capsys: pytest.CaptureFixture[str],
) -> None:
    code, out, _ = run(["post-merge", "--pr", "735"], pr("MERGED", mergedAt="2026-12-09T20:53:51Z"), capsys)
    assert code == 0
    assert "Flow slug: hac-agent-turn-watches-tree" in out
    assert "Flow worktree: apps/holon-agentic-coder/flow-hac-agent-turn-watches-tree" in out
    assert make_brief.standing_preamble() in out
    assert CLOCK.search(out)


def test_cf_0021_a_merged_pr_refuses_a_resume_brief(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, err = run(["resume", "--pr", "735"], pr("MERGED"), capsys)
    assert code == 1 and out == ""
    assert "PR #735 is MERGED" in err


def test_a_queued_pr_refuses_a_resume_brief(capsys: pytest.CaptureFixture[str]) -> None:
    code, _, err = run(["resume", "--pr", "735"], pr(autoMergeRequest={"mergeMethod": "SQUASH"}), capsys)
    assert code == 1
    assert "queued to merge" in err


def test_an_open_pr_refuses_a_post_merge_brief_and_yields_a_resume_brief(capsys: pytest.CaptureFixture[str]) -> None:
    assert run(["post-merge", "--pr", "735"], pr(), capsys)[0] == 1
    code, out, _ = run(["resume", "--pr", "735"], pr(), capsys)
    assert code == 0
    assert "--checkpoint" in out and make_brief.CAPACITY_RULE in out
    assert make_brief.PR_TITLE_RULE in out


def test_a_gh_failure_fails_closed_with_exit_two(capsys: pytest.CaptureFixture[str]) -> None:
    def broken(repo: str, number: str) -> Never:
        raise make_brief.GhFailure("gh: HTTP 502")

    assert make_brief.main(["review", "--pr", "735"], view=broken) == 2
    assert "failing closed" in capsys.readouterr().err


def test_cf_0176_cf_0179_a_launch_brief_lists_the_wrapper_checks_capacity_rule_and_no_base_sha(
    capsys: pytest.CaptureFixture[str],
) -> None:
    argv = ["launch", "--issue", "holon-agentic-coder#999", "--intent", "todo/i.json", "--model", "claude-opus-5-5"]
    code, out, _ = run(argv, {}, capsys)
    assert code == 0
    source = make_brief.WRAPPER.read_text(encoding="utf-8")
    for name in make_brief.wrapper_checks(source):
        assert f"- {name}: " in out
    assert "coverage_refusal" in out and "full_suite_refusal" in out and "base_ci_refusal" in out
    assert make_brief.CAPACITY_RULE in out and make_brief.AWAIT_RULE in out
    assert not re.search(r"\b[0-9a-f]{8,40}\b", out)
    assert "--issue holon-agentic-coder#999" in out and "--model claude-opus-5-5" in out


def test_every_check_the_wrapper_runs_has_a_brief_description() -> None:
    source = make_brief.WRAPPER.read_text(encoding="utf-8")
    assert set(make_brief.wrapper_checks(source)) <= set(make_brief.WRAPPER_CHECKS)


def test_wrapper_checks_skip_local_helpers() -> None:
    source = "def is_overlap_refusal(x):\n    pass\nis_overlap_refusal(o)\nnew_gate_refusal(i)\n"
    assert make_brief.wrapper_checks(source) == ["new_gate_refusal"]


def test_a_missing_preamble_section_fails_closed(tmp_path: Path) -> None:
    doc = tmp_path / "subagents.md"
    doc.write_text("# Subagents\n\nno preamble here\n")
    with pytest.raises(make_brief.BriefRefused):
        make_brief.standing_preamble(doc)


def test_the_preamble_is_the_subagents_section_verbatim() -> None:
    text = make_brief.SUBAGENTS_DOC.read_text(encoding="utf-8")
    preamble = make_brief.standing_preamble()
    assert preamble.startswith("Every subagent brief includes this block verbatim.")
    assert preamble in text and "Never `git stash`" in preamble and "## Subagent names" not in preamble


def test_the_audit_brief_says_plainly_it_is_a_self_improvement_audit(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["audit"], {}, capsys)
    assert code == 0 and "This is a self-improvement audit" in out
    assert "isDraft: false" in out and "gh pr ready" in out and "never finish with a draft PR" in out
    assert make_brief.PR_TITLE_RULE in out


def test_review_brief_checks_pr_title_before_marking_ready(capsys: pytest.CaptureFixture[str]) -> None:
    code, out, _ = run(["review", "--pr", "735"], pr(), capsys)
    assert code == 0
    assert make_brief.PR_TITLE_RULE in out
    assert "feat(agy): 4 c2356" in out


def test_launch_without_issue_or_model_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as stopped:
        make_brief.main(["launch", "--intent", "todo/i.json"])
    assert stopped.value.code == 2
