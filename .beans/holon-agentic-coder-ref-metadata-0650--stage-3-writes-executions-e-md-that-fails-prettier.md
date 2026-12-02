---
# holon-agentic-coder-ref-metadata-0650
title: "Stage 3 writes executions/E-*.md that fails Prettier, halting Stage 4 on CI hygiene"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - holon-coherence
  - flow
created_at: 2026-12-01T02:25:43Z
updated_at: 2026-12-02T22:52:32Z
---

## Notes

### Evidence

- holon-coherence PR #96 (flow `coherence-bookkeeping-gate`). The CI hygiene job fails `prettier --check` on
  `executions/E-1795835098-ANA-CS5.5M.md`: the Stage 3 executor writes a metrics table with misaligned columns.
- The file is outside the touch set, so the Stage 4 resolver gets no outcome for the hygiene finding and the review loop
  repeats without consensus (four iterations, about 75 min, before diagnosis).
- Sibling of bean 0645 (HAC PR #461), which fixes plan python fences only; this covers the execution artifact.

### Proposed Change

1. Stage 3 runs Prettier on the execution markdown it writes before committing it.
2. And/or the Stage 4 resolver treats the flow's own `executions/` artifacts as formattable bookkeeping, so a Prettier
   failure limited to them is fixed, not halted on.

## Acceptance Criteria

- An execution report with a misaligned metrics table is committed Prettier-clean (test asserts `prettier --check`
  passes on the committed file).
- A Prettier failure limited to the flow's own `executions/` artifacts is handled by the resolver, not raised as a halt
  (test asserts it).
- Regression tests run under `uv run pytest`.

## Resolution

Delivered via [PR #471](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/471) and merged into `main`
(`2cf1735b`):

- **Readiness (`pr_readiness.py --record`)**: Head `da0243d9` (MERGED), Review Verdict `APPROVED` on `e577b68d`, Stage 5
  Calibration `calibrate=success`
  (`plans/I-1796129417-exec-notes-format-before-commit/P-1796129440-CLA-CO5.5_calibration.md`), CI `15/16` `SUCCESS`
  with `unit (macos-latest, shard 1 of 2)` `QUEUED`/`PENDING` (`outstanding gates: pipeline`).
- **Key Architectural Deliverables**:
  - Added `sandbox_executor/execution_notes_format.py` (own `executions/E-<id>.md` branch derivation, Python-fence
    formatting + repository Prettier `npx --yes prettier --write` / `--check`, and `resolver_stage_pathspec`).
  - Updated `entrypoint/changed_markdown.py`, `entrypoint/executor/__init__.py`, and `entrypoint/executor/outcome.py` so
    Stage 3 formats committed Markdown (`git diff --name-only --diff-filter=d`), working-tree Markdown, and its own
    `executions/E-*.md` before committing.
  - Updated `entrypoint/review_loop.py` (`_commit_resolution`) to format and commit the flow's own `executions/E-*.md`
    even as a formatting-only `ITER-<iteration>` commit; documented in `docs/review_consensus.md`.
- **Verification & Tests**: Added `tests/test_execution_notes_format.py` (19 passed),
  `tests/test_executor_committed_notes_format.py` (7 passed), and `tests/test_review_loop_execution_notes.py` (6
  passed); `uv run task lint` exit 0; `uv run task test` 11236 passed, 8 skipped.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`I-1796129417-exec-notes-format-before-commit`).
