---
# holon-agentic-coder-ref-metadata-0424
title: "A transient DNS or Docker failure ends the review stage and throws away finished reviewer work"
status: completed
type: bug
priority: high
tags:
  - flow
  - review
  - reliability
  - holon-agentic-coder
created_at: 2026-11-24T12:58:00Z
updated_at: 2026-12-10T07:38:56Z
---

## Problem

At 2026-11-24T12:52:22Z the host lost DNS for a short time. Two flows failed in the same second:

- Bean 0405 (PR #275): Stage 4 failed with "Reviewer ensemble container dispatch exited with code 125 without writing
  results" after 12.5 minutes of iteration 1. The three reviewers' work was lost; the resume at 12:53:01Z started
  iteration 2 from nothing.
- Bean 0403 (PR #272): iteration 4 ended `verdict FAILED` after 4.5 minutes, and the ledger push failed with
  `ssh: Could not resolve hostname github.com`.

Both wrappers relaunched within 50 seconds, so the network was back at once. The same signatures appear at
2026-11-23T21:17:09Z (exit 125) and 2026-11-24T06:23:58Z (Stage 3 failed on the same DNS error), and on 2026-11-21
(ledger push).

## Goal

- The engine classifies these as transient infrastructure failures: `docker run` exit 125, DNS resolution failure,
  connection reset or refused to github.com or the model API.
- A transient failure is retried in place with backoff (for example 3 tries over 2 minutes) before the step fails. It
  does not count as a review iteration, and reviewer results already written are kept.
- A reviewer container writes each reviewer's result as soon as that reviewer finishes, so a later failure of the
  ensemble container loses at most the unfinished reviewers.
- The log names the failure as transient infrastructure, with the retry count.

## Expected gain

12.5 minutes of reviewer time and one iteration on PR #275 in this event alone; the previous audit counted 3 iterations
(22 minutes) of infrastructure churn.

## Notes

- Related: Bean 0384 (stall budget), Bean 0417 (wrapper completion gate), Bean 0421 (OOM kill, a different
  infrastructure failure).
- 2026-12-08T10:13:52Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md): Stage 3 host push of
  `0810` failed `3` attempts inside `3 s` (`21:25:26Z-21:25:29Z`, `ssh: Could not resolve hostname github.com`) during a
  host DarkWake and ended `stage:execute` as failed after `24.5 min` of finished executor work; the push retry has no
  backoff long enough to outlive a transient DNS loss. Host-sleep prevention is bean `0818`.
- 2026-12-08T10:25:11Z: Slice hac-host-push-dns-backoff readied on HAC main f238db02: none of the six acceptance items
  is delivered (no is_transient_infra_failure / retry_transient_infra, posting.py has no retry, no exit-125 retry). This
  slice covers only the host push part (audit note + 'retries transient ledger push DNS errors' of the Slice 2 item):
  push_commit in flow/host_remote.py gets a 6-attempt 5/10/20/40/45 s schedule for transient network failures. Remaining
  after it: classifier + retry wrapper + posting.py retry, reviewer/resolver exit-125 retry with per-reviewer
  persistence, resolver partial-edit preservation, and the direct Stage 5 pushes (calibrate_sync.py,
  calibrate_rebuild.py, stage5_test_failure.py). Scope: host_remote.py,
  tests/flow/test_host_push_retry_record_branch.py, new tests/flow/test_host_push_transient_network.py;
  launch_readiness: no overlap; intent-check 'missing' lists only the new test file already in scope; proposed
  companions not added (no caller changes; private _push_commit_once kept by constraint).
- 2026-12-08T11:28:18Z: Slice hac-host-push-dns-backoff finished all 5 stages: HAC PR #686 (head 071d2223), Stage 4
  consensus 3/3 APPROVED (0/0/0) at iteration 1, calibration
  plans/I-1796725533-hac-host-push-dns-backoff/P-1796725565-ANA-G4N_calibration.md in the PR diff (EV predicted 66.14,
  actual 69.67), CI 18/18 pass, MERGEABLE/CLEAN; awaiting maintainer merge. Delivers the host push part only
  (push_commit: 6 attempts, waits 5/10/20/40/45 s on DNS/connection failures, logged as transient infrastructure). Bean
  stays open for: classifier + retry wrapper + posting.py retry, reviewer/resolver exit-125 retry with per-reviewer
  persistence, resolver partial-edit preservation, direct Stage 5 pushes.
- 2026-12-08T11:33:34Z: Slice hac-host-push-dns-backoff merged: HAC PR #686 merged into main as f9446c09
  (flow/host_remote.push_commit retries a failed host push PUSH_ATTEMPTS = 3 times with backoff on transient network
  errors; tests/flow/test_host_push_transient_network.py). pr_readiness --record: READY, head 071d2223, APPROVED on
  ea014adb, calibrate=success, 18/18 merge-time checks green. Worktree flow-hac-host-push-dns-backoff and its
  I-1796725533 branches pruned (PRUNED CLEAN). Bean stays in-progress: five of six acceptance items remain (shared
  classifier/retry wrapper and posting retry; reviewer/resolver exit-125 retry with per-reviewer persistence; preserving
  resolver partial edits; Stage 5 direct git pushes).
- 2026-12-09T01:09:35Z: Slice hac-posting-transient-retry (shared classifier + retry helper + posting.py retry)
  re-validated on HAC main 8a937b51: posting.py unchanged since bc9eec7d (167 lines), the two new files absent, main CI
  green, launch_readiness no overlap, intent-check missing lists only the two new files in scope; proposed test
  companions left out (existing posting tests must pass unmodified). Launching on claude-agent/claude-fable-5-2.
- 2026-12-09T05:13:30Z: PR #700 (HAC) head 1517559a approved by Review Loop (iter 3, opus-5-5), calibrated (fable-5-2
  then opus-5-5 fallback), CI green, MERGEABLE/CLEAN; merged by maintainer thomashan at 05:09:18Z (merge commit 7815dfe)
