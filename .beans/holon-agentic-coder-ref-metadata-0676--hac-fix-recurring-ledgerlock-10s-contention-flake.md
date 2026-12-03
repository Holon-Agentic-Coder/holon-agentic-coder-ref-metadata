---
# holon-agentic-coder-ref-metadata-0676
title: "HAC: fix recurring LedgerLock 10s contention flake in test_concurrent_process_appends_do_not_interleave"
status: in-progress
type: bug
priority: high
created_at: 2026-12-03T07:22:52Z
updated_at: 2026-12-03T11:39:42Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@2278e5d1e` / `PR #494`)

- Even after Bean `0667` (`PR #489`, `0c4f9a68d`) switched `test_concurrent_process_appends_do_not_interleave` to
  file-backed payloads (`payload_paths`) and added `LedgerLock` progress backoff resets, **`PR #494`**
  (`I-1796266274-hac-review-loop-verdict-core`, cut directly from `0c4f9a68d`) STILL failed Stage 3 `uv run task test`
  on `apps/sandbox-executor/tests/test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` at
  `2026-12-03T03:32:59.866277Z` (`ACT-1796268779-37b1657b`, `classification=flaky`), inflating Stage 3
  `last_step -> execute` to `7.83 min`.
- Root cause: `apps/sandbox-executor/tests/test_ledger_lock.py` spawns 8 child Python processes each performing 50
  `append_action_record` calls (`400` total `os.fsync()` cycles) using `LedgerLock`'s default `timeout=10.0`
  (`apps/sandbox-executor/src/sandbox_executor/ledger/lock.py:45`). Under concurrent multi-container `pytest -n auto`
  CPU/I/O load, one child worker can still stall `>10.0s` waiting for 400 fsyncs and raise `TimeoutError`.

### Proposed Change

1. Allow passing an explicit lock timeout or increase contention headroom in
   `apps/sandbox-executor/tests/test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` (and/or tune the
   multi-process stress batch size while keeping real 8-process `flock` mutual exclusion and production
   `LedgerLock(timeout=10.0)` `TimeoutError` semantics intact).
2. Verify zero flakes across repeated concurrent `uv run pytest -n auto` stress runs.

### Expected Gain & Cost

- Eliminates the remaining `~3–5 min` Stage 3 pre-push retry churn from
  `test_concurrent_process_appends_do_not_interleave` under concurrent Stage 3 flows (Aspects 7 & 12).
- Cost: small, isolated to `apps/sandbox-executor/tests/test_ledger_lock.py` (and optional `timeout` parameter plumbing
  in `ledger/` if needed), delivered via Holon flow.

## Acceptance Criteria

- [ ] `apps/sandbox-executor/tests/test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` passes
      deterministically under multi-worker `pytest -n auto` and concurrent host load without weakening 8-process `flock`
      or production `LedgerLock` `TimeoutError` assertions.
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Launched (`hac-fix-ledger-lock-flake`, Slot 5):** `todo/intent-0676-hac-fix-ledger-lock-flake.json`
  (`antigravity-agent` / `gemini-4-neon`, `todo/intent-coverage-0676.json`) targeting
  `apps/holon-agentic-coder/flow-hac-fix-ledger-lock-flake`. Scope: `ledger/rows.py` + `tests/test_ledger_lock.py`
  (`holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across all 8 slots).
