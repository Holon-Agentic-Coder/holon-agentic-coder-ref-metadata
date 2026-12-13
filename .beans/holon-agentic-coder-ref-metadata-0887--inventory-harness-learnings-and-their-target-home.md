---
# holon-agentic-coder-ref-metadata-0887
title: "Inventory harness learnings and their target home in holon-agentic-coder"
status: todo
type: task
priority: normal
created_at: 2026-12-10T00:15:52Z
updated_at: 2026-12-13T13:41:56Z
---

## Notes

- 2026-12-10T00:34:14Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): harness
  coordinator ledger has 183 rows with a 94% category repeat rate (intent-scope 60, brief 39, overlap-scheduling 26,
  readiness-check 24, resume-checkpoint 13). Harness code audited for the first time: beans 0889-0895 each name their
  HAC home. Biggest port candidate: run_holon_flow.py preflight steps (runner-image, base-ci, coverage refusal) into
  apps/sandbox-executor/src/sandbox_executor/flow/ and launcher/, which also removes harness CC 66 and a 1,466-line
  file.
- 2026-12-10T02:27:25Z: Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md): the four
  ledger rows written since the HAC-home rule (CF-0182 to CF-0185) carry no HAC-home field (keys: id, created_at,
  session_date, category, failure, my_part, cost, rule, refs), so acceptance item 3's check is needed now. Suggested
  homes: CF-0183 launcher/ preflight (fixed in harness by bean 0896), CF-0184 sandbox_executor
  entrypoint/partial_resume.py (bean 0897), CF-0185 sandbox_executor flow/ local test runner (bean 0898).
- 2026-12-10T04:12:25Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): CF-0186 to
  CF-0192 (7 rows) again name no HAC home. Proposed homes: CF-0186, 0188, 0189 and 0191 go to launcher/ detached
  supervision (bean 0605); CF-0187 to launcher/ admission (bean 0886); CF-0190 to holon status and a merge watcher (bean
  0791); CF-0192 to Stage 1 scope derivation (bean 0648).
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z: coordinator failure rows CF-0209..CF-0218 reviewed; new harness bean
  0943 (slot_keeper cross-repo overlap and fulfilled/own-PR guard, HAC home launcher/admission + holon status) plus HAC
  engine beans 0944 and 0945 logged. Harness run_holon_flow.py remains 1,431 LOC with CC=69, nesting=5, noqa=92 (0894).

## Acceptance

- [ ] An inventory lists every harness learning (coordinator-failure ledger rules, invariants and their checks, brief
      rules, readiness and coverage gates, `.agents/` knowledge) with its target home in holon-agentic-coder.
- [ ] The inventory orders the learnings into a port plan with a first slice that can be a flow.
- [ ] A check fails when a new ledger rule or harness finding names no HAC home, and the port-harness-learnings-into-hac
      entry in .agents/invariants.yml becomes enforced.

## Resolution
