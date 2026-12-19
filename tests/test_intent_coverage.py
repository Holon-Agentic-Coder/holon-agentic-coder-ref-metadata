import json
import subprocess
import sys
from pathlib import Path
from typing import Never

import intent_coverage
import issue_ref
import pytest
import run_holon_flow

REF_574 = "holon-agentic-coder#574"
REF_558 = "holon-agentic-coder#558"
SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"

BODY_0574 = """# 0574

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

BODY_0570 = """# 0570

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

BODY_0558 = """# 0558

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


def missing_for(issue_markdown: str, intent_list: list[str], mapping: dict[str, str] | None = None) -> list[str]:
    return intent_coverage.uncovered_items(intent_coverage.acceptance_items(issue_markdown), intent_list, mapping or {})


def test_issue_0574_missing_second_goal_copy_is_refused_and_complete_passes() -> None:
    missing = missing_for(BODY_0574, INTENT_0574_MISSING_SECOND_COPY)
    assert len(missing) == 1 and "stage_results" in missing[0]
    assert missing_for(BODY_0574, INTENT_0574_COMPLETE) == []


def test_issue_0570_missing_ci_read_is_refused_and_complete_passes() -> None:
    missing = missing_for(BODY_0570, INTENT_0570_MISSING_CI_READ)
    assert len(missing) == 1 and missing[0].startswith("Target CI")
    assert missing_for(BODY_0570, INTENT_0570_COMPLETE) == []


def test_issue_0558_missing_summary_calibration_and_pre_push_is_refused_and_complete_passes() -> None:
    missing = missing_for(BODY_0558, INTENT_0558_FAIL_CLOSED_ONLY)
    assert len(missing) == 2
    assert any("job summary" in item for item in missing)
    assert any("pre-push" in item for item in missing)
    assert missing_for(BODY_0558, INTENT_0558_COMPLETE) == []


def test_extraction_reads_checkboxes_bullets_numbers_table_rows_and_ignores_other_sections() -> None:
    markdown = (
        "## Problem\n\n- not an item\n\n## Acceptance\n\n- [x] first\n  continued\n* second\n3. third\n\n"
        "| a | b |\n| :-- | :-- |\n| row one | cell |\n\n## Notes\n\n- ignored\n"
    )
    assert intent_coverage.acceptance_items(markdown) == ["first continued", "second", "third", "a b", "row one cell"]


def test_an_explicit_mapping_covers_an_item_the_fuzzy_match_rejects() -> None:
    items = intent_coverage.acceptance_items(BODY_0574)
    rephrased = "Intent resume keeps both checkpoint goal copies consistent."
    acceptance_item = items[0]
    assert missing_for(BODY_0574, ["x", INTENT_0574_COMPLETE[1], rephrased]) == [acceptance_item]
    assert missing_for(BODY_0574, ["x", INTENT_0574_COMPLETE[1], rephrased], {acceptance_item: rephrased}) == []


def test_a_one_token_explicit_mapping_is_refused() -> None:
    acceptance_item = intent_coverage.acceptance_items(BODY_0574)[0]
    one_token = "Resume keeps the checkpoint consistent."
    assert intent_coverage.explicit_match_score(acceptance_item, one_token) is None
    assert missing_for(BODY_0574, ["x", INTENT_0574_COMPLETE[1], one_token], {acceptance_item: one_token}) == [
        acceptance_item
    ]


def test_a_mapping_to_an_item_the_intent_lacks_does_not_cover() -> None:
    acceptance_item = intent_coverage.acceptance_items(BODY_0574)[0]
    assert missing_for(BODY_0574, ["x", INTENT_0574_COMPLETE[1]], {acceptance_item: "not in the intent"}) == [
        acceptance_item
    ]


ISSUE_BODIES: dict[str, str] = {}
ISSUE_COMMENTS: dict[str, list[str] | None] = {}


@pytest.fixture(autouse=True)
def github_issue_bodies(monkeypatch: pytest.MonkeyPatch) -> None:
    ISSUE_BODIES.clear()
    ISSUE_COMMENTS.clear()
    monkeypatch.setattr(issue_ref, "gh_issue_body", lambda ref: ISSUE_BODIES.get(ref))
    monkeypatch.setattr(issue_ref, "gh_issue_comments", lambda ref: ISSUE_COMMENTS.get(ref, []))


def harness(tmp_path: Path, issue: str, issue_markdown: str, mapping: dict[str, object] | None = None) -> Path:
    ISSUE_BODIES[issue] = issue_markdown
    if mapping is not None:
        (tmp_path / "todo").mkdir(exist_ok=True)
        (tmp_path / "todo" / f"intent-coverage-{issue_ref.issue_key(issue)}.json").write_text(json.dumps(mapping))
    return tmp_path


def test_coverage_refusal_names_the_unmatched_items(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_0574)
    intent = {"slug": "s", "goal": "g", "acceptance_criteria": INTENT_0574_MISSING_SECOND_COPY}
    refusal = intent_coverage.coverage_refusal(intent, REF_574, root)
    assert refusal and "1 of 2" in refusal and "stage_results" in refusal
    assert (
        intent_coverage.coverage_refusal({**intent, "acceptance_criteria": INTENT_0574_COMPLETE}, REF_574, root) is None
    )


def test_the_mapping_file_in_todo_is_honoured(tmp_path: Path) -> None:
    acceptance_item = intent_coverage.acceptance_items(BODY_0574)[0]
    rephrased = "Intent resume keeps both checkpoint goal copies consistent."
    root = harness(tmp_path, REF_574, BODY_0574, {acceptance_item: rephrased})
    intent = {"acceptance_criteria": [rephrased, INTENT_0574_COMPLETE[1]]}
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is None


def test_two_slices_of_one_issue_use_their_own_coverage_files(tmp_path: Path) -> None:
    acceptance_item = intent_coverage.acceptance_items(BODY_0574)[0]
    rephrased = "Intent resume keeps both checkpoint goal copies consistent."
    other = "Another unrelated criterion."
    root = harness(tmp_path, REF_574, BODY_0574, {})
    todo = root / "todo"
    (todo / "intent-coverage-holon-agentic-coder-574-slice-a.json").write_text(json.dumps({acceptance_item: rephrased}))
    (todo / "intent-coverage-holon-agentic-coder-574-slice-b.json").write_text(json.dumps({acceptance_item: other}))
    criteria = [INTENT_0574_COMPLETE[1]]
    slice_a = {"slug": "slice-a", "acceptance_criteria": [rephrased, *criteria]}
    slice_b = {"slug": "slice-b", "acceptance_criteria": [rephrased, *criteria]}
    assert intent_coverage.coverage_refusal(slice_a, REF_574, root) is None
    refusal = intent_coverage.coverage_refusal(slice_b, REF_574, root)
    assert refusal and "todo/intent-coverage-holon-agentic-coder-574-slice-b.json" in refusal
    fallback = {"slug": "slice-c", "acceptance_criteria": [rephrased, *criteria]}
    fallback_refusal = intent_coverage.coverage_refusal(fallback, REF_574, root)
    assert fallback_refusal is not None
    assert "todo/intent-coverage-holon-agentic-coder-574.json" in fallback_refusal


def test_an_unknown_issue_or_a_issue_without_a_section_refuses(tmp_path: Path) -> None:
    unknown = intent_coverage.coverage_refusal({}, "holon-agentic-coder#9999", tmp_path)
    assert unknown is not None
    assert "could not be read" in unknown
    root = harness(tmp_path, "holon-agentic-coder#1", "# empty\n")
    sectionless = intent_coverage.coverage_refusal({}, "holon-agentic-coder#1", root)
    assert sectionless is not None
    assert "issue has no acceptance section" in sectionless


def test_a_recognised_section_without_items_refuses_with_a_different_message(tmp_path: Path) -> None:
    root = harness(tmp_path, "holon-agentic-coder#2", "## Acceptance\n\nprose only\n")
    refusal = intent_coverage.coverage_refusal({}, "holon-agentic-coder#2", root)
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
    assert intent_coverage.acceptance_items(f"## {heading}\n\n- one item\n") == ["one item"]
    assert intent_coverage.has_acceptance_section(f"## {heading}\n")


AUDIT_BODY_0742 = """# 0742

