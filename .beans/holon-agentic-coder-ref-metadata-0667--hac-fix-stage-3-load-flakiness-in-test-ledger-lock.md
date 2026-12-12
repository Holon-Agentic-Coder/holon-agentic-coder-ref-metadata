---
# holon-agentic-coder-ref-metadata-0667
title: "HAC: fix Stage 3 load flakiness in test_ledger_lock.py and test_process_reaper.py"
status: completed
type: bug
priority: high
created_at: 2026-12-03T01:12:15Z
updated_at: 2026-12-03T02:47:48Z
---

## Notes

- Launched `holon flow` with `todo/intent-0667-hac-fix-stage3-test-flakiness.json` (`antigravity-agent` /
  `gemini-4-neon`) targeting `apps/holon-agentic-coder/flow-hac-fix-stage3-test-flakiness`.

### Evidence (2026-12-03 fifth-merge audit, `HAC #475`, `#477`, `#478`, `#479`, `#480`)

- Across all **`5/5`** flows in the `2026-12-02T23:26Z–2026-12-03T01:00Z` batch, Stage 3 `uv run task test` failed on
  `apps/sandbox-executor/tests/test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` (`15+` recorded
  `test_run` `test_failure` rows in `holon-knowledge/ledger/pending/executions/*.jsonl`):
  - `HAC #475` (`hac-model-scoped-cooldown`): failed `3` times (`23:34:59Z`, `23:35:06Z`, `23:35:11Z`) + `1` failure in
    `apps/sandbox-executor/tests/flow/test_process_reaper.py::test_a_halted_run_leaves_no_child_and_stops_its_container`
    (`23:40:08Z`); `command_execution -> execute` commit took `8.60 min`.
  - `HAC #477` (`hac-split-test-local-llm`): failed `4` times (`23:40:29Z`, `23:40:36Z`, `23:40:42Z`, `23:46:28Z`);
    `command_execution -> execute` commit took `11.04 min`.
  - `HAC #478` (`hac-ubuntu-bookkeeping-gate`): `executions/E-1796254438-CLA-CO5.5.md` recorded `11364 passed, 1 failed`
    on `test_concurrent_process_appends_do_not_interleave` in `uv run task test`, then `15 passed` standalone.
  - `HAC #479` (`hac-restore-why-src-batch3`): failed `4` times (`23:40:27Z`, `23:40:34Z`, `23:40:40Z`, `23:46:28Z`);
    `command_execution -> execute` commit took `11.15 min`.
  - `HAC #480` (`hac-skip-post-no-ci-wait`): failed `3` times (`23:46:34Z`, `23:46:39Z`, `23:46:45Z`);
    `command_execution -> execute` commit took `8.61 min`.
- `test_a_halted_run_leaves_no_child_and_stops_its_container` (`test_process_reaper.py`) also flaked once in CI
  `Test - Stress` on `ff77b3bf` (`#473`) before passing on `c176d4a3a` (`#474`).
- Root cause: `test_concurrent_process_appends_do_not_interleave` spawns `8` fresh Python subprocesses under an xdist
  worker while up to `8` concurrent Stage 3 containers run full pytest suites on one host, hitting `LedgerLock`
  contention/timeouts (`15s` / `60s`), and `test_process_reaper.py` uses a `15s` teardown polling deadline sensitive to
  host CPU load.

### Proposed Change

1. Diagnose and fix the load sensitivity in `apps/sandbox-executor/tests/test_ledger_lock.py` (and `LedgerLock` retry
   jitter/timeout defaults if lock starvation occurs under heavy process contention) and `test_process_reaper.py`
   teardown/polling without weakening concurrency or orphan-reaping assertions.
2. Add or verify a stress test under parallel xdist load (`uv run pytest -n auto`).

### Expected Gain & Cost

- Eliminates ~`3–8 min` of Stage 3 pre-push full-suite retry churn per flow across concurrent batches (`5/5` flows
  affected) and removes CI `Test - Stress` flake risk.
- Cost: small, isolated to two test modules (and `LedgerLock` backoff if warranted), delivered via Holon flow.

## Acceptance Criteria

- [x] `apps/sandbox-executor/tests/test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` and
      `apps/sandbox-executor/tests/flow/test_process_reaper.py::test_a_halted_run_leaves_no_child_and_stops_its_container`
      pass deterministically under multi-worker xdist load (`uv run pytest -n auto` / `uv run task test`) without
      skipping or relaxing assertions.
- [x] All affected unit and stress tests pass under `uv run pytest` and `uv run task lint` with self-explaining code (no
      docstrings or prose comments except `# why:`).

## Resolution

- Merged
  [Holon-Agentic-Coder/holon-agentic-coder#489](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/489)
  (`0c4f9a68d2ec7428ee2dc1949648c050f3c46c53`, `2026-12-03T02:40:54Z`; `pr_readiness.py 489 --record` = `READY`,
  consensus `APPROVED` on `32c86adb`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796262633-hac-fix-stage3-test-flakiness/P-1796262670-ANA-G4N_calibration.md`).
- Fixed parallel xdist load flakiness in `ledger/lock.py`, `tests/test_ledger_lock.py`, and
  `tests/flow/test_process_reaper.py`; pruned worktree `flow-hac-fix-stage3-test-flakiness`.
