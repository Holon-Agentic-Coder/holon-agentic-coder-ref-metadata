---
# holon-agentic-coder-ref-metadata-0900
title: "Harness: launch_readiness skips overlap checks for source files under any ledger/ directory"
status: todo
type: task
priority: normal
created_at: 2026-12-10T02:48:34Z
updated_at: 2026-12-10T02:48:42Z
---

## Notes

.agents/scripts/launch_readiness.py generated() returns True for any path containing "ledger/", so HAC source modules
such as apps/sandbox-executor/src/sandbox_executor/ledger/*.py are dropped from every intent's overlap check. Found
while drafting the 0713 wave 1 slice hac-shallow-w1-ledger-planner: its 17-file scope was reported as "No overlap ...
for 10 file(s)". The rule meant for generated ledger rows (holon-knowledge/ledger/...) and plans/ or executions/
silently exempts source code.

## Acceptance

- generated() exempts only generated ledger artefacts (holon-knowledge/ledger/ rows and pending fragments, plans/,
  executions/), not source or test modules whose path happens to contain ledger/.
- A regression test feeds apps/sandbox-executor/src/sandbox_executor/ledger/route.py and tests/test_ledger_route.py and
  expects both kept for the overlap check.

## Resolution
