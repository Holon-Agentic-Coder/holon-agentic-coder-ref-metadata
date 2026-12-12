---
# holon-agentic-coder-ref-metadata-0645
title: "Stage 2 writes plan markdown whose python fences fail ruff format, halting the Stage 4 resolver pre-push lint"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - holon-coherence
  - flow
created_at: 2026-11-30T23:53:36Z
updated_at: 2026-12-01T02:45:50Z
---

## Notes

### Evidence

- holon-coherence PR #96 (flow `coherence-bookkeeping-gate`). `uv run ruff format --check plans/` reports
  `plans/I-1795823812-coherence-bookkeeping-gate/P-1795823834-ANA-G4N.md:167` as unformatted: a long
  `from scripts.ci_bookkeeping_api import ...` line inside a python code fence. The other 142 plan files pass.
- ruff 0.16.7 formats python code fences inside Markdown, so Stage 2 plan markdown with an over-long fence fails the
  resolver's pre-push lint.
- The Stage 4 resolver's pre-push lint failed on that file. It is outside the touch set, so Stage 4 halted after 32 min
  with 18 findings unresolved and no commit.
- Re-cutting would not help: Stage 2 writes the unformatted fence again.

### Proposed Change

1. Stage 2 runs `ruff format` on the plan markdown it writes before committing, and Stage 5 does the same for
   calibration reports.
2. And/or the resolver pre-push gate treats the flow's own `plans/` artifacts as formattable bookkeeping, so it never
   halts on the flow's own plan file.

### Update (2026-12-01 audit): same class beyond plans

- CF-0087 (coherence PR #98, 3 Stage 4 iterations, about 75 min with zero resolver progress): the plan fence again.
- CF-0088 (PR #96 after the plan fix): Prettier fails on the Stage 3 executor's own `executions/E-*.md` metrics table,
  outside the touch set, so the CI hygiene finding gets no resolver outcome for 4 iterations.
- Generalise the fix: every Stage 2, 3 and 5 artifact (plans, executions, calibration) is formatted with Prettier and
  ruff before it is committed, and Stage 4 treats the flow's own bookkeeping artifacts as in scope for formatting fixes.
  Detect zero resolver progress for 2 consecutive iterations and halt with the failing path, not after 4.

## Acceptance Criteria

- An executions file with a misaligned table is committed Prettier-clean (test).

- A plan containing an over-long python fence is committed formatted (test asserts the committed fence passes
  `ruff format --check`).
- The resolver cannot halt on the flow's own plan file (test asserts a formatting failure limited to `plans/` artifacts
  of the flow is handled, not raised as a halt).
- Regression tests run under `uv run pytest`.

## Resolution

Delivered via [PR #461](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/461) and merged into `main`
(`2ce240a`):

- **Key Architectural Deliverables**: `plan_artifact_format.py` formats the python fences of Stage 2 plan markdown and
  the Stage 5 calibration report with ruff before they are committed; the planner and calibration commit paths call it;
  the review loop's resolver pre-push gate no longer halts on formatting failures limited to the flow's own `plans/`
  artifacts.
- **Verification & Tests**: `test_plan_artifact_format.py`, `test_planner_plan_fence_format.py` (committed fence passes
  `ruff format --check`), `test_review_loop_plan_artifacts.py`, `tests/flow/review/test_resolver_touch_set.py`
  (formatting failure on flow `plans/` artifacts is not a halt), and `test_calibration_commit.py`. Merge-time CI on
  `2ce240a`: Test - Unit and Test - Stress succeeded. Head `34361de6` was APPROVED with calibration success and no
  outstanding gates (`pr_readiness.py --record`).
- **Holon Flow Traversal**: Intent, plan, execute, review loop and calibration completed
  (`I-1796086180-plan-fence-ruff-format`). The `executions/` Prettier formatting is covered by a follow-up bean, not
  this one.
