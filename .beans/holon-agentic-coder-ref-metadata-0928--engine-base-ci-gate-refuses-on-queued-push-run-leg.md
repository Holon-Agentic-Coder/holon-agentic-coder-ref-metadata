---
# holon-agentic-coder-ref-metadata-0928
title: "Engine base CI gate refuses on queued push-run legs of a main SHA the merge queue already tested green"
status: in-progress
type: bug
priority: high
tags:
  - flow
  - ci
  - holon-agentic-coder
created_at: 2026-12-10T15:34:20Z
updated_at: 2026-12-13T11:23:57Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T15:28:42Z (`docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md`).
Target: `holon-agentic-coder` (`apps/sandbox-executor/src/sandbox_executor/base_ci_gate.py`, 348 of 350 lines, and
`base_ci_capacity.py`), through the Holon flow. Harness side: `.agents/skills/holon_flow/scripts/flow_base_ci.py`. HAC
home: the engine gate itself; the wrapper's `preflight:base-ci` retires once the engine applies the same rules (record
the move with bean 0887).

### Evidence

- Three flows halted in Stage 2 within 21 s of each other: 0916 `hac-intent-rerun-single-row` (12:24:37Z), 0901
  `hac-adjudicated-nit-turn-v2` (12:24:56Z) and 0897 `hac-git-status-timeout-floor` (12:24:58Z), each with
  `Base CI gate: base main a80064b is pending after 1200 s: build (macos-latest), ... unit (macos-latest, shard 1 of 2), ...; refusing`.
- `a80064b` is HAC `#776`, merged by the queue at 12:01:55Z. Its `merge_group` checks had all passed on that same SHA
  (11:09-12:01Z). The `push` re-run of the same tree then waited for macOS runners: `unit (macos-latest, shard 2 of 2)`
  started 12:23:45Z, `build (macos-latest)` 12:32:15Z, `shard 1 of 2` 12:48:16Z (46 min in the queue). The gate waited
  1,200 s on those legs only.
- The wrapper's `preflight:base-ci` had passed the same base minutes earlier (203-282 s, 12:04Z) because
  `flow_base_ci.base_red_refusal` calls `settled_ci(..., settle_on_queued_only=True)`: queued-only legs proceed. The
  engine gate has no such rule, so the two gates disagree on the same SHA, and the flow spends 20 min in Stage 2 before
  the engine refuses.
- Cost: 3 x 1,205 s inside the gate (1.0 slot-hour), three slots idle until the resumes at 12:48-12:49Z (1.2
  slot-hours), and three resume pre-flights that re-waited on base CI for 323-403 s each (0.3 slot-hours): about 2.5
  slot-hours and three resumes. These three were the only HAC halts of the window (HAC window halt rate 3 of 8 finished
  attempts).
- HAC PR `#785` (bean 0883, macOS legs on `merge_group` only) removes the macOS push legs that were pending here, but
  not the rule mismatch: any slow push leg on a queue-tested SHA (Linux included) still halts the engine gate.

### Proposed change

1. The engine gate reads the check runs of the base SHA by event: when the `merge_group` suite on that SHA is complete
   and green, the SHA is green, whatever its `push` re-run is doing (the queue fast-forwards `main` to the tree it
   tested).
2. Otherwise the engine applies the wrapper's rule: queued-only legs (no runner yet) proceed with a logged line, as
   `settle_on_queued_only` does.
3. One shared verdict: the wrapper passes its pre-flight verdict (SHA, state, time) to the engine, and the engine does
   not wait again on a SHA the wrapper has already passed.

### Expected gain and cost

- Gain: about 2.5 slot-hours and three resumes per main merge that lands while flows start (here one merge cost that),
  and the HAC halt rate of the window falls from 0.375 to 0.
- Cost: one engine change in `base_ci_gate.py` (at 348 of 350 lines: split the check-run read into a sibling module),
  tests for the three cases, and removing the duplicate wrapper wait afterwards.
- Related: 0872 (push runs re-test queue-tested SHAs), 0883 (macOS legs on merge_group only), 0394.
- 2026-12-10T15:51:16Z: Intent drafted: todo/intent-0928-hac-base-ci-gate-queue-green.json (slug
  hac-base-ci-gate-queue-green, 6 files: base_ci_gate.py, new base_ci_settle.py, flow/github/ci_head_checks.py, tests
  test_base_ci_settle.py (new), test_base_ci_capacity.py, flow/github/test_ci_head_checks.py). Engine gate proceeds at
  once on a green merge_group run of the base SHA (merge_queue_green) or when only runner-less queued legs remain
  (queued_only, the wrapper's rule). Prototype todo/prototype-hac-base-ci-gate-queue-green.patch (+249/-37); full suite
  15015 passed/10 skipped on 884764995ac0, lint exit 0; launch_readiness --bean 0928 exit 0, no overlap. Acceptance item
  3 (wrapper gets the merge_queue_green rule too) is harness-side and excluded. Not launched.
- 2026-12-10T15:56:43Z: Acceptance item 3 harness part delivered in 248b116: flow_base_ci pre-flight passes a base SHA
  whose merge_group run is all green while its push re-run is pending (CommitCi.merge_queue_green, settled_ci
  settle_on_merge_queue_green); merge_group red refuses; no merge_group run keeps the old rule (queued-only legs pass).
  Tests in tests/test_flow_base_ci.py; full harness suite 1118 passed. Engine part stays with the HAC flow.
- 2026-12-10T16:34:15Z: PR #789 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/789, head
  accc7893164a440d5ebe6f4312eab053e2d57b30, approved (3 reviewers, 0 findings), calibrated (calibration report in PR
  diff), model claude-opus-5-5, runner claude-agent, CI 18/18 green, MERGEABLE/CLEAN, not draft
- 2026-12-10T23:27:23Z: PR #789 (merge 48138c586, main ef7281bb0) delivered the settle rules (base_ci_settle.py:
  merge_queue_green and queued_only, tests in test_base_ci_settle.py) and the shared verdict. Remaining: acceptance item
  3 (0 Stage 2 'pending after 1200 s' halts in the next audit window) is not yet observable; bean stays in-progress.
- 2026-12-12T14:02:04Z: post-merge run for PR #789 on 2026-12-12: trunk synced and MAIN GREEN at 48138c58, required
  checks and ty pins OK, #789 worktree/branches already pruned by an earlier run (post_merge_prune 0 intents); today's
  mistaken resume worktree flow-hac-base-ci-gate-queue-green (epoch I-1797079855, halted execute) stays until the 4c
  two-hour window passes at ~15:00Z, then bundle+delete; bean stays in-progress until acceptance item 3 (0 Stage 2
  pending halts) is observable in the next audit window
- 2026-12-13T11:23:57Z: Post-merge run for PR #789 completed 2026-12-12 (PR #73 merged); bean stays in-progress until
  acceptance item 3 (0 Stage-2 halts) is observable in the next audit window

## Acceptance

- A base SHA whose `merge_group` checks are all green is treated as green by the engine gate while its `push` re-run is
  pending; a test pins it.
- A base SHA with only queued (runner-less) legs pending proceeds with a logged line in the engine gate, matching the
  wrapper's `settle_on_queued_only` rule; a test pins it.
- The wrapper and engine gate give the same verdict for the same SHA (one shared rule, or the wrapper verdict is
  reused), and the next audit window shows 0 Stage 2 `pending after 1200 s` halts.

## Resolution
