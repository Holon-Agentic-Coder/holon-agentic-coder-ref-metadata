---
# holon-agentic-coder-ref-metadata-0695
title: "Harness: update invariants.yml after bean 0565 and validate invariant_registry in staged_validation"
status: completed
type: bug
priority: high
tags:
  - harness
  - invariants
  - post-merge
  - ci
created_at: 2026-12-04T02:52:28Z
updated_at: 2026-12-04T03:02:46Z
---

## Problem

Running `uv run pytest tests/test_invariant_registry.py` on the harness currently fails (`2 failed, 23 passed`):

```
intent-scope-lists-files-only: bean 0565 is completed; update the entry
```

When `post-pr-merge` closed Bean `0565` after `holon-agentic-coder#565` (`9c134ece1`) merged, `.agents/invariants.yml`
(`intent-scope-lists-files-only`, lines `204-216`) was left at `status: "partial"` with `open_beans: ["0565"]` (and
without the new Stage 1 regression test from `apps/sandbox-executor/tests/flow/test_intent_questions.py`). Meanwhile,
`.agents/scripts/staged_validation.py` only runs `check_beans` (and not `invariant_registry.py`) when `.beans/*.md`
changes, so `harness_commit.py` committed the bean closure without catching the registry break until CI.

## Proposed Change

1. Update `.agents/invariants.yml` entry `intent-scope-lists-files-only` to `status: "enforced"`, `open_beans: []`, and
   add the Stage 1 test check path from `#565`.
2. Update `.agents/scripts/staged_validation.py` (when `.beans/` or `.agents/invariants.yml` is staged) to run
   `invariant_registry.py` validation so `harness_commit.py` refuses closing a registry-referenced bean without updating
   `.agents/invariants.yml`.
3. Update `.agents/skills/post_pr_merge/SKILL.md` Step 3/6 to remind agents to update `.agents/invariants.yml` if the
   closed bean appears there, and add a unit test in `tests/test_harness_commit.py` / `tests/test_invariant_registry.py`
   proving `staged_validation` rejects a completed bean still listed in `open_beans`.

## Expected Gain & Cost

- Restores green `tests/test_invariant_registry.py` and prevents `post-pr-merge` from silently breaking harness CI
  `test-hygiene.yml` whenever a partial invariant bean completes.
- Cost: tiny harness-only update across `.agents/invariants.yml`, `.agents/scripts/staged_validation.py`,
  `post_pr_merge/SKILL.md`, and tests.

## Acceptance Criteria

- [x] `.agents/invariants.yml` updates `intent-scope-lists-files-only` for completed Bean `0565`, and
      `uv run pytest tests/test_invariant_registry.py` passes (`25/25`).
- [x] `.agents/scripts/staged_validation.py` runs `invariant_registry` open-bean validation when `.beans/` or
      `.agents/invariants.yml` is staged, verified by a hermetic test under `uv run pytest`.

## Notes

- Discovered during the `2026-12-04` fifth-merge audit (`holon-agentic-coder@693f81789`).

## Resolution

- `.agents/invariants.yml`: `intent-scope-lists-files-only` is now `enforced` with `open_beans: []` and adds the two
  Stage 1 checks from `holon-agentic-coder#565` (`tests/flow/test_intent_questions.py`).
- `.agents/scripts/staged_validation.py` validates the staged `.agents/invariants.yml` against staged bean statuses
  (`invariant_registry.open_bean_problems_by`) whenever `.beans/` or the registry is staged, so `harness_commit.py`
  refuses closing a bean the registry still lists as open.
- `post_pr_merge/SKILL.md` Step 3 tells the closer to update the registry entry in the same commit.
- Tests: three hermetic cases in `tests/test_harness_commit.py`;
  `uv run pytest tests/test_invariant_registry.py tests/test_harness_commit.py` passes (42).
