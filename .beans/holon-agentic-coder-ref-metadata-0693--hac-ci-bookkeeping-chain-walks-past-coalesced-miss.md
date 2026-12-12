---
# holon-agentic-coder-ref-metadata-0693
title: "HAC: ci_bookkeeping_chain walks past coalesced missing-run bookkeeping commits under walk_cancelled"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ci
  - pipeline
  - stage-5
created_at: 2026-12-04T02:52:27Z
updated_at: 2026-12-04T05:21:41Z
---

## Problem

When Stage 4 pushes `chore(review)` and Stage 5 pushes `chore(calibration)` 28–32 s later (under `0443`), GitHub Actions
under load frequently coalesces or skips creating workflow runs (`test-unit.yml`, `make.yml`, `test-hygiene.yml`) on the
intermediate `chore(review)` commit (only CodeQL's dynamic `Analyze` runs register). In
`scripts/ci_bookkeeping_chain.py:154-155`, `find_real_success` checks `runs[0].head_sha != query.target_sha` and
immediately fails closed with `RULE_PREVIOUS_RUN_MISSING` (`run X is on another commit`). Even after Bean `0689`
(`PR #546`) added walking past `in_progress` and pre-matrix `cancelled` runs, `walk_cancelled=True` still cannot walk
past commits for which GitHub never created a workflow run at all.

## Evidence (2026-12-04 fifth-merge audit, `holon-agentic-coder@693f81789`)

Across `00:25Z–00:58Z`, **5 PRs** ran all `18/18` CI checks in full on `chore(calibration)` (`84.42 min` total Stage 5
`finalCI` wait instead of `~1.5–2.1 min` gate skips) because GitHub Actions only ran CodeQL (`3` runs) on their prior
commit(s) and created `0` `test-unit`/`make`/`hygiene` workflow runs:

- **`PR #560`**: `a5469f8e` (`chore(review) iter 2`, `00:34:17Z`) -> `+28 s` `b2cb46d4` (`chore(calibration)`,
  `00:34:45Z`) ran full CI (`11.68 m`).
- **`PR #562`**: `0ca1548f` (`chore(review)`, `00:28:18Z`) -> `+29 s` `1a48ff7f` (`chore(calibration)`, `00:28:47Z`) ran
  full CI (`12.70 m`).
- **`PR #563`**: `3134828b` (`chore(review)`, `00:31:06Z`) -> `+32 s` `7802fa5a` (`chore(calibration)`, `00:31:38Z`) ran
  full CI (`14.40 m`).
- **`PR #565`**: `18369ae7` (`chore(review)`, `00:37:27Z`) -> `+28 s` `6cc9f58d` (`chore(calibration)`, `00:37:55Z`) ran
  full CI (`16.67 m`).
- **`PR #567`**: `85873e01` (`execute:`, `00:48:12Z`) and `b89a62b6` (`chore(review)`, `00:57:51Z`) each got only `3`
  CodeQL runs (`0` `test-unit` runs), forcing `c24d09a1` (`chore(calibration)`, `00:58:22Z`) through full CI
  (`28.97 m`).

## Proposed Change

1. Update `scripts/ci_bookkeeping_chain.py` and `scripts/ci_bookkeeping_gate.py` so when `walk_cancelled=True` and
   `runs[0].head_sha != query.target_sha`, the gate inspects the git commit chain from `query.target_sha` back to
   `runs[0].head_sha` (bounded by `MAX_CHAIN_HOPS` and single-parent linear history): if `diff_rule` confirms every
   intermediate missing-run commit changed only bookkeeping paths, walk past them and evaluate `runs[0]` as the target
   commit.
2. Preserve strict fail-closed `RULE_PREVIOUS_RUN_MISSING` whenever `walk_cancelled=False`, whenever any intermediate
   missing-run commit is a merge/root/non-bookkeeping change (such as `PR #567`'s `85873e01` `execute:` commit), or
   whenever `runs[0]` is unreachable within `MAX_CHAIN_HOPS`.
3. Add hermetic unit tests in `apps/sandbox-executor/tests/test_ci_bookkeeping_chain.py` and
   `tests/test_ci_bookkeeping_gate_macos.py` covering both the coalesced bookkeeping commit (`SKIP`) and non-bookkeeping
   missing-run commit (`RUN` fail-closed).

## Expected Gain & Cost

- Eliminates `~10–15 min` full-CI Stage 5 penalties whenever GitHub Actions coalesces `<35 s` double-push bookkeeping
  runs (`55.45 min` across `#560`, `#562`, `#563`, `#565`; complementary to `0443` Slice 2).
- Cost: small stdlib-only update in `scripts/ci_bookkeeping_chain.py` + `scripts/ci_bookkeeping_gate.py` and unit tests.

## Acceptance Criteria

- [ ] `find_real_success` / `ci_bookkeeping_gate.py` (`walk_cancelled=True`) walks past missing-run intermediate commits
      between `query.target_sha` and `runs[0].head_sha` when `diff_rule` confirms every intermediate commit is strictly
      bookkeeping-only, while failing closed (`RUN`) on non-bookkeeping commits or `walk_cancelled=False`.
- [ ] Hermetic tests pass under `uv run pytest` and `uv run task lint` with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`693f81789`). Related: Beans `0443` (Stage 4 push-batching), `0689`.

## Resolution

Delivered via [PR #570](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/570) and merged into `main`
(`26c43928a`):

- **Key Deliverables**: `scripts/ci_bookkeeping_chain.py` walks past coalesced bookkeeping commits on which GitHub
  created no core workflow run (instead of failing closed with `RULE_PREVIOUS_RUN_MISSING`); hermetic tests in
  `tests/test_ci_bookkeeping_missing_run.py` and the macOS gate test.
- **Verification**: `pr_readiness.py 570 --record`: READY: PR #570 (Holon-Agentic-Coder/holon-agentic-coder) — head
  `c65a02ce` (gates: consensus=ok, calibration=ok, pipeline=ok)
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
