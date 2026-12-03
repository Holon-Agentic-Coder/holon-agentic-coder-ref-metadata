---
# holon-agentic-coder-ref-metadata-0672
title: "HAC: wire held-out Pass@1 task suite and report reader into ecosystem_audit.py"
status: in-progress
type: task
priority: normal
created_at: 2026-12-03T02:52:10Z
updated_at: 2026-12-03T07:22:57Z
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

- [ ] `holon-agentic-coder` provides a runnable held-out task suite emitting `PassAtOneReport` JSON via
      `sandbox_executor.benchmark.pass_at_1`.
- [ ] `ecosystem_audit.py` reads the commit-keyed `PassAtOneReport` when present (preserving explicit `NOT_MEASURED`
      otherwise), verified under `uv run pytest`.

## Resolution

- **Slice 1 (launched, `hac-pass-at-1-held-out-suite`):** Launched `holon flow` with
  `todo/intent-0672-hac-pass-at-1-held-out-suite.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0672.json`) targeting `apps/holon-agentic-coder/flow-hac-pass-at-1-held-out-suite` to add
  `held_out_suite.py` and `__main__.py` CLI runner backed by `benchmark.pass_at_1`. `holon intent-check` reported 0
  missing files and 0 companion proposals; harness `ecosystem_audit.py` reader stays deferred until this suite merges.
