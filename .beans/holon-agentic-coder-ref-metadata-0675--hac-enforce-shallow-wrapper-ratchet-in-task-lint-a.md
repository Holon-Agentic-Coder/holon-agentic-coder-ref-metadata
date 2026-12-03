---
# holon-agentic-coder-ref-metadata-0675
title: "HAC: enforce shallow-wrapper ratchet in task lint across all source trees and reduce below 266"
status: completed
type: task
priority: normal
created_at: 2026-12-03T07:22:52Z
updated_at: 2026-12-03T21:19:19Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@f009800b7`)

- Although Bean `0666` (`PR #491`, `02b275202`) added `scripts/check_shallow_wrappers.py`, `src.shallow_wrappers` in
  `ecosystem_audit.py` regressed further from `266` (`7.0%`, latched baseline `c176d4a3a`) -> `274` (`0c4f9a68d`) ->
  **`276` (`7.1%`)** at `f009800b7` (`+10` vs baseline; `+2` vs `0c4f9a68d` from `scripts/check_shallow_wrappers.py`
  `+2` and `flow/review/loop_state.py` `+1` vs `preflight_cooldown.py` `-1`).
- Three gaps let the regression pass undetected:
  1. `scripts/check_shallow_wrappers.py` is **not** invoked in `pyproject.toml` `[tool.taskipy.tasks] lint`
     (`uv run task lint`).
  2. `DEFAULT_SCAN_ROOT` covers only `apps/sandbox-executor/src/sandbox_executor`, skipping `scripts/` (where
     `check_shallow_wrappers.py` itself added 2 shallow wrappers) and `integration_test/`.
  3. `DEFAULT_MAX_WRAPPER_COUNT = 298` is already saturated (`298/298` across `3,413` functions, ratio
     `0.0873 <= 0.0884`), allowing 1-for-1 wrapper additions.

### Proposed Change

1. Update `scripts/check_shallow_wrappers.py` so default scanning covers all non-test `.py` source trees
   (`apps/sandbox-executor/src`, `scripts/`, `integration_test/`).
2. Wire `python scripts/check_shallow_wrappers.py` into `pyproject.toml` `[tool.taskipy.tasks] lint` (matching
   `check_module_budgets.py` and `check_self_explaining.py`).
3. Collapse unnecessary shallow pass-through wrappers (starting with `scripts/check_shallow_wrappers.py` and
   `flow/review/loop_state.py` plus top offenders) and lower `DEFAULT_MAX_WRAPPER_COUNT` / `DEFAULT_MAX_WRAPPER_RATIO`
   so `ecosystem_audit.py` `src.shallow_wrappers` drops below the `266` baseline.

### Expected Gain & Cost

- Closes the baseline latch regression (`276` -> `< 266`) and enforces shallow-wrapper hygiene on every
  `uv run task lint` run (Aspects 2 & 11).
- Cost: small scope across `scripts/check_shallow_wrappers.py`, `pyproject.toml`, `tests/test_shallow_wrappers.py`, and
  targeted wrapper removals via Holon flow.

## Acceptance Criteria

- [x] `pyproject.toml` `task lint` executes `scripts/check_shallow_wrappers.py` across `apps/sandbox-executor/src`,
      `scripts/`, and `integration_test/`.
- [x] Unnecessary shallow pass-through wrappers are collapsed so `src.shallow_wrappers` drops below `266` and the
      ratchet ceiling is lowered accordingly.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Launched (`hac-enforce-shallow-wrapper-ratchet`):** Launched `holon flow` with
  `todo/intent-0675-hac-enforce-shallow-wrapper-ratchet.json` (`antigravity-agent` / `gemini-4-neon`) targeting
  `apps/holon-agentic-coder/flow-hac-enforce-shallow-wrapper-ratchet`. `holon intent-check` reported 0 missing files and
  6 advisory companions (`ledger/order.py`, `preflight_cooldown.py`, `test_ledger_interleave.py`,
  `scripts/check_self_explaining.py`, `scripts/pre_commit_check.py`, `scripts/self_explaining_comments.py`), excluded
  because public exported APIs remain intact; `coverage_refusal` returned `None` and 10-way scope overlap is empty.
- **Audit update (`2026-12-03`, `holon-agentic-coder@3fdece020`):** Prior to `0675` landing, `src.shallow_wrappers`
  ticked up **`276 -> 278`** (`+2` via `PR #499` in `turns.py`, `+12` vs baseline `266`; `launcher/mounts.py`'s `1`
  wrapper moved cleanly to `github_token.py` in `PR #496`).
- **PR #503 superseded (`CF-0102`) & Re-cut (`hac-shallow-wrapper-lint-ratchet`, Slot 4):** Closed
  [PR #503](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/503) after Stage 4 halted (`no-convergence`
  on unreachable `< 266` multi-root ceiling when expanding `scripts/check_shallow_wrappers.py` to include `scripts/`).
  Re-cut with `todo/intent-0675-hac-shallow-wrapper-lint-ratchet.json` (`todo/intent-coverage-0675.json`) on
  `antigravity-agent` / `gemini-4-neon` using verified counts (`351 -> <= 333` / `<= 0.0850` across `src/` + `scripts/`
  in `check_shallow_wrappers.py`, reducing `ecosystem_audit` `src.shallow_wrappers` `278 -> 259 < 266`).
- **[PR #516](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/516) (merged into `main` as `c36c09feeb`
  at `2026-12-03T21:04:56Z`):** Completed all 5 stages and merged; `pr_readiness.py 516 --record` = `READY` (head
  `d48f1540a`, consensus `APPROVED` on `c36c09feeb` pre-merge/head, `18/18` CI `SUCCESS`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree `flow-hac-shallow-wrapper-lint-ratchet`, local/remote
  branches, and state file pruned. Bean completed.
