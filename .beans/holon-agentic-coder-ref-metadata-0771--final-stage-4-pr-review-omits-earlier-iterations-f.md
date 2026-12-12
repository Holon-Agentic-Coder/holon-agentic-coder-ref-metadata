---
# holon-agentic-coder-ref-metadata-0771
title:
  "Final Stage 4 PR review omits earlier iterations' findings and their resolutions, so fixed findings are invisible on
  GitHub"
status: completed
type: bug
priority: normal
tags:
  - flow
  - review-loop
  - holon-agentic-coder
created_at: 2026-12-05T14:18:10Z
updated_at: 2026-12-07T11:32:41Z
---

## Notes

Engine bug (holon-agentic-coder sandbox_executor, Stage 4 posting), seen on holon-agentic-coder PR #604 (flow
hac-agy-ladder-known-models, execution branch
`I-1796361162-hac-agy-ladder-known-models/P-1796361186-CLA-CO5.5/E-1796476803-CLA-CO5.5/_`).

Not a request to post intermediate iterations: beans 0260 and 0288 keep non-final iterations off the PR on purpose. The
gap is that the one terminal post carries no history, so what iteration 1 found and the resolver fixed never reaches
GitHub at all.

### Evidence

- `gh pr view 604 --json reviews,comments`: exactly one review (id `PRR_kwDORMmd1c8AAAABccJjdw`, 2026-12-05T14:08:15Z,
  head `f54db564`, "Ensemble Consensus Review — APPROVED (3/3)", "0 critical, 0 important and 0 nit findings"); zero
  issue comments and zero inline review comments. The body never mentions iteration 1 or the resolver commit.
- Target ledger `holon-knowledge/ledger/pending/executions/I-1796361162-hac-agy-ladder-known-models.jsonl` rows 8-15
  (13:50:49Z): iteration 1 reviewers 1 and 3 `CHANGES_REQUESTED` (each important 1, nit 1), reviewer 2 one finding;
  findings FIND-R1-001-01/02, FIND-R2-001-01, FIND-R3-001-01/02 (e.g. FIND-R1-001-01, important, `failure_cause.py:15`:
  "Broad MODEL_ERROR_RE applied to the executor transcript tail misclassifies unrelated non-zero exits as unknown
  model"). Rows 25-29 record R1-F1, R1-F2, R2-F1, R3-F1, R3-F2 "adjudicated: applied".
- Resolver commit 9ba8b698f "fix(review): resolve findings R1-F1, R1-F2, R2-F1, R3-F1, R3-F2 (iteration 1)" changes 5
  files (`failure_cause.py`, `model_tiers.py`, `preflight_model_error.py`, two tests).
- Row 37 "Review consensus dual-posted to GitHub" is `review_iteration: 2`; no posting row exists for iteration 1.
- 2026-12-05T14:18:38Z: Logged from PR #604 evidence (gh pr view reviews/comments, target pending executions ledger rows
  8-37, commit 9ba8b698f).
- 2026-12-07T09:40:54Z: Launched holon flow (todo/intent-0771-hac-terminal-review-iteration-history.json) under
  gemini-4-neon.
- 2026-12-07T11:11:51Z: PR #659 (head 54dc979e, APPROVED 3/3 on 88032e28, 18/18 CI SUCCESS, calibrated EV 55.02 / 57.71
  delta +2.69) verified READY and combined green (#657 #659 on 76dcaa48); awaiting maintainer merge.

## Acceptance

- The terminal Stage 4 review post (approval or budget exhaustion) includes a per-iteration history section: each
  earlier iteration's findings (id, severity, file:line, one-line summary) and the resolver outcome for each (applied
  with commit sha, or rejected with reason). Test covers a two-iteration loop where iteration 1 had findings.
- Non-final iterations are still never posted on their own (beans 0260/0288 behaviour kept). Existing posting tests stay
  green.

## Resolution

Delivered via [PR #659](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/659) and merged into `main`
(`f830ab125eabc548dadfc72fab64f00a6e30f8f0`, head `54dc979e71cc90cad9162465c40412d65988509e`, merged
`2026-12-07T11:17:09Z`; `MAIN GREEN` on `1e6aa04b`):

- **Key Deliverables**: Added terminal Stage 4 review iteration history reporting across
  `apps/sandbox-executor/src/sandbox_executor/flow/review/iteration_history.py`, `flow/review/loop_finalize.py`, and
  `review_report.py` so the final consensus post records earlier iterations' findings and resolver outcomes while
  keeping non-final iterations off GitHub.
- **Verification & Tests**: Added/updated `tests/flow/review/test_iteration_history.py`,
  `tests/flow/review/test_posting_terminal.py`, and `tests/test_review_report.py`; all 18 CI checks green on head
  `54dc979e` (`17 SUCCESS`, `1 NEUTRAL` `CodeQL`).
- **Holon Flow Traversal**: Consensus `APPROVED` (3/3) on `88032e28`; Stage 5 calibration completed
  (`plans/I-1796636576-hac-terminal-review-iteration/P-1796636622-ANA-G4N_calibration.md`, EV `55.02` predicted /
  `57.71` actual, delta `+2.69`, Bug EV Drag `0.00`).
