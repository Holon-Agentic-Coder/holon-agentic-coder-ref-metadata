---
# holon-agentic-coder-ref-metadata-0829
title:
  "HAC macOS unit shards queue up to 13 min under 8 concurrent flows; Stage 4 CI wait reaches 814.6 s and the queue time
  is not recorded"
status: completed
type: task
priority: high
tags:
  - pipeline
  - ci
  - flow
  - holon-agentic-coder
created_at: 2026-12-08T11:44:56Z
updated_at: 2026-12-10T04:19:55Z
---

## Notes

Logged by the fifth-merge self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md`). Target
repository: `holon-agentic-coder` (workflows under `.github/workflows/`), through the Holon flow; the timing record
belongs to the engine's Stage 4 CI wait.

- **Evidence (`8` HAC flows in flight, `257` workflow runs since `2026-12-08T10:16:16Z`, `0` failures):**
  - `Test - Unit` took `470 s` median and `1,295 s` longest (`n = 23`); the three longest were `1,295 s` (`#686`),
    `1,160 s` (`#682`) and `920 s` (`#685`).
  - Run `48043869920` (`#686`, created `10:50:54Z`): `unit (ubuntu-latest)` ran `10:51:31Z-10:56:11Z` (`280 s`);
    `unit (macos-latest, shard 1 of 2)` started `10:54:51Z` (queued `3.9 min`, ran `506 s`);
    `unit (macos-latest, shard 2 of 2)` started `11:04:05Z` (queued `13.2 min`, ran `503 s`). Of the `1,295 s`, about
    `790 s` was a macOS runner queue.
  - Stage 4 CI wait after the reviewers had finished (`CI wait settled after`): `7` measured, `294.3 s` median,
    `814.6 s` longest (`#686`), then `571.1 s` (`#682`) and `392.7 s` (`#685`). The reviewers themselves took
    `7.8-10.0 min`; on `#686` Stage 4 was `1,325.1 s`, of which `814.6 s` was this wait.
  - The same queue is paid again in Stage 5 when `main` moved (`0383`: `687 s`-`838 s` on `4` flows).
- **Not measured:** the queue time itself. The log gives only the settle total; job `created -> started` had to be read
  from `gh run view --json jobs` by hand, and `patch_to_verdict_latency_seconds` stays `NOT_MEASURED` (`0759`).
- **Proposed change:** (1) the Stage 4 and Stage 5 CI wait lines record, per settled wait, the slowest check and its
  queued and running seconds (from the check run's `started_at` against the workflow run's `created_at`); (2) with that
  series, decide between running the two macOS unit shards only on the head that Stage 5 will calibrate (the Linux unit
  job stays on every head) and a workflow `concurrency` group that cancels a superseded head's macOS shards. The
  decision is the maintainer's; the bean delivers the measurement and one of the two changes.
- **Expected gain:** up to `~13 min` per flow on the Stage 4 wait at `8` concurrent flows (`~9 min` at the `#682`
  level), and the same again on each Stage 5 merged-head wait.
- **Cost:** one small engine change (log fields) plus one workflow change; the workflow change needs the maintainer's
  word because it changes what a PR head is tested on.
- **Related:** `0383`, `0400`, `0403`, `0404`, `0759`, `0813`.
- 2026-12-08T12:45:11Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): with 1-2 HAC flows in
  flight the Stage 4 CI wait after the reviewers was 81.5 s (#688) and 506.5 s (#689, review 19.1 min of which 8.4 min
  was this wait); coherence waited 0 s and 32.7 s. Queue time per check is still not recorded.
- 2026-12-08T23:50:38Z: Slice 1 drafted on HAC origin/main bc9eec7d: todo/intent-0829-hac-ci-wait-queue-run-seconds.json
  (touch set flow/github/ci_wait.py, flow/github/ci_wait_timing.py new, flow/review/loop_runtime.py,
  tests/flow/github/test_ci_wait_timing.py new). Design: the review-stage summary line gains "; slowest check NAME
  queued Qs, ran Rs" from one read-only gh run view per settled wait; private names keep lazy_exports.json unchanged.
  Not prototyped; the main risk (an existing test that settles a tracked wait through the real seams) is listed as
  assumption A3. Companions not added: CiWaitPolicy.check_timing defaults to None, so every importer of ci_wait keeps
  its output. Stage 5 wait lines are a later slice that must run after the 0383 slice 2 flow (shared Stage 5 files).
  launch_readiness exit 1 only on the solo whole-tree-ratchet flow hac-complexity-final-s5b (it holds the scan roots
  until it lands); exit 0 with --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing none, no violation,
  exit 1 on advisory companion proposals only; intent_coverage COVERED (todo/intent-coverage-0829.json). Pairwise
  disjoint from the other nine drafted HAC intents. Not launched.
