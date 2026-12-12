---
# holon-agentic-coder-ref-metadata-0793
title: "Stage 4 quota abort pushes wasted CI head and re-runs already-approved reviewers on resume"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-4
  - quotas
  - ci
created_at: 2026-12-07T01:54:20Z
updated_at: 2026-12-10T07:38:56Z
---

## Notes

Found by the 2026-12-07T01:48:29Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md`).

### Evidence

- During the `00:56Z–01:05Z` `RESOURCE_EXHAUSTED (code 429)` quota event, `4` concurrent flows (`COH #150`, `COH #151`,
  `HAC #630`, `HAC #631`) entered `limit-wait` (`988s–1308s`) and resumed cleanly at `01:20Z–01:23Z`.
- **Wasted `chore(review)` CI heads on `verdict FAILED` aborts:** All `4` flows committed and pushed
  `chore(review): record review ledger rows` on the aborted `iteration 1` (`adebd226` on `#150`, `62100d13` on `#151`,
  `a20b67fd` on `#630`, `d3dfcd61` on `#631`), even though no code changed and no complete ensemble verdict existed. On
  Coherence (`#150`, `#151`, which lacks the `ubuntu-latest` bookkeeping gate), each aborted push triggered a full
  `8`-workflow CI pipeline (`+8` runs each; `24` vs `16` runs), and on `HAC #630` it triggered `10` runs (`2`
  cancelled), driving bookkeeping/sync commits to `49/70` (`70.0%`) across the `7` merged PRs.
- **Re-running already-`APPROVED` reviewers on quota resume:** On `COH #150` (`00:56:31Z`) and `COH #151` (`00:56:42Z`),
  Reviewer 1 had already returned `APPROVED (critical 0, important 0, nit 0)` before Reviewers 2 and 3 exited `3` (`429`
  quota). Upon resume (`01:20Z`), Stage 4 ran `iteration 2` in `full` mode (`4.8m–4.9m`), discarding Reviewer 1's valid
  verdict for the unchanged head SHA and re-running all `3` reviewers from scratch.

### Proposed Change

1. In `apps/sandbox-executor/src/sandbox_executor/flow/review/loop.py` (and ledger commit/sync helpers), when a Stage 4
   iteration halts with `consensus == FAILED` (infra/quota abort with incomplete ensemble and no code changes), keep the
   incomplete ledger rows local/deferred instead of pushing a `chore(review)` commit to `origin` that triggers CI on an
   unreviewed head.
2. Persist completed per-reviewer verdicts keyed by `(head_sha, iteration)` so a quota resume on the same unchanged
   `head_sha` only dispatches the missing/failed reviewers (`R2`, `R3`) instead of re-running already-`APPROVED`
   reviewers (`R1`).

### Expected Gain & Cost

- Eliminates `1` full CI pipeline (`8–10` workflow runs, `~2–4m` CI churn) per quota-aborted Stage 4 iteration and saves
  `1–2` redundant LLM reviewer turns (`~1.5–4m` + inference quota) per partial-ensemble quota resume.
- Cost: small Stage 4 review-loop state persistence and push-gate guard in `sandbox_executor/flow/review/` plus hermetic
  unit tests in `apps/sandbox-executor/tests/flow/review/`.
- 2026-12-08T11:05:29Z: Backfill readiness (HAC origin/main dc6692f9): skipped, not launched. Both acceptance items are
  undelivered (no reviewer-verdict reuse on resume; ledger_commit still pushes chore(review) on a FAILED iteration), but
  dispatching only the missing reviewers changes the ensemble call in flow/review/loop_iteration.py (line 169), which is
  in the plan touch set of live flow hac-s4-diffgate-reuse-v2 (bean 0810, which also persists reviewer summaries in
  review_state); launch_readiness exit 1 on that file. Queue behind the 0810 PR merge.
- 2026-12-09T03:48:56Z: Audit 2026-12-09T03:41:32Z (docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md): Fable monthly
  spend limit, 2026-12-09T02:09Z-02:34Z. 7 of 8 HAC flows that met it committed and pushed a ledger-only head on the
  failed iteration (6a956930, 0c18b43a, 046dccf6, 10dec5c7, 12ff9731, ac6cf9e3, plus hac-noise-rerun-after-run-ends
  twice). On hac-replan-keeps-scope-files the opus iteration 2 approved at 02:46:29Z and then waited 25.6 min (to
  03:12:06Z) for test evidence on that ledger-only head 6a95693 before consensus.
