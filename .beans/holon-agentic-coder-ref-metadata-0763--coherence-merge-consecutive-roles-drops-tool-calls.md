---
# holon-agentic-coder-ref-metadata-0763
title: "coherence merge_consecutive_roles drops tool_calls and writes None content"
status: completed
type: bug
priority: normal
tags:
  - coherence
created_at: 2026-12-05T12:51:43Z
updated_at: 2026-12-07T00:11:59Z
---

## Notes

Confirmed on holon-coherence `main` 5b3e6ef by the bean 0745 flow (re-read on `origin/main` 5b3e6ef in a throwaway
worktree).

- `merge_consecutive_roles` (`src/holon_coherence/providers/_common.py:109`) folds same-role neighbours through
  `_merge_two_messages` (`_common.py:93-106`), which merges only `content` and `parts`:
  - `tool_calls` on the second message is dropped (never copied into `prev`), so an assistant turn followed by a
    tool-calling assistant turn loses its tool calls.
  - When either side's `content` is `None` (typical for a tool-calling assistant message), the string branch at
    `_common.py:100` builds `f"{prev_content}\n\n{curr_content}"` and writes a literal `"None"` into `content`.

- **Held-out benchmark open-defect tasks**: these defects are open-defect tasks in the coherence held-out benchmark
  added by the bean 0745 flow (holon-coherence PR #132). Fixing them raises coherence pass@1; once they are fixed the
  benchmark needs new real open defects (verified on main, never synthetic) so pass@1 stays below saturation (the bean
  0745/0715 rule). The fixing flow must update the matching benchmark task expectations in the same change.
- 2026-12-05T14:58:52Z: Audit 2026-12-05T14-54-27Z: the coherence held-out benchmark task merge_roles_keeps_tool_calls
  (held_out_defect_handlers.py) is one of the 5 failing tasks at 50f52d0 (pass@1 30/35); fixing this bean moves it.
- 2026-12-06T23:47:08Z: Launched Coherence flow coh-merge-consecutive-roles (antigravity-agent/gemini-4-neon) off
  94e7b768; launch_readiness (0 overlap), intent-check (Missing: none), and intent_coverage green.
- 2026-12-07T00:03:58Z: PR #147 (coh-merge-consecutive-roles, head ef7e0f41) verified READY: consensus APPROVED on
  91568902, Stage 5 calibrated (P-1796600909-ANA-G4N_calibration.md, EV pred 0.70 / actual 0.20, delta -0.50), 12/12 CI
  green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions; combined batch #143 #146 #147 BATCH READY and
  SWEEP VERIFIED on origin/main 94e7b768; awaiting maintainer merge.

## Acceptance

- Merging two same-role messages keeps every `tool_calls` entry from both, in order.
- A `None` (or missing) `content` on either side is skipped, never rendered as `"None"`; two `None` contents stay
  `None`.
- Regression tests through `uv run pytest` fail on 5b3e6ef and pass after the fix.
- The held-out benchmark task for this defect is updated to pass, and new real open-defect tasks (or a recorded
  follow-up) keep coherence pass@1 below saturation.

## Resolution

Delivered via [PR #147](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/147) (`coh-merge-consecutive-roles`,
head `ef7e0f41`), merged into `holon-coherence` `main` (`5cc09778`):

- **Key Deliverables**: Fixed `merge_consecutive_roles` / `_merge_two_messages` in
  `src/holon_coherence/providers/_common.py` so `tool_calls` are preserved in order across merged same-role messages and
  `None` content is never stringified as `"None"`, alongside regression tests and the matching held-out benchmark
  expectation update.
- **Verification & Readiness**: `pr_readiness.py 147 --repo Holon-Agentic-Coder/holon-coherence --record` reported
  `READY` (`gates: consensus=ok, calibration=ok, pipeline=ok`, `APPROVED` on `91568902`, Stage 5 `calibrate=success` at
  `plans/I-1796600882-coh-merge-consecutive-roles/P-1796600909-ANA-G4N_calibration.md`, `12/12` CI checks `SUCCESS`);
  post-merge `main_ci_check.py` confirmed `MAIN GREEN` at `5cc09778`.
- **Holon Flow Traversal & Benchmark Follow-up**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration)
  completed; follow-up bean `0790`
  ([holon-agentic-coder-ref-metadata-0790](holon-agentic-coder-ref-metadata-0790--coherence-add-new-real-open-defect-tasks-to-held-o.md))
  logged to add new verified real open-defect tasks to the held-out benchmark per the bean 0745/0715 rule.
