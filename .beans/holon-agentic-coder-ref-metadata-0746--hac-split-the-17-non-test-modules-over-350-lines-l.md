---
# holon-agentic-coder-ref-metadata-0746
title: "HAC: split the 17 non-test modules over 350 lines (local_llm 858, review_ensemble 828, turns 805 first)"
status: todo
type: task
priority: normal
tags:
  - self-improvement
  - hac
  - modularity
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T14:38:10Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

HAC@9935ff189: **17** non-test modules over 350 lines (14 over 400) against a default budget of 350; largest
`local_llm.py` 858, `review_ensemble.py` 828, `turns.py` 805, `agent_runner.py` 662, `scaffold.py` 651, `git_flow.py`
620, `entrypoint/review_loop.py` 615, `review_report.py` 613, `e2e_harness.py` 500, `preflight.py` 496. No open bean
covers them (0684 completed; 0719 is coherence). Modularity stays at 8.5.

### Proposed change

Split by responsibility, one module per flow, verbatim moves plus imports, as the coherence splits #116, #119, #122,
#124 did (each 11 to 14 min, first-pass approval). Each split prunes its own override in the same PR (see 0537).

- 2026-12-05T14:38:10Z: Blocked on maintainer (CF-0137 check, driver 2026-12-05): the acceptance item 'stale overrides
  removed with each split' needs edits to holon-config/hygiene/module_budgets.json, which is frozen
  (scripts/module_budget_freeze.py fails any change without the intent module_budget_change field or the maintainer-only
  module-budget-change label) and no standing maintainer approval for shrink-only override edits in split flows is
  recorded (see 0537 evidence). No flow launched. Unblock options: (a) maintainer grants standing shrink-only approval
  for split flows, or (b) re-scope acceptance so splits leave overrides and 0537 prunes them. Slice ready once
  unblocked: local_llm.py, turns.py, git_flow.py, review_report.py are in no open HAC PR (#592, #599-#608) and no local
  flow touch set.

## Acceptance

- No HAC non-test module over 350 lines; no override raised; stale overrides removed with each split.

## Gain and cost

Moves HAC Modularity towards 9.5. About ten small flows; touch sets are disjoint so several can run at once.

## Resolution