- 2026-12-09T01:05:58Z: Re-validated slice 1 intent on HAC origin/main 8a937b51 (main CI green, no open PRs):
  intent-check Missing none, launch_readiness exit 0 (no overlap, 4 files), ci_wait.py 158 and loop_runtime.py 139 lines
  unchanged; intent not edited. Launching on claude-agent/claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-09T04:48:29Z: PR #699 ready: head b01bcf6a, review approved, calibrated, final-head CI success, model
  claude-opus-5-5 (claude-agent)
- 2026-12-09T05:21:03Z: Post-merge 2026-12-09: PR #699 merged (slice 1: CI wait settled line names the slowest check
  with its queued and running seconds; merge commit 64963703). Still open: acceptance item 2 (audit prints count, median
  and longest macOS queue time per window from flow logs) and item 3 (one of the two workflow changes with the
  maintainer's recorded choice). Stays in-progress.
- 2026-12-09T11:17:37Z: Slice 2 drafted on HAC origin/main 9011e896: todo/intent-0829-hac-s5-ci-wait-slowest-check.json
  (touch set flow/github/ci_final_head.py, flow/review/merged_head_gate.py,
  tests/flow/github/test_stage5_ci_wait_timing.py new): the final-head CI wait gets the timing lookup and the
  merged-head line gains the same slowest-check suffix, reusing ci_wait_timing.py unchanged. Prototyped in a throwaway
  detached worktree: full suite 14620 passed, 1 failed (test_adapter_boundary forbids shutil.which in ci_final_head.py);
  after dropping that call 1650 Stage 5/CI-wait tests + adapter boundary pass, task lint green; the intent forbids
  shutil.which. holon intent-check Missing none (exit 1 on 12 advisory proposals only); launch_readiness exit 0 (3
  files); intent_coverage COVERED. Not launched. Item 3 (workflow change) still needs the maintainer's choice.
- 2026-12-09T12:02:21Z: Audit 2026-12-09T11:58:40Z: PR #705 (hac-resolver-step-down-sticks) lost 8.0 min to a macOS
  shard cancel: 'unit (macos-latest, shard 1 of 2)' finished 'cancel' after running 901 s (11:35:28Z), the noise re-run
  re-ran both macOS shards and settled 458.8 s later (shard 2 'queued 942 s' counts from the original run's creation).
  test-unit.yml sets no timeout-minutes and no push happened, so the cancel is the hosted runner's. macOS shard cancels
  appear in 9 flow logs since 2026-12-07; the cause of a 900 s macOS cancel is not recorded anywhere.
- 2026-12-09T12:19:24Z: PR #710 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/710), head
  36080f2a21cb1cd63a1662736ccf95bed5cd14f0, review approved at c89b4ce, calibrated (report
  plans/I-1796815270-hac-s5-ci-wait-slowest-check/P-1796815322-CLA-CO5.5_calibration.md in PR diff), model
  claude-opus-5-5 on claude-agent, final-head CI success, MERGEABLE/CLEAN
- 2026-12-09T12:41:08Z: Slice 1 (queued and running seconds on the Stage 4 CI wait line) delivered by merged PR #710
  (merge 219ad227). Slice 2 and the workflow-change items remain open; stays in-progress.
- 2026-12-09T12:46:39Z: Fifth-merge audit (2026-12-09T12:42:32Z): five PRs pushed final heads at 12:05-12:07Z. On #707
  head 87e7e8c, macOS shard 1 started at 12:18:21Z (queued about 12 min) and ended at 12:26:09Z, which set its 20.3 min
  Stage 5 wait. On #709 head 9146827, macOS shard 1 started at 12:17:54Z and ended at 12:24:03Z. The ubuntu jobs of the
  same heads started 12:09-12:12Z. macOS runner queueing under concurrent flows stays the longest single wait.
- 2026-12-09T21:58:55Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md):
  macOS queue is now the largest Stage 4 cost. Window HAC flows logged macOS legs queued up to 3,797 s
  (hac-resolver-pass-timing unit shard 2), 2,596 s (s5-publish-push-retry) and 2,348 s. There were 14 Stage 4 halts on
  PENDING_CI ("CI still pending after the wait budget ... no test failed") across 9 of 17 flows, each after the full
  1,800 s budget. The Stage 4 median rose from 1,195 s to 3,341 s. #730 (0874) stops charging queue time to that budget;
  it merged at 20:53Z, so no window flow ran with it. Coherence Stage 4 on #167 took 3,236 s, with unit (macos-latest)
  queued 3,004 s. hac-s3-test-time-logged Stage 5 was refused at 21:28Z on merged-head CI still pending after 1,984 s
  (macOS legs queued after the sweep). Its engine started before #730, so check that the merged-head gate
  (merged_head_gate.py imports CiWaitPolicy) also gets the queue allowance. Item 2 now competes with the merge queue,
  which runs every macOS leg in full (see 0883).
- 2026-12-10T00:27:32Z: Slice 3 drafted on HAC origin/main a291d30a: todo/intent-0829-hac-s5-ci-queue-not-budget.json
  (coverage todo/intent-coverage-0829-hac-s5-ci-queue-not-budget.json, prototype
  todo/prototype-hac-s5-ci-queue-not-budget.patch). Checked: PR #730 gave the queue allowance only to settle_pending_ci
  (Stage 4); on main the merged-head gate (own poll loop, fixed deadline) and the final-head wait (wait_for_pending_ci
  with a 0.0 allowance) still charge runner-queue time. Touch set: flow/review/merged_head_gate.py,
  flow/github/ci_final_head.py, tests/flow/github/test_stage5_queued_allowance.py (new). Both Stage 5 default policies
  grant queued_allowance_seconds = budget; the merged-head loop extends its deadline by time in which every unsettled
  check (pending or cancelled) has status queued, capped by the allowance, and logs one credit line; the lagged-head
  commit probe maps status queued to state QUEUED. Added acceptance section slice 3. Prototype: full suite 14834 passed,
  10 skipped, 0 failed; task lint green (shallow wrappers 256/310). Callers checked (git grep): gate_merged_head_ci from
  review_restart.py x2 and merged_head_routing.py, check_final_head_ci from stages/calibrate.py; none injects a policy;
  _pr_bucket only via _commit_probe. coverage_refusal None; launch_readiness exit 0, 'No overlap ... for 3 file(s)';
  holon intent-check Missing none, 15 advisory companions. Remaining: item 2 (audit queue stats) and item 3 (workflow
  change, maintainer's choice). Not launched.
- 2026-12-10T02:52:24Z: PR #742 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/742), head 2c16ed9b,
  review consensus approved, calibrated
  (plans/I-1796862581-hac-s5-ci-queue-not-budget/P-1796862614-CLA-CO5.5_calibration.md in PR diff), final-head CI
  success, MERGEABLE/CLEAN, model claude-opus-5-5 on claude-agent; flow resumed once from checkpoint after a
  launch-timeout kill during Stage 4

## Acceptance

- Each `CI wait settled` log line in Stage 4 and Stage 5 names the slowest check with its queued and running seconds; a
  test covers a check that queued longer than it ran.
- The audit can print count, median and longest macOS queue time per window from the flow logs alone.
- One of the two workflow changes is delivered with the maintainer's recorded choice, and a PR head still gets a Linux
  unit verdict on every push.

## Acceptance (slice 1: queued and running seconds on the Stage 4 CI wait line)

- Each 'CI wait settled' log line of the review stage names the slowest check with its queued and running seconds; a
  test covers a check that queued longer than it ran.
- The suffix has one fixed form, so count, median and longest queue time per window can be computed from flow logs
  alone.
- With no timing lookup, or a lookup that fails, the summary line is byte-identical to today and the wait result is
  unchanged.
- apps/sandbox-executor/tests/test_review_ci_wait.py and apps/sandbox-executor/tests/test_review_ci_wait_loop.py pass
  unchanged, and apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.
- uv run pytest and uv run task lint pass.

## Acceptance (slice 2: queued and running seconds on the Stage 5 CI wait lines)

- The calibration-stage final-head 'CI wait settled' line names the slowest check with its queued and running seconds,
  in the same fixed form as the review-stage line.
- The merged-head CI line of a settled head names the slowest check with its queued and running seconds; a test covers a
  check that queued longer than it ran.
- With an injected probe, no timing lookup, or a lookup that fails, the final-head and merged-head lines and records are
  byte-identical to today.
- apps/sandbox-executor/tests/flow/github/test_adapter_boundary.py passes unchanged and
  apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical; uv run pytest and uv run task
  lint pass.

## Acceptance (slice 3: runner-queue time not charged to the Stage 5 CI waits)

- The Stage 5 merged-head CI gate and the Stage 5 final-head CI wait do not charge time in which every pending check
  sits queued for a runner to their budget, up to an allowance equal to the budget; running checks are charged as today.
- A Stage 5 wait that used the allowance logs one line naming the credited seconds; a wait with no queue credit logs and
  records exactly what it does today.
- Hermetic tests cover a queued-then-running check, a queued check beside a running one, the allowance cap and a zero
  allowance; uv run pytest and uv run task lint pass.

## Resolution

Delivered via [PR #742](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/742) and merged into `main`
(`506032b5`):

- **Key Architectural Deliverables**: slice 3. The Stage 5 merged-head gate and the final-head CI wait no longer charge
  runner-queue time to their budget: a pending check that sits queued is credited up to the budget allowance, and one
  credit line is logged when it is used. Running checks are charged as before.
- **Verification & Tests**: `pr_readiness.py 742 --record` READY (head `2c16ed9b`, review `APPROVED` on `b42124fa`,
  calibrate success, all 18 checks `SUCCESS`).
- **Holon Flow Traversal**: all 5 stages completed; the flow resumed once from checkpoint after a launch-timeout kill
  during Stage 4.
- **Not delivered by #742**: acceptance item 2 (audit queue statistics from flow logs) and item 3 (the workflow change,
  maintainer's choice). Slices 1 and 2 were delivered earlier (PR #710 and PR #699 per the notes above).
