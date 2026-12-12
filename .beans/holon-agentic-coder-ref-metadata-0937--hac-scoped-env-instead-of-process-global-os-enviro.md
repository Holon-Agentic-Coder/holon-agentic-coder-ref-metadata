---
# holon-agentic-coder-ref-metadata-0937
title: "HAC: scoped env instead of process-global os.environ writes, and remove _support_legacy_repo_dir"
status: todo
type: task
priority: normal
tags:
  - holon-agentic-coder
  - clean-code
created_at: 2026-12-10T23:20:00Z
updated_at: 2026-12-10T23:20:00Z
---

## Notes

Split out of bean `0533` when it closed: these were Proposed Change items of 0533 that were never in its Acceptance
section and are still on HAC `origin/main` `ef7281bb0`.

- Process-global `os.environ` writes: `agent_runner.py:362` (`HOLON_AGENT_KEY`) and `flow/stages/plan_support.py:79-97`
  (`ENV_REPLAN_FEEDBACK_FILE`, `ENV_REPLAN_FEEDBACK`, restore of the previous value). `module_budget_guard.py:47`
  restores `ALLOW_MODULE_BUDGET_CHANGE_ENV` the same way.
- Dead legacy shim: `_support_legacy_repo_dir` in `flow/context.py:107-119`, still exported through
  `flow/lazy_exports.json:203` and `flow_export_map.py:24`.

HAC home: `apps/sandbox-executor/src/sandbox_executor` (the modules above).

## Acceptance

- No module under `sandbox_executor` assigns to `os.environ`; each consumer gets a scoped `env` mapping instead, with a
  test that fails on a new assignment.
- `_support_legacy_repo_dir` and its export entries are gone, and every caller uses the current field name.

## Resolution
