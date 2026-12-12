---
# holon-agentic-coder-ref-metadata-0625
title: "Stage 3 and 4 quota exit-3 halts idle 2h instead of stepping down model ladder"
status: completed
type: feature
priority: high
tags:
  - flow
  - quotas
  - model-tiers
  - holon-agentic-coder
created_at: 2026-11-27T10:55:04Z
updated_at: 2026-12-07T10:27:01Z
---

## Notes

### Evidence (2026-11-27T07:49Z–10:49Z fifth-merge audit)

- At `08:42–08:46Z`, `antigravity-agent / gemini-4-neon` hit `quota (resets 2026-11-27T10:30Z)` (`RESOURCE_EXHAUSTED`),
  cleanly halting **6 concurrent flows** with container exit code `3`:
  - Stage 4: `HAC #414` (`flow-hac-broad-except-ratchet`, `08:44:20Z`), `HAC #415` (`flow-hac-import-cycle-ratchet`,
    `08:45:53Z`). Both resumed cleanly after `10:30Z` (`110–112 min` idle) and passed `3/3 APPROVED` + Stage 5.
  - Stage 3: `0538` (`flow-hac-architecture-audit-kb-entries`, `08:43:20Z`), `0617`
    (`flow-stage5-fail-closed-calibrate`, `08:44:29Z`), `0621` (`flow-coherence-import-cycle-ratchet`, `08:42:23Z`),
    `0623` (`flow-coherence-ratchet-test-deadlock`, `08:42:21Z`). All four idled `~126 min` before resuming at `10:49Z`.
- While exit-code-3 failure containment worked cleanly with zero corrupted state, the engine made no attempt to step
  down the configured `antigravity-agent` fallback ladder (`gemini-4-neon` $\rightarrow$ `gemini-4-argon` $\rightarrow$
  `gemini-4-hydrogen` $\rightarrow$ `gemini-3.8-flash` per `AGENTS.md`), costing `110.8 min` median (`126.2 min` max)
  idle wall time across `6` slots.
- Related: Bean `0612` tracks a shared host-level cooldown marker for org-level spend limits so launches do not re-probe
  exhausted providers; Bean `0424` covers Stage 4 transient network/Docker retries. This bean owns automatic
  intra-ladder model step-down on Stage 3/4 quota `exit code 3`.

### Evidence (2026-11-27T15:46Z fifth-merge audit)

- At `12:45:16Z–12:45:46Z`, **3 concurrent Stage 3 flows** (`0599` `flow-replan-feedback-file-dispatch`, `0590`
  `flow-stage1-requires-assumptions`, `0619` `flow-stage4-main-baseline-guard`) failed Stage 3 `execute` with
  `exit code 3` (`3.8–9.4 min` execute turns) and sat idle for **`~181 min` (`3.0 hours`, `>9` flow-hours lost)** until
  restarted at `15:46:55Z–15:47:02Z` (coordinated with `0612`).

### Proposed Change

1. Detect quota/rate-limit `exit code 3` signatures (`RESOURCE_EXHAUSTED`, `Individual quota reached`, `resets ...`) in
   Stage 3 (`execute`) and Stage 4 (`review` / `resolver`) turns.
2. Automatically step down to the next available model on the configured runner ladder (`gemini-4-neon` $\rightarrow$
   `gemini-4-argon` $\rightarrow$ `gemini-4-hydrogen` $\rightarrow$ `gemini-3.8-flash`), persist the active cooldown in
   the host cooldown marker (`0612`), and record the fallback model in the execution/review ledger row.
3. Halt cleanly (preserving checkpoint) only when the entire configured ladder is exhausted.

### Expected Gain & Cost

- Eliminates `~110–126 min` quota-reset idle stalls per halted flow (`>11` flow-hours saved in one quota window) when
  lower ladder tiers still have capacity.
- Cost: small ladder-advance helper wired into Stage 3/4 turn failure handling + hermetic tests.
- 2026-12-07T08:04:44Z: Launched Slice 3 flow hac-resolver-quota-step-down (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 85164a08: classifies Stage 4 resolver-turn quota stops via quota_park /
  quota_step_down in entrypoint/review_loop.py with tests in test_review_loop_quota.py (intent
  todo/intent-0625-hac-resolver-quota-step-down.json, coverage todo/intent-coverage-0625.json).
- 2026-12-07T09:46:13Z: PR #648 (hac-resolver-quota-step-down) completed all 5 stages (APPROVED, 18/18 CI green,
  calibrated EV 62.36/64.96 delta +2.60, pr_readiness READY) and merged to main.

## Acceptance Criteria

- [x] Stage 3 and Stage 4 turns exiting with code `3` and a quota-exhaustion message automatically retry on the next
      configured fallback model in the runner's ladder without halting the flow.
- [x] Each fallback step records the exhausted model + reset hint and the replacement model in checkpoint/ledger logs.
- [x] When all ladder tiers are exhausted, the flow halts cleanly at the checkpoint without corrupting branch state.
- [x] Hermetic tests verify ladder step-down and full-ladder exhaustion; `uv run pytest` passes.

## Progress

