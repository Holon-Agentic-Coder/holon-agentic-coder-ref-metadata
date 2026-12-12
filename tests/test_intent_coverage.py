import json
import subprocess
import sys
from pathlib import Path
from typing import Never

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import intent_coverage  # noqa: E402
import run_holon_flow  # noqa: E402

BEAN_0574 = """# 0574

## Acceptance

- [ ] Refresh both goal copies when a resume re-reads the intent file: `context.intent_data.goal` and
      `context.stage_results.intent.payload.intent.goal`.
- [ ] A goal without the self-explaining-code sentence is refused.
"""
INTENT_0574_MISSING_SECOND_COPY = [
    "A resume re-reads the intent file and refreshes context.intent_data.goal.",
    "A goal without the self-explaining-code sentence is refused.",
]
INTENT_0574_COMPLETE = [
    "A resume re-reads the intent file and refreshes both goal copies: context.intent_data.goal and "
    "context.stage_results.intent.payload.intent.goal.",
    "A goal without the self-explaining-code sentence is refused.",
]

BEAN_0570 = """# 0570

## Check

- Remove the auto-injection; a test proves an intent touching the budget file without the field is refused.
- Target CI: a PR changing the budget file fails unless it carries the `module-budget-change` label applied by the
  maintainer account, and the intent has the field.

## Common acceptance

- The check is proven to fail on a real or reconstructed violation before it is trusted.
"""
INTENT_0570_MISSING_CI_READ = [
    "The auto-injection of module_budget_change is removed; a test proves an intent touching the budget file without "
    "the field is refused.",
    "The check is proven to fail on a real or reconstructed violation before it is trusted.",
]
INTENT_0570_COMPLETE = INTENT_0570_MISSING_CI_READ + [
    "Target CI: a PR changing the budget file fails unless it carries the module-budget-change label applied by the "
    "maintainer account, and the intent has the field.",
]

BEAN_0558 = """# 0558

## Gaps to close

1. **Fails open.** With no merge base the check prints skipped and exits 0; in CI it must fail when origin/main is
   missing.
2. **No count.** Emit the docstring and comment counts in the CI job summary and in the calibration report.
3. **Run in Stage 3.** The gate must run in the executor turn before the push (pre-push), not only in CI.
"""
INTENT_0558_FAIL_CLOSED_ONLY = [
    "With no merge base the check fails in CI when origin/main is missing instead of skipping and exiting 0.",
    "The check reports per-file docstring and comment counts.",
]
INTENT_0558_COMPLETE = INTENT_0558_FAIL_CLOSED_ONLY + [
    "The docstring and comment counts are emitted in the CI job summary and in the calibration report.",
    "The gate runs in the executor turn before the push (pre-push), not only in CI.",
]


def missing_for(bean_markdown: str, intent_list: list[str], mapping: dict[str, str] | None = None) -> list[str]:
    return intent_coverage.uncovered_items(intent_coverage.bean_items(bean_markdown), intent_list, mapping or {})


def test_bean_0574_missing_second_goal_copy_is_refused_and_complete_passes() -> None:
    missing = missing_for(BEAN_0574, INTENT_0574_MISSING_SECOND_COPY)
    assert len(missing) == 1 and "stage_results" in missing[0]
    assert missing_for(BEAN_0574, INTENT_0574_COMPLETE) == []


def test_bean_0570_missing_ci_read_is_refused_and_complete_passes() -> None:
    missing = missing_for(BEAN_0570, INTENT_0570_MISSING_CI_READ)
    assert len(missing) == 1 and missing[0].startswith("Target CI")
    assert missing_for(BEAN_0570, INTENT_0570_COMPLETE) == []


def test_bean_0558_missing_summary_calibration_and_pre_push_is_refused_and_complete_passes() -> None:
    missing = missing_for(BEAN_0558, INTENT_0558_FAIL_CLOSED_ONLY)
    assert len(missing) == 2
    assert any("job summary" in item for item in missing)
    assert any("pre-push" in item for item in missing)
    assert missing_for(BEAN_0558, INTENT_0558_COMPLETE) == []


def test_extraction_reads_checkboxes_bullets_numbers_table_rows_and_ignores_other_sections() -> None:
    markdown = (
        "## Problem\n\n- not an item\n\n## Acceptance\n\n- [x] first\n  continued\n* second\n3. third\n\n"
        "| a | b |\n| :-- | :-- |\n| row one | cell |\n\n## Notes\n\n- ignored\n"
    )
    assert intent_coverage.bean_items(markdown) == ["first continued", "second", "third", "a b", "row one cell"]


