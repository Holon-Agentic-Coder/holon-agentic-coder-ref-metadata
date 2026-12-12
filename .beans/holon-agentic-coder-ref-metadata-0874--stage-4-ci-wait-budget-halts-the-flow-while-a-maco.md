---
# holon-agentic-coder-ref-metadata-0874
title: "Stage 4 CI wait budget halts the flow while a macOS shard sits queued for a runner"
status: completed
type: bug
priority: high
tags:
  - flow
  - ci
  - stage-4
  - holon-agentic-coder
created_at: 2026-12-09T16:25:36Z
updated_at: 2026-12-09T20:56:18Z
---

## Notes

Seen 2026-12-09 on HAC PR #721 (flow hac-workflows-run-on-merge-queue, todo/flow-hac-workflows-run-on-merge-queue.log).
Target repository: `holon-agentic-coder` (the review-stage CI wait in `flow/github/ci_wait.py`), through the Holon flow.

- Head 546bdd1d, run 48333203332: `unit (macos-latest, shard 2 of 2)` was queued from 15:11:59Z and got a runner only at
  15:47:41Z (about 36 min queued). The review stage tracked it from 15:23:53Z with a 1800 s budget, logged
  `CI wait budget of 1800s spent: 1 check(s) still pending` at 15:53:54Z, and Stage 4 failed with
  `Autonomous review stopped: CI still pending after the wait budget` although all three reviewers had approved. The
  resume pushed a new head, which cancelled the shard 6 min into its run; the resumed wait settled in 691.8 s.
- `gh pr checks --json state` reports a check still waiting for a runner as `QUEUED` and a running one as `IN_PROGRESS`
  (confirmed live on #723-#725 the same afternoon), so the wait can tell capacity from a slow job.
- Related: `0813` (capacity delays auto-continue, item 1 open), `0829` (macOS queue under concurrent flows), `0843`,
  `0872`.
- 2026-12-09T16:39:18Z: Slice drafted on HAC origin/main e66753a8 (CF-0175):
  todo/intent-0874-hac-ci-queue-not-budget.json (touch set flow/github/ci_wait.py, tests/test_review_ci_wait_loop.py).
  Time in which every pending check is QUEUED is credited back to the wait, up to the budget again, only through
  settle_pending_ci (the review-stage post-review gate); Stage 5 waits and the fixed-run settle keep the 0.0 default (a
  first prototype that set it in loop_runtime would have leaked it into the 180 s fixed-run settle through
  dataclasses.replace, so it was moved). Forced fix baked in:
  test_exhausted_wait_reports_pending_never_failed_nor_all_passed expects waited 200.0 and sleeps 200.0. FULL suite (uv
  run task test, NPM_CONFIG_OFFLINE=true) 14688 passed, 10 skipped, 0 failed; lint green; intent-check Missing none
  (advisory only); launch_readiness exit 0; coverage COVERED by verbatim acceptance items (no coverage file needed).
  Patch todo/prototype-hac-ci-queue-not-budget.patch. Not launched.
- 2026-12-09T18:01:28Z: PR #730 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/730), head 8da98509,
  review approved 3/3 reviewers (0/0/0), calibrated (plans/P-1796834567-CLA-CO5.5-2_calibration.md, covers execution
  head d5c1031b1f4b), final-head CI success, MERGEABLE/CLEAN, model claude-opus-5-5 via claude-agent; Stage 4 halted
  once on the CI wait budget (17:38Z) and was resumed from checkpoint

## Acceptance

- Time during which every pending check is `QUEUED` (no runner yet) is not charged to the review-stage CI wait budget,
  up to an allowance equal to that budget; a check that is running is charged as today.
- A wait that used the allowance logs one line naming the credited seconds; a wait with no queue credit logs exactly
  today's lines.
- Hermetic tests cover a queued-then-running check that settles inside budget plus credit, a running check that exhausts
  the budget, a queued check beside a running one, and the allowance cap.

## Resolution

Delivered via [PR #730](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/730): time with every pending
check queued is not charged to the review-stage CI wait budget, up to the budget.

Merged into `main`: PR #730 (`4c67583`).