- **Slice 1 (2026-12-01T07:01:17Z, `quota-stop-park-record`)**:
  [PR #465](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/465) (`696a1bdc`) merged into `main`: new
  `sandbox_executor/quota_park.py` renders and reads back the quota stop cause; `executor/outcome.py` appends
  `(quota (resets <time>))` to quota-classified Stage 3 failure summaries; failed Stage 3 (`stages/execute.py`) and
  Stage 4 (`stages/review.py`) results carry a `quota_park` payload (`status: parked_quota`, stage, exhausted
  agent/model, `reset_at`, `resume_after` = reset + 60 s) saved in the checkpoint, with a `parked_quota` log line;
  documented in `docs/budgets.md`; tests in `test_quota_park.py`, `test_executor_outcome.py`, `test_execute_steps.py`,
  `test_review.py`. Readiness (`pr_readiness.py --record`): head `de5125b9` (gates: consensus=ok, calibration=ok,
  pipeline=ok); Stage 5 `calibrate=success`
  (`plans/I-1796097816-quota-stop-park-record/P-1796097840-CLA-CF5.2_calibration.md`); PR CI 16/16 `SUCCESS`. All 5
  stages completed.
- **Not delivered (bean stays open)**: AC 1 (automatic in-engine step-down to the next ladder model on a Stage 3/4 quota
  exit), AC 3 (halt only once the whole ladder is exhausted) and the resolver-turn quota stop. AC 2 is partly met: the
  exhausted model and reset hint are recorded, the replacement model is not (no step-down yet). AC 4 covers the record
  only, not step-down or ladder exhaustion.

### Update (2026-12-01T07:36:03Z audit): quota stops still misreported outside the slice 1 paths

- About 04:13Z the claude-fable-5-2 monthly spend limit was hit by three flows at once. Stage 2
  (`hac-restore-why-llm-git-flow`) reported "Plan generation produced an empty or invalid plan file (508 bytes ...)
  (planner agent exited with code 1)"; Stage 3 (`admission-remote-in-flight` at 04:14:53Z, `quota-stop-park-record` at
  04:16:32Z) reported "Execution produced no changes ... Plan execution failed with exit code 1"; the Stage 4 resolver
  (`stage5-evaluator-plan-ev-sync`, 04:14:22Z) showed the raw "You've hit your monthly spend limit" text. None named
  quota as the cause.
- Halt to resume took 13.6, 15.7 and about 13 min while the coordinator diagnosed by hand and relaunched on
  claude-opus-5-5 (about 42 min idle in all).
- Gap to cover next: classify the planner and resolver turns with the same quota classifier (preflight `_PATTERNS`
  already matches "spend limit") and write the `quota_park` record for Stage 2 and the resolver, not only Stage 3
  executor summaries and Stage 4 reviewer verdicts.
- **Intent-check companions (`quota-intra-ladder-step-down`):** `holon intent-check` reported 0 missing companions, 1
  warning (`docs/budgets.md` hub), and 66 advisory proposed companions (untouched imported modules/tests or
  sibling-held/forbidden files such as `flow/review/loop.py`, `entrypoint/review_loop.py`,
  `tests/flow/test_pipeline.py`, `tests/test_planner.py`, `tests/test_review_loop.py`, and
  `tests/test_calibrate_sync.py`); all excluded to keep scope disjoint from `0617`, `0650`, and `0255`.
- **Slice 2 (`quota-intra-ladder-step-down`)**:
  [PR #474](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/474) (`c176d4a3`) merged into `main`:
  - **Readiness (`pr_readiness.py --record`)**: head `7d95d135` (MERGED), Consensus `APPROVED` (`ce400bc6`), Stage 5
    calibration `calibrate=success`
    (`plans/I-1796130017-quota-intra-ladder-step-down/P-1796130057-CLA-CO5.5_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok` (`16/16` CI checks `SUCCESS`).
  - **Key Deliverables**: `RunnerSpec.quota_fallback_ladder` and `model_tiers` ladder helpers, model-scoped cooldown
    markers in `preflight_cooldown.py`, `PLAN_STAGE`/`park_plan`/`review_quota_stop` in `quota_park.py`,
    `quota_step_down.py` (`step_down_for_quota`, `execution_step_down`), Stage 2 planner quota classification
    (`entrypoint/planner.py`) and step-down (`flow/stages/plan.py`), Stage 3 step-down (`flow/stages/execute.py`), Stage
    4 review-loop step-down (`flow/stages/review.py`), `docs/budgets.md`, and hermetic tests (`uv run task lint` passed;
    `uv run task test` 11263 passed, 8 skipped).
- **Remaining (bean stays `in-progress`)**: Stage 4 resolver-turn quota classification and `quota_park`/step-down wiring
  in `entrypoint/review_loop.py`.

## Resolution

Delivered across three slices merged into `main`:

- **Slice 1 (`quota-stop-park-record`)**: [PR #465](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/465)
  (`696a1bdc`) added `quota_park.py` payloads, Stage 3 failure summary formatting, and Stage 3/4 reviewer `parked_quota`
  checkpoint persistence.
- **Slice 2 (`quota-intra-ladder-step-down`)**:
  [PR #474](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/474) (`c176d4a3`) added
  `RunnerSpec.quota_fallback_ladder`, model-scoped cooldown markers, and Stage 2/3/4 review-loop step-down wiring.
- **Slice 3 (`hac-resolver-quota-step-down`, final slice)**:
  [PR #648](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/648)
  (`78c513e263eb3f5dee215e9706570a4ae8d3c9d0`) delivered Stage 4 resolver-turn quota classification &
  `quota_park`/step-down wiring in `entrypoint/review_loop.py` with hermetic tests in `test_review_loop_quota.py`.
- **Readiness & Verification (`pr_readiness.py 648 --record`)**: Head SHA `f92ee0d2c2f4454ff0337b6c1a267e64c87ce28a`
  (MERGED), consensus `APPROVED` on `7b77a006`, Stage 5 calibration `calibrate=success`
  (`plans/I-1796630718-hac-resolver-quota-step-down/P-1796631551-ANA-G4N_calibration.md`), `18/18` PR CI checks
  `SUCCESS` (gates: `consensus=ok, calibration=ok, pipeline=ok`), and `MAIN GREEN` on `98aa0409`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully.
