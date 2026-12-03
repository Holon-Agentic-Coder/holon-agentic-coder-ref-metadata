---
# holon-agentic-coder-ref-metadata-0683
title: "Harness: wire sandbox_executor.benchmark PassAtOneReport into ecosystem_audit.py"
status: todo
type: task
priority: normal
created_at: 2026-12-03T13:34:09Z
updated_at: 2026-12-03T13:35:03Z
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

- [ ] `ecosystem_audit.py` populates `held_out_pass_at_1` on `holon-agentic-coder` from `sandbox_executor.benchmark`
      (`PassAtOneReport` keyed by `commit_sha`).
- [ ] Target repositories without a deterministic benchmark suite continue to report explicit `NOT_MEASURED`.
- [ ] `uv run pytest` passes on the harness suite.

## Resolution
