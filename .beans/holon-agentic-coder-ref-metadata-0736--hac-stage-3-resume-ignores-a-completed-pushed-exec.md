---
# holon-agentic-coder-ref-metadata-0736
title: "HAC: Stage 3 resume ignores a completed, pushed execution branch when the checkpoint still says execute"
status: todo
type: task
priority: normal
created_at: 2026-12-05T11:04:03Z
updated_at: 2026-12-05T13:21:38Z
---

## Notes

- 2026-12-05T13:21:38Z: Second case 2026-12-05 (bean 0722 flow hac-resolver-out-of-set-widen): the completed
  E-1796465614 branch was committed locally but never pushed, and the checkpoint's execution_branch was null although
  _record_execution_before_push had saved it before the push (a later checkpoint save restored the in-memory None).
  Worked around by restoring execution_branch in the checkpoint by hand; the resume then took the existing
  _republish_recorded_execution path (re-pushed, Stage 3 done in 59 s). Fix candidate: keep context.execution_branch set
  once recorded, or have _reusable_execution fall back to the newest local E branch carrying a success summary row.

## Resolution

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

- [ ] A resume after a finished-but-unrecorded Stage 3 adopts the completed execution branch and does not re-dispatch
      the executor.
- [ ] A container that has exited while its removal hangs does not block the stage for more than a bounded time.
- [ ] Hermetic tests cover both; `uv run pytest` and `uv run task lint` pass.
