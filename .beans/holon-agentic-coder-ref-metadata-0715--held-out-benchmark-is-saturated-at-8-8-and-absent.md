---
# holon-agentic-coder-ref-metadata-0715
title: "Held-out benchmark is saturated at 8/8 and absent for coherence; grow it so gains are visible"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-05T14:48:57Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`): HAC `held_out_benchmark` is now
MEASURED (bean 0683) but `pass_at_1 = 1.0` on only **8/8** tasks; a saturated 8-task set cannot show a capability gain
or a small regression (Goodhart risk). Coherence reports `NOT_MEASURED` because the script looks only for a
`sandbox_executor.benchmark` entrypoint.

Harness slice (2026-12-04T08:41:34Z): `ecosystem_audit.py` now resolves a per-repo benchmark entrypoint (discovered at
`[apps/*/]src/<pkg>/benchmark/__main__.py` in a pyproject project, or `--benchmark-entrypoint NAME=PROJECT:MODULE`);
none or ambiguous is `NOT_MEASURED` with the reason (coherence: no entrypoint yet). Each report has a `Held-out pass@1`
row and, with `--out-dir`/`--history-dir`, a `Held-out pass@1 per Audit` plot over earlier reports;
`held_out_history.py <dir>` exports CSV. Benchmark growth (42 tasks) is HAC PR #594.

Verified 2026-12-05T10:04:38Z on HAC origin/main 9935ff1 (PR #594 merged 2026-12-05T10:00:20Z): 42 tasks (40 regression,
2 open-defect), 3 tiers, 5 domains, import-isolation test present, but `pass_at_1 = 0.952381` (40/42), above the 0.9
acceptance bar. Follow-up flow `hac-heldout-open-defects` adds further real open-defect tasks so pass@1 sits below 0.9.

parked 2026-12-05T11:06:02Z: blocked by HAC PR #597 (main-red fix) on tests/flow/review/test_loop_modules.py. Stage 3
executor (E-1796465669-CLA-CO5.5, pushed) also patched the main-red files; the auto re-plan P-1796468547 widened the
touch set to them and admission refused. Resume when #597 merges: re-cut fresh from origin/main with
`todo/intent-0715-hac-heldout-open-defects.json` (now names the red files as do-not-touch), not `--checkpoint` (its plan
holds the red files). Probe evidence for the 7 defects: `todo/probes-0715/`. CF-0125.

- 2026-12-05T13:24:30Z: relaunched fresh (re-cut) from HAC origin/main d2c8d6a after #597/#598 merged,
  claude-agent/claude-opus-5-5; intent now names the repaired main files as do-not-edit; old checkpoint backed up under
  todo/backup-0715/, old I-1796465368 branches kept as audit evidence. Overlap check vs #599-#602 and local flows
  0702/0697/0717: none. Defects 1-7 re-probed on d2c8d6a: still reproduce.
- 2026-12-05T14:36:14Z: PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/606 approved 3/3 at review
  iteration 3 and calibrated (EV predicted 42.34, actual 53.25; report in PR diff); MERGEABLE/CLEAN, all CI green.
  Held-out set 49 tasks, pass_at_1 = 0.816327 (40/49); all 7 candidate defects reproduced, none dropped. Diff touches
  only benchmark modules + test_held_out_suite_tasks.py, none of the former main-red files. Nits: iter1 R2-F1/R3-F1
  rejected with reason; iter2 R1-F1/R2-F1 applied, R3-F1 rejected. Awaiting maintainer merge.

## Acceptance

- The HAC held-out set grows to at least 30 tasks with a spread of difficulty so pass@1 sits below 0.9, drawn from real
  merged history (no synthetic data), and its tasks are never shown to the planner.
- `ecosystem_audit.py` reads a per-repo benchmark entrypoint (configurable, not hard-coded to `sandbox_executor`) so
  coherence gets a held-out measure or an explicit reason.
- The report plots pass@1 per audit.

## Resolution

## Resolution (merged)

Delivered via [PR #606](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/606), merged into `main`
(`1cec6ac`) on 2026-12-05 in the #599-#607 sweep.

- **Deliverables**: Held-out set grows to 49 tasks, pass_at_1 = 0.816327 (below 0.9), from real open defects; per-repo
  benchmark entrypoint and pass@1-per-audit plot landed in the harness slice. All three acceptance items met.
- **Verification**: consensus approval and Stage 5 calibration recorded in the notes above; batch readiness for the
  sweep recorded (harness e48ccd1).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
