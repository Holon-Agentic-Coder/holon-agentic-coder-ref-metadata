---
# holon-agentic-coder-ref-metadata-0683
title: "Harness: wire sandbox_executor.benchmark PassAtOneReport into ecosystem_audit.py"
status: completed
type: task
priority: normal
created_at: 2026-12-03T13:34:09Z
updated_at: 2026-12-04T03:06:56Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@ca57b27f07`)

- Bean `0672` (`PR #502`, `711747069`) delivered
  `apps/sandbox-executor/src/sandbox_executor/benchmark/held_out_suite.py` and `__main__.py`
  (`python -m sandbox_executor.benchmark --commit-sha <sha> --out <path>`), which runs hermetically with zero network or
  Docker access and emits a commit-keyed `PassAtOneReport` JSON artifact.
- However, Bean `0672` was marked `completed` while its second acceptance criterion remained unimplemented:
  `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py:301` still hardcodes
  `"held_out_pass_at_1": "NOT_MEASURED: no held-out benchmark runner wired into ecosystem-audit yet"` and
  `todo/ecosystem-audit-report-2026-12-03T13-29-15Z.json` still reports `held_out_pass_at_1 = NOT_MEASURED`.

### Proposed Change

1. Update `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py` and `ecosystem_audit.py` to detect
   `sandbox_executor.benchmark.__main__` inside the audited throwaway detached worktree (or read a commit-keyed
   `PassAtOneReport` JSON artifact matching `commit_sha`), run `uv run python -m sandbox_executor.benchmark` with a
   bounded timeout into a temp path, and populate `held_out_pass_at_1` (`pass_at_1`, `passed`, `total`, `commit_sha`).
2. Keep explicit `NOT_MEASURED` with the exact reason when a target repository does not ship
   `sandbox_executor.benchmark` or execution fails/times out.
3. Add hermetic unit tests covering both measured `PassAtOneReport` extraction and `NOT_MEASURED` fallback.

### Expected Gain & Cost

- Moves Aspect 11 `held_out_pass_at_1` off `NOT_MEASURED` on `holon-agentic-coder` with zero synthetic data.
- Cost: small harness script + unit test change in `.agents/skills/ecosystem_audit/`.

## Acceptance Criteria

- [x] `ecosystem_audit.py` populates `held_out_pass_at_1` on `holon-agentic-coder` from `sandbox_executor.benchmark`
      (`PassAtOneReport` keyed by `commit_sha`).
- [x] Target repositories without a deterministic benchmark suite continue to report explicit `NOT_MEASURED`.
- [x] `uv run pytest` passes on the harness suite.

## Resolution

- `measure_agent_loop.py`: `measure_held_out_pass_at_1` runs `uv run --frozen python -m sandbox_executor.benchmark` in
  the audit's throwaway detached worktree (`apps/sandbox-executor`, 300 s timeout) into a temp path and reads the
  `PassAtOneReport` JSON (`metric == held_out_pass_at_1`, `commit_sha` must match the audited commit, integer
  `passed`/`total`, numeric `pass_at_1`). The result lands in `agent_loop.held_out_benchmark`; any absent entrypoint,
  runner failure/timeout, missing or mismatched report keeps an explicit `NOT_MEASURED: <reason>` gap.
- `ecosystem_audit.py`: Aspect 11 shows `pass@1=<value> (<passed>/<total>)` and `held_out_benchmark.pass_at_1` is a
  `higher`-is-better latch metric.
- Tests: five hermetic cases in `tests/test_ecosystem_audit.py` (measured, wrong commit/shape, absent, runner failure,
  `measure_agent_loop` integration). Real run on `holon-agentic-coder@693f81789`: `MEASURED`, `pass_at_1 = 1.0` (8/8).
  No target-repository change was needed.
