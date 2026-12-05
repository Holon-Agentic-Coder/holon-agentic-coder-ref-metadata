---
# holon-agentic-coder-ref-metadata-0771
title:
  "Final Stage 4 PR review omits earlier iterations' findings and their resolutions, so fixed findings are invisible on
  GitHub"
status: todo
type: bug
priority: normal
tags:
  - flow
  - review-loop
  - holon-agentic-coder
created_at: 2026-12-05T14:18:10Z
updated_at: 2026-12-05T14:18:38Z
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

## Acceptance

- The terminal Stage 4 review post (approval or budget exhaustion) includes a per-iteration history section: each
  earlier iteration's findings (id, severity, file:line, one-line summary) and the resolver outcome for each (applied
  with commit sha, or rejected with reason). Test covers a two-iteration loop where iteration 1 had findings.
- Non-final iterations are still never posted on their own (beans 0260/0288 behaviour kept). Existing posting tests stay
  green.

## Resolution