def test_an_explicit_mapping_covers_an_item_the_fuzzy_match_rejects() -> None:
    items = intent_coverage.bean_items(BEAN_0574)
    unrelated = "Resume keeps the checkpoint consistent."
    bean_item = items[0]
    assert missing_for(BEAN_0574, ["x", INTENT_0574_COMPLETE[1], unrelated]) == [bean_item]
    assert missing_for(BEAN_0574, ["x", INTENT_0574_COMPLETE[1], unrelated], {bean_item: unrelated}) == []


def test_a_mapping_to_an_item_the_intent_lacks_does_not_cover() -> None:
    bean_item = intent_coverage.bean_items(BEAN_0574)[0]
    assert missing_for(BEAN_0574, ["x", INTENT_0574_COMPLETE[1]], {bean_item: "not in the intent"}) == [bean_item]


def harness(tmp_path: Path, bean_id: str, bean_markdown: str, mapping: dict[str, object] | None = None) -> Path:
    (tmp_path / ".beans").mkdir()
    (tmp_path / ".beans" / f"proj-{bean_id}--title.md").write_text(bean_markdown)
    if mapping is not None:
        (tmp_path / "todo").mkdir()
        (tmp_path / "todo" / f"intent-coverage-{bean_id}.json").write_text(json.dumps(mapping))
    return tmp_path


def test_coverage_refusal_names_the_unmatched_items(tmp_path: Path) -> None:
    root = harness(tmp_path, "0574", BEAN_0574)
    intent = {"slug": "s", "goal": "g", "acceptance_criteria": INTENT_0574_MISSING_SECOND_COPY}
    refusal = intent_coverage.coverage_refusal(intent, "0574", root)
    assert refusal and "1 of 2" in refusal and "stage_results" in refusal
    assert (
        intent_coverage.coverage_refusal({**intent, "acceptance_criteria": INTENT_0574_COMPLETE}, "0574", root) is None
    )


def test_the_mapping_file_in_todo_is_honoured(tmp_path: Path) -> None:
    bean_item = intent_coverage.bean_items(BEAN_0574)[0]
    unrelated = "Resume keeps the checkpoint consistent."
    root = harness(tmp_path, "0574", BEAN_0574, {bean_item: unrelated})
    intent = {"acceptance_criteria": [unrelated, INTENT_0574_COMPLETE[1]]}
    assert intent_coverage.coverage_refusal(intent, "0574", root) is None


def test_two_slices_of_one_bean_use_their_own_coverage_files(tmp_path: Path) -> None:
    bean_item = intent_coverage.bean_items(BEAN_0574)[0]
    unrelated = "Resume keeps the checkpoint consistent."
    other = "Another unrelated criterion."
    root = harness(tmp_path, "0574", BEAN_0574, {})
    todo = root / "todo"
    (todo / "intent-coverage-0574-slice-a.json").write_text(json.dumps({bean_item: unrelated}))
    (todo / "intent-coverage-0574-slice-b.json").write_text(json.dumps({bean_item: other}))
    criteria = [INTENT_0574_COMPLETE[1]]
    slice_a = {"slug": "slice-a", "acceptance_criteria": [unrelated, *criteria]}
    slice_b = {"slug": "slice-b", "acceptance_criteria": [unrelated, *criteria]}
    assert intent_coverage.coverage_refusal(slice_a, "0574", root) is None
    refusal = intent_coverage.coverage_refusal(slice_b, "0574", root)
    assert refusal and "todo/intent-coverage-0574-slice-b.json" in refusal
    fallback = {"slug": "slice-c", "acceptance_criteria": [unrelated, *criteria]}
    fallback_refusal = intent_coverage.coverage_refusal(fallback, "0574", root)
    assert fallback_refusal is not None
    assert "todo/intent-coverage-0574.json" in fallback_refusal


def test_an_unknown_bean_or_a_bean_without_a_section_refuses(tmp_path: Path) -> None:
    unknown = intent_coverage.coverage_refusal({}, "9999", tmp_path)
    assert unknown is not None
    assert "no file" in unknown
    root = harness(tmp_path, "0001", "# empty\n")
    sectionless = intent_coverage.coverage_refusal({}, "0001", root)
    assert sectionless is not None
    assert "bean has no acceptance section" in sectionless


def test_a_recognised_section_without_items_refuses_with_a_different_message(tmp_path: Path) -> None:
    root = harness(tmp_path, "0002", "## Acceptance\n\nprose only\n")
    refusal = intent_coverage.coverage_refusal({}, "0002", root)
    assert refusal is not None
    assert "lists no acceptance items" in refusal


