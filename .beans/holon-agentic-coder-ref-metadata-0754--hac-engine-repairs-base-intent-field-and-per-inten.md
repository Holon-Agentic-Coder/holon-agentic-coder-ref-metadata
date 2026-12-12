---
# holon-agentic-coder-ref-metadata-0754
title: "HAC engine: repairs_base intent field and per-intent base-CI gate for child intents"
status: completed
type: feature
priority: high
tags:
  - self-improvement
  - holon-agentic-coder
created_at: 2026-12-05T12:32:52Z
updated_at: 2026-12-06T23:40:58Z
---

## Notes

Maintainer decision (2026-12-05): Holon is fractal. A flow's base is `main` for a top-level intent but the parent plan
branch for a decomposed child intent, and a red parent branch should hold its other children too. The harness flag
`--main-red-fix` was renamed `--repairs-base` (bean 0755); the harness pre-flight `preflight:base-ci`
(`.agents/skills/holon_flow/scripts/flow_base_ci.py`) now checks CI on the intent's `target_branch`, else `main`.

### Harness limitation (why the engine must own this)

- The wrapper only sees the top-level intent it launches. Child intents are decomposed and run inside `holon flow`, so
  the wrapper never sees a child's base and cannot gate a child on a red parent plan branch.
- A `--target-worktree` other than `main` does not tell the wrapper the base: flow worktrees are cut `--no-track`, so
  the checked-out branch is the flow's own branch, never its base. Without `target_branch` in the intent the wrapper
  keeps `main`.
- The harness exemption is a bean id (`--repairs-base <bean>`); bean ids must never reach the intent, which lands in the
  append-only `intents.jsonl` ledger.

### Proposed engine change (holon-agentic-coder)

- Intent field `repairs_base: true` (boolean only; no bean ids or harness paths, since the intent row is copied into the
  append-only ledger). The harness sets it when `--repairs-base` is given.
- Before Stage 2 (plan) and Stage 3 (execute) of every intent, top-level and child, the engine reads the latest CI of
  that intent's own base branch (`main`, or the parent plan branch for a child) and refuses when it is red or still
  pending past a bounded wait, unless the intent carries `repairs_base: true`. Unreadable CI fails closed.
- A red parent plan branch holds every sibling child intent except repair children; held children resume from their
  checkpoint once the branch is green.
- Children decomposed from a repair intent inherit `repairs_base: true`.
- 2026-12-05T14:00:42Z: slice 1 launched as flow hac-repairs-base-ci-gate (claude-agent/claude-opus-5-5): repairs_base
  boolean field, base-CI gate before Stage 2 and 3 in PipelineEngine (new base_ci_gate.py outside the flow package).
  Slice 2 left: child inheritance of repairs_base and sibling hold/resume (children.py held by PR #602), plan-branch CI
  semantics, harness run_holon_flow.py setting the field.
- 2026-12-06T13:44:43Z: parked 2026-12-06: blocked by red HAC main aac09d5f (test_calibrate_full_stage5.py 14-day TTL
  failure, repair bean 0778); resume from checkpoint on antigravity-agent/gemini-4-neon once 0778 merges and HAC main is
  green.
- 2026-12-06T20:23:49Z: Unparked and resumed from checkpoint on antigravity-agent/gemini-4-neon after HAC PR #613 merged
  (MAIN GREEN at f0381695, holon/agent-antigravity rebuilt to f0381695).
- 2026-12-06T21:04:42Z: PR #611 merged (19a515ee; head e3ef6683, pr_readiness READY consensus=ok, calibration=ok,
  pipeline=ok); main_ci_check MAIN GREEN (d617f4b0); holon images/CLI rebuilt to d617f4b0; keeping in-progress for slice
  2 (children.py, sibling hold/resume, plan-branch CI, harness run_holon_flow.py).
- 2026-12-06T21:13:54Z: Launched slice 2 flow hac-child-repairs-base-gate (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T22:22:22Z: Slice 2 PR #617 ready for maintainer merge: head 5aeb1013, consensus APPROVED on b64c3dc1, Stage
  5 calibrated (P-1796591791-ANA-G4N_calibration.md, EV predicted 74.26, actual 75.29, delta +1.03), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions. Note: harness run_holon_flow.py --repairs-base ->
  repairs_base: true wiring remains for harness completion after merge.
- 2026-12-06T22:43:33Z: HOLD PR #617 from merging with PR #616: combined 5-PR batch check (pr_readiness.py 616 617 618
  619 620) caught apps/sandbox-executor/tests/flow/stages/test_children.py at 914 lines (> 900L ceiling introduced by PR
  #616 in scripts/check_module_budgets.py). Merge #616/#618/#619/#620 first; then update/split test_children.py (<800L)
  on #617 (or re-cut) once #616 lands.
- 2026-12-06T23:13:56Z: PR #617 merged into HAC main at a2eae914 (2026-12-06T23:04:49Z); pr_readiness.py --record READY
  on head 5aeb1013 (APPROVED on b64c3dc1, Stage 5 calibrated P-1796591791-ANA-G4N_calibration.md, 18/18 CI green,
  consensus=ok, calibration=ok, pipeline=ok). Remaining: harness run_holon_flow.py --repairs-base -> repairs_base: true
  wiring. Note: test_children.py 914L collision with PR #616 triggered main_ci_check MAIN RED (hygiene (ubuntu-latest),
  unit (macos-latest, shard 1 of 2), unit (ubuntu-latest)), tracked in critical repair bean 0787.

## Acceptance

- [x] The intent schema accepts an optional boolean `repairs_base` (default false) and rejects non-boolean values.
- [x] Before Stage 2 and Stage 3, every intent (top-level and child) checks CI of its own base branch; red or pending
      past the deadline refuses, naming the branch, head sha and failing jobs; unreadable CI fails closed.
- [x] A red parent plan branch holds all sibling children except those with `repairs_base: true`.
- [x] Children of a repair intent inherit `repairs_base: true`.
- [x] `repairs_base` carries no bean id or harness path; the ledger row holds only the boolean.
- [x] Tests fail before and pass after: red/green/pending/unreadable base for a top-level intent and for a child on a
      parent plan branch, sibling hold, repair exemption, inheritance.
- [x] The harness `run_holon_flow.py` sets `repairs_base: true` in the intent when `--repairs-base` is given, once the
      engine accepts the field.

## Resolution

Delivered across `holon-agentic-coder` and harness wrapper:

- **Engine Slice 1** ([PR #611](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/611), merged
  `19a515ee`): Added boolean `repairs_base` intent schema validation and `base_ci_gate.py` Stage 2/3 base-CI gating;
  5-stage flow completed (`APPROVED`, calibrated).
- **Engine Slice 2** ([PR #617](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/617), merged
  `a2eae914`): Added `children.py` `repairs_base` inheritance, red-plan sibling hold/resume, and plan-branch CI
  semantics; 5-stage flow completed (`APPROVED` on `b64c3dc1`, calibrated `P-1796591791-ANA-G4N_calibration.md`, `18/18`
  CI passed at PR time; follow-up `test_children.py` 914L line-budget split tracked separately in Bean `0787`).
- **Harness Wrapper** (`.agents/skills/holon_flow/scripts/run_holon_flow.py` & `tests/test_flow_base_ci.py`): Wired
  `--repairs-base` in `run_flow()` to inject boolean `"repairs_base": true` (never bean IDs or harness paths) into the
  effective temp intent JSON; verified with `uv run pytest tests/test_flow_base_ci.py` (`34 passed`).
