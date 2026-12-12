---
# holon-agentic-coder-ref-metadata-0420
title: "A flow whose pull request is merged while it is running fails instead of finishing cleanly"
status: completed
type: bug
priority: high
tags:
  - flow
  - review
  - holon-agentic-coder
created_at: 2026-11-24T11:45:00Z
updated_at: 2026-12-07T20:34:35Z
---

## Problem

The flow `ledger-temp-worktree-cleanup` (Bean 0387, holon-agentic-coder PR #270) exited with code 1 after the pull
request had merged. The maintainer merged PR #270 through the merge queue at 2026-11-24T11:31:45Z (merge commit
`bfbd9f4e`) and GitHub deleted the remote head branch. The flow was still in its merged-head CI wait. The log
`todo/flow-ledger-temp-worktree-cleanup.log` shows:

```text
[11:37:53Z] Merged-head CI on c341f7845d34: failed; ... unit (ubuntu-latest) ...: failure
[11:37:55Z] Consensus withdrawn: CI failed on merged head c341f7845d34; restarting Stage 4 at iteration 1 (restart 1 of 3).
[11:38:04Z] [Review Loop] Skipping PR creation: could not verify the execution diff (fetching 'I-.../_' and
  'I-.../E-1795505480-CLA-CF5.2/_' from origin failed: fatal: couldn't find remote ref refs/heads/I-.../E-.../_).
[11:38:07Z] Stage 4 failed: Autonomous review halted: Refusing to create or update a PR ...: could not verify the
  execution diff
[11:38:07Z] Pipeline halted due to failure in stage 'review'.
```

The message is raised in `sandbox_executor/flow/review/loop.py` (line 246, the empty-diff guard that fetches the plan
and execution branches) and, for Stage 3, in `sandbox_executor/flow/stages/execute.py` (line 376). Neither checks
whether the pull request is already merged. The flow therefore treated a finished delivery as a failed review, left
calibration skipped ("calibration report not refreshed for the current head") and told the maintainer to resume a flow
that has nothing left to do. Its CI failure trigger (Bean 0419) made it re-enter Stage 4 for a pull request that no
longer existed.

## Goal

- At each Stage 4 and Stage 5 entry, and before any consensus withdrawal or Stage 4 restart, the flow queries the pull
  request state. A merged (or closed with a merge commit) pull request ends the loop.
- On a merged pull request the flow stops its remaining stages, records the outcome as merged (a ledger row and the
  checkpoint status, with the merge commit), and exits 0. It does not post a withdrawal, restart Stage 4 or print the
  manual resume hint.
- A missing remote branch for a merged pull request is not an error; a missing remote branch for an open pull request
  stays one.
- A regression test simulates a merge and branch deletion while the CI wait is in progress and asserts exit 0 and the
  merged outcome.

## Notes

- Related: Bean 0419 (the timing-gate failure that triggered the withdrawal), Bean 0376, Bean 0403.
- Calibration after a merge is a separate question; this bean only requires a clean exit and a recorded outcome.
- **Audit evidence (2026-11-27T04:43Z–05:18Z):** `PR #404` (`self-doc-tests-47`) merged at `05:13:02Z`, cancelling CI
  runs on its `Merge branch 'main'` head (`fe081dfe`); Stage 5's `ci_head_reruns`
  (`Merged-head CI: re-triggering cancelled run ...`) re-triggered cancelled runs 7 times (`05:12:53Z`–`05:13:19Z`, 4
  after the merge) and kept the host runner alive past merge until killed manually (`CF-0021` pattern). The PR-merged
  check must also run inside Stage 5's `ci_head_reruns` / CI polling loop before re-triggering any cancelled run.
- 2026-12-07T08:04:44Z: Launched Slice 1 flow hac-merged-pr-ci-reruns-guard (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 85164a08: short-circuits CancelledReruns.retrigger() in
  flow/github/ci_head_reruns.py when optional is_pr_merged reports PR already merged (intent
  todo/intent-0420-hac-merged-pr-ci-reruns-guard.json, coverage todo/intent-coverage-0420.json).
- 2026-12-07T08:49:18Z: Slice 1 READY: HAC PR #646 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/646,
  head 19d1837c8a871ecb0f8aa9f20eea54050286955c, MERGEABLE/CLEAN) completed all 5 stages on
  antigravity-agent/gemini-4-neon. pr_readiness.py 646 --record: consensus APPROVED on 01892384, Stage 5 calibrated
  (plans/I-1796630717-hac-merged-pr-ci-reruns-guard/P-1796630746-ANA-G4N_calibration.md, Predicted EV 76.22 / Actual EV
  77.83, delta +1.61), 18/18 CI checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok); awaiting maintainer
  merge.
- 2026-12-07T08:57:58Z: Slice 1 merged via PR #646 (d417af94f9e9f924d6349735e687691972b32cdc). pr_readiness.py 646
  --record: READY head 19d1837c (consensus=ok APPROVED on 01892384, calibration=ok, pipeline=ok, 18/18 CI SUCCESS).
  main_ci_check.py: MAIN GREEN (d417af94). Keeping status in-progress: missing-branch guard in flow/review/loop.py and
  flow/stages/execute.py still remains.
- 2026-12-07T16:27:50Z: Launched HAC Slice 2 flow hac-review-loop-merged-pr-guard (e7a77ee7,
  antigravity-agent/gemini-4-neon, HOLON_TURN_STALL_SECONDS=600, --bean 0420) off green main e5ee26ef.
- 2026-12-07T19:18:50Z: PR #678 (5dabcda5) completed Stage 1-5 (APPROVED 3/3 iter 4 on 8f9a8cbd 18/18 CI, calibrated EV
  70.55/76.40); final head 5dabcda5 hit transient GitHub startup_failure on 8/8 workflows — reruns queued before PR
  readiness certification.

## Acceptance

- At Stage 4 and Stage 5 entry, before consensus withdrawal/restart, and before `ci_head_reruns` re-triggers any
  cancelled run, the flow queries PR state and exits cleanly (`0`, merged outcome) when the PR is merged.
- A missing remote branch for a merged PR is not treated as an error; a missing branch for an open PR stays one.
- Hermetic regression tests cover merged-PR handling across CI polling / `ci_head_reruns` and branch deletion.

## Resolution

All acceptance criteria delivered across [PR #646](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/646)
(`d417af94`, Slice 1), [PR #675](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/675) (`52af21e4`, Stage
5 fetch guard / bean `0739`), and [PR #678](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/678)
(`38b54c43`, Slice 2):

- **Key Architectural Deliverables**: Short-circuited `CancelledReruns.retrigger()` in `flow/github/ci_head_reruns.py`
  (`#646`), added Stage 5 merged-PR guards (`#675`), and updated `flow/review/loop.py` and
  `flow/review/loop_iteration.py` (`#678`) so a merged PR or deleted remote execution branch ends Stage 4 cleanly
  instead of withdrawing consensus or restarting.
- **Verification & Tests**: Added hermetic regression tests in `tests/flow/review/test_loop_merged_pr_guard.py`.
  `pr_readiness` (`--record`) for `#678`: head `5dabcda5`, consensus `APPROVED` on `8f9a8cbd`, calibration `ok`,
  pipeline reported `not ready: CI pending (outstanding gates: pipeline)` (`(none)` `PENDING`).
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed for both
  slices; `#678` Stage 5 calibration `success`
  (`plans/I-1796659404-hac-review-loop-merged-pr-guard/P-1796661227-ANA-G4N_calibration.md`).
