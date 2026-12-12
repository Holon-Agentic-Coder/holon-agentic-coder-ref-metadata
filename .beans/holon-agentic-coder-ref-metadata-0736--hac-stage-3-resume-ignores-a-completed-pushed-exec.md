---
# holon-agentic-coder-ref-metadata-0736
title: "HAC: Stage 3 resume ignores a completed, pushed execution branch when the checkpoint still says execute"
status: completed
type: task
priority: normal
created_at: 2026-12-05T11:04:03Z
updated_at: 2026-12-07T03:37:04Z
---

## Notes

- 2026-12-05T13:21:38Z: Second case 2026-12-05 (bean 0722 flow hac-resolver-out-of-set-widen): the completed
  E-1796465614 branch was committed locally but never pushed, and the checkpoint's execution_branch was null although
  _record_execution_before_push had saved it before the push (a later checkpoint save restored the in-memory None).
  Worked around by restoring execution_branch in the checkpoint by hand; the resume then took the existing
  _republish_recorded_execution path (re-pushed, Stage 3 done in 59 s). Fix candidate: keep context.execution_branch set
  once recorded, or have _reusable_execution fall back to the newest local E branch carrying a success summary row.
- 2026-12-07T00:21:52Z: Launched HAC flow hac-s3-adopt-completed-exec (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main ef28e340; covers AC1 Stage 3 resume adoption of completed execution branches
  (container removal hang excluded to separate flow).
- 2026-12-07T01:20:12Z: Merged AC1 PR #629 (f8ac0a92, hac-s3-adopt-completed-exec): Stage 3 resume adopts completed
  local/origin execution branches; AC2 container-removal hang tracked on 0733. pr_readiness.py 629 --record: READY (head
  6bf0ee3e, consensus APPROVED on eb12f9fb, 18/18 CI SUCCESS, calibrate=success).

## Resolution

- **AC1 ([PR #629](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/629), merged into `main` as
  `f8ac0a92ee3602c2a525b06185cdfb640f8bbd66`, `hac-s3-adopt-completed-exec`):** Completed all 5 stages
  (`antigravity-agent` / `gemini-4-neon`), adding `_adopt_completed_execution` and completed-summary helpers in
  `flow/execution_recovery.py` and wiring fallback adoption into `ExecuteStage.salvage_partial` and
  `ExecuteStage.adopt_execution_branch` in `flow/stages/execute.py` so Stage 3 resume adopts completed local or
  origin-pushed execution branches instead of re-dispatching. Verified via `pr_readiness.py 629 --record` (`READY`, head
  `6bf0ee3ed0bfdad93d53c76016fb3031142e8d46`, consensus `APPROVED` on `eb12f9fb`, `18/18` CI `SUCCESS`, Stage 5
  calibration `calibrate=success` at
  `plans/I-1796602988-hac-s3-adopt-completed-exec/P-1796603017-ANA-G4N_calibration.md`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`; `uv run task test`: `13485 passed, 8 skipped, 0 failed`).
- **AC2 & AC3 ([PR #636](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/636), merged into `main` as
  `3f0f9ec6918fc52b3a3dde87c7f76c8422eb0246`, `hac-bounded-container-removal`, shared with bean `0733`):** Completed all
  5 stages (`antigravity-agent` / `gemini-4-neon`), adding polled `docker inspect` exit detection, bounded
  `REMOVAL_GRACE_SECONDS` client detach, and pending-removal handoff in `launcher/run_tracking.py` plus out-of-band
  removal and reaper sweeping in `flow/process_reaper.py`, covered by hermetic fake-docker tests in
  `tests/flow/test_process_reaper.py` and `tests/test_container_cleanup_logging.py`. Verified via
  `pr_readiness.py 636 --record` (`READY`, head `8c636ddc938301d316bf2ae399a85ed8f511c0f9`, consensus `APPROVED` on
  `51096704`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796608506-hac-bounded-container-removal/P-1796608538-ANA-G4N_calibration.md`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`; `uv run task test`: `13557 passed, 0 failed, 8 skipped`;
  `uv run task lint`: passed).

## Problem

Flow `hac-agy-ladder-known-models` (2026-12-05): the Stage 3 executor exited 0 at 10:42:48Z, and
`I-1796361162-.../P-1796361186-CLA-CO5.5/E-1796465133-CLA-CO5.5/_` was committed and pushed (`2826862b`). The
`docker run --rm` client then hung for ~18 min because the container stayed `Dead` in removal (every flow container on
the host was the same). The flow was stopped before the checkpoint recorded execute as completed. On `--checkpoint`
resume, Stage 3 logged "no failed execution branch carries partial work; starting from the plan tip" and re-ran the
whole executor, ignoring the complete pushed branch.

Separately, the executor's container commit included files outside the intent scope (`flow/lazy_exports.json`,
`flow/review/workspace.py`, `tests/flow/review/test_loop_modules.py`), which hand-fix the known main-red failure (also
being fixed by PR #597), and Stage 3 still reported `execute: ok` (see bean 0414).

## Proposed Change

On Stage 3 resume, detect an execution branch under the plan whose tip is a completed `execute:` commit with its
execution ledger row (local or on origin), and adopt it, so the flow goes straight to Stage 4 instead of re-running.
Beans 0733/0734 own the Docker hang; this bean is only about the resume. Also bound the wait on the `docker run` client
after the container has exited (for example, `docker wait` plus a timeout), so a slow `--rm` removal cannot hold a
finished stage.

## Acceptance Criteria

- [x] A resume after a finished-but-unrecorded Stage 3 adopts the completed execution branch and does not re-dispatch
      the executor.
- [x] A container that has exited while its removal hangs does not block the stage for more than a bounded time.
- [x] Hermetic tests cover both; `uv run pytest` and `uv run task lint` pass.
