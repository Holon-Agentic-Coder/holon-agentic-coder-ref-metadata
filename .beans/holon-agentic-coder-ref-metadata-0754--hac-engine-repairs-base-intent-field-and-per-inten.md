---
# holon-agentic-coder-ref-metadata-0754
title: "HAC engine: repairs_base intent field and per-intent base-CI gate for child intents"
status: in-progress
type: feature
priority: high
tags:
  - self-improvement
  - holon-agentic-coder
created_at: 2026-12-05T12:32:52Z
updated_at: 2026-12-05T14:00:42Z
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

## Acceptance

- [ ] The intent schema accepts an optional boolean `repairs_base` (default false) and rejects non-boolean values.
- [ ] Before Stage 2 and Stage 3, every intent (top-level and child) checks CI of its own base branch; red or pending
      past the deadline refuses, naming the branch, head sha and failing jobs; unreadable CI fails closed.
- [ ] A red parent plan branch holds all sibling children except those with `repairs_base: true`.
- [ ] Children of a repair intent inherit `repairs_base: true`.
- [ ] `repairs_base` carries no bean id or harness path; the ledger row holds only the boolean.
- [ ] Tests fail before and pass after: red/green/pending/unreadable base for a top-level intent and for a child on a
      parent plan branch, sibling hold, repair exemption, inheritance.
- [ ] The harness `run_holon_flow.py` sets `repairs_base: true` in the intent when `--repairs-base` is given, once the
      engine accepts the field.

## Resolution
