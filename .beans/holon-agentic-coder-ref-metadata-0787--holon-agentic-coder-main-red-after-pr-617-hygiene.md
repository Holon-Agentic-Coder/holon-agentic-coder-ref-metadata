---
# holon-agentic-coder-ref-metadata-0787
title:
  "holon-agentic-coder main red after PR #617: hygiene (ubuntu-latest), unit (macos-latest, shard 1 of 2), unit
  (ubuntu-latest)"
status: completed
type: bug
priority: critical
tags:
  - main-red
  - post-merge
created_at: 2026-12-06T23:12:55Z
updated_at: 2026-12-07T00:09:12Z
---

## Notes

Found by the post-pr-merge main CI check on `Holon-Agentic-Coder/holon-agentic-coder`.

- Merged head: `ca004c7bb8c6b8e99a3e110924402371626d53fd`
- Failing jobs: hygiene (ubuntu-latest), unit (macos-latest, shard 1 of 2), unit (ubuntu-latest)
- First red: PR #617 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/617)
- Sweep: #616, #617, #618, #619, #620
- Breaking commit: a2eae914b621b19e90cbf80d16986f7a95f2640b

Hold new flow launches on `Holon-Agentic-Coder/holon-agentic-coder` until this is fixed; fix it with a flow off current
`origin/main`.

- main_ci_check 2026-12-06T23:18:07Z: `Holon-Agentic-Coder/holon-agentic-coder` head
  `debd441fd08d4ff1c8d83ed4d3ea46d3deb4a6a5` red on hygiene (ubuntu-latest); main was already red before the sweep;
  sweep #621, #623, #624.
- 2026-12-06T23:27:30Z: Launched emergency repair flow hac-split-test-children (--repairs-base 0787) on
  antigravity-agent/gemini-4-neon off debd441f to split test_children.py (914L -> <800L) into test_children.py +
  test_children_repairs_base.py.
- 2026-12-07T00:00:29Z: PR #625 (hac-split-test-children, head c9c86c80) verified READY: splits test_children.py into
  test_children.py (660L) + test_children_repairs_base.py (274L); consensus APPROVED on 78fee527, Stage 5 calibrated
  (P-1796600004-ANA-G4N_calibration.md, EV pred 91.19 / actual 83.41, delta -7.78), 18/18 CI green (hygiene & unit
  passed), MERGEABLE/CLEAN, zero docstring/non-# why comment regressions; awaiting maintainer merge.

## Acceptance

- Split `apps/sandbox-executor/tests/flow/stages/test_children.py` (`914` lines) into cohesive pure-`pytest` modules
  strictly below the `900`-line test-module ceiling (prefer `< 800` lines each) with zero tests lost.
- `uv run python scripts/check_module_budgets.py` and
  `apps/sandbox-executor/tests/flow/test_module_budgets.py::test_the_live_configuration_passes_against_the_real_tree`
  pass on `origin/main`.
- Push-to-main CI on `Holon-Agentic-Coder/holon-agentic-coder` returns green (`hygiene (ubuntu-latest)`,
  `unit (macos-latest, shard 1 of 2)`, `unit (ubuntu-latest)`).

## Resolution

Delivered via [PR #625](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/625) and merged into `main`
(`ef28e34004218ef4470c32df162d64dd6d45dd07`):

- **Key Architectural Deliverables**: Split `apps/sandbox-executor/tests/flow/stages/test_children.py` (`914` lines)
  into cohesive pure-`pytest` modules strictly below the `900`-line test-module ceiling: `test_children.py` (`660L`) and
  `test_children_repairs_base.py` (`274L`).
- **Verification & Tests**:
  - `pr_readiness.py --record`:
    `READY: PR #625 (Holon-Agentic-Coder/holon-agentic-coder) — head c9c86c80 (gates: consensus=ok, calibration=ok, pipeline=ok)`
    (`APPROVED` on `78fee527`, 18/18 CI green including `hygiene (ubuntu-latest)`, `unit (macos-latest, shard 1 of 2)`,
    and `unit (ubuntu-latest)`).
  - `main_ci_check.py`: `MAIN GREEN: Holon-Agentic-Coder/holon-agentic-coder ef28e340`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`plans/I-1796599978-hac-split-test-children/P-1796600004-ANA-G4N_calibration.md`).