- 2026-12-09T22:20:47Z: Intent drafted: todo/intent-0793-hac-quota-park-no-ledger-push.json (slug
  hac-quota-park-no-ledger-push; 2 files: flow/review/ledger_commit.py, new
  tests/flow/review/test_quota_park_keeps_ledger_local.py). Slice 1 (acceptance item 1): a Stage 4 iteration that parks
  on a quota limit commits its review ledger rows locally and does not push them, so no ledger-only chore(review) head
  triggers a wasted CI run; the rows ride the resumed run's next push. A park with an approved unpushed head and every
  non-park failure push exactly as today. Item 2 (reuse surviving reviewer verdicts on resume) is a later slice: it
  needs a partial ensemble dispatch in the review-loop container. Lint-forced fix baked in: a one-call _parked_on_quota
  helper raised shallow wrappers 256 -> 257, so the check is inline. Prototype on HAC main 024f1f52: full uv run task
  test (NPM_CONFIG_OFFLINE=true) 14822 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-quota-park-no-ledger-push.patch. Callers (CF-0178): _close_review_stage has one caller
  (flow/stages/review.py); the quota_park record is attached only by park_review. holon intent-check Missing none
  (ledger_commit.py 315/350); coverage todo/intent-coverage-0793-hac-quota-park-no-ledger-push.json (None);
  launch_readiness exit 0 (no overlap, 2 files). Not launched.
- 2026-12-09T23:05:18Z: PR #739 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/739) head
  9cf2f74a956b1e3bc5c9dd89f044b648eb0f90bf; review consensus APPROVED 3/3 (critical 0, important 0, nit 0); calibrated:
  plans/I-1796854913-hac-quota-park-no-ledger-push/P-1796854948-CLA-CO5.5_calibration.md (execution head 0f367db14ab9);
  18/18 checks green, MERGEABLE/CLEAN; model claude-agent claude-opus-5-5
- 2026-12-10T01:02:13Z: Post-merge 2026-12-10: PR #739 merged (slice 1: quota-parked Stage 4 keeps its ledger rows
  local). Remaining slices stay open; stays in-progress.
- 2026-12-10T02:13:08Z: Intent drafted (combined, per coordinator 2026-12-10 'ambitious' direction):
  todo/intent-0793-hac-resume-keeps-done-reviewers.json (slug hac-resume-keeps-done-reviewers); coverage
  todo/intent-coverage-0793-hac-resume-keeps-done-reviewers.json; prototype
  todo/prototype-hac-resume-keeps-done-reviewers.patch. 4 files: review_ensemble.py, new reviewer_result_store.py, new
  tests/test_reviewer_result_store.py, new tests/flow/review/test_reviewer_result_reuse.py. Delivers acceptance item 2
  whole and folds in the 0424 'save each reviewer result as it finishes' patch: each finished reviewer (serialized
  result + report_text) is saved to <worktree git dir>/holon-reviewer-results/iter-N/reviewer-I.json with head_sha;
  run_ensemble reads the latest saved pass up to the current iteration and, when it reviewed the same head and was cut
  short (not every slot COMPLETED), keeps the completed reviewers (log line per kept reviewer) and dispatches only
  missing/failed slots; a full pass, a changed head, a newer pass on another head or a damaged file dispatch everyone as
  today. Item 1 and slice-1 items excluded as delivered by PR #739 (merged). Earlier quota_park.py surviving-verdicts
  prototype dropped (redundant with the store). Base HAC origin/main e6b27ce4e2d1e05ff18248439eecdd5198aff7ab: full
  NPM_CONFIG_OFFLINE=true uv run task test 14855 passed, 10 skipped, 0 failed; uv run task lint green
  (review_ensemble.py 914/991, shallow wrappers 257/310, import-cycle ratchet ok). A rerun after moving the reuse test
  into tests/flow/review/ under host load avg 40-75 hit 10 subprocess timeouts in unrelated pipeline/e2e tests; all 10
  plus the 11 reuse tests pass on rerun (21 passed). Callers (CF-0178): run_ensemble has one production caller
  (flow/review/loop_iteration.py via flow/review/ensemble._ensemble_iteration, host and container);
  serialize/deserialize_reviewer_result unchanged; DiffGate reuse bypasses run_ensemble; existing run_ensemble tests use
  repo dirs without .git. launch_readiness exit 0, no Refused, 'No overlap ... for 4 file(s)'; intent_coverage
  coverage_refusal None, full_suite_refusal None; holon intent-check (run from the prototype) Missing none, advisory
  importer companions only. Not launched.
