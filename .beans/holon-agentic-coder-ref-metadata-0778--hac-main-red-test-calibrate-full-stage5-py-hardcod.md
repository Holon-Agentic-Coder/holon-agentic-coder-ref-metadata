---
# holon-agentic-coder-ref-metadata-0778
title: "HAC main red: test_calibrate_full_stage5.py hardcoded 2026-11-22 timestamp exceeds 14-day TTL"
status: completed
type: bug
priority: critical
tags:
  - holon-agentic-coder
  - ci
  - main-red
created_at: 2026-12-06T13:43:05Z
updated_at: 2026-12-06T20:21:33Z
---

## Notes

- Scheduled HAC `main` (`aac09d5f9`) CI runs `47648066097` (`Test - Unit`: `unit (ubuntu-latest)`,
  `unit (macos-latest, shard 1 of 2)`) and `47650199338` (`Test - Stress`: `Workspace survival (ubuntu-latest)`) failed
  on 2026-12-06 on
  `apps/sandbox-executor/tests/test_calibrate_full_stage5.py::test_json_output_is_one_document_with_the_stage5_outcome`
  (`rows_appended: 2` instead of `1`) because `_seed_rows()` hardcodes `"created_at": "2026-11-22T10:00:00+00:00"`,
  which aged past `stage5.py`'s `max_age_days=14` reconciliation TTL on 2026-12-06T10:00:00Z and began emitting an extra
  `ttl_expiration` row.
- 2026-12-06T13:43:50Z: intent-check: 0 missing companions; 8 advisory proposed companions (imported production modules
  calibration/run.py, cli/commands/calibrate.py, flow/stage5.py, flow/stage5_ledger.py, flow/stages/calibrate.py,
  knowledge/index.py, ledger/**init**.py, ref_names.py) excluded because this fix only replaces the hardcoded 2026-11-22
  timestamp inside test_calibrate_full_stage5.py.
- 2026-12-06T20:18:17Z: READY: HAC PR #613 (hac-fix-stage5-test-ttl-date, head 871b648f): 5/5 stages complete on
  antigravity-agent/gemini-4-neon; Consensus APPROVED (205fe2eb); Stage 5 calibrate=success (EV predicted 72.35, actual
  78.06, delta +5.71, P-1796564739-ANA-G4N_calibration.md in diff); 18/18 CI SUCCESS; MERGEABLE/CLEAN. Awaiting human
  maintainer merge to restore green HAC main and unblock the 5 parked HAC flows.

## Acceptance

- `_seed_rows()` in `apps/sandbox-executor/tests/test_calibrate_full_stage5.py` computes timestamps relative to current
  UTC time (within the 14-day reconciliation window) instead of hardcoding `2026-11-22`.
- `apps/sandbox-executor/tests/test_calibrate_full_stage5.py` passes `uv run pytest` deterministically regardless of
  wall-clock date and keeps `test_json_output_is_one_document_with_the_stage5_outcome` asserting `rows_appended == 1`.
- No docstrings or non-`# why:` explanatory comments remain in
  `apps/sandbox-executor/tests/test_calibrate_full_stage5.py` so the file stays compliant with
  `Test - Self-Doc Behavior` and `Test - Hygiene`.

## Resolution

Delivered via [PR #613](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/613) and merged into `main`
(`f0381695` / `f03816951f16814d3735ef3ef876b21b1b998dd0`):

- **Readiness & CI Summary (`pr_readiness.py --record`)**: Head `871b648fcea5d27e7d4c689223f9ddcc07e25f42`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`, `APPROVED` on `205fe2eb`, calibration
  `plans/I-1796564715-hac-fix-stage5-test-ttl-date/P-1796564739-ANA-G4N_calibration.md`, 18/18 PR CI checks `SUCCESS`,
  and post-merge `main_ci_check.py`: `MAIN GREEN` on `f0381695`.
- **Key Architectural Deliverables**: Updated `_seed_rows()` in
  `apps/sandbox-executor/tests/test_calibrate_full_stage5.py` to compute `created_at` timestamps relative to
  `datetime.now(UTC).replace(microsecond=0)` (`now - timedelta(hours=1)` and `now - timedelta(minutes=55)`) within the
  14-day Stage 5 reconciliation TTL window instead of hardcoding `2026-11-22`, and removed the module docstring for
  self-explaining code compliance.
- **Verification & Tests**: `uv run pytest apps/sandbox-executor/tests/test_calibrate_full_stage5.py`
  (`15 passed, 0 failed`), `uv run task test` (`13178 passed, 8 skipped, 0 failed`), and `uv run task lint`
  (`uv lock --check`, `ruff check .`, `ruff format --check .`, `check_module_budgets.py`, `check_self_explaining.py`,
  `check_shallow_wrappers.py`, and `mypy` across 442 source files exited `0`).
- **Holon Flow Traversal**: All 5 stages completed cleanly (`I-1796564715-hac-fix-stage5-test-ttl-date/_` -> Plan
  `P-1796564739-ANA-G4N` -> Execute `E-1796564962-ANA-G4N` -> Review Loop `APPROVED` on `205fe2eb` -> Calibration
  `calibrate=success`, `P-1796564739-ANA-G4N_calibration.md`).
