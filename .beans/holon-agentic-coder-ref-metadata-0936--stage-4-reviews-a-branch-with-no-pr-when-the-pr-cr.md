---
# holon-agentic-coder-ref-metadata-0936
title:
  "Stage 4 reviews a branch with no PR when the PR create fails: the failure is swallowed and the consensus post fails
  at the end"
status: in-progress
type: bug
priority: high
created_at: 2026-12-10T23:19:44Z
updated_at: 2026-12-13T11:23:57Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T23:13:09Z (docs/ecosystem-audit-report-2026-12-10T23-13-09Z.md).

- Evidence: flow hac-split-preflight (bean 0746 v1, todo/flow-hac-split-preflight.log). Stage 3 pushed the execution
  branch at 17:13:59Z; Stage 4 logged "Empty-diff guard passed" at 17:14:31Z and "Starting review iteration 1/4" at
  17:14:38Z with no "PR create successful" line between them (every other window flow logs one, e.g. split-preflight-v2
  at 18:16:57Z). It ran 4 review iterations (about 34 min) on a branch with no pull request. At 17:48:24Z the consensus
  post failed with "no pull requests found for branch", the halted-PR draft/on-hold step logged "Failed to inspect PR"
  twice, and no PR exists for that branch on GitHub.
- Cause in the engine: `flow/review/loop_iteration.py` `_prepare_target_and_pr` calls `create_or_update_pr`, logs only
  when `success` is true, ignores a `success: False` result and logs an exception at debug level ("Non-fatal PR
  create/update in review loop"). The failure reason is lost; the window had GitHub 5xx errors at 15:48-15:50Z (beans
  0926, 0916), so a transient create failure is the likely cause.
- Cost: the maintainer could not see the flow's work, the halted-PR rule (draft + on-hold comment) could not run, and a
  scope halt that reviewers flagged at iteration 1 ran to the iteration budget before anyone could read it.
- HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/review/loop_iteration.py` (with
  `transient_infra.retry_transient_infra`, which bean 0930 / PR #791 extends to HTTP 5xx).
- 2026-12-10T23:55:24Z: Drafted intent hac-pr-create-halts-review (todo/intent-0936-hac-pr-create-halts-review.json,
  prototype todo/prototype-hac-pr-create-halts-review.patch, 4 files): new top-level review_pr_open.py runs the create
  through retry_transient_infra and returns a named 'PR create failed' reason that becomes infra_error, so Stage 4 halts
  before iteration 1; the broad except moves into loop_iteration._attempt_pr_create. Suite 15099 passed on ef7281bb0 and
  15031 passed with the patch on the PR #791 head, lint green. launch_readiness: no Refused, only overlap is PR #791 on
  tests/test_review_loop_ensemble.py, so launch after #791 merges. EV 38, P(clean) 0.85. Not launched.
- 2026-12-13T11:23:57Z: PR #800 flow-complete (consensus 3/3, Stage 5 calibrated, CI green at cbf50200, non-draft,
  CLEAN) and Ready-to-merge comment posted; as of 2026-12-13T11:45Z GitHub still reports state OPEN with no mergedAt -
  post-merge waits on the actual merge (watcher armed)

## Acceptance

- A failed PR create or update in Stage 4 logs a warning with the gh error text, never only at debug level.
- The create goes through `transient_infra.retry_transient_infra` (5xx and network errors retried).
- When no PR exists for the review target after the retries, Stage 4 stops before review iteration 1 with a named
  failure ("PR create failed: ...") instead of reviewing a branch with no PR; a resume retries the create.
- Tests with a fake gh cover: create fails then succeeds on retry (review proceeds, one success line), create fails
  persistently (Stage 4 fails before any reviewer runs), and create raises (warning logged, same failure).

## Resolution
