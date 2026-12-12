---
# holon-agentic-coder-ref-metadata-0449
title:
  "Stage 4 unchanged_streak keys on raw head_sha and ignores open findings, letting target sync / doc-only commits loop
  indefinitely"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - review-loop
  - convergence
created_at: 2026-11-25T05:07:00Z
updated_at: 2026-12-09T20:56:17Z
---

# Stage 4 `unchanged_streak` keys on raw `head_sha` and ignores `open` findings, letting target sync / doc-only commits loop indefinitely

## Summary

Stage 4 convergence detection (`unchanged_streak` in `flow/review/loop.py:568-578`) requires
`current_sha == prev_head_sha` in addition to `current_sigs == prev_finding_sigs`. Whenever target-branch
synchronization merges `origin/main` or the resolver makes a bookkeeping/doc-only commit (such as writing a `FIND-CI`
section in `executions/E-*.md` with zero code diff), `head_sha` changes and resets `unchanged_streak` to zero — allowing
an unresolvable set of `open` reviewer findings to loop indefinitely through full reviewer ensembles, local test runs,
and resolver turns.

## Evidence

- `apps/sandbox-executor/src/sandbox_executor/flow/review/loop.py:568-578`:
  - `current_sigs = frozenset(...)` and `current_sha = (resolved_target.head_sha if resolved_target else "") or ""`.
  - `if current_sigs and current_sigs == prev_finding_sigs and current_sha == prev_head_sha: unchanged_streak += 1`
    resets `unchanged_streak` on **any** `head_sha` bump, including `origin/main` target merges (`bd581a65`) and
    resolver commits touching only `executions/E-*.md` (`3595c1f1`, `54321e50`) while leaving all reviewer findings
    `open`.
- **`holon-agentic-coder#308` (`workspace-survival-job-parallel`, Round 2, 2026-11-25T04:14:18Z–05:04:00Z+, `49.6+ min`
  and still live in Iter 3):**
  - Reviewer findings `R1-F1`/`R2-F1`/`R3-F1` required maintainer intent re-scope beyond Stage 4's authority, so the
    resolver left them `open` across both Round 2 Iter 1 (`04:21:54Z..04:48:55Z`, `27.02 min`) and Iter 2
    (`04:56:21Z..05:00:49Z`, `4.47 min`), changing only `executions/E-*.md` (`3595c1f1`, `54321e50`) and merging
    `origin/main` (`bd581a65`).
  - Because raw `head_sha` changed on those non-code commits, `unchanged_streak` failed to trip and dispatched Iter 3 at
    `05:01:27Z` (`49.6+ min` spent on `3` iterations with zero code change on the PR).

## Proposed Change

1. Compute `unchanged_streak` against `(reviewer_finding_sigs, pr_own_code_diff_fingerprint)` rather than raw `head_sha`
   (reusing the PR-own code diff fingerprint excl. `holon-knowledge/`, `.holon/`, and target-branch merges), so
   `origin/main` merges and ledger/execution-markdown commits do **not** reset `unchanged_streak`.
2. Halt Stage 4 cleanly for human/maintainer escalation when consecutive iterations produce identical open reviewer
   finding signatures with zero PR-own code diff change (or when the resolver returns with remaining actionable reviewer
   findings left `open` and zero non-ledger/non-doc diff added).
3. Add unit tests covering `run_review_loop` convergence when `origin/main` merges or `executions/E-*.md`-only commits
   advance `head_sha` while `R*-F*` findings stay `open`.

## Acceptance

- When consecutive iterations leave the same reviewer findings open with no change to the pull request's own code, Stage
  4 halts cleanly for a maintainer decision instead of re-running the full ensemble.
- A resolver 'applied' disposition whose only change is to execution notes or other bookkeeping is not counted as
  progress.

## Acceptance (slice 1: the no-convergence guard compares the pull request's own change)

