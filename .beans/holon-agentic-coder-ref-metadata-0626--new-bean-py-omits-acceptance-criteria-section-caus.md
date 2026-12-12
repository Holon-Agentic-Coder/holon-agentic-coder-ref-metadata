---
# holon-agentic-coder-ref-metadata-0626
title: "new_bean.py omits Acceptance Criteria section causing run_holon_flow pre-flight exit 2"
status: completed
type: bug
priority: normal
tags:
  - harness
  - beans
  - preflight
created_at: 2026-11-27T10:55:04Z
updated_at: 2026-12-07T10:40:13Z
---

## Notes

### Evidence (2026-11-27T07:49Z–10:49Z fifth-merge audit)

- **`CF-0049` (`08:09:17Z`):** Audit-created bean `0617` was generated via `.agents/scripts/new_bean.py`, whose
  `skeleton()` (`lines 38–44`) emits only `## Notes` and `## Resolution`, omitting `## Acceptance Criteria`.
- Because `run_holon_flow.py` pre-flight runs `intent_coverage.py` (`0589`, which rejects beans lacking an `Acceptance`
  / `Acceptance Criteria` section with exit code `2`), launching `0617` halted immediately at pre-flight (`<1 min`)
  until `## Acceptance Criteria` was manually patched into `0617` and `0618`.

### Proposed Change

1. Update `skeleton()` in `.agents/scripts/new_bean.py` to include an explicit `## Acceptance Criteria` section (between
   `## Notes` and `## Resolution`) with a checklist placeholder.
2. Add a check in `.agents/scripts/check_beans.py` / `staged_validation.py` warning or rejecting new
   `todo`/`in-progress` beans that lack an `## Acceptance` or `## Acceptance Criteria` heading.

### Expected Gain & Cost

- Eliminates immediate `run_holon_flow.py` pre-flight exit-2 halts (`CF-0049`) on newly created audit and coordinator
  beans.
- Cost: ~10 lines in `new_bean.py`, `staged_validation.py` / `check_beans.py`, and harness tests.

## Acceptance Criteria

- [x] `uv run python .agents/scripts/new_bean.py` emits a `## Acceptance` section in every newly generated bean file
      (standardised from `## Acceptance Criteria` in `bd24e40` to satisfy `check_beans.py` / `intent_coverage.py`).
- [x] `uv run pytest` passes for harness script tests verifying the new skeleton and acceptance-heading validation.

## Resolution

Solved in harness commit `bd24e40` (bean `0750`) and verified on `HEAD` (`169af9d`):

- `.agents/scripts/new_bean.py` (`skeleton()`) emits a top-level `## Acceptance` section between `## Notes` and
  `## Resolution` in every generated bean file.
- `.agents/scripts/check_beans.py` (`LAYOUT_FROM = 761`, invoked on staged blobs by
  `.agents/scripts/staged_validation.py` at pre-commit) enforces top-level `## Acceptance` with items in
  `todo`/`in-progress` beans, and `.agents/skills/holon_flow/scripts/intent_coverage.py` accepts `## Acceptance`
  headings.
- Verified by
  `tests/test_harness_commit.py::test_new_bean_skeleton_has_a_top_level_acceptance_section_between_notes_and_resolution`,
  `tests/test_harness_commit.py::test_new_bean_skeleton_is_valid_and_clock_stamped`, and `tests/test_check_beans.py`.
