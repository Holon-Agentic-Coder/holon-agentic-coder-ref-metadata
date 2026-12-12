---
# holon-agentic-coder-ref-metadata-0843
title:
  "HAC: Stage 4 CI-noise rerun cannot be dispatched while the run still has a pending job, so a capacity cancel goes to
  the resolver"
status: completed
type: bug
priority: normal
tags:
  - flow
  - stage-4
  - ci
  - holon-agentic-coder
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-09T20:56:17Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`). Concrete evidence for the open residue of bean `0813`
(acceptance item 1).

### Evidence

- Flow `hac-s5-sync-defers-ci-wait` (PR `#693`, `todo/flow-hac-s5-sync-defers-ci-wait.log`): iteration `3` reached
  `3/3 APPROVED (0/0/0)` at `2026-12-08T15:47:11Z`. `unit (macos-latest, shard 1 of 2)` then finished `cancel`
  (`15:51:37Z`); the loop logged `CI noise (cancelled run) on cf0abdc: rerunning failed jobs of run 48095566576 once`
  (`15:54:50Z`).
- On the rerun, `unit (macos-latest, shard 2 of 2)` finished `cancel` at `16:10:36Z` and the CI wait stopped
  `on a failure after 905.951s: 16 passed, 1 failed, 1 still pending`. Five seconds later:
  `CI noise rerun on cf0abdc could not be dispatched; resolving.` and
  `CI failure on cf0abdc classified noise_cancelled: sent to the resolver.`
- The resolver spent `5.4 min` on a head with no defect (its own evidence line: the suite passes locally), the ledger
  commit made a new head, and iteration `4` (`DiffGate holds`) waited `12.4 min` for CI on it. Approval came at
  `16:28:38Z`: `41.5 min` after the reviewers approved, all of it macOS runner capacity.
- Iterations `1` and `2` of the same flow also carried the cancelled macOS shards to the resolver as an `important`
  finding (`CI checks failed in iteration 1: unit (macos-latest, shard 2 of 2)`; the reviewer evidence says the job was
  cancelled with zero steps executed).
- The rerun was asked for while one job of the run was still pending. GitHub does not accept a rerun of a run that is
  still in progress, which would explain `could not be dispatched`; this cause is read from the log order and is not yet
  confirmed against `flow/review/ci_noise_rerun.py` lines `218` and `285`.
- All `4` failed HAC workflow runs of the window (`190` runs) are `Test - Unit` runs on pull-request heads (`3` on
  `#693`, `1` on `#690`); `0` are code failures on the approved heads.

### Proposed change

In `apps/sandbox-executor/src/sandbox_executor/flow/review/ci_noise_rerun.py` and the CI wait that feeds it: when a
`noise_cancelled` job is seen while other jobs of the same run are pending, wait for the run to complete before asking
for the rerun; if the dispatch is refused, retry it inside the capacity rerun budget before falling back. A head whose
only red checks are capacity cancels (no step ran) never goes to the resolver while that budget lasts, and a
cancelled-with-zero-steps check is not turned into a reviewer finding.

### Expected gain and cost

- Gain: `41.5 min` on `#693` in this window (one resolver pass, one extra head, one extra CI wait); the earlier window
  recorded Stage 4 of `70.7-140.7 min` on `#675-#678` for the same cause (bean `0813`).
- Cost: one engine flow with hermetic tests around a fake `gh` rerun.
- 2026-12-08T23:50:38Z: Cause confirmed in code on HAC origin/main bc9eec7d: flow/review/ci_noise_rerun.py _eligible
  accepts only-cancelled failures while other checks are pending, _dispatch_all then calls rerun_run for the cancelled
  check's run, and _dispatch turns the refusal into False without the reason; the existing tests use a pending sibling
  in a different run (11 vs 12), which is why the same-run case of #693 was never covered. That GitHub refuses a rerun
  of a run still in progress is read from the log order and the service's behaviour, not reproduced. Slice 1 drafted:
  todo/intent-0843-hac-noise-rerun-after-run-ends.json (touch set flow/review/ci_noise_rerun.py,
  flow/review/ci_noise_run_wait.py new, tests/flow/review/test_ci_noise_run_wait.py new): wait for the cancelled check's
  own run to end before the rerun. Not prototyped. Later slices: retry a refused dispatch with the gh reason (needs the
  adapter), keep zero-step cancels out of reviewer findings. Disjoint from the 0842 slice. launch_readiness exit 1 only
  on the solo whole-tree-ratchet flow hac-complexity-final-s5b (it holds the scan roots until it lands); exit 0 with
  --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing none, no violation, exit 1 on advisory companion
  proposals only; intent_coverage COVERED (todo/intent-coverage-0843.json). Pairwise disjoint from the other nine
  drafted HAC intents. Not launched.
- 2026-12-09T00:50:31Z: Re-validated the slice 1 intent against HAC origin/main 8a937b51: holon intent-check Missing
  none (3 advisory companions, unchanged reasons), launch_readiness exit 0 (no overlap for 3 files),
  flow/review/ci_noise_rerun.py still 330 lines and untouched since bc9eec7d; intent unchanged. Launching flow
  hac-noise-rerun-after-run-ends on claude-agent/claude-fable-5-2.
- 2026-12-09T01:50:34Z: Flow hac-noise-rerun-after-run-ends: Stages 1-3 done on claude-agent/claude-fable-5-2 (plan 16.5
  min, execute 42.3 min; the in-container test measurement timed out at 900 s, exit 124, with the machine shared by
  eight flows); HAC PR #696 opened (ci_noise_rerun.py +6, ci_noise_run_wait.py 76 lines new, test_ci_noise_run_wait.py
  262 lines new); Stage 4 iteration 1 running.
