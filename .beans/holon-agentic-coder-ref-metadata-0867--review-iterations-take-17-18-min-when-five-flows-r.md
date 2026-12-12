---
# holon-agentic-coder-ref-metadata-0867
title:
  "Review iterations take 17-18 min when five flows review at once against 7.4 min alone, and the review container log
  is buffered so the cause cannot be read"
status: completed
type: bug
priority: normal
tags:
  - flow
  - stage-4
  - performance
created_at: 2026-12-09T12:46:00Z
updated_at: 2026-12-10T04:19:55Z
---

## Notes

Found by the 2026-12-09T12:42:32Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-09T12-42-32Z.md`).

### Evidence (flow logs `todo/flow-hac-*.log`, review-loop lines)

- `hac-tests-npm-offline` ran its iteration 1 review alone at `11:21:33Z`, a full review: `7.4 min`. Earlier window
  flows measured `7.0-7.6 min` (report `2026-12-09T11-58-40Z`).
- Between `11:45:57Z` and `12:05:35Z` five flows reviewed at once, `15` opus reviewer sessions in total. Their
  iterations took `18.1` (`#708`), `17.6` (`#709`), `17.1` (`#710`), `17.1` (`#711`, `11:48:30Z-12:05:35Z`) and
  `16.8 min` (`#707` iteration 2). The `#707` iteration was a scoped review of a `3`-line delta and still took as long
  as the full reviews, so the time does not depend on the size of the diff.
- CI was not the wait. On every approved head the last check finished before the review summary: `#708` CI done
  `11:54:46Z`, summary `12:03:34Z`; `#710` CI done `11:59:43Z`, summary `12:04:24Z`.
- Three flows reviewing at once at about `12:30Z` took `8.7 min` (`hac-pr-title-names-the-slice`) and `10.3 min`
  (`hac-first-push-survives-prune`).
- The cause cannot be read. All output of the review-loop container is printed at container exit under one timestamp:
  the three `claude ... -p` command lines and the summary all show `12:03:34Z`. So per-reviewer start and end, API
  latency or retry, host CPU (each container runs with `--cpus=2`) and any in-container test run are not measured. The
  summary's `CI Checks: 13 total, 1 passed, 11 pending` is also a snapshot from container start, not from the verdict.

### Proposed change

1. Stream the review-loop container output line by line with real timestamps, and log each reviewer's start, end, exit
   and token count (this extends the per-reviewer row of bean `0412`).
2. Once the cause is measured: if it is API or host contention, add an engine-wide limit on concurrent reviewer
   ensembles (for example a host-level semaphore under `~/.holon/`) so that two ensembles run at full speed instead of
   five at 40%. Otherwise fix the measured cause.
3. Refresh the `CI Checks` line of the summary when the verdict is written.

### Expected gain and cost

- Gain: about `10 min` per flow per review iteration whenever four or more flows reach Stage 4 together (the usual case
  with backfill). Cost: logging changes in the review dispatcher, plus a small semaphore if contention is confirmed.
- 2026-12-09T14:22:56Z: Slice 1 drafted on HAC origin/main 2e34eba8: todo/intent-0867-hac-review-log-streams-live.json
  (touch set entrypoint/role_dispatcher.sh, review_ensemble.py, tests/test_review_live_log.py new). role_dispatcher.sh
  exports PYTHONUNBUFFERED=1 so role output streams live; run_reviewer's start line and _logged's end line (status,
  elapsed s, counts) go through a private _announce that also prints a UTC-stamped copy when no log handler is
  configured (the review-loop container configures none, so these lines never reached the flow log). Full-suite-forced
  fix baked in: setting the variable in launcher/container_env.forwarded_env failed 6 tests of
  test_container_launch_characterisation.py (pinned docker argv), so the intent forbids it. FULL suite (uv run task
  test, NPM_CONFIG_OFFLINE=true) 14685 passed, 11 skipped, 0 failed; task lint green. intent-check Missing none
  (advisory only); launch_readiness exit 0 (no overlap, 3 files); intent_coverage COVERED
  (todo/intent-coverage-0867.json; audit-attribution and ensemble-limit items excluded as later slices). Needs a role
  image rebuild after merge. Not launched.
- 2026-12-09T15:51:43Z: PR #720 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/720), final head
  f0b47aaf649259ff37e78de5b5b3ffbab55d1182; review approved iteration 1 by 3 claude-opus-5-5 reviewers (critical 0,
  important 0, nit 0) on 535a67e, approval stands after the head moved; calibrated
  (plans/I-1796826957-hac-review-log-streams-live/P-1796826988-CLA-CO5.5_calibration.md in PR diff, calibrated branch on
  E-1796827164-CLA-CO5.5); model claude-opus-5-5 via claude-agent; final head CI success, MERGEABLE/CLEAN; the macOS
  build cancelled once was re-run by the engine.
- 2026-12-09T20:56:24Z: Post-merge 2026-12-09: slice 1 merged as PR #720 (live per-reviewer start and end lines with own
  UTC times). Still open: the audit-attribution item (log shows whether a slow iteration waited on model API, CPU or
  tests) and the 1.5x contention measurement on a batch of four or more flows.
