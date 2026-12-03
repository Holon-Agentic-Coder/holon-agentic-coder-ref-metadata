---
# holon-agentic-coder-ref-metadata-0678
title: "HAC: annotate final 15 untyped functions in sandbox_executor/src to reach 100.0% return typing"
status: in-progress
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - typing
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-03T11:39:43Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 4 (`return_typed_pct`) sits at `99.6%` (`3,862 / 3,877`), missing explicit
return-type annotations on `15` functions across `agent_runner.py` (8 `__init__` methods), `cli/logging.py:stream`,
`entrypoint/intent_creator.py:main`, `entrypoint/planner.py` (`get_file_structure`, `parse_metrics`, `main`),
`flow/child_progress.py:reconcile_with_origin`, and `local_llm.py:redirect_request`.

## Proposed Change

Add explicit return-type annotations to all `15` functions in `apps/sandbox-executor/src/` (sequenced clear of
`entrypoint/planner.py` while Bean `0656` is active/parked) so `return_typed_pct` reaches `100.0%` via Holon flow.

## Acceptance Criteria

- [ ] All `15` currently untyped functions in `apps/sandbox-executor/src/` carry explicit return-type annotations
      (`return_typed_pct == 100.0%` in `ecosystem_audit.py`).
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`).
- Source: `/ecosystem-audit` Aspect 4 gap (`7.5 / 10 -> 9.5+ / 10`).

## Resolution

- **Slice 1 launched (`hac-annotate-untyped-non-planner`, Slot 8):**
  `todo/intent-0678-hac-annotate-untyped-non-planner.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0678.json`) targeting `apps/holon-agentic-coder/flow-hac-annotate-untyped-non-planner` to
  annotate the 12 non-planner untyped functions across `agent_runner.py`, `cli/logging.py`,
  `entrypoint/intent_creator.py`, `flow/child_progress.py`, and `local_llm.py` (`holon intent-check` = 0 missing, 0
  warnings; `coverage_refusal = None`; 0 overlap across all 8 slots). `entrypoint/planner.py` (3 functions) stays
  deferred behind `0656`.
