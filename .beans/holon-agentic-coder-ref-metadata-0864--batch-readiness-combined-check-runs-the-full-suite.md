---
# holon-agentic-coder-ref-metadata-0864
title:
  "Batch readiness combined check runs the full suite locally for 70 min, lands after the merge and gives a red with no
  failing tests"
status: completed
type: bug
priority: high
tags:
  - harness
  - merge
  - readiness
created_at: 2026-12-09T11:03:47Z
updated_at: 2026-12-13T16:07:52Z
---

## Notes

Found by the 2026-12-09T11:01:04Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-09T11-01-04Z.md`).

### Evidence

- HAC PRs `#696`, `#697`, `#699` and `#703` were approved and calibrated between `04:23Z` and `04:48Z`. The batch
  readiness check took about `70 min`. The maintainer merged all four at `05:08:58-05:09:51Z`, and the rows reached
  `.agents/ledger/batch-readiness.jsonl` at `06:01:06-06:01:34Z`, about `52 min` after the merges (commit `ab2eee5`).
- The first row says
  `batch not ready: combined check red on origin/main bd506a63 + #696 #703: adding PR #703 turns the combined suites red`.
  `main` at `9011e8961`, which holds all four PRs, then passed every workflow (`Test - Unit`, `Integration`, `Stress`,
  `Hygiene`, `Docker Build`; `0` failures in `186` HAC runs since `03:41Z`). So the red was not a defect in the code.
  The row names no failing test, so nobody can tell whether it was the local environment. On this host the likely cause
  is `npx prettier` through the Fortinet TLS interception (beans 0646, 0856), and the host suite takes `1,073 s` or more
  for `14,335` tests (resolver pre-push run on `hac-ci-wait-queue-run-seconds`, `03:18:00Z`).
- The two later rows say `combined check could not run: git fetch ...`: the head branches had been deleted by the merge,
  so the check spent its time on PRs that were already merged.
- `combined_check.run` (called from `.agents/scripts/pr_readiness.py`) runs the target's suites in a local scratch
  worktree. For HAC that is the whole `14k`-test suite on one host that also runs up to eight flows.

### Proposed change

1. Before and after the combined run, `pr_readiness.py` re-reads each PR's state. If any PR has merged or closed, it
   stops and records `batch superseded: #N merged at <t>` (no `not-ready` verdict).
2. A red combined row carries the failing test ids and the first error line, and puts a failure whose text matches a
   known environment cause (`UNABLE_TO_VERIFY_LEAF_SIGNATURE`, `ENOTFOUND`, npm registry, the Docker daemon) in
   `environment`, not `red`.
3. Move the combined run off the host: push the merge of the PR heads onto `origin/main` as a throwaway branch
   (`batch/<n1>-<n2>-...`). CI runs on it, in parallel and in about the time of one PR's CI. The script waits for those
   checks and then deletes the branch. Running only the union of affected tests on the host is the fallback.
4. Record the start and end time of each batch check in its row, so the wait can be measured (bean 0412).

### Expected gain and cost

- Gain: a verdict in about one CI run (about `10-15 min`) in place of `70 min`, issued before the maintainer merges. No
  false red from the host network, and no wasted runs on merged PRs.
- Cost: a branch push and a CI wait per batch, which CI capacity can absorb (`35` cancels, `0` failures since `03:41Z`).
  The change is in `pr_readiness.py` and `combined_check.py` only.

Related: 0838 (the driver records the batch row itself), 0791 (`--verify-sweep`), 0774 (`main_ci_check` warning), 0646
and 0856 (npm TLS on this host).

- 2026-12-09T12:46:38Z: Fifth-merge audit (2026-12-09T12:42:32Z): for the five-PR sweep HAC #707-#711 (merged
  12:25:21-12:26:33Z), post-merge warned that no batch-ready verdict was recorded. No pr_readiness batch row exists, and
  #707 merged at 12:25:39Z while a check on its head was still running (bean 0866). The batch check cannot finish in the
  0-10 min between the flows ending (12:16-12:26Z) and the merges, so the gate is effectively absent. This supports step
  3 (run the combined check on GitHub, not on the host).

## Acceptance

- A batch check whose PRs merge or close while it runs records `batch superseded` and runs no tests on the merged heads.
- A red combined row names the failing test ids, and puts known environment failures in `environment`, not `red`.
- The combined check gives its verdict from CI on a throwaway merge branch, or from affected tests only, and the row
  records its start and end times.
- Hermetic tests under `uv run pytest` cover the superseded path and the environment classification.

## Resolution

- Added pre- and post-run PR state checks in `pr_readiness.py` (`_refresh_superseded`) and `flow_batch_readiness.py`,
  plus `is_superseded` mid-run abort in `combined_check.py`, recording `verdict: "superseded"` with
  `batch superseded: ...` and running no tests on merged/closed heads.
- Added failing test ID and first error line extraction (`first_error_line`) plus known host environment failure
  classification (`classify_environment_failure` in `combined_check_classify.py` for `UNABLE_TO_VERIFY_LEAF_SIGNATURE`,
  `ENOTFOUND`, npm registry, and Docker daemon), recording environment failures under `verdict: "environment"` in
  `batch_ledger.py`.
- Added throwaway merge-branch CI verification (`run_throwaway_branch_ci` / `resolve_ci_verdict` pushing and cleaning up
  `batch/<n1>-<n2>-...`) and affected-tests fallback (`affected_suite_commands` in `combined_check_ci.py`), recording
  `started_at` and `ended_at` in every `batch-readiness.jsonl` row.
- Added hermetic tests in `tests/test_combined_check.py` and `tests/test_pr_readiness.py`.