## Notes

Evidence from the audit.

### Acceptance

- The wrapper reads nested acceptance headings.
- A refusal names the issue.

### Evidence

- not an item

## Resolution

- not an item either
"""


def test_an_h3_acceptance_nested_under_notes_is_a_section(tmp_path: Path) -> None:
    assert intent_coverage.has_acceptance_section(AUDIT_BODY_0742)
    assert intent_coverage.acceptance_items(AUDIT_BODY_0742) == [
        "The wrapper reads nested acceptance headings.",
        "A refusal names the issue.",
    ]
    root = harness(tmp_path, "holon-agentic-coder#742", AUDIT_BODY_0742)
    intent = {"acceptance_criteria": intent_coverage.acceptance_items(AUDIT_BODY_0742)}
    assert intent_coverage.coverage_refusal(intent, "holon-agentic-coder#742", root) is None


@pytest.mark.parametrize("level", ["##", "###", "####"])
@pytest.mark.parametrize("name", ["Acceptance", "Acceptance Criteria"])
def test_acceptance_headings_count_at_levels_two_to_four(level: str, name: str) -> None:
    assert intent_coverage.acceptance_items(f"{level} {name}\n\n- one item\n") == ["one item"]
    assert intent_coverage.has_acceptance_section(f"{level} {name}\n")


def test_a_deeper_heading_stays_inside_the_section_and_a_same_level_one_ends_it() -> None:
    markdown = "### Acceptance\n\n- first\n\n#### Part two\n\n- second\n\n### Evidence\n\n- outside\n"
    assert intent_coverage.acceptance_items(markdown) == ["first", "second"]


def test_level_one_and_level_five_headings_are_not_sections() -> None:
    assert not intent_coverage.has_acceptance_section("# Acceptance\n\n##### Acceptance\n")


def test_unrelated_headings_are_not_sections() -> None:
    assert not intent_coverage.has_acceptance_section("## Problem\n\n## Notes\n")


def test_a_mapping_to_an_unrelated_criterion_is_refused() -> None:
    acceptance_item = intent_coverage.acceptance_items(BODY_0574)[0]
    bogus = "Docs are updated."
    assert missing_for(BODY_0574, ["x", INTENT_0574_COMPLETE[1], bogus], {acceptance_item: bogus}) == [acceptance_item]


def exclusion_root(tmp_path: Path, excluded: dict[str, dict[str, object]]) -> Path:
    return harness(tmp_path, REF_574, BODY_0574, {"excluded": excluded})


def intent_with_second_only() -> dict[str, object]:
    return {"acceptance_criteria": [INTENT_0574_COMPLETE[1]]}


def test_an_exclusion_without_a_reason_does_not_cover(tmp_path: Path) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "  "}})
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert refusal and "exclusion has no reason" in refusal


def test_an_out_of_scope_exclusion_with_a_reason_covers_and_is_logged(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "out of scope: split to a coherence flow"}})
    assert intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root) is None
    assert "excluded (out of scope)" in capsys.readouterr().err


def test_a_free_text_reason_is_refused(tmp_path: Path) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "later"}})
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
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
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "delivered by PR #361", "pr": 361}})
    monkeypatch.setattr(intent_coverage, "pr_merged", lambda number, repo=None: merged)
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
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


def test_run_flow_refuses_an_uncovered_issue_with_exit_2(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    (tmp_path / "h").mkdir()
    root = harness(tmp_path / "h", REF_574, BODY_0574)
    monkeypatch.setattr(
        run_holon_flow, "coverage_refusal", lambda intent, issue: intent_coverage.coverage_refusal(intent, issue, root)
    )
    code = run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF_574)
    assert code == 2
    assert f"acceptance items of issue {REF_574}" in "".join(capsys.readouterr())


def test_run_flow_skips_the_check_when_resuming(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    called: list[str] = []

    def fake_refusal(intent: object, issue: str) -> str:
        called.append(issue)
        return "refused"

    monkeypatch.setattr(run_holon_flow, "coverage_refusal", fake_refusal)
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(
            intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF_574, from_stage="review"
        )
    assert called == []


def test_run_flow_warns_loudly_without_a_issue(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True)
    assert "No --issue given" in "".join(capsys.readouterr())


def test_the_command_line_accepts_issue() -> None:
    out = subprocess.run(
        [sys.executable, str(SCRIPTS / "run_holon_flow.py"), "--help"], capture_output=True, text=True, check=True
    ).stdout
    assert "--issue" in out


PASSING_SUITE = {"base_sha": "0123abcd", "exit_code": 0, "passed": 812, "failed": 0}


def covered_intent() -> dict[str, object]:
    return {"slug": "s", "acceptance_criteria": INTENT_0574_COMPLETE}


def test_cf_0175_a_launch_with_no_full_suite_record_is_refused(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_0574, mapping={})
    assert intent_coverage.coverage_refusal(covered_intent(), REF_574, root) is None
    refusal = intent_coverage.full_suite_refusal(covered_intent(), REF_574, root)
    assert refusal is not None
    assert "records no full-suite result" in refusal and "todo/intent-coverage-holon-agentic-coder-574.json" in refusal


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
    root = harness(tmp_path, REF_574, BODY_0574, mapping={"full_suite": record})
    refusal = intent_coverage.full_suite_refusal(covered_intent(), REF_574, root)
    assert refusal is not None
    assert named in refusal


def test_a_passing_full_suite_record_allows_the_launch_and_is_not_read_as_a_mapping(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_0574, mapping={"full_suite": PASSING_SUITE})
    assert intent_coverage.full_suite_refusal(covered_intent(), REF_574, root) is None
    assert intent_coverage.explicit_mapping(REF_574, root) == {}


def test_run_flow_refuses_a_covered_issue_with_no_full_suite_record_with_exit_2(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("HOLON_LAUNCH_FULL_SUITE", "1")
    (tmp_path / "h").mkdir()
    root = harness(tmp_path / "h", REF_574, BODY_0574, mapping={})
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "s", "goal": "g", **covered_intent()}))
    monkeypatch.setattr(
        run_holon_flow, "coverage_refusal", lambda intent, issue: intent_coverage.coverage_refusal(intent, issue, root)
    )
    monkeypatch.setattr(
        run_holon_flow,
        "full_suite_refusal",
        lambda intent, issue: intent_coverage.full_suite_refusal(intent, issue, root),
    )
    code = run_holon_flow.run_flow(intent_path, tmp_path, "claude-agent", "m", dry_run=True, issue=REF_574)
    assert code == 2
    assert "records no full-suite result" in "".join(capsys.readouterr())


def test_run_flow_skips_the_full_suite_check_when_resuming(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    called: list[str] = []

    def fake_refusal(intent: object, issue: str) -> str:
        called.append(issue)
        return "refused"

    monkeypatch.setattr(run_holon_flow, "full_suite_refusal", fake_refusal)
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(
            intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF_574, checkpoint=tmp_path
        )
    assert called == []


BODY_0532 = (
    "# 0532\n\n## Acceptance Criteria\n\n"
    "- Container launch tests assert `--memory`, `--cpus`, `--pids-limit`, and `/tmp/intent.json:ro`.\n"
    "- Unpacked secret files and `local_llm` configs use `0o600`/`0o700` without emitting secrets.\n"
    "- `Dockerfile` verifies a pinned version and SHA256 checksum instead of piping `install.sh`.\n"
    "- Network metadata endpoint blocking is enforced.\n"
)

BODY_0558_SPLIT = """# 0558