@pytest.mark.parametrize(
    "heading",
    [
        "Acceptance Criteria",
        "Acceptance criteria",
        "ACCEPTANCE (all)",
        "Done when",
        "Checks",
        "Next steps",
        "Gaps to close",
    ],
)
def test_headings_match_case_insensitively_by_prefix(heading: str) -> None:
    assert intent_coverage.bean_items(f"## {heading}\n\n- one item\n") == ["one item"]
    assert intent_coverage.has_acceptance_section(f"## {heading}\n")


AUDIT_BEAN_0742 = """# 0742

## Notes

Evidence from the audit.

### Acceptance

- The wrapper reads nested acceptance headings.
- A refusal names the bean.

### Evidence

- not an item

## Resolution

- not an item either
"""


def test_an_h3_acceptance_nested_under_notes_is_a_section(tmp_path: Path) -> None:
    assert intent_coverage.has_acceptance_section(AUDIT_BEAN_0742)
    assert intent_coverage.bean_items(AUDIT_BEAN_0742) == [
        "The wrapper reads nested acceptance headings.",
        "A refusal names the bean.",
    ]
    root = harness(tmp_path, "0742", AUDIT_BEAN_0742)
    intent = {"acceptance_criteria": intent_coverage.bean_items(AUDIT_BEAN_0742)}
    assert intent_coverage.coverage_refusal(intent, "0742", root) is None


@pytest.mark.parametrize("level", ["##", "###", "####"])
@pytest.mark.parametrize("name", ["Acceptance", "Acceptance Criteria"])
def test_acceptance_headings_count_at_levels_two_to_four(level: str, name: str) -> None:
    assert intent_coverage.bean_items(f"{level} {name}\n\n- one item\n") == ["one item"]
    assert intent_coverage.has_acceptance_section(f"{level} {name}\n")


def test_a_deeper_heading_stays_inside_the_section_and_a_same_level_one_ends_it() -> None:
    markdown = "### Acceptance\n\n- first\n\n#### Part two\n\n- second\n\n### Evidence\n\n- outside\n"
    assert intent_coverage.bean_items(markdown) == ["first", "second"]


def test_level_one_and_level_five_headings_are_not_sections() -> None:
    assert not intent_coverage.has_acceptance_section("# Acceptance\n\n##### Acceptance\n")


def test_unrelated_headings_are_not_sections() -> None:
    assert not intent_coverage.has_acceptance_section("## Problem\n\n## Notes\n")


def test_a_mapping_to_an_unrelated_criterion_is_refused() -> None:
    bean_item = intent_coverage.bean_items(BEAN_0574)[0]
    bogus = "Docs are updated."
    assert missing_for(BEAN_0574, ["x", INTENT_0574_COMPLETE[1], bogus], {bean_item: bogus}) == [bean_item]


def exclusion_root(tmp_path: Path, excluded: dict[str, dict[str, object]]) -> Path:
    return harness(tmp_path, "0574", BEAN_0574, {"excluded": excluded})


def intent_with_second_only() -> dict[str, object]:
    return {"acceptance_criteria": [INTENT_0574_COMPLETE[1]]}


def test_an_exclusion_without_a_reason_does_not_cover(tmp_path: Path) -> None:
    item = intent_coverage.bean_items(BEAN_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "  "}})
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), "0574", root)
    assert refusal and "exclusion has no reason" in refusal


def test_an_out_of_scope_exclusion_with_a_reason_covers_and_is_logged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    item = intent_coverage.bean_items(BEAN_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "out of scope: split to a coherence flow"}})
    assert intent_coverage.coverage_refusal(intent_with_second_only(), "0574", root) is None
    assert "excluded (out of scope)" in capsys.readouterr().err


def test_a_free_text_reason_is_refused(tmp_path: Path) -> None:
    item = intent_coverage.bean_items(BEAN_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "later"}})
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), "0574", root)
    assert refusal is not None
    assert "reason must be" in refusal


@pytest.mark.parametrize(
    ("merged", "expected"),
    [(True, "merged"), (False, "is not merged"), (None, "WARNING")],
)
def test_a_delivered_by_pr_exclusion_is_verified_via_gh(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    merged: bool | None,
    expected: str,
) -> None:
    item = intent_coverage.bean_items(BEAN_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "delivered by PR #361", "pr": 361}})
    monkeypatch.setattr(intent_coverage, "pr_merged", lambda number, repo=None: merged)
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), "0574", root)
    if merged is False:
        assert refusal and expected in refusal
    else:
        assert refusal is None
        assert expected in capsys.readouterr().err


def test_pr_merged_is_none_when_gh_is_unavailable(monkeypatch: pytest.MonkeyPatch) -> None:
    def missing(*args: object, **kwargs: object) -> Never:
        raise FileNotFoundError

    monkeypatch.setattr(intent_coverage.subprocess, "run", missing)
    assert intent_coverage.pr_merged(1) is None