- 2026-12-09T05:21:03Z: Post-merge 2026-12-09: PR #700 merged (posting retry with the shared transient classifier; merge
  commit 7815dfe2). Still open, the deferred slice 2 items: reviewer ensemble container dispatch retries exit 125 in
  place and persists each reviewer result as it finishes; ledger push DNS errors retried; resolver exit 125 or
  unexpected EOF retried with backoff, and the halt preserves partial edits. Stays in-progress.
- 2026-12-09T11:17:37Z: Slice 3 drafted on HAC origin/main 9011e896:
  todo/intent-0424-hac-role-exit125-retry-in-place.json (touch set flow/dispatch.py, flow/dispatch_retry.py new,
  tests/flow/test_dispatch_transient_retry.py new). _dispatch_role retries a reviewer, resolver or conflict-resolver
  container that exited 125 and changed nothing (result file unchanged, its worktree clean, no new commit), backoff 5/30
  s, 3 tries. Prototyped in a throwaway detached worktree (patch scratchpad proto-0424-9011e896.patch): 6 new tests
  pass; guard fixed to inspect the dispatcher's effective target_worktree (conflict resolver passes its own); 952
  dispatch/ensemble/resolver/conflict-resolver/import-cycle/export-map tests pass; task lint green. holon intent-check
  Missing none (exit 1 on 32 advisory importer proposals only); launch_readiness exit 0 (no overlap, 3 files);
  intent_coverage COVERED. Disjoint from flows 0846 0826 0856 0857 0858 and queued 0859. Later slices: per-reviewer
  persistence, resolver partial-edit preservation on exhaustion, engine-ready wait before a try. Not launched.
- 2026-12-09T12:28:52Z: PR #709 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/709), head
  9146827ab07cd3a168a759ad200ff433767ad3aa; approved at iteration 1 (3/3 reviewers APPROVED, 0 findings); calibrated
  (calibration report plans/I-1796815236-hac-role-exit125-retry-in-place/P-1796815288-CLA-CO5.5_calibration.md,
  /calibrated branch); model claude-agent/claude-opus-5-5; CI green on final head; MERGEABLE/CLEAN; not merged
  (maintainer merges).
