---
# holon-agentic-coder-ref-metadata-0772
title: "Stage 4 writes each iteration's reviewer and finding rows to the executions ledger twice"
status: completed
type: bug
priority: normal
tags:
  - flow
  - ledger
  - holon-agentic-coder
created_at: 2026-12-05T14:18:10Z
updated_at: 2026-12-07T11:49:36Z
---

## Notes

Engine bug (holon-agentic-coder sandbox_executor, Stage 4 ledger recording), seen on holon-agentic-coder PR #604 (flow
hac-agy-ladder-known-models). Every reviewer row, and every finding row, of both review iterations is appended twice to
the append-only executions ledger with fresh action and execution ids, so counts of findings and reviewer verdicts drawn
from the ledger (calibration, audits, promotion) are doubled.

### Evidence

Target ledger `holon-knowledge/ledger/pending/executions/I-1796361162-hac-agy-ladder-known-models.jsonl` (41 rows):

- Iteration 1, first copy, lines 8-15 at 13:50:49Z (`execution_id` `REV-ITR-1-1796478649` / `REV-FIND-1-1796478649`):
  reviewer 1/2/3 completed plus FIND-R1-001-01, FIND-R1-001-02, FIND-R2-001-01, FIND-R3-001-01, FIND-R3-001-02. No
  "iteration 1 evaluation" row precedes them.
- Iteration 1, second copy, lines 16-24 at 13:50:59Z (`REV-ITR-1-1796478659` / `REV-FIND-1-1796478659`): the "Review
  Loop iteration 1 evaluation" row (line 16), then the same 3 reviewer rows and 5 finding rows with identical verdicts,
  counts, files, lines and summaries (e.g. FIND-R1-001-01 at lines 9 and 18, both `failure_cause.py:15`).
- Iteration 2 repeats the pattern: reviewer 1/2/3 completed at lines 30-32 (14:07:15Z, `REV-ITR-2-1796479635`), then the
  evaluation row (line 33) and the same three reviewer rows again at lines 34-36 (14:08:12Z, `REV-ITR-2-1796479692`).
- In the flow worktree, the only caller of `records._record_reviewer_rows` is `_record_iteration_ledger`
  (`flow/review/loop_iteration.py` ~line 237), which writes the evaluation row first. The first copy has no evaluation
  row, so a second writer (or a pass whose evaluation row is dropped) is the likely source; root cause not yet
  confirmed.
- 2026-12-05T14:18:38Z: Logged from PR #604 target pending executions ledger (rows 8-36), read-only.
- 2026-12-07T10:45:34Z: Launched flow hac-dedup-review-ledger-rows in subagent e0a2ea21 on green 98aa0409.

## Acceptance

- One review iteration appends exactly one evaluation row, one row per reviewer and one row per finding to the
  executions ledger. Test drives one iteration with findings and asserts each row is written once.
- The ledger checker (or a test over a recorded ledger) flags two reviewer or finding rows for the same iteration,
  reviewer index and finding id within one review target.

## Resolution

Delivered via [PR #661](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/661) and merged into `main`
(`791ef0185`, head `16aa37bc`, `MAIN GREEN` on `9d933e61d`):

- **Key Architectural Deliverables**: Updated `flow/review/loop_iteration.py` to pass `exec_file=rt.exec_file` into
  `flow/review/records.py:_record_reviewer_rows` (defaulting to the canonical executions ledger when omitted) so
  scratch-ledger runs do not duplicate reviewer and finding rows into canonical `executions.jsonl`. Added duplicate
  reviewer/finding detection in `flow/review/records.py` (exported in `flow/lazy_exports.json`).
- **Verification & Tests**: Added `tests/flow/review/test_review_ledger_dedup.py` covering single-write execution,
  scratch-ledger isolation, and duplicate row detection; `18/18` CI checks passed on PR `#661` (`pr_readiness` `READY`),
  and push CI on `9d933e61d` is `MAIN GREEN`.
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  (`APPROVED` 3/3 on `ed3ba1d4`; Stage 5 calibrated
  `plans/I-1796640682-hac-dedup-review-ledger-rows/P-1796640711-ANA-G4N_calibration.md`, EV `67.58 / 66.68`, delta
  `-0.90`).
