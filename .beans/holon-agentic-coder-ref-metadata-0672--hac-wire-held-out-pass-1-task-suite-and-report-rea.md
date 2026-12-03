---
# holon-agentic-coder-ref-metadata-0672
title: "HAC: wire held-out Pass@1 task suite and report reader into ecosystem_audit.py"
status: completed
type: task
priority: normal
created_at: 2026-12-03T02:52:10Z
updated_at: 2026-12-03T13:26:59Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@0c4f9a68d`)

- `HAC #484` (`9a66c1921`, Bean `0664` completed) added the deterministic benchmark runner
  `apps/sandbox-executor/src/sandbox_executor/benchmark/pass_at_1.py` (`PassAtOneReport`, `run_pass_at_1`,
  `write_report`) and `tests/test_pass_at_1_benchmark.py`.
- However, `ecosystem_audit.py` (`measure_agent_loop.py`) still hardcodes
  `held_out_pass_at_1: NOT_MEASURED: no held-out benchmark runner wired into ecosystem-audit yet`, and
  `holon-agentic-coder` does not yet ship a held-out task suite or emit/commit a `PassAtOneReport` JSON artifact for
  `ecosystem_audit.py` to consume.

### Proposed Change

1. Add a fixed, held-out benchmark task suite and CLI/CI artifact writer in `holon-agentic-coder` backed by
   `sandbox_executor.benchmark.pass_at_1` (delivered via Holon flow).
2. Wire `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` to read the latest matching `PassAtOneReport`
   JSON artifact for the audited commit (or report `NOT_MEASURED` with the exact missing-artifact reason when absent),
   covered by harness unit tests.

### Expected Gain & Cost

- Moves Aspect 11 `held_out_pass_at_1` from `NOT_MEASURED` to live commit-keyed measurement without fabricating numbers.
- Cost: small harness reader + target held-out suite/CLI entry.

## Acceptance Criteria

- [x] `holon-agentic-coder` provides a runnable held-out task suite emitting `PassAtOneReport` JSON via
      `sandbox_executor.benchmark.pass_at_1`.
- [x] `ecosystem_audit.py` reads the commit-keyed `PassAtOneReport` when present (preserving explicit `NOT_MEASURED`
      otherwise), verified under `uv run pytest`.

## Resolution

- **Merged ([PR #502](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/502),
  `hac-pass-at-1-held-out-suite`):** Completed all 5 stages and merged into `main` as
  `71174706983bc2c39bfbe8bfcc468f0658142b38` at `2026-12-03T13:18:12Z`, delivering
  `apps/sandbox-executor/src/sandbox_executor/benchmark/held_out_suite.py` and `__main__.py` CLI runner emitting
  commit-keyed `PassAtOneReport` JSON via `sandbox_executor.benchmark.pass_at_1`.
  - **Readiness (`pr_readiness.py 502 --record`)**: Head `59a62905de38aa9d83974a6085e8095162d6044a`, Consensus
    `APPROVED` (`57f52e2b`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796282773-hac-pass-at-1-held-out-suite/P-1796282806-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status**: Target-repo deliverable merged and worktree/branches pruned; note `ecosystem_audit.py` already handles
    optional commit-keyed `PassAtOneReport` or explicit `NOT_MEASURED`. Bean closed as completed.
