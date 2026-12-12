---
# holon-agentic-coder-ref-metadata-0868
title:
  "HAC test order fragility: a test module importing flow.review.approval_fingerprint or loop_state before
  flow.review.loop makes 2 test_loop.py tests fail in a serial run"
status: todo
type: task
priority: normal
created_at: 2026-12-09T13:50:51Z
updated_at: 2026-12-09T14:22:57Z
---

## Notes

2026-12-09, found by the intent drafter on clean HAC main fb5e8073 while prototyping the 0449 slice: a new test module
that imports sandbox_executor.flow.review.approval_fingerprint or flow.review.loop_state before flow.review.loop makes 2
tests in apps/sandbox-executor/tests/flow/review/test_loop.py fail when run serially after it. Same family as the
order-dependence beans (0386). Any new review-loop test file can trip it.

- 2026-12-09T14:22:57Z: 2026-12-09: Not reproducible on HAC origin/main 2e34eba8 (checked while drafting intents): a
  test module importing flow.review.approval_fingerprint, or flow.review.loop_state, before
  tests/flow/review/test_loop.py passes in a serial run (22 passed each); the exact 0449 prototype test file, with and
  without the 0449 source patch applied, passes with test_loop.py (27 passed), and the whole tests/flow/review directory
  runs serially with it (811 passed). No intent drafted; reopen with the failing test names if it recurs.

## Acceptance

- [ ] test_loop.py passes in a serial run after a module that imports approval_fingerprint or loop_state first.
- [ ] A test pins the import-order independence.

## Resolution
