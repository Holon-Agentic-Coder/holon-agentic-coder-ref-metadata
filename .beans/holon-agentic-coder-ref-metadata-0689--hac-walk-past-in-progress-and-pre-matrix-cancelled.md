---
# holon-agentic-coder-ref-metadata-0689
title: "HAC: walk past in-progress and pre-matrix cancelled bookkeeping runs in ci_bookkeeping_chain"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ci
  - pipeline
  - stage-5
created_at: 2026-12-03T21:56:26Z
updated_at: 2026-12-04T02:39:53Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@37380da37`)

Three Stage 5 `chore(calibration)` pushes in the 24-PR merge wave (`#528`, `#530`, `#536`) ran full `macos-latest` unit
suites (`22.6m–32m`), triggered `holon-approval-invalidated`, and forced duplicate `26.8m–46.7m` (`~108 min` total)
Stage 5 calibration reruns instead of skipping via `walk_cancelled=True`:

1. **`PR #536` (`2c0738a`, `chore(calibration): record stage 5 reconciliation`):** Parent commit `f26c9525`
   (`chore(review)`) had `test-unit.yml` cancelled while `gate` was running — **before** matrix expansion — so GitHub
   recorded a single job named
   `unit (${{ matrix.os }}${{ (((matrix.shards > 1) && format(', {0}', matrix.gate-leg)) || '') }})` with
   `status="completed"`, `conclusion="cancelled"`. Meanwhile, `f26c9525` was still `in_progress` when `2c0738a` started.
   In `scripts/ci_bookkeeping_chain.py`, `_untrusted()` returned `(RULE_PREVIOUS_RUN_NOT_FINISHED, cancelled=False)` on
   `in_progress` runs, and `match_job()` returned `None` (`RULE_PREVIOUS_RUN_MISSING, cancelled=False`) on the
   unevaluated matrix job name, so `walk_cancelled=True` refused to walk past `f26c9525` to `fd0c09ec` (`REAL_SUCCESS`).
   `2c0738a` ran all 3 `unit` legs in full; `unit (macos-latest, shard 1 of 2)` timed out / cancelled after `22.65m`,
   posting `holon-approval-invalidated:2c0738a` and forcing rerun `5bbe03e1` (`+26.78m`).
2. **`PR #528` (`1733120`) & `PR #530` (`7e939e5`):** Same Stage 5 `chore(calibration)` pattern after cancelled
   `chore(review)` parents (`529dacf4` on `#528`), where `test-unit.yml` `macOS gate` ran before the prior run's macOS
   jobs finished cancelling (`unit (ubuntu-latest)` skipped in `12s` once cancelled, while `macos-latest` legs were
   latched `skip=false`, queued `18.5m–27m`, invalidated approval, and forced `34.45m` (`#528`) and `46.70m` (`#530`)
   calibration reruns).

### Proposed Change

1. Update `scripts/ci_bookkeeping_chain.py:_visit_or_cancelled` / `_walk_runs` (when `walk_cancelled=True`) so:
   - An intermediate `in_progress` / `queued` run on a bookkeeping commit (which `cancel-in-progress: true` is
     cancelling) or a run whose workflow/jobs were cancelled before matrix expansion (e.g., job name starts with
     `f"{query.job_name} ("` and contains `${{` with `conclusion == "cancelled"`) is walked past when `diff_rule`
     confirms only bookkeeping paths changed across it, until a completed `REAL_SUCCESS` run is reached.
   - Preserve fail-closed behavior whenever `diff_rule` sees non-bookkeeping changes or an actual `failure` conclusion.
2. Add hermetic unit tests in `apps/sandbox-executor/tests/test_ci_bookkeeping_chain.py` covering both the `in_progress`
   concurrent-cancel case (`#528`/`#536`) and the unevaluated matrix job name case (`#536`).

### Expected Gain & Cost

- Eliminates `~30–47 min` Stage 5 calibration approval invalidations and full `macos-latest` unit reruns (`~108 min`
  across 3 PRs in the `#504–#536` wave).
- Cost: small stdlib-only update to `scripts/ci_bookkeeping_chain.py` + unit tests.

## Acceptance Criteria

- [x] `find_real_success(..., walk_cancelled=True)` walks past `in_progress`/`queued` runs and pre-matrix-expansion
      cancelled matrix jobs (`unit (${{ matrix.os }}...)`) when intermediate commits are strictly bookkeeping-only.
- [x] Hermetic tests in `apps/sandbox-executor/tests/test_ci_bookkeeping_chain.py` cover both failure modes and pass
      under `uv run pytest` and `uv run task lint` with self-explaining code.

## Resolution

- **Merged (`hac-walk-inprog-prematrix-v2`):**
  [PR #546](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/546) merged into `main` as
  `1bde662920e30631972f57598ad2d471b9d6eaab` at `2026-12-04T02:21:31Z` after completing all 5 stages cleanly
  (`antigravity-agent` / `gemini-4-neon`), updating `scripts/ci_bookkeeping_chain.py` and tests to walk past
  `in_progress`/`queued` runs and pre-matrix cancelled jobs when bookkeeping-only. Verified via
  `pr_readiness.py 546 --record` (`READY`, head `3b7a9ce22b05f67490ea868b14f3e30227c0c46b`, consensus `APPROVED` on
  `c329ad39`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796336152-hac-walk-inprog-prematrix-v2/P-1796336174-ANA-G4N_calibration.md`, Predicted EV `56.12` / Actual
  EV `66.94`, ΔEV `+10.82`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-walk-inprog-prematrix-v2`, local/remote `I-1796336152-hac-walk-inprog-prematrix-v2/*` branches, and state
  file pruned.