@pytest.fixture
def intent_file(tmp_path: Path) -> Path:
    path = tmp_path / "intent.json"
    path.write_text(json.dumps({"slug": "s", "goal": "g", "acceptance_criteria": ["unrelated"]}))
    return path


def test_run_flow_refuses_an_uncovered_bean_with_exit_2(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "h").mkdir()
    root = harness(tmp_path / "h", "0574", BEAN_0574)
    monkeypatch.setattr(
        run_holon_flow, "coverage_refusal", lambda intent, bean: intent_coverage.coverage_refusal(intent, bean, root)
    )
    code = run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True, bean="0574")
    assert code == 2
    assert "acceptance items of bean 0574" in "".join(capsys.readouterr())


def test_run_flow_skips_the_check_when_resuming(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    called: list[str] = []

    def fake_refusal(intent: object, bean: str) -> str:
        called.append(bean)
        return "refused"

    monkeypatch.setattr(run_holon_flow, "coverage_refusal", fake_refusal)
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(
            intent_file, tmp_path, "claude-agent", "m", dry_run=True, bean="0574", from_stage="review"
        )
    assert called == []


def test_run_flow_warns_loudly_without_a_bean(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True)
    assert "No --bean given" in "".join(capsys.readouterr())


def test_the_command_line_accepts_bean() -> None:
    out = subprocess.run(
        [sys.executable, str(SCRIPTS / "run_holon_flow.py"), "--help"], capture_output=True, text=True, check=True
    ).stdout
    assert "--bean" in out


PASSING_SUITE = {"base_sha": "0123abcd", "exit_code": 0, "passed": 812, "failed": 0}


def covered_intent() -> dict[str, object]:
    return {"slug": "s", "acceptance_criteria": INTENT_0574_COMPLETE}


def test_cf_0175_a_launch_with_no_full_suite_record_is_refused(tmp_path: Path) -> None:
    root = harness(tmp_path, "0574", BEAN_0574, mapping={})
    assert intent_coverage.coverage_refusal(covered_intent(), "0574", root) is None
    refusal = intent_coverage.full_suite_refusal(covered_intent(), "0574", root)
    assert refusal is not None
    assert "records no full-suite result" in refusal and "todo/intent-coverage-0574.json" in refusal


@pytest.mark.parametrize(
    "record, named",
    [
        ({"base_sha": "0123abcd", "exit_code": None, "passed": 0}, "exit_code is None"),
        ({"base_sha": "0123abcd", "exit_code": 1, "passed": 800, "failed": 3}, "failed is 3"),
        ({"base_sha": "0123abcd", "exit_code": False, "passed": 800}, "exit_code is False"),
        ({"base_sha": "main", "exit_code": 0, "passed": 800}, "base_sha"),
    ],
)
def test_a_pending_or_failing_full_suite_record_is_refused(
    tmp_path: Path, record: dict[str, object], named: str
) -> None:
    root = harness(tmp_path, "0574", BEAN_0574, mapping={"full_suite": record})
    refusal = intent_coverage.full_suite_refusal(covered_intent(), "0574", root)
    assert refusal is not None
    assert named in refusal


def test_a_passing_full_suite_record_allows_the_launch_and_is_not_read_as_a_mapping(tmp_path: Path) -> None:
    root = harness(tmp_path, "0574", BEAN_0574, mapping={"full_suite": PASSING_SUITE})
    assert intent_coverage.full_suite_refusal(covered_intent(), "0574", root) is None
    assert intent_coverage.explicit_mapping("0574", root) == {}


def test_run_flow_refuses_a_covered_bean_with_no_full_suite_record_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "h").mkdir()
    root = harness(tmp_path / "h", "0574", BEAN_0574, mapping={})
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "s", "goal": "g", **covered_intent()}))
    monkeypatch.setattr(
        run_holon_flow, "coverage_refusal", lambda intent, bean: intent_coverage.coverage_refusal(intent, bean, root)
    )
    monkeypatch.setattr(
        run_holon_flow,
        "full_suite_refusal",
        lambda intent, bean: intent_coverage.full_suite_refusal(intent, bean, root),
    )
    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "m", dry_run=True, bean="0574")
    assert code == 2
    assert "records no full-suite result" in "".join(capsys.readouterr())


def test_run_flow_skips_the_full_suite_check_when_resuming(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    called: list[str] = []

    def fake_refusal(intent: object, bean: str) -> str:
        called.append(bean)
        return "refused"

    monkeypatch.setattr(run_holon_flow, "full_suite_refusal", fake_refusal)
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(
            intent_file, tmp_path, "claude-agent", "m", dry_run=True, bean="0574", checkpoint=tmp_path
        )
    assert called == []