- 2026-12-09T12:41:08Z: Slice 1 (transient infra classification and in-place retry) delivered by merged PR #709 (merge
  17684f45). Slice 2 (reviewer dispatch exit 125 retry, resolver retry) remains deferred; stays in-progress.
- 2026-12-09T14:12:05Z: Slice 4 drafted on HAC origin/main 2e34eba8: todo/intent-0424-hac-retry-waits-for-engine.json
  (touch set flow/dispatch_retry.py, flow/dispatch.py, tests/flow/test_dispatch_engine_ready.py new). Each in-place
  retry of a 125 container that changed nothing now waits for 'docker info' to answer (5 s polls, 300 s ceiling, waited
  time counted from the poll so a patched sleep ends the loop); only the real dispatcher waits (context.dispatcher
  None), injected dispatchers never probe. Prototype: 15 new tests + test_dispatch_transient_retry.py pass, task lint
  green; FULL suite (uv run task test, NPM_CONFIG_OFFLINE=true) 14665 passed, 10 skipped, 1 failed:
  test_flow_watchdog.py::test_spawn_detached_runs_child_in_worktree_and_appends_log (ChildProcessError under two
  concurrent full suites; passes alone and with the new tests; environmental). intent-check Missing none (35 advisory
  proposals); launch_readiness exit 0 (no overlap, 3 files); intent_coverage COVERED (todo/intent-coverage-0424.json,
  slice 3 kept as .slice3.json). Later slices: per-reviewer persistence, resolver partial-edit preservation. Not
  launched.
- 2026-12-09T18:16:34Z: Slices 5 and 6 drafted on HAC origin/main e66753a8 (CF-0175, CF-0178): the remaining direct
  Stage 5 git pushes retry transient network failures. Slice 5 todo/intent-0424-hac-s5-publish-push-retry.json (touch
  set flow/host_remote.py new private _retry_transient_push, flow/calibrate_sync.py three publish pushes,
  tests/flow/test_stage5_push_transient_network.py new): same 5/10/20/40/45 s schedule and markers as push_commit,
  today's argv and calibrate_sync's own run_git kept. Forced fix baked in: a first prototype via push_branch failed 8
  tests (test_stage5_merged_pr.py, test_calibrate_final_head_ci.py pin calibrate_sync.run_git argv). Callers:
  publish_calibration only from flow/stages/calibrate.py; push_commit/push_branch unchanged. FULL suite (uv run task
  test, NPM_CONFIG_OFFLINE=true) 14688 passed, 10 skipped, 0 failed; lint green. Slice 6
  todo/intent-0424-hac-s5-failure-row-push-retry.json (touch set flow/github/stage5_test_failure.py,
  tests/flow/github/test_stage5_test_failure_push_retry.py new): the test-failure row push goes through push_branch;
  _commit_and_push_ledger is called only via record_stage5_test_failure from ci_reverify. FULL suite 14685 passed, 10
  skipped, 0 failed; lint green. Both: intent-check Missing none (advisory only), launch_readiness exit 0,
  intent_coverage COVERED with todo/intent-coverage-0424.slice5.json / .slice6.json (copy the matching one to
  todo/intent-coverage-0424.json before launch; the live file currently holds the slice 4 version). Pairwise disjoint.
  Patches todo/prototype-hac-s5-publish-push-retry.patch, todo/prototype-hac-s5-failure-row-push-retry.patch. Out of
  both: the --force-with-lease rebuild push (calibrate_rebuild.py) and the calibration follow-up branch push. Not
  launched.
- 2026-12-09T18:27:37Z: PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/719, head
  cb710c62a221aa8cc1187175e38311e119c07510, approved (3/3 reviewers APPROVED, 0/0/0 open), calibrated (calibrated branch
  E-1796827091-CLA-CO5.5; calibration report covers execution head b37a575f14ff), model claude-opus-5-5 via
  claude-agent, CI green, MERGEABLE/CLEAN, not draft
