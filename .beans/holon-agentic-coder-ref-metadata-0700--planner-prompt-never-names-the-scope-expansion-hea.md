---
# holon-agentic-coder-ref-metadata-0700
title: "Planner prompt never names the Scope Expansion heading, so a justified extra touch-set file fails Stage 2"
status: completed
type: task
priority: normal
created_at: 2026-12-04T03:21:08Z
updated_at: 2026-12-05T10:06:01Z
---

## Notes

## Resolution

Delivered via [HAC PR #586](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/586) (`e9b9d37155`), merged
2026-12-05: planner and Stage 3 re-plan prompts name the `## Scope Expansion` heading the Stage 2 guard accepts, with a
test tying prompt text to the guard. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus,
calibration and CI gates ok).

## Problem

Flow `hac-batch-stage4-pushes` (2026-12-04, claude-opus-5-5): the planner correctly found that `flow/review/cli.py`
(standalone `holon review`) also calls `run_review_loop` and needed a one-call change, and wrote a "recorded scope note"
in its step text, but did not use the `## Scope Expansion` heading (or a `scope_expansion` key) that
`flow/stages/plan_scope_guard.py` accepts. Stage 2 failed after 4 min with "lists ## Touch Set path(s) outside
intent.scope without a recorded scope expansion". Only `plan_scope_guard.py` and its test mention the heading; no
planner prompt does. A `--checkpoint` resume cannot pick up a corrected intent file either (checkpoint `intent_data`
wins), so the only recovery is a re-cut.

## Acceptance Criteria

- [ ] The planner prompt names the exact `## Scope Expansion` heading format the guard accepts, with a hermetic test
      tying the prompt text to `plan_scope_guard`'s regex.
- [ ] A resume with an updated intent file either refreshes `intent_data.scope` or says plainly that it ignores the
      file.
