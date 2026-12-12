---
# holon-agentic-coder-ref-metadata-0386
title:
  "Some review tests fail when run together in one serial invocation, and test_backgrounded_sleep hangs with redirected
  output"
status: in-progress
type: bug
priority: normal
tags:
  - tests
  - hygiene
  - holon-agentic-coder
created_at: 2026-11-23T12:40:00Z
updated_at: 2026-12-07T10:49:43Z
---

## Problem

Two test-hygiene defects reported by agents on 2026-11-23, both present on `main` (not caused by the PRs that hit them):

1. **Order dependence.** Some review test files fail when run together in one serial pytest invocation and pass on their
   own or under xdist; identical at the PR #255 base (`11b66276`). Reviewers treated it as out of scope.
2. **A hanging test.** The host-only `test_backgrounded_sleep` appears to hang when pytest's output is redirected to a
   file; a full serial run also takes about 25 minutes when the hermetic canary test (`test_sandbox_hermetic_guard`,
   which runs the suite in a nested sandbox) is included.

## Goal

- Find the shared state (module globals, environment, git config, monkeypatched module attributes) behind the order
  dependence and isolate it; add a CI job or a periodic check that runs the suite serially in random order.
- `test_backgrounded_sleep` does not depend on a TTY or an unredirected stdout, and has a timeout.
- State the expected wall time of a full local run in the developer docs, with the flag that skips the nested canary.

## Acceptance

- Serial review test order dependence is isolated and verified.
- `test_backgrounded_sleep_is_named_after_the_runner_exits` does not depend on a TTY or unredirected stdout and carries
  an explicit bounded timeout.
- Developer docs state the expected local suite wall time and the flag skipping the nested canary.

## Notes

- 2026-12-07T08:04:59Z: Launched Slice 1 flow hac-fix-backgrounded-sleep-timeout (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 85164a08: hardens test_backgrounded_sleep_is_named_after_the_runner_exits in
  tests/test_turns.py with bounded TurnBudgets timeout and non-TTY redirected-output regression test (intent
  todo/intent-0386-hac-fix-backgrounded-sleep-timeout.json, coverage todo/intent-coverage-0386.json).
- 2026-12-07T10:35:35Z: PR #644 (hac-fix-backgrounded-sleep) completed all 5 stages (APPROVED 3/3 on 5c6cb3a9, 18/18 CI
  green, calibrated EV 58.64/60.56 delta +1.92, pr_readiness READY).
- 2026-12-07T10:49:43Z: Post-merge PR #644 (merge f680c46bba1779a402b03d7f9e41431704ea7eb7, head
  53eb1d7c448fc54b51c53eafa0dedbd71839226f, APPROVED on 5c6cb3a9, 18/18 CI SUCCESS, MAIN GREEN on 76dcaa48, calibrated
  EV 58.64 / 60.56 delta +1.92): test_backgrounded_sleep_is_named_after_the_runner_exits timeout and non-TTY
  redirected-output fix landed in tests/test_turns.py; serial review-test order dependence and developer docs remain.