- The no-convergence guard counts an iteration as unchanged when the reviewer finding signatures and the pull request's
  own change fingerprint are unchanged, so a merge of the target branch or a bookkeeping-only commit (execution notes,
  plans, ledgers) no longer resets the streak, and three such iterations halt with 'rejected: no-convergence'.
- A code change of the pull request's own resets the streak, and when no fingerprint can be computed the raw head sha
  decides exactly as today.
- The ledger-commit carry-over that reads prev_head_sha behaves exactly as today, and
  apps/sandbox-executor/tests/flow/review/test_loop_state.py, apps/sandbox-executor/tests/flow/review/test_loop.py,
  apps/sandbox-executor/tests/test_review_loop_resolver.py and
  apps/sandbox-executor/tests/test_review_carried_findings.py pass unchanged.

## Expected gain

Prevents `30–50+ min` stalled Stage 4 re-review loops (`49.6+ min` in `PR #308` Round 2 across 3 iterations) when
reviewer objections cannot be solved within Stage 4 scope or only ledger/`origin/main` commits occurred.

## Cost

Small: fingerprint-based streak comparison in `flow/review/loop.py` + unit test, delivered via the Holon flow
(`holon-agentic-coder`).

## Notes

- Target repo change through the Holon flow (`holon-agentic-coder`).
- Related: Bean `0407` (ledger-only sync shouldn't re-enter Stage 4), Bean `0439` (resolver scope guard), Bean `0450`
  (`review_local` `FIND-CI` churn feeding doc-only resolver commits).
- Audit source: `2026-11-25T05:07Z` fifth-merge self-improvement audit.
- 2026-12-09T12:49:19Z: Slice 1 drafted on HAC origin/main fb5e8073: todo/intent-0449-hac-convergence-pr-own-change.json
  (touch set flow/review/loop_state.py, flow/review/loop_resolver_step.py,
  tests/flow/review/test_convergence_pr_own_change.py new). The no-convergence streak (now
  loop_state._advance_convergence_streak) still keyed on the raw reviewed head sha; the slice passes the PR-own approval
  fingerprint as a change key (raw-sha fallback), keeping prev_head_sha for the ledger carry-over. Prototype: 5 new
  tests plus 108 loop tests pass, task lint green; loop_state.py lands at exactly 350 lines. intent-check Missing none
  (advisory only); launch_readiness exit 0; intent_coverage COVERED (escalation halt and doc-only applied items excluded
  as later slices).
- 2026-12-09T14:59:42Z: PR #718 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/718), head
  8c42cc83484151cc9c707ac3037ccbec7d6cb397, review approved (3/3 claude-agent/claude-opus-5-5 reviewers, iteration 2),
  calibrated (report plans/I-1796820471-hac-convergence-pr-own-change/P-1796823590-CLA-CO5.5_calibration.md, covers
  execution head ef2d93be9bb6), CI success, MERGEABLE/CLEAN. Stage 4 iteration 1 had halted on an out-of-touch-set
  resolver edit; resumed once from checkpoint.

## Audit evidence, 2026-11-25T05:41Z (self-improvement audit, fifth merge #295–#299)

- **`holon-agentic-coder#308` Round 2 Iter 3 (`05:09:01Z..05:16:12Z`, `7.18 min`):** the resolver marked `R1-F1`
  `"disposition": "applied"` (`ebb688d6`) while modifying **only `executions/E-1795573757-CLA-CO5.5.md`** (zero code or
  workflow diff) and left `R2-F1` `"open"`. That doc-only commit plus target sync `8857f506` drove Stage 4 into **Iter 4
  (`05:16:46Z..05:21:18Z`)**, where Reviewer 3 reversed Iter 3 approval (`CHANGES_REQUESTED` `3/3`). Treating
  `"applied"` with an `executions/*.md`-only change as non-code progress prevents this loop from repeating past Iter 3.

## Resolution

Delivered via [PR #718](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/718): the no-convergence guard
compares the pull request's own change fingerprint, so bookkeeping-only and target-sync commits no longer reset the
streak.

Merged into `main`: PR #718 (`182b517`).
