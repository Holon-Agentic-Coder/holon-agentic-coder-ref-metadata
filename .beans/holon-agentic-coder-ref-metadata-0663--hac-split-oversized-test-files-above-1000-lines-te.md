---
# holon-agentic-coder-ref-metadata-0663
title: "HAC: split oversized test files above 1000 lines (test_review_loop.py 2577L, test_local_llm.py 1289L)"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - testing
  - modularity
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-02T23:24:35Z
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

## Resolution
