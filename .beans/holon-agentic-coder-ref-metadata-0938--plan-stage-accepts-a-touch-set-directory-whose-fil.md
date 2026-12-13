---
# holon-agentic-coder-ref-metadata-0938
title: "Plan stage accepts a Touch Set directory whose files are all in intent.scope"
status: in-progress
type: bug
priority: high
created_at: 2026-12-10T23:36:16Z
updated_at: 2026-12-13T11:23:57Z
---

## Notes

Coherence flow coh-reexport-facades-t2 (bean 0922) halted twice in Stage 2 (CF-0210). The intent deletes the package
`src/holon_coherence/proxy/translation/` and lists its two files (`__init__.py`, `gemini_openai.py`) in `intent.scope`;
the planner wrote the directory `src/holon_coherence/proxy/translation/` in the plan's `## Touch Set`, and the
plan-stage check refused it: "lists ## Touch Set path(s) outside intent.scope without a recorded scope expansion". The
resume re-adopted the same plan branch and failed again in 12 s, so the flow had to be retired and re-cut. A directory
entry whose every tracked file (at the base commit) is in `intent.scope` names no file outside the scope.

HAC home: the plan-stage touch-set check (the check that compares the plan's `## Touch Set` with `intent.scope`).

- 2026-12-11T00:06:03Z: Intent drafted: todo/intent-0938-hac-plan-touch-set-dir.json (slug hac-plan-touch-set-dir, HAC,
  3 files: flow/stages/plan_scope_guard.py 331 -> 340, flow/stages/plan.py, tests/flow/stages/test_plan_scope_guard.py).
  A Touch Set directory entry ending in '/' passes when the base branch has files under it and all match scope or a
  recorded expansion; globs, slash-less names and empty directories still refused; Stage 3 expand_entry already expands
  it (pinned by test); resume re-adopts and re-checks (end-to-end test). Prototype
  todo/prototype-hac-plan-touch-set-dir.patch on HAC main 9b0af6de5: full suite 15102 passed, 10 skipped, 0 failed; lint
  exit 0. launch_readiness --bean 0938 exit 0, no Refused, no overlap. EV 40, P(clean) 0.88. Not launched.
- 2026-12-13T11:23:57Z: PR #799 CI-green, consensus APPROVED 3/3, READY-TO-MERGE comment posted; state OPEN awaiting
  maintainer merge

## Acceptance

- [ ] The plan-stage touch-set check accepts a `## Touch Set` directory entry when every file under it at the base
      commit is in `intent.scope`, and expands the entry to those files in the touch set used for Stage 3 admission and
      overlap checks.
- [ ] A directory entry with any file outside `intent.scope` (or with no files at the base commit and no scope entry
      under it) is still refused with the current message.
- [ ] Tests cover: a deleted package listed as a directory (accepted, expanded), a directory with one out-of-scope file
      (refused) and a file-only touch set (unchanged).
- [ ] A resume that adopts an existing plan branch re-runs the same check, so a plan that now passes is not re-refused.

## Resolution