- 2026-12-09T21:58:56Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md):
  the same contention shows in Stage 3. Window HAC execute median is 1,368 s (previous window 678 s). The 9 flows that
  executed together in 14:35-16:45Z took 1,344-1,862 s. Flows executing in 18:20-20:24Z with 4 or fewer in flight took
  729-804 s. #720 (review log streams live) merged; the Stage 3 test-time split is in flight as #734
  (hac-s3-test-time-logged). Re-measure both once #734 lands before deciding a cap on concurrent heavy stages.
- 2026-12-10T00:28:12Z: Slice 2 drafted on HAC origin/main a291d30a: todo/intent-0867-hac-s4-ci-line-at-verdict.json
  (coverage todo/intent-coverage-0867-hac-s4-ci-line-at-verdict.json, prototype
  todo/prototype-hac-s4-ci-line-at-verdict.patch). Touch set: flow/review/verdict.py (new private _ci_at_verdict_line),
  flow/stages/review.py (import + existing accounting loop, stays 349/350 lines),
  tests/flow/stages/test_review_ci_at_verdict.py (new). After the Stage 4 loop the host logs '[Review Loop] CI at
  verdict : N total, P passed, F failed, Q pending (source)' (or 'not measured (reason)') from loop_res ci_checks, the
  status the host settled and decided the verdict on, instead of only the container's pre-settle snapshot. No new probe;
  container and CLI summaries unchanged. Added slice 2 acceptance section. Callers checked (git grep):
  _review_loop_with_step_down has 1 production caller (_run_review_stage_body) and test_pr_halt.py (no log assertion).
  FULL suite (uv run task test, NPM_CONFIG_OFFLINE=true) 14828 passed, 10 skipped, 0 failed; task lint green (budgets,
  self-explaining, shallow wrappers 256/310, mypy). coverage_refusal None, full_suite_refusal None; launch_readiness
  exit 0, 'No overlap ... for 3 file(s).'; holon intent-check advisory listed verdict.py and stages/review.py as
  Missing. Still open: audit attribution (model API / host CPU / tests) and the 1.5x contention cap. origin/main has
  since moved to 94b05dce, with no change to the 3 files. Not launched.
- 2026-12-10T03:28:14Z: PR #750 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/750, head 3a3addbf48e3,
  approved (3/3 ensemble consensus, review on 990474f6f3), calibrated
  (plans/I-1796862632-hac-s4-ci-line-at-verdict/P-1796863402-CLA-CO5.5_calibration.md), CI 18/18 pass, MERGEABLE/CLEAN,
  model claude-opus-5-5 via claude-agent; first wrapper killed by REPL limit at 02:30Z, resumed once from checkpoint

## Acceptance

- The flow log shows per-reviewer start and end times with their own timestamps, read from a live (not buffered) stream.
- An audit can tell from the log whether a slow iteration waited on the model API, host CPU or tests.
- If contention is confirmed, concurrent review iterations stay within `1.5x` the solo time, measured on a batch of four
  or more flows.

## Resolution

Delivered via [PR #750](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/750) and merged into `main`
(`c42250fc`):

- **Key Architectural Deliverables**: slice 2. The Stage 4 flow log gains one `CI at verdict` line with the total,
  passed, failed and pending counts and the source of the CI status the host measured when it decided the verdict; an
  unmeasured status logs `not measured` with its reason. Slice 1 (live per-reviewer start and end lines) was delivered
  earlier by PR #720.
- **Verification & Tests**: `pr_readiness.py 750 --record` READY (head `3a3addbf`, review `APPROVED` on `990474f6`,
  calibrate success, all 18 checks `SUCCESS`).
- **Holon Flow Traversal**: all 5 stages completed; the first wrapper was killed by a REPL limit and the flow resumed
  once from checkpoint.
- **Not delivered by #750**: the audit-attribution item and the 1.5x contention measurement on a batch of four or more
  flows (acceptance items of slice 3 and later).

## Acceptance (slice 1: the review log streams live with each reviewer's own times)

- The flow log shows each reviewer's start and end with its own UTC time, and the end line carries the status, the
  elapsed seconds and the finding counts, read from a live stream instead of a block printed when the container exits.
- Every role container started through role_dispatcher.sh runs with PYTHONUNBUFFERED=1, and the docker argv of every
  role launch is unchanged, so apps/sandbox-executor/tests/test_container_launch_characterisation.py passes unchanged.
- When a log handler is configured (the host CLI, pytest) the reviewer lines go to the handler with exactly today's text
  and nothing extra is printed, so apps/sandbox-executor/tests/test_review_ensemble.py passes unchanged.

## Acceptance (slice 2: Stage 4 logs the CI checks its verdict was decided on)

- After the Stage 4 review loop, the flow log shows one `CI at verdict` line with the total, passed, failed and pending
  counts and the source of the CI status the host measured when it decided the verdict, instead of only the container's
  earlier CI snapshot.
- An unmeasured CI status logs `not measured` with its reason.