- 2026-12-10T04:24:00Z: PR #746 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/746), head
  af255ce96970fb49cc945a4a183a011845f4c85f, approved (review consensus at iteration 2), calibrated, model
  claude-opus-5-5 via claude-agent; CI green on final head; MERGEABLE/CLEAN
- 2026-12-10T04:57:54Z: #746 merged (resume keeps done reviewers, main d717d4ac): acceptance item 2 (resume reuses
  surviving reviewer verdicts on an unchanged head) ticked. Still open: item 1 (a FAILED Stage 4 must not push
  chore(review) before a valid ensemble; slice 1 quota-parked rows stay local) and the hermetic test for item 1; the
  bean stays in-progress.
- 2026-12-10T05:22:10Z: Item 1 intent drafted: todo/intent-0793-hac-failed-review-ledger-local.json (slug
  hac-failed-review-ledger-local). _close_review_stage keeps ledger rows local for any FAILED Stage 4 (not only quota
  park) unless an approved unpushed head waits; new private _ledger_stay_local_reason; 4 files (ledger_commit.py
  330/350, new tests/flow/review/test_failed_review_keeps_ledger_local.py, updated test_quota_park_keeps_ledger_local.py
  and tests/flow/test_stage4_stage5_single_push.py which pinned the old push-on-failure). Prototype on HAC main
  f0077adb6: full uv run task test 14896 passed, 10 skipped, 0 failed; task lint green; patch
  todo/prototype-hac-failed-review-ledger-local.patch. launch_readiness --bean 0793 exit 0 no overlap; flow worktree
  diffs and intent scopes checked by hand; intent-check Missing none. Remaining ledger-only pushes found (not in this
  slice): loop_iteration pre-iteration push after CHANGES_REQUESTED (held file). Not launched.
- 2026-12-10T06:41:07Z: PR #762 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/762), head
  beacc274ef4cd8587706957365b371ef59c503c8, approved (review consensus at iteration 2 on execution head 0b86f5a4b151),
  calibrated (plans/I-1796880445-hac-failed-review-ledger-local/P-1796880501-CLA-CO5.5_calibration.md), CI green on
  final head, MERGEABLE/CLEAN, model claude-opus-5-5 via claude-agent
- 2026-12-10T07:34:59Z: #762 merged (hac-failed-review-ledger-local).
- 2026-12-10T07:38:56Z: 2026-12-10: Delivered on main. Item 1 (a FAILED Stage 4 pushes no chore(review) head before a
  valid ensemble): slice 1 by PR #739 (quota-parked rows stay local) and PR #762 (merged 07:03Z:
  _ledger_stay_local_reason in ledger_commit.py, with its hermetic tests). Item 2 (resume reuses surviving reviewer
  verdicts on an unchanged head): PR #746 (merged 04:57Z, reviewer_result_store.py). Closed.

## Acceptance

- [x] A Stage 4 review iteration terminating with `verdict == FAILED` (infra or quota abort) does not push a
      `chore(review)` commit to `origin` before a valid ensemble completes (no extra CI head triggered).
- [x] Resuming Stage 4 after a partial-ensemble quota/infra failure on the same unchanged `head_sha` reuses surviving
      completed reviewer verdicts and dispatches only the missing/failed reviewer slots (delivered by PR #746).
- [x] Hermetic unit tests in `apps/sandbox-executor/tests/flow/review/` verify both behaviours; `uv run pytest` passes.

## Acceptance (slice 1: a quota-parked Stage 4 keeps its ledger rows local)

- [x] A Stage 4 review that ends FAILED on a quota stop (its result carries a quota_park record) does not push a
      chore(review) ledger commit to origin: the rows are committed locally, origin's branch tip is unchanged, and the
      flow log says the rows stay local while Stage 4 waits for a quota reset.
- [x] The rows kept locally go out with the next push after the resume: a later ledger commit pushes both ledger commits
      and origin's tip moves to it.
- [x] A failed Stage 4 without a quota_park record, an approved Stage 4 and a quota-parked Stage 4 that holds an
      approved unpushed resolver commit push exactly as today.

## Resolution