## Acceptance

- Fail closed in CI when origin/main is missing instead of printing skipped.
- Emit per-PR docstring and comment counts in the job summary and calibration report.
- Run the self-explaining gate in Stage 3 executor turn before push.
- Verify markdown ledger and plan exemption coverage.
"""


def test_issue_0532_and_0570_free_text_exclusions_are_refused(tmp_path: Path) -> None:
    items_0532 = intent_coverage.acceptance_items(BODY_0532)
    (tmp_path / "b0532").mkdir()
    root_0532 = harness(
        tmp_path / "b0532",
        "holon-agentic-coder#532",
        BODY_0532,
        {"excluded": {item: {"reason": "queued as separate intents"} for item in items_0532[1:]}},
    )
    intent_0532 = {"slug": "secret-bundle-private-files", "acceptance_criteria": [items_0532[0]]}
    refusal_0532 = intent_coverage.coverage_refusal(intent_0532, "holon-agentic-coder#532", root_0532)
    assert refusal_0532 is not None and "Invalid exclusions" in refusal_0532

    items_0570 = intent_coverage.acceptance_items(BODY_0570)
    (tmp_path / "b0570").mkdir()
    root_0570 = harness(
        tmp_path / "b0570",
        "holon-agentic-coder#570",
        BODY_0570,
        {"excluded": {items_0570[0]: {"reason": "delivered in the harness repository"}}},
    )
    refusal_0570 = intent_coverage.coverage_refusal(
        {"acceptance_criteria": items_0570[1:]}, "holon-agentic-coder#570", root_0570
    )
    assert refusal_0570 is not None and "Invalid exclusions" in refusal_0570


def test_sibling_intent_exclusion_requires_existing_file_and_strict_mode_checks_out_of_scope(tmp_path: Path) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(
        tmp_path,
        {item: {"reason": "split to todo/intent-0574-missing.json", "intent": "todo/intent-0574-missing.json"}},
    )
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert refusal is not None and "does not exist" in refusal

    (root / "todo" / "intent-0574-missing.json").write_text(json.dumps({"slug": "missing"}))
    assert intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root) is None

    (tmp_path / "strict").mkdir()
    legacy = harness(tmp_path / "strict", REF_574, BODY_0574, {"excluded": {item: {"reason": "out of scope: later"}}})
    assert intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, legacy, strict_exclusions=False) is None
    strict_err = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, legacy, strict_exclusions=True)
    assert strict_err is not None and "Invalid exclusions" in strict_err


def test_half_issue_coverage_floor_refuses_unless_every_sibling_is_queued(tmp_path: Path) -> None:
    items = intent_coverage.acceptance_items(BODY_0558_SPLIT)
    siblings = [f"todo/intent-0558-s{i}.json" for i in range(2, 5)]
    excluded = {
        items[idx]: {"reason": f"split to {siblings[idx - 1]}", "intent": siblings[idx - 1]} for idx in range(1, 4)
    }
    root = harness(tmp_path, REF_558, BODY_0558_SPLIT, {"excluded": excluded})
    for rel in siblings:
        (root / rel).write_text(json.dumps({"slug": Path(rel).stem}))

    one_of_four = {"acceptance_criteria": [items[0]]}
    refusal = intent_coverage.coverage_refusal(one_of_four, REF_558, root)
    assert refusal is not None and "fewer than half" in refusal

    queue = [{"issue": REF_558, "intent_path": rel} for rel in siblings[:2]]
    (root / "todo" / "slot-queue.json").write_text(json.dumps(queue))
    assert intent_coverage.coverage_refusal(one_of_four, REF_558, root) is not None

    queue.append({"issue": REF_558, "intent_path": siblings[2]})
    (root / "todo" / "slot-queue.json").write_text(json.dumps(queue))
    assert intent_coverage.coverage_refusal(one_of_four, REF_558, root) is None


def test_record_coverage_writes_scores_and_preserves_legacy_fields(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_0574, {"full_suite": PASSING_SUITE})
    intent = {"slug": "goal-copy", "acceptance_criteria": INTENT_0574_COMPLETE}
    dest = intent_coverage.record_coverage(intent, REF_574, root, intent_ref="todo/intent-0574-goal-copy.json")
    saved = json.loads(dest.read_text(encoding="utf-8"))
    assert saved["full_suite"] == PASSING_SUITE
    assert set(saved["scores"]) == set(intent_coverage.acceptance_items(BODY_0574))
    assert all(score >= intent_coverage.MATCH_THRESHOLD for score in saved["scores"].values())
    assert (
        saved["ledger"][intent_coverage.acceptance_items(BODY_0574)[0]]["intent"] == "todo/intent-0574-goal-copy.json"
    )


def test_cli_requires_issue_on_launch_and_resume_and_writes_scores(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    root = harness(tmp_path, REF_574, BODY_0574, {"full_suite": PASSING_SUITE})
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps({"slug": "s", "acceptance_criteria": INTENT_0574_COMPLETE}))

    assert intent_coverage.main(["--intent", str(intent_path), "--root", str(root)]) == 2
    assert "--issue is required" in capsys.readouterr().err
    assert intent_coverage.main(["--intent", str(intent_path), "--resume", "--root", str(root)]) == 2
    assert "--issue is required" in capsys.readouterr().err

    assert (
        intent_coverage.main(
            ["--intent", str(intent_path), "--issue", REF_574, "--resume", "--write", "--root", str(root)]
        )
        == 0
    )
    written = json.loads((root / "todo" / "intent-coverage-holon-agentic-coder-574.json").read_text(encoding="utf-8"))
    assert len(written["scores"]) == 2


def test_issue_0558_four_intent_split_blocks_closure_until_all_prs_merge(tmp_path: Path) -> None:
    items = intent_coverage.acceptance_items(BODY_0558_SPLIT)
    root = harness(tmp_path, REF_558, BODY_0558_SPLIT)
    (root / "todo").mkdir(exist_ok=True)
    slices = [
        ("fail-closed", items[0], 364),
        ("pre-push", items[2], 375),
        ("counts", items[1], 378),
        ("markdown", items[3], 411),
    ]
    for slug, item, _ in slices:
        intent_coverage.record_coverage(
            {"slug": slug, "acceptance_criteria": [item]},
            REF_558,
            root,
            intent_ref=f"todo/intent-0558-{slug}.json",
        )
    assert intent_coverage.issue_closure_refusal(REF_558, root) is not None

    for slug, _, pr_num in slices[:-1]:
        intent_coverage.record_pr_merge(REF_558, pr_num, root, slug=slug)
        assert intent_coverage.issue_closure_refusal(REF_558, root) is not None

    last_slug, _, last_pr = slices[-1]
    intent_coverage.record_pr_merge(REF_558, last_pr, root, slug=last_slug)
    assert intent_coverage.issue_closure_refusal(REF_558, root) is None


def test_recheck_issue_against_diff_reports_pass_and_gaps(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_0574)
    diff = (
        "+ context.intent_data.goal\n"
        "+ context.stage_results.intent.payload.intent.goal\n"
        "+ refresh both goal copies on resume\n"
    )
    passed, gaps = intent_coverage.recheck_issue_against_diff(REF_574, diff, root)
    assert len(passed) == 1 and "stage_results" in passed[0]
    assert len(gaps) == 1 and "self-explaining-code" in gaps[0]


def test_single_file_ledger_for_issue_0558_updates_only_matching_slug_on_merge(tmp_path: Path) -> None:
    items = intent_coverage.acceptance_items(BODY_0558_SPLIT)
    slices = [
        ("fail-closed", items[0], 364),
        ("counts", items[1], 378),
        ("pre-push", items[2], 375),
        ("markdown", items[3], 411),
    ]
    ledger = {item: {"intent": f"todo/intent-0558-{slug}.json", "intent_item": item} for slug, item, _ in slices}
    root = harness(tmp_path, REF_558, BODY_0558_SPLIT, {"ledger": ledger})
    for slug, _, pr_num in slices[:-1]:
        intent_coverage.record_pr_merge(REF_558, pr_num, root, slug=slug)
        refusal = intent_coverage.issue_closure_refusal(REF_558, root)
        assert refusal is not None and "markdown" in refusal
    intent_coverage.record_pr_merge(REF_558, slices[-1][2], root, slug=slices[-1][0])
    assert intent_coverage.issue_closure_refusal(REF_558, root) is None


def test_legacy_coverage_file_without_scores_or_ledger_remains_compatible(tmp_path: Path) -> None:
    items = intent_coverage.acceptance_items(BODY_0574)
    rephrased = "Intent resume keeps both checkpoint goal copies consistent."
    legacy: dict[str, object] = {
        items[0]: rephrased,
        "excluded": {items[1]: {"reason": "out of scope: already handled"}},
        "full_suite": PASSING_SUITE,
    }
    root = harness(tmp_path, REF_574, BODY_0574, legacy)
    intent = {"slug": "legacy", "acceptance_criteria": [rephrased]}
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is None
    assert intent_coverage.full_suite_refusal(intent, REF_574, root) is None


NINE_NAMES = ["alpha", "bravo", "charlie", "delta", "echo", "foxtrot", "golf", "hotel", "india"]
BODY_NINE = "## Acceptance\n\n" + "".join(
    f"- [{'x' if n < 7 else ' '}] {name} widget\n" for n, name in enumerate(NINE_NAMES)
)


def test_ticked_boxes_in_the_body_need_no_coverage_and_the_half_rule_counts_unticked_only(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_NINE)
    items = intent_coverage.acceptance_items(BODY_NINE)
    assert intent_coverage.coverage_refusal({"acceptance_criteria": items[7:]}, REF_574, root) is None


def test_an_unticked_box_with_no_coverage_is_still_refused(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, BODY_NINE)
    items = intent_coverage.acceptance_items(BODY_NINE)
    refusal = intent_coverage.coverage_refusal({"acceptance_criteria": items[7:8]}, REF_574, root)
    assert refusal is not None and items[8] in refusal


def test_the_half_rule_still_refuses_when_unticked_boxes_are_mostly_uncited(tmp_path: Path) -> None:
    body = "## Acceptance\n\n- [x] done one\n- [ ] first open alpha\n- [ ] second open beta\n- [ ] third open gamma\n"
    root = harness(tmp_path, REF_574, body, {"excluded": {"second open beta": {"reason": "out of scope: later"}}})
    refusal = intent_coverage.coverage_refusal({"acceptance_criteria": ["first open alpha"]}, REF_574, root)
    assert refusal is not None and "third open gamma" in refusal


def test_a_box_ticked_in_a_comment_counts_as_delivered(tmp_path: Path) -> None:
    body = "## Acceptance\n\n- [ ] first open alpha\n1. [ ] second open beta\n"
    root = harness(tmp_path, REF_574, body)
    intent = {"acceptance_criteria": ["first open alpha"]}
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is not None
    ISSUE_COMMENTS[REF_574] = ["Verified:\n- [x] second open beta\n"]
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is None


def test_a_numbered_ticked_box_and_a_superseded_box_count_as_delivered(tmp_path: Path) -> None:
    body = "## Acceptance\n\n1. [x] numbered done\n- [x] ~~replaced box~~ superseded by a decision\n- [ ] open alpha\n"
    root = harness(tmp_path, REF_574, body)
    assert intent_coverage.coverage_refusal({"acceptance_criteria": ["open alpha"]}, REF_574, root) is None


def test_an_issue_with_every_box_ticked_leaves_nothing_to_deliver(tmp_path: Path) -> None:
    root = harness(tmp_path, REF_574, "## Acceptance\n\n- [x] only one\n")
    refusal = intent_coverage.coverage_refusal({"acceptance_criteria": ["only one"]}, REF_574, root)
    assert refusal is not None and "already ticked" in refusal


@pytest.mark.parametrize(
    ("reason", "repo"),
    [
        ("delivered by hac#361", "Holon-Agentic-Coder/holon-agentic-coder"),
        ("delivered by PR coh#12", "Holon-Agentic-Coder/holon-coherence"),
        ("delivered by meta#421", "Holon-Agentic-Coder/holon-agentic-coder-ref-metadata"),
        ("delivered by PR #7", "Holon-Agentic-Coder/holon-agentic-coder"),
    ],
)
def test_an_exclusion_cites_a_merged_pr_in_any_managed_repo_and_is_checked_there(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reason: str, repo: str
) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": reason}})
    seen: list[tuple[int, str | None]] = []
    monkeypatch.setattr(
        intent_coverage, "pr_merged", lambda number, repo_name=None: seen.append((number, repo_name)) or True
    )
    assert intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root) is None
    assert seen == [(int(reason.rsplit("#", 1)[1]), repo)]


def test_a_cited_pr_that_is_not_merged_in_its_repo_is_refused(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "delivered by meta#999"}})
    monkeypatch.setattr(intent_coverage, "pr_merged", lambda number, repo_name=None: False)
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert refusal is not None and "PR #999 is not merged" in refusal


@pytest.mark.parametrize(
    ("reason", "phrase"),
    [
        ("needs maintainer decision: cap on concurrent reviews", "needs maintainer decision"),
        ("post-merge measurement: four-flow batch timing", "post-merge measurement"),
    ],
)
def test_a_measurement_or_decision_exclusion_needs_a_comment_asking_and_prints_refs(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], reason: str, phrase: str
) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": reason}})
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert refusal is not None and "no comment asking for it" in refusal
    ISSUE_COMMENTS[REF_574] = None
    unreadable = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert unreadable is not None and "could not be read" in unreadable
    ISSUE_COMMENTS[REF_574] = [f"Please record: {phrase}: details"]
    assert intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root) is None
    assert "must say Refs" in capsys.readouterr().err


def test_a_measurement_exclusion_with_no_what_is_refused(tmp_path: Path) -> None:
    item = intent_coverage.acceptance_items(BODY_0574)[0]
    root = exclusion_root(tmp_path, {item: {"reason": "post-merge measurement:"}})
    ISSUE_COMMENTS[REF_574] = ["post-merge measurement: x"]
    refusal = intent_coverage.coverage_refusal(intent_with_second_only(), REF_574, root)
    assert refusal is not None and "reason must be" in refusal


def test_a_wrapped_ticked_item_counts_as_delivered_in_the_body_and_by_prefix_in_a_comment(tmp_path: Path) -> None:
    body = (
        "## Acceptance\n\n- [x] a long criterion that wraps\n  onto a second line\n- [ ] open alpha bravo\n"
        "- [ ] another long criterion that wraps\n  onto a second line\n"
    )
    root = harness(tmp_path, REF_574, body)
    intent = {"acceptance_criteria": ["open alpha bravo"]}
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is not None
    ISSUE_COMMENTS[REF_574] = ["- [x] another long criterion that wraps"]
    assert intent_coverage.coverage_refusal(intent, REF_574, root) is None


def test_write_coverage_record_adds_the_full_text_key_beside_a_prefix_key(tmp_path: Path) -> None:
    long_item = "Every acceptance item longer than eighty characters is matched by its full text and never by a prefix"
    record = tmp_path / "record.json"
    record.write_text(json.dumps({long_item[:80]: "intent item"}))
    intent_coverage.write_coverage_record(record, {}, acceptance_list=[long_item, "short item"])
    written = json.loads(record.read_text())
    assert written[long_item] == "intent item"
    assert written[long_item[:80]] == "intent item"
