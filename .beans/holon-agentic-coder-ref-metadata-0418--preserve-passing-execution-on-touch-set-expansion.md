---
# holon-agentic-coder-ref-metadata-0418
title: "Preserve passing executions on touch-set expansion and decompose re-plan failures"
status: in-progress
type: feature
priority: normal
tags:
  - flow
  - stage-2
  - stage-3
  - touch-set
  - holon-agentic-coder
created_at: 2026-11-24T11:05:00Z
updated_at: 2026-12-10T12:03:07Z
---

## Why

When Stage 3 finishes with a passing test suite and only a small out-of-touch-set companion edit (e.g. `README.md` or
tests), `pipeline._replan_after_over_budget` discards the entire passing execution branch and reruns Stage 2 and Stage 3
from scratch (and aborts decomposed parent flows if Stage 2 re-plan hits an error). Bean 0414 blocks out-of-set writes
_during_ an executor turn; this bean covers preserving passing work and safely resuming decomposed flows when
expansion/re-planning still triggers.

## Evidence

- `todo/flow-claude-code-mode-default-on.log` (lines 139–165): Stage 3 finished in `8.3 min` (`6437 passed, 0 failed`),
  then `touch_set_guard` discarded the execution over 1 file (`holon-config/metrics/README.md`) and reran Stage 2
  (`3.6 min`) + Stage 3 (`7.2 min`) from scratch.
- `todo/flow-resolve-conflicts-in-flow.log` (lines 1796–1833): sub-intent 3/5 ran `15.8 min` (`6350 passed`), hit
  `touch_set_guard` on 3 files, returned to Stage 2 (`re-plan attempt 1 of 2`), immediately hit
  `ConflictResolutionError` in `plan` stage, and aborted `198.7 min` of a decomposed flow.
- `apps/sandbox-executor/src/sandbox_executor/flow/pipeline.py` (lines 242–308) and `budgets.py`
  (`MAX_REPLAN_ATTEMPTS = 2`): on exhaustion, `touch_set_replan_exhausted` throws away the execution branch even when
  tests are green.

## Proposed change

1. When `touch_set_guard` triggers on a passing execution (`rate == 1.0`) and the out-of-set paths are bounded companion
   files (or the executor explicitly requests touch-set expansion), widen the plan's touch set and re-run admission
   against the expanded set **preserving the execution branch** rather than discarding it and re-executing from scratch.
2. When a decomposed sub-intent fails during re-plan (`_replan_after_over_budget`), persist the sub-intent
   checkpoint/branch state cleanly so resume continues from that sub-intent rather than throwing away earlier progress.

## Expected gain

Saves 10–30+ minutes per touch-set expansion on passing executions and prevents parent decomposed flow restarts.

## Cost

Medium change in `apps/sandbox-executor/src/sandbox_executor/flow/pipeline.py` and `flow/stages/touch_set_guard.py`.

## Notes

- Complementary to Bean 0414 (in-turn write guard) and Bean 0376 (in-flow conflict resolution in Stage 2).
- 2026-12-08T11:41:04Z: Evidence 2026-12-08 (bean 0810 v2, todo/flow-hac-s4-diffgate-reuse-v2.log): 3 green executions
  (13984, 14015 and ~13998 passed; 22.4 + 19.6 + 18.3 min) discarded over one in-intent-scope file
  (flow/review/records.py) that the planner left out of the Touch Set three times; touch_set_replan_feedback named the
  file but neither re-plan added it. A violated file that is inside the intent scope should be added to the re-plan
  Touch Set deterministically (or the passing execution kept and the Touch Set widened).
- 2026-12-08T23:50:38Z: Slice 1 drafted on HAC origin/main bc9eec7d: todo/intent-0418-hac-replan-keeps-scope-files.json
  (touch set replan_touch_set.py new, entrypoint/planner_helpers.py, entrypoint/planner_run.py,
  tests/test_replan_touch_set.py new). Design: on a touch-set re-plan the planner entrypoint adds every violated file
  that the intent scope names to the touch_set of the plans row, whatever the planner wrote (the 0810 v2 case).
  pipeline.py is 430 of 431 budgeted lines and is not touched; the entrypoint gains no flow import (cycle edge at
  baseline). Not prototyped. Left for later: keeping the passing execution and re-running admission; sub-intent state on
  a failed decomposed re-plan. launch_readiness exit 1 only on the solo whole-tree-ratchet flow hac-complexity-final-s5b
  (it holds the scan roots until it lands); exit 0 with --exclude-slug hac-complexity-final-s5b. holon intent-check:
  Missing none, no violation, exit 1 on advisory companion proposals only; intent_coverage COVERED
  (todo/intent-coverage-0418.json). Pairwise disjoint from the other nine drafted HAC intents. Not launched.
- 2026-12-09T01:32:41Z: Slice 1 launched on HAC origin/main 8a937b51 (claude-agent/claude-fable-5-2, flow worktree
  apps/holon-agentic-coder/flow-hac-replan-keeps-scope-files): intent re-validated (intent-check Missing none,
  launch_readiness exit 0, main CI green); Stage 1 I-1796778876-hac-replan-keeps-scope-files, Stage 2 plan
  P-1796778909-CLA-CF5.2 (EV 57.25, 16.8 min), Stage 3 admission clear, executing.
- 2026-12-09T03:22:57Z: PR #701 head 97d8d10 (approved on b2150ca, 3/3 APPROVED, 0 findings), calibrated, CI green,
  MERGEABLE/CLEAN, model claude-opus-5-5 fallback
- 2026-12-09T03:37:47Z: Slice 1 (re-plan keeps violated scope files) merged as PR #701, main f4f7773b. Bean stays
  in-progress for the later slices: keeping the passing execution on touch-set expansion and sub-intent state on a
  failed decomposed re-plan.
- 2026-12-10T12:03:07Z: 2026-12-10: four Stage 4 out-of-touch-set halts in one day (0901 delta_review.py, 0910
  loop_state.py/loop_iteration.py, 0919 check_no_harness_references.py, plus CF-0192); two needed a full re-cut and a
  closed PR (#769, #176). Evidence that letting Stage 4 widen the touch set to a reviewed neighbour file (keeping the
  passing execution) has high EV.

## Audit evidence (`2026-11-26T03:50Z`, fifth-merge audit)

- `ledger-fragments-and-promotion` (`0371`, `todo/flow-ledger-fragments-and-promotion.log`): all `4` sub-intents
  (`#310`–`#313`) lost `39.85 min` of Stage 3 work + `10.57 min` of Stage 2 re-planning to post-turn `touch_set_guard`
  discards (`15.57 min`, `2.63 min`, `9.12 min`, `12.53 min`), even on `#311` where `7958 passed, 0 failed`
  (`rate 1.000`) had just completed.

## Acceptance (slice 1: a re-plan keeps violated files that the intent scope names)

- On a re-plan after a touch-set violation, a violated file that the intent scope names is in the touch set recorded in
  the plans ledger row even when the plan's Touch Set section omits it; a hermetic test covers it.
- A violated file outside the intent scope is never added by the engine, and a first plan (no feedback) records exactly
  the touch set it records today.
- The parser round-trips the feedback text of touch_set_replan_feedback; a test fails if the two drift apart.
- apps/sandbox-executor/tests/test_planner_touch_set.py and apps/sandbox-executor/tests/test_planner_helpers.py pass
  unchanged.
- uv run pytest and uv run task lint pass.
