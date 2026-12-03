---
# holon-agentic-coder-ref-metadata-0679
title: "HAC: split remaining 8 oversized (>900L) test files below 800L and migrate them off unittest"
status: in-progress
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - tests
  - modularity
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-03T12:31:30Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 7 still has `tests.files_over_900 == 8` oversized test modules (including
`tests/flow/test_pipeline.py` `985L`, `tests/test_host_worktree_sandbox.py` `964L`, `tests/test_review_ci_wait.py`
`964L`, `tests/flow/review/test_loop.py` `952L`, `tests/test_calibrate_rerun.py` `950L`), risking >1,000-line ceiling
breaches whenever new regression tests are added (`CF-0080`).

## Proposed Change

Split each of the `8` `>900L` test files into cohesive `<800L` feature-focused modules using pure `pytest` (introducing
zero new `unittest` imports) via disjoint per-file Holon flows.

## Acceptance Criteria

- [ ] All `8` `>900L` test files in `apps/sandbox-executor/tests/` are split into `<800L` modules using pure `pytest`
      (`tests.files_over_900 == 0` in `ecosystem_audit.py` and zero new `unittest` imports).
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`).
- Source: `/ecosystem-audit` Aspect 7 gap (`8.3 / 10 -> 9.5+ / 10`).
- **Audit update (`2026-12-03`, `holon-agentic-coder@3fdece020`):** `tests.files_over_900` grew **`8 -> 9`** because
  `PR #482` (`69a6be173`) grew `apps/sandbox-executor/tests/test_preflight.py` from `870L` to **`999L`** (temporarily
  hitting `1,024L` in Stage 4 iter 2). Include `tests/test_preflight.py` (`999L`, splitting image-commit tests into
  `tests/test_preflight_image_commit.py`) in this split wave so `tests.files_over_900 == 0`.

## Resolution

- **Slice 1 (launched in Slot 8, `hac-split-test-preflight-pytest`):** Launched `holon flow` with
  `todo/intent-0679-hac-split-test-preflight-pytest.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0679.json`) targeting `apps/holon-agentic-coder/main` (auto-creates
  `flow-hac-split-test-preflight-pytest`) to split `apps/sandbox-executor/tests/test_preflight.py` (`999L`) into `<750L`
  pure-`pytest` modules (`test_preflight.py` + `test_preflight_flow_and_image.py`) with zero `unittest` /
  `unittest.mock` imports. `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap across all
  10 active/open scopes. Remaining 8 `>900L` test files stay queued for subsequent disjoint slices.