- 2026-12-09T19:22:15Z: PR #732 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/732), head ef8e22a79,
  review 3/3 APPROVED at iteration 1 (0 critical/important/nit), calibrated
  (plans/I-1796840391-hac-s5-failure-row-push-retry/P-1796840423-CLA-CO5.5_calibration.md in PR diff), model
  claude-agent/claude-opus-5-5, CI 18/18 pass, MERGEABLE/CLEAN
- 2026-12-09T19:25:15Z: PR #731 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/731), head
  8e97c35a66293dc968653d02dc11a81e198ea5fa; review approved (3 reviewers, claude-agent/claude-opus-5-5, consensus
  approval); calibrated (plans/I-1796840145-hac-s5-publish-push-retry/P-1796840180-CLA-CO5.5_calibration.md); final head
  CI success; MERGEABLE/CLEAN; model claude-agent/claude-opus-5-5
- 2026-12-09T20:56:24Z: Post-merge 2026-12-09: slices 4 (#719), 5 (#731) and 6 (#732) merged; slices 1 and 3 delivered
  earlier (#709, and the exit-125 role retry). Slice 2 item 'reviewer ensemble persists each reviewer result as soon as
  it finishes' is not confirmed in any merged PR, so the bean stays in-progress.
- 2026-12-10T00:28:45Z: Slice 2a drafted (per-reviewer persistence, no reuse):
  todo/intent-0424-hac-reviewer-result-saved-early.json, slug hac-reviewer-result-saved-early, coverage
  todo/intent-coverage-0424-hac-reviewer-result-saved-early.json. Touch set
  apps/sandbox-executor/src/sandbox_executor/review_ensemble.py,
  apps/sandbox-executor/src/sandbox_executor/reviewer_result_store.py (new),
  apps/sandbox-executor/tests/test_reviewer_result_store.py (new). run_ensemble saves each dispatched reviewer's
  serialized result to <worktree git dir>/holon-reviewer-results/iter-<n>/reviewer-<i>.json (head_sha, iteration,
  reviewer; tmp + os.replace) the moment it finishes; the git dir is mounted rw at its host path in the review-loop
  container and sits outside the working tree, so a container death loses only unfinished reviewers and no later
  reviewer sees saved results. Best effort: no git dir or write failure logs a warning and the ensemble is unchanged.
  Remaining: reuse saved results on resume (dispatch only missing reviewers, check head_sha), resolver partial-edit
  preservation. Base HAC main a291d30a prototyped (origin/main later 94b05dce, no change to scope files). FULL suite (uv
  run task test, NPM_CONFIG_OFFLINE=true) 14832 passed, 10 skipped, 0 failed; uv run task lint green (forced fix:
  121-char why line split). Callers: run_ensemble only from flow/review/loop_iteration.py (in container);
  serialize_reviewer_result unchanged; existing run_ensemble tests use repo_dir without .git. launch_readiness exit 0,
  No overlap for 3 files, no Refused; coverage_refusal None; holon intent-check Missing none (12 advisory proposals).
  Patch todo/prototype-hac-reviewer-result-saved-early.patch. Not launched.
- 2026-12-10T02:30:25Z: Slice 2 intent todo/intent-0424-hac-reviewer-result-saved-early.json is superseded, not to be
  launched alone: under the 2026-12-10 maintainer direction for bigger slices it was folded into the bean 0793 intent
  todo/intent-0793-hac-resume-keeps-done-reviewers.json. That intent saves each reviewer's result as it finishes and, on
  a resume with an unchanged head, reuses the finished reviewers and dispatches only the missing ones. Full suite on HAC
  c44abf49: 14861 passed, 0 failed. Still open here: resolver exit-125 partial-edit preservation.
- 2026-12-10T04:57:54Z: #746 merged (resume keeps done reviewers, main d717d4ac): the Slice 2 persist-as-finished clause
  is ticked. Still open: the transient-infrastructure retry (is_transient_infra_failure, retry_transient_infra, posting
  retry, exit-125 dispatch retry, ledger push DNS retry) and resolver partial-edit preservation.
- 2026-12-10T05:26:29Z: Remaining item intent drafted: todo/intent-0424-hac-resolver-partial-edits-kept.json (slug
  hac-resolver-partial-edits-kept). The transient-infra retries are already on main (classifier + posting retry #700,
  role exit-125 retry in place #709 + engine wait #719, push DNS retries #686/#731/#732), so coverage excludes them as
  delivered. This slice: a failed resolver pass (main loop and carried pre-pass) saves its partial edits as one binary
  patch under <git dir>/holon-resolver-partial/ (scratch index, apply --check --reverse), restores those paths to HEAD,
  keeps host ledger rows untouched, names the patch in the halt error; 4 files (new resolver_partial_edits.py,
  loop_resolver_step.py +2, carried_findings.py 334/350, new test file 8 tests). Prototype on HAC main f0077adb6: full
  uv run task test 14900 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-resolver-partial-edits-kept.patch. launch_readiness --bean 0424 exit 0 no overlap; flow
  diffs/scopes checked by hand; intent-check Missing none. Not launched.
- 2026-12-10T06:43:28Z: PR #763 head 56884622c99d93d53db03c17f29ee57f554013bb; review approved (iteration 2 clean after
  iteration 1 nit); calibrated (plans/I-1796880582-hac-resolver-partial-edits-kept/P-1796880642-CLA-CO5.5_calibration.md
  on .../calibrated); model claude-agent claude-opus-5-5; final-head CI success; MERGEABLE/CLEAN, not draft
- 2026-12-10T07:34:59Z: #763 merged (hac-resolver-partial-edits-kept).
- 2026-12-10T07:38:56Z: 2026-12-10: Delivered on main. Slice 1 (transient_infra.retry_transient_infra and posting retry)
  and slices 3 and 4 (flow/dispatch_retry.py: container exit 125 retried in place after an engine wait); slice 2
  resolver partial edits saved as a patch (PR #763, merged 07:06Z) and reviewer results kept (PR #746); slices 5 and 6
  (calibrate_sync and stage5_test_failure pushes) go through host_remote.push_commit's transient retry schedule of 5,
  10, 20, 40, 45 s. Closed with all items ticked.

## Audit evidence, 2026-11-27T07:49Z (fifth-merge audit)

- **`holon-coherence#66` (`coherence-metrics-unification`, `07:16:26Z`):** after `13.1 min` of Stage 4 review produced
  `3/3 APPROVED (0/0/0)` verdicts, `posting.py` (`gh pr comment` and `gh pr review` via GraphQL) failed with
  `Post "https://api.github.com/graphql": read tcp 127.0.0.1:63992->127.0.0.1:8080: read: connection reset by peer`.
  Stage 4 exited `failed` immediately without retrying the transient `gh` proxy reset, discarding `3/3` approval work
  and precipitating `CF-0044`. Ensure `flow/review/posting.py` uses the in-place retry wrapper.

## Evidence, 2026-12-01T03:45:52Z (bean 0619 flow, PR #462)

- Stage 4 review halted at iteration 2 because the **resolver** container exited `125` (`unexpected EOF`). Docker was
  healthy immediately afterwards, so the failure was transient. The loop did not retry the container start, and the
  resolver's partial edits were left uncommitted in the worktree (saved by hand to
  `/private/tmp/claude-501/-Users-thomashan-git-holon-agentic-coder-ref-metadata/ad94deee-79fe-4dc3-ae1e-0efa4ff315ae/scratchpad/partial-resolver-iter2-1796094551936.patch`).
- Proposed change: retry transient container exits (`125` / `unexpected EOF`) with backoff before halting, for the
  resolver as well as the reviewer ensemble, and preserve partial resolver work (commit or save it as a patch recorded
  in the checkpoint) so a resume does not lose or trip over it.

## Evidence, 2026-12-01T04:01:37Z (fifth-merge audit: Docker engine restarts end every live stage)

- The exit `125` on PR #462 was not a single-container fault. The Docker Desktop engine restarted twice and every stage
  container in flight died with `error waiting for container: unexpected EOF` in the same second:
  - 03:04:26Z, four flows: `stage4-main-baseline-guard` (resolver, iteration 2), `coherence-bookkeeping-gate` (reviewer
    ensemble, iteration 8), `coherence-wire-log-rotation` (planner, 30.4 min into a 35 min budget) and
    `stage5-evaluator-plan-ev-sync` (planner, 15.5 min). `com.docker.virtualization` logs "starting with pid 36240" at
    03:04:29Z; what stopped the engine is not in the logs read.
  - 03:38:29Z, three flows: `coherence-wire-log-rotation` (executor, 4.8 min), `stage5-evaluator-plan-ev-sync`
    (executor, 20.9 min) and `coherence-bookkeeping-gate` (reviewers, iteration 10). `com.docker.backend` logs
    `POST /update/apply` at 03:38:19Z (Docker Desktop 4.100.1 to 4.101.0) and "shutting down engines" at 03:38:23Z.
- Cost: seven stage runs ended; 71.6 min of planner and executor work was discarded (30.4 + 15.5 + 4.8 + 20.9) plus two
  reviewer passes and one resolver pass. The hand resumes were fast (0.4 to 0.8 min after the halt, 4.7 min for #462),
  so the loss is the redone stage, not the idle time.
- For the retry in this bean: an engine restart takes longer than "3 tries over up to 2 minutes" may allow; the retry
  should wait for `docker info` to succeed before it counts a try, and it applies to the planner and executor containers
  as well as the reviewers and the resolver. Auto-resume after the halt is bean `0630`.

## Evidence, 2026-12-01T04:12:24Z (who touched Docker Desktop at the two engine restarts)

- Read: the bean `0588` flow subagent transcript, the Docker Desktop host logs (`com.docker.backend`, `electron`,
  `install.log`, `Docker.log`) and every tool call of the session between 02:50Z and 03:40Z.
- 03:04Z restart: the backend log stops at 03:04:23Z with no shutdown line, Electron logs `before-quit` and
  `app.exit(104)` at 03:04:26Z, a new backend starts at 03:04:27Z and the engine runs again at 03:04:43Z. The `0588`
  subagent only probed afterwards (`docker info` 03:04:31Z, `docker version` 03:04:46Z) and relaunched its flow at
  03:04:49Z. No agent tool call quits or restarts Docker in that window. Cause still unconfirmed.
- 03:38Z restart: the GUI sent `POST /update/apply` at 03:38:19Z, the installer sent `/app/quit` at 03:38:23Z and
  relaunched the app at 03:38:29Z. The `0588` subagent ran `open -a Docker` once at 03:38:47Z, after the relaunch: it
  followed the restart and did not cause it.
- So the subagent restarted Docker zero times and launched it once; neither engine restart is its doing. The launch was
  still outside its brief: `CF-0091` and the new preamble bullet in `.agents/subagents.md` forbid restarting, quitting,
  updating or pruning Docker from any subagent.

## Acceptance Criteria

- [x] `is_transient_infra_failure` classifies `docker run` exit `125`, DNS resolution failures, and connection
      reset/refused/timeout errors to GitHub, the local proxy, or model APIs as transient, while returning `False` for
      permanent HTTP/validation/auth failures.
- [x] `retry_transient_infra` retries transient infrastructure failures in place with configurable backoff (default 3
      tries over up to 2 minutes, injectable `sleep_fn`), logging each retry as `"transient infrastructure"` with the
      retry count and redacting secrets.
- [x] `flow/review/posting.py` (`post_review_consensus`) retries transient posting failures (both raised exceptions and
      non-posted error result dicts from `post_fn`) in place without consuming a review iteration or discarding
      consensus work, emits a single `ACT-POST` ledger record, and fails immediately with zero retries on permanent
      errors.
- [x] Unit tests in `apps/sandbox-executor/tests/test_posting_transient_retry.py` pass under `uv run pytest` covering
      transient classification, backoff retry recovery, retry exhaustion fail-closed behavior, and non-retry on
      permanent errors.
- [x] Slice 2 (deferred): reviewer ensemble persists each reviewer's result as soon as it finishes (delivered by PR
      #746).
- [x] Slice 2 (remaining): reviewer ensemble container dispatch retries exit `125` in place, and retries transient
      ledger push DNS errors.
- [x] Slice 2 also covers the resolver (evidence 2026-12-01): a resolver container exit `125` or `unexpected EOF` is
      retried in place with backoff without consuming a review iteration, and when retries are exhausted the halt
      preserves the resolver's partial edits (committed or saved as a patch named in the checkpoint) instead of leaving
      them uncommitted.

## Progress

- Started slice 1 (`review-posting-transient-retry`) to classify transient infrastructure errors and retry
  `post_review_consensus` in place with backoff without touching `flow/review/loop.py` or `tests/flow/`.
- parked 2026-11-27: halted Stage 3 after 2 re-plans on omitted `flow/lazy_exports_review.py` and
  `tests/test_review_loop.py` (`CF-0064`); expanded intent scope upfront and queued behind Bean `0607` on
  `lazy_exports_review.py`.

## Acceptance (slice 3: a role container that failed to start is retried in place)

- [x] A reviewer, resolver or merge-conflict-resolver container that exits 125 and changed nothing (result file
      unchanged, its worktree clean, no new commit) is retried in place with backoff, up to three tries, without
      consuming a review iteration; each retry is logged as transient infrastructure with the try count.
- [x] A container that exits 125 after writing its result, dirtying the worktree or committing is never retried;
      dispatches without a result file (intent creator, planner, executor) behave exactly as today.
- [x] When the retries are exhausted the last exit code is returned and the caller's existing failure handling runs.
- [x] apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical; uv run pytest and uv run task
      lint pass.

## Acceptance (slice 4: a role container retry waits for the container engine)

- [x] Before every in-place retry of a reviewer, resolver or merge-conflict-resolver container that exited 125 and
      changed nothing, the flow waits until the container engine answers, polling every 5 s; the first try is never
      delayed.
- [x] The wait is logged as transient infrastructure (one line when the engine is not ready, one when it is ready
      again), and after 300 s without an answer the try is made anyway with a give-up line, so a dead engine never hangs
      the flow.
- [x] Only the real container dispatcher waits; an injected dispatcher never probes the engine, dispatches without a
      result file behave exactly as today, and apps/sandbox-executor/tests/flow/test_dispatch_transient_retry.py passes
      unchanged.
- [x] apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical; uv run pytest and uv run task
      lint pass.

## Acceptance (slice 5: the Stage 5 calibration pushes retry a transient network failure)

- [x] A Stage 5 push of the calibrated branch or of the execution branch that fails with a transient network error (DNS
      resolution, connection reset, refused or timed out, network unreachable) is retried in place on the host push
      schedule (waits 5, 10, 20, 40, 45 s; six attempts), and each retry is logged as transient infrastructure with its
      attempt number.
- [x] A push that fails for any other reason (rejected, non-fast-forward, permission) is not retried, and
      publish_calibration returns exactly what it returns today; skip_push still makes no push.
- [x] Every Stage 5 push keeps today's argv (push -u for the calibrated branch, plain push for the execution branch) and
      goes through calibrate_sync's own run_git, so apps/sandbox-executor/tests/flow/test_stage5_merged_pr.py and
      apps/sandbox-executor/tests/test_calibrate_final_head_ci.py pass unchanged.
- [x] push_commit, push_branch and their retry schedule are unchanged, and
      apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.

## Acceptance (slice 6: the Stage 5 test-failure row push retries a transient network failure)

- [x] The Stage 5 test-failure ledger row is pushed through the host push, so a transient network failure (DNS
      resolution, connection reset, refused or timed out, network unreachable) is retried in place on the host push
      schedule (waits 5, 10, 20, 40, 45 s; six attempts) and each retry is logged as transient infrastructure.
- [x] A rejected push (non-fast-forward, over-long ref, missing workflow scope) is not retried on the network schedule;
      when the push finally fails the row stays committed locally, the record reports pushed False and head_after_push
      None, and Stage 5 continues exactly as today.
- [x] record_stage5_test_failure keeps its signature and returned keys, and
      apps/sandbox-executor/tests/test_stage5_test_failure_record.py passes unchanged.
- [x] push_branch, push_commit and their retry schedule are unchanged, and
      apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.