- 2026-12-09T04:43:20Z: PR #696 ready: head d7f6e8f6, reviewers 3/3 APPROVED on opus-5-5, calibrated (model
  claude-fable-5-2 flow, review on claude-opus-5-5), CI green, MERGEABLE/CLEAN
- 2026-12-09T05:21:03Z: Post-merge 2026-12-09: PR #696 merged (slice 1: waits for the cancelled check's run to end
  before the CI-noise re-run; merge commit 830d945f). Still open: acceptance item 2 (a refused rerun dispatch retried
  within the capacity rerun budget and logged with the reason gh gave) and item 3 (a cancelled check with zero executed
  steps not written as a finding for the resolver). Stays in-progress.
- 2026-12-09T14:42:28Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): same race on
  the Stage 5 merged-head path. PR #716 (hac-detached-removal-in-progress): unit (macos-latest, shard 1 of 2) of run
  48310773890 was cancelled at 13:41:26Z after 22 min with no runner while shard 2 was still running; at 13:41:32Z Stage
  5 logged "Merged-head CI: re-triggering cancelled run 48310773890", the re-trigger failed (run still in progress) and
  Stage 5 failed closed (calibrate refused, 1483.4 s). The flow sat stopped 13.4 min until a hand resume at 13:55:12Z
  and calibrated at 14:16:45Z (another 21.3 min incl. a timing-gate noise rerun). The fix must cover the Stage 5
  merged-head re-trigger as well as the Stage 4 rerun: wait for the run to complete, then rerun.
- 2026-12-09T14:54:27Z: Slice 2 drafted on HAC origin/main e66753a8:
  todo/intent-0843-hac-cancelled-ci-not-a-finding.json (slug hac-cancelled-ci-not-a-finding; touch set
  flow/review/ci_noise_rerun.py, tests/flow/review/test_ci_noise_cancel_routing.py one assertion,
  tests/flow/review/test_ci_cancel_not_finding.py new). Under a reviewer objection a CI failure made only of cancelled
  checks no longer becomes a CI finding for the resolver (logged once; no rerun, no routing, baseline not read; ci_green
  stays False). Full-suite-forced fixes baked in: the cancelled check sits at the top of _without_inherited_finding
  because a branch in rerun_noise_once failed the complexity gate (cc=16 > 15), and the one assertion of
  test_cancelled_run_while_sibling_pending_never_reruns_on_reviewer_objection changes. FULL suite (uv run task test,
  NPM_CONFIG_OFFLINE=true) 14686 passed, 10 skipped, 0 failed; task lint green; ci_noise_rerun.py 337 -> 350 lines.
  intent-check Missing none (advisory only); launch_readiness exit 0; intent_coverage COVERED
  (todo/intent-coverage-0843.json; item 2, refused dispatch with the gh reason plus the Stage 5 merged-head re-trigger,
  is a later slice). Not launched.
- 2026-12-09T16:28:18Z: PR #725 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/725), head
  b56363c8fb3120dc2df89d9db776214f15644eeb, Stage 4 approved (3/3, 0/0/0), calibrated
  (plans/I-1796828506-hac-cancelled-ci-not-a-finding/P-1796828547-CLA-CO5.5_calibration.md, covers head dbe819d3), model
  claude-opus-5-5 (claude-agent); CI success, MERGEABLE/CLEAN

## Acceptance

- A capacity cancel seen while a sibling job is pending is re-run after the run completes; a hermetic test reproduces
  the `#693` order of events and ends approved with no resolver pass.
- A refused rerun dispatch is retried within the existing capacity rerun budget and logged with the reason `gh` gave.
- A cancelled check with zero executed steps is not written as a finding for the resolver.
- `uv run pytest` and `uv run task lint` pass in the target.

## Acceptance (slice 1: the noise rerun waits for the cancelled run to end)

- A capacity cancel seen while a sibling job of the same run is pending is re-run after the run completes; a hermetic
  test reproduces the recorded order of events and ends approved with no resolver pass.
- A cancelled check whose pending sibling belongs to another run is re-run at once, and a sibling that fails with a
  defect during the wait is routed as a defect; tests cover both.
- apps/sandbox-executor/tests/flow/review/test_ci_noise_rerun.py and
  apps/sandbox-executor/tests/flow/review/test_ci_noise_cancel_routing.py pass unchanged, and
  apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.
- uv run pytest and uv run task lint pass.

## Acceptance (slice 2: cancelled-only CI is not a resolver finding under an objection)

- A cancelled check with zero executed steps is not written as a finding for the resolver: when the reviewers object and
  every red CI check of the head is cancelled, the iteration sends the reviewer findings to the resolver without a CI
  finding and logs one line naming the cancelled checks.
- The head still cannot approve on that inspection (ci_green stays False), no rerun is dispatched, no routing row is
  recorded and the target baseline is not read on that path.
- A head with any failed (not cancelled) check under an objection keeps its CI finding exactly as today, and a
  cancelled-only failure without an objection is still rerun as noise exactly as today.
- The only change to an existing test is the one assertion of
  test_cancelled_run_while_sibling_pending_never_reruns_on_reviewer_objection in
  apps/sandbox-executor/tests/flow/review/test_ci_noise_cancel_routing.py;
  apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical.

## Resolution

Delivered via [PR #696](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/696) (slice 1: the noise rerun
waits for the cancelled run to end) and [PR #725](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/725)
(slice 2: cancelled-only CI is not a resolver finding).

Merged into `main`: PR #696 (`830d945`), PR #725 (`2529641`).
