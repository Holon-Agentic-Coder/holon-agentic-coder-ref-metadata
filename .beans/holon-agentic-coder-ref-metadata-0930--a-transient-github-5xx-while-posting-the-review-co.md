---
# holon-agentic-coder-ref-metadata-0930
title: "A transient GitHub 5xx while posting the review consensus halts Stage 4 and the wrapper verify"
status: completed
type: task
priority: normal
created_at: 2026-12-10T15:53:44Z
updated_at: 2026-12-11T00:09:17Z
---

## Notes

2026-12-10 about 15:48-15:50Z two HAC flows stopped on GitHub errors, not code: 0926 (PR #786) halted Stage 4 after 108
min of review because posting the consensus comment got `HTTP 504: Gateway Timeout` from api.github.com/graphql (after
the expected 422 self-approval fallback), with no retry; 0916 (PR #782) exited 0 but the wrapper's verify could not read
the PR diff ("Could not read the diff of PR #782"), so its deliverables were reported incomplete. Both calls succeed a
minute later. Rate limits were far from exhausted.

HAC home: the engine's GitHub client (review posting, PR diff reads) retries transient 5xx/timeouts with backoff before
failing a stage; the harness wrapper's verify step does the same.

- 2026-12-10T17:07:11Z: Intent drafted: todo/intent-0930-hac-gh-transient-retry.json (slug hac-gh-transient-retry, 6
  files: transient_infra.py, flow/pr_changed_files.py, tests/test_posting_transient_retry.py,
  tests/flow/test_pr_changed_files_retry.py, tests/flow/test_in_flight.py, tests/test_review_loop_ensemble.py), coverage
  todo/intent-coverage-0930-hac-gh-transient-retry.json, prototype todo/prototype-hac-gh-transient-retry.patch on
  base 88476499. Seam: the existing retry_transient_infra used by flow/review/posting.py gains HTTP 500/502/503/504 and
  gateway/unavailable texts and a 3-retry (5,15,30 s) schedule; pr_changed_files reuses it with injectable sleep_fn;
  wrapper verify excluded as out of scope. Full suite 15021 passed 0 failed 10 skipped (one load flake in
  test_executor_identity_isolation passed alone and on rerun); lint exit 0 (shallow wrappers 108/310 equal to base);
  launch_readiness exit 0, no Refused. Predicted EV 40, P(clean) 0.80, F3 3.8, F4 9.1. Not launched.
- 2026-12-10T17:13:50Z: Harness part delivered in 4f0ef32: holon_flow verify step (new
  .agents/skills/holon_flow/scripts/gh_retry.py, used by run_holon_flow.py for gh pr list/diff/view/checks) retries HTTP
  5xx and network timeouts 3 times with 5/15/45 s backoff, logging each retry, before reporting deliverables incomplete;
  tests/test_flow_gh_retry.py covers 503-clears-on-retry, persistent 503 reported, non-transient not retried. Bean stays
  open for the HAC flow part.
- 2026-12-10T18:09:47Z: PR #791 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/791), head
  5649cfaf82c87530c9dc563cc25e347aadd2a9de, review consensus approved (3 of 3 reviewers APPROVED at iteration 1),
  calibrated (plans/I-1796922617-hac-gh-transient-retry/P-1796922650-CLA-CO5.5_calibration.md in PR diff), model
  claude-agent/claude-opus-5-5

## Acceptance

- Review consensus posting and PR diff reads retry HTTP 5xx and network timeouts at least 3 times with backoff before
  failing, and log each retry.
- A transient error that clears within the retries never halts Stage 4 or marks a wrapper run incomplete.
- Tests cover a 504 that clears on retry and one that persists.

## Resolution

Delivered via [PR #791](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/791) and merged into `main`
(`6c4d9119`):

- **Key Architectural Deliverables**: `retry_transient_infra` in `transient_infra.py` retries transient HTTP 5xx and
  network timeouts with backoff and logs each retry; PR diff reads and review posting use it.
- **Verification & Tests**: `test_posting_transient_retry.py` covers a 504 that clears on retry and one that persists;
  review ensemble and in-flight tests updated. CI on the merge head (`f31c0f20`) green on all non-macOS jobs.
- **Holon Flow Traversal**: intent, plan, execute, review (approved 3 of 3), and calibration completed.
