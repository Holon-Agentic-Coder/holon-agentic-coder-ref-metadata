---
# holon-agentic-coder-ref-metadata-0727
title: "HAC main red: test_loop_modules.py imports flow.lazy_exports_review, which the derived lazy-export map removed"
status: in-progress
type: bug
priority: critical
tags:
  - holon-agentic-coder
  - pipeline
created_at: 2026-12-05T10:00:59Z
updated_at: 2026-12-05T10:05:17Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit.

### Evidence

- `holon-agentic-coder` `main` is red from `1808a58` (#581) onward: `Test - Integration` (run 47506869540 and the runs
  on `230efdf`, `7d0991c`, `e9b9d37`) fails at collection with
  `ModuleNotFoundError: No module named 'sandbox_executor.flow.lazy_exports_review'` from
  `apps/sandbox-executor/tests/flow/review/test_loop_modules.py:8`
  (`from sandbox_executor.flow.lazy_exports_review import REVIEW_LAZY_EXPORTS`).
- #579 (`hac-derive-lazy-exports`, `9bcdb8d`) deleted `flow/lazy_exports_review.py` and derives the map into
  `flow/lazy_exports.json`; #581 (`hac-split-loop-py`, `1808a58`) was built on a base that still had the module and
  added a test importing it. Both were green on their own base; the maintainer merged them 34 s apart. Same failure
  shape as bean 0724 (systemic fix: bean 0725).

### Fix

- Rewrite `test_loop_modules.py` to read the derived map (`sandbox_executor.flow.lazy_exports`) instead of the removed
  module; check every other reference with `git grep lazy_exports_review`.

## Acceptance

- `Test - Integration` and `Test - Unit` green on HAC `main`; `git grep lazy_exports_review` returns nothing.

## Resolution
