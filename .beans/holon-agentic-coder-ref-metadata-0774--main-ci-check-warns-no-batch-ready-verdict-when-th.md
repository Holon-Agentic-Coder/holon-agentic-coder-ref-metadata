---
# holon-agentic-coder-ref-metadata-0774
title:
  "main_ci_check warns 'no BATCH READY verdict' when the merged sweep is a green subset of a recorded not-ready batch"
status: completed
type: bug
priority: normal
tags:
  - harness
  - post-merge
created_at: 2026-12-05T14:58:19Z
updated_at: 2026-12-13T14:09:32Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (report
`docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md`).

`.agents/scripts/main_ci_check.py` `warn_unrecorded_batch` asks `batch_ledger.sweep_recorded`, whose `covers()` accepts
only rows with `verdict == "ready"` that list every merged PR. Two sweeps today miss it although the combined check was
run:

- holon-coherence #130-#134, #136 (merged 14:43:43Z-14:44:38Z): the only row (0d29a4e, recorded 13:52:23Z) lists
  #130-#136 with `verdict: not-ready` because #135 was not ready; its summary says "combined check green for #136 #134
  #133 #132 #131 #130 on `5b3e6efd`". #135 was left out of the merge, so the merged set is exactly the green subset, yet
  the check prints "WARN: no BATCH READY verdict recorded".
- holon-agentic-coder #599-#607 (merged 14:38:55Z-14:41:10Z): the READY row at 14:16:34Z covers #599-#605 and #607; #606
  is in no row, so this warning is real for #606 but the message does not say which PR is uncovered.

A warning that fires on a correctly gated merge trains the reader to ignore it, and the one real gap (#606) is not
named.

## Acceptance

- `pr_readiness.py` records the green subset of a not-ready batch as its own READY row (PR numbers and heads of the
  green PRs, same base), or `covers()` accepts a not-ready row whose recorded green subset covers the sweep; a test
  replays the coherence 0d29a4e row against sweep #130-#134, #136 and expects no warning.
- The warning names the uncovered PR numbers (test: HAC sweep #599-#607 against the 14:16:34Z row warns for #606 only).

## Resolution

- Updated `.agents/scripts/batch_ledger.py` (`_row_green_numbers`, `covered_prs`, `covers`, `uncovered_prs`) so
  `covers()` accepts a `not-ready` row when its recorded `combined check green for ...` subset covers every PR and head
  SHA in the sweep, and `uncovered_prs()` identifies the specific uncovered PR numbers against the best-covering ledger
  row.
- Updated `.agents/scripts/main_ci_check_beans.py` (`warn_unrecorded_batch`) to include `(uncovered: #...)` naming only
  the uncovered PRs in the warning output.
- Added regression tests in `tests/test_batch_ledger.py` replaying the coherence `0d29a4e` (`2026-12-05T13:52:23Z`) row
  against `#130-#134, #136` and the HAC `14:16:34Z` row against `#599-#607`.
