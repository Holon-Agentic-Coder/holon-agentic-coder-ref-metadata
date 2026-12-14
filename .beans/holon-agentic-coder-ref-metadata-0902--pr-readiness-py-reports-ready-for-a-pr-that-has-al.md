---
# holon-agentic-coder-ref-metadata-0902
title: "pr_readiness.py reports READY for a PR that has already merged"
status: completed
type: task
priority: high
created_at: 2026-12-10T04:37:24Z
updated_at: 2026-12-13T13:55:48Z
---

## Notes

2026-12-10: HAC #751 merged at 04:07:35Z, but pr_readiness.py 751 still printed "READY: PR #751 ... (gates:
consensus=ok, calibration=ok, pipeline=ok)" at 04:24Z, so the coordinator re-listed a merged PR as ready to merge
(repeat of CF-0190, this time with the check run). The script never reads the PR state.

- 2026-12-10T07:10:31Z: Also: pr_readiness_evaluate.py reads mergeable/mergeStateStatus but never gates on them; it
  reported READY for HAC #766 at 07:10Z while GitHub showed UNKNOWN/UNKNOWN (main had just advanced). Acceptance
  addition: READY requires state OPEN, not draft, mergeable MERGEABLE and mergeStateStatus CLEAN; UNKNOWN yields a
  retry-later verdict, never READY.
- 2026-12-10T07:11:59Z: Audit 2026-12-10T07:06:42Z: CF-0193 (04:37Z) repeats CF-0190: pr_readiness.py printed READY for
  HAC #751 after it merged and the stale list reached the maintainer twice; post-merge was 30 min late. Second ledger
  row for the same gap, so high priority.

## Acceptance

- [x] pr_readiness.py reads the PR state first and prints "MERGED: PR #n ... post-merge due" (non-zero exit, distinct
      code) for a merged PR and "CLOSED" for a closed one, never READY.
- [x] A test covers a merged and a closed PR.

## Resolution

- Completed on `2026-12-13T13:55:48Z`:
  - `.agents/scripts/pr_readiness_evaluate.py`: `evaluate_pr` gates on `state == "OPEN"`, `not isDraft`,
    `mergeable == "MERGEABLE"`, and `mergeStateStatus == "CLEAN"`, returning a retry-later verdict when `state`,
    `mergeable`, or `mergeStateStatus` is `UNKNOWN` and `post-merge due` for `MERGED`/`CLOSED`.
  - `.agents/scripts/pr_readiness_report.py` and `.agents/scripts/pr_readiness.py`: `format_markdown` prints
    `MERGED: PR #n ... — post-merge due` / `CLOSED: PR #n ... — post-merge due` and `main` returns distinct non-zero
    exit codes (`2` for `MERGED`, `3` for `CLOSED`, `0` with `--record`).
  - `tests/test_pr_readiness.py`: verified `MERGED` (exit `2`), `CLOSED` (exit `3`), `--record` (exit `0`), draft,
    `UNKNOWN` retry-later, and `CONFLICTING`/`DIRTY` cases
    (`uv run pytest tests/test_pr_readiness.py tests/test_batch_ledger.py`: 32 passed).
