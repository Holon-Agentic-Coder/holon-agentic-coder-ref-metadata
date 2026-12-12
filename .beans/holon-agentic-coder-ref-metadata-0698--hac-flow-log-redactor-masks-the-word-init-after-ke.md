---
# holon-agentic-coder-ref-metadata-0698
title: "HAC: flow log redactor masks the word init after key: in intent goal text (false-positive secret redaction)"
status: completed
type: task
priority: normal
created_at: 2026-12-04T03:13:17Z
updated_at: 2026-12-06T23:13:56Z
---

## Notes

- 2026-12-06T21:38:05Z: Launched flow hac-fix-log-redactor-init (antigravity-agent/gemini-4-neon, --no-wait-on-overlap);
  launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T22:16:11Z: PR #619 ready for maintainer merge: head 9468e286, consensus APPROVED on ce980223, Stage 5
  calibrated (P-1796593172-ANA-G4N_calibration.md, EV predicted 51.63, actual 49.62, delta -2.01), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions.

## Resolution

Delivered via [PR #619](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/619) and merged into `main`
(`b0e03ce6`, `2026-12-06T23:05:09Z`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**: `READY` — head `9468e286`, `APPROVED` on `ce980223`, Stage 5
  calibrated (`plans/I-1796593142-hac-fix-log-redactor-init/P-1796593172-ANA-G4N_calibration.md`), `18/18` CI checks
  passed (`consensus=ok, calibration=ok, pipeline=ok`).
- **Key Architectural Deliverables**: Narrowed the log redaction pattern in
  `apps/sandbox-executor/src/sandbox_executor/redaction.py` so quoted ordinary words after `key:` in prose are not
  masked as secret values while real secret assignments stay redacted.
- **Verification & Tests**: Added hermetic tests in `apps/sandbox-executor/tests/test_redaction.py`; all `18/18` PR CI
  jobs green.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`I-1796593142-hac-fix-log-redactor-init`, `P-1796593172-ANA-G4N`, `E-1796593487-ANA-G4N`).

## Notes

### Evidence

- Flow `hac-antigravity-token-usage` Stage 1 log (`todo/flow-hac-antigravity-token-usage.log`, the echoed Goal): the
  intent text `an 'event' key: 'init', 'step_update'` printed as `an 'event' key: '*******', 'step_update'`. The
  committed intents ledger row keeps `'init'`, so only the host log display is affected.

### Proposed Change

Narrow the log redaction pattern so a quoted ordinary word after `key:` in prose is not treated as a secret value, with
a hermetic test.

## Acceptance Criteria

- [ ] Intent goal text `'event' key: 'init'` is echoed unredacted while real secret assignments stay masked; tests pass.
