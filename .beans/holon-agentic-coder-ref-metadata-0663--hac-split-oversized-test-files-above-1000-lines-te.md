---
# holon-agentic-coder-ref-metadata-0663
title: "HAC: split oversized test files above 1000 lines (test_review_loop.py 2577L, test_local_llm.py 1289L)"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - testing
  - modularity
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-03T02:47:48Z
---

## Problem

Large monolithic test modules in `holon-agentic-coder` slow editing, inflate touch sets, and create merge conflicts
between concurrent Stage 4 fixes (Aspect 7 target: `< 1,000L` per test module).

## Evidence

- `ecosystem-audit` at `c176d4a3a` (`2026-12-02T23:12:44Z`) found `8` test files `> 900L`, led by
  `apps/sandbox-executor/tests/test_review_loop.py` (`2,577L`) and `apps/sandbox-executor/tests/test_local_llm.py`
  (`1,289L`).

## Proposed Change

1. Slice 1: Split `apps/sandbox-executor/tests/test_local_llm.py` (`1,289L`) into focused test modules each under `700`
   lines, preserving all test cases and fixtures.
2. Slice 2: Split `apps/sandbox-executor/tests/test_review_loop.py` (`2,577L`) into focused test modules each under
   `900` lines, preserving all test cases and fixtures.

## Acceptance Criteria

- `apps/sandbox-executor/tests/test_local_llm.py` (`1,289L`) is split into focused test modules each under `700` lines
  with zero tests lost.
- `apps/sandbox-executor/tests/test_review_loop.py` (`2,577L`) is split into focused test modules each under `900` lines
  with zero tests lost.
- All tests pass under `uv run pytest` and `uv run task lint` passes.

## Notes

- **Slice 1 (`hac-split-test-local-llm`)**: Merged into `holon-agentic-coder@main` via
  [PR #477](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/477)
  (`5e54c6a991faad56520186f46f041393fba40d15` at `2026-12-03T00:38:30Z`), splitting `test_local_llm.py`
  (`1,289L -> 401L`) into focused modules (`test_local_llm_config.py` `448L`, `test_local_llm_health.py` `295L`,
  `test_local_llm_rewrites.py` `162L`) with zero tests lost.
  - **Readiness (`pr_readiness.py --record`)**: Head `f8bbde5c` (`MERGED`), Consensus `APPROVED` on `9005a677`, Stage 5
    calibration `calibrate=success`
    (`plans/I-1796253987-hac-split-test-local-llm/P-1796254011-CLA-CO5.5_calibration.md`), `16/16` CI checks `SUCCESS`.
- Bean stays `in-progress` for Slice 2 (`test_review_loop.py` `2,577L`).

## Resolution

- Delivered in two slices:
  - **Slice 1 ([PR #477](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/477), `5e54c6a991`):** split
    `test_local_llm.py` (`1,289L -> 401L`) into `test_local_llm_config.py`, `test_local_llm_health.py`, and
    `test_local_llm_rewrites.py`.
  - **Slice 2 ([PR #486](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/486),
    `971d467a99491f9d3fc32eb800c4ecb66b956aa4`, `2026-12-03T02:39:42Z`):** split `test_review_loop.py` (`2,577L`) into
    focused modules (`test_review_loop_empty_diff.py`, `test_review_loop_ensemble.py`, `test_review_loop_resolver.py`);
    `pr_readiness.py 486 --record` = `READY`, `APPROVED` on `e240bc50`, `18/18` checks `SUCCESS`, calibrated at
    `plans/I-1796258848-hac-split-test-review-loop/P-1796258916-CLA-CO5.5_calibration.md`; pruned worktree
    `flow-hac-split-test-review-loop`.
