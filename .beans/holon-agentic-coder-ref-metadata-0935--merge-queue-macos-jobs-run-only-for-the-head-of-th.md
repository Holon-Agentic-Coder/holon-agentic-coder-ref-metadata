---
# holon-agentic-coder-ref-metadata-0935
title: "Merge-queue macOS jobs run only for the head of the queue group, with HEADGREEN grouping and groups of up to 10"
status: completed
type: task
priority: normal
created_at: 2026-12-10T22:46:12Z
updated_at: 2026-12-11T00:21:40Z
---

## Notes

Maintainer decision 2026-12-10: since macOS moved to the merge queue (#785 HAC, #179 Coherence), every queued PR runs
its own 3 macOS jobs and entries wait about 45 min for runners; a capacity cancel ejects the entry. Group size was
raised to 10 on both main rulesets (HAC 12665348, Coherence 23978119; build concurrency still 5), which alone does not
cut runs because GitHub runs checks per entry.

Change: in each repo's merge_group CI, the macOS legs run only when the entry is the head (last entry) of the current
queue build window; other entries report the macOS checks as passed without running them. Then the rulesets switch to
grouping_strategy HEADGREEN and max_entries_to_build 10, so a group of up to 10 needs one macOS run. Known cost
(accepted by the maintainer): a macOS-only failure in a mid-group PR is caught by the next head's run, and if every
later entry leaves the queue a skipped entry can merge without a macOS run; the daily scheduled macOS run on main
catches that.

Order (compatibility principle): workflow change merges first in each repo; the ruleset switch follows only after it is
on main in that repo. HAC home: each repo's CI workflows and the main ruleset.

- 2026-12-10T22:47:34Z: Maintainer accepted (2026-12-10) the risk that a skipped entry merges without a macOS run when
  every later entry leaves the queue; the daily scheduled macOS run on main catches it. Drafters need not close that
  gap.
- 2026-12-10T22:53:35Z: Coherence intent drafted: todo/intent-0935-coh-macos-group-head-only.json (slug
  coh-macos-group-head-only, 6 files: make.yml, test-unit.yml, workflows README, new scripts/ci_macos_group_head.py, new
  tests/test_ci_macos_group_head.py, tests/test_ci_bookkeeping_gate.py), prototype
  todo/prototype-coh-macos-group-head-only.patch, coverage todo/intent-coverage-0935-coh-macos-group-head-only.json.
  Gate job gains merge_group-only sparse checkout + GraphQL mergeQueue.entries lookup (GITHUB_TOKEN,
  contents+pull-requests read); skip macOS only when own entry found once and a later entry is non-QUEUED; every failure
  fails closed. Suite 2827 passed on 9ec514a1f; lint, mypy, ty, actionlint clean. Readiness: only blocker PR #181
  (coh-mypy-relaxed-final) whole-tree ratchets vs scan root scripts/. GITHUB_TOKEN merge-queue read is unconfirmed
  (fails closed); first proof is the PR's own merge_group run. EV 0.6, P(clean) 0.8. Not launched.
- 2026-12-10T22:56:32Z: HAC intent drafted: todo/intent-0935-hac-macos-group-head-only.json (slug
  hac-macos-group-head-only, 6 files: new scripts/merge_queue_head.py + test, macos-relevance-gate action second step on
  merge_group only, make.yml gate job pull-requests: read, README Merge Queue Head section). GraphQL
  repository.mergeQueue entries; skip only when a later entry is AWAITING_CHECKS/MERGEABLE; every lookup failure runs
  macOS. Prototype todo/prototype-hac-macos-group-head-only.patch on PR #785 head 0ff1c543 (applies there, not on
  current main): full suite 15079 passed/10 skipped, lint green. Readiness: only blocker is overlap with PR #785 (4
  files); launch after #785 merges. Unverified until first merge_group run: GITHUB_TOKEN can read mergeQueue (fails
  closed if not). EV high, P(clean) 0.8.
- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z baseline (docs/ecosystem-audit-report-2026-12-10T23-13-09Z.md), HAC
  merge queue after #785 (macOS on merge_group only), ruleset ALLGREEN, max_entries_to_build 5, max_entries_to_merge 10,
  check_response_timeout 60. 11 PRs (#782-#792) were added at 21:55:26Z; groups for #782, #783, #785, #786, #787 built
  at once. The head #782 never got a macOS runner: build (macos-latest) was cancelled with no runner at 22:21:32Z (26
  min) and both unit macOS shards were cancelled later (22:28Z, 22:37Z), so #782 was ejected (failed_checks) and the 4
  groups behind it were discarded and rebuilt from 22:21Z, while later groups' macOS jobs did get runners (runner
  assignment is not FIFO, so the queue head can starve). #783 and #785-#788 merged at 23:04Z, #789 at 23:07Z: queue wait
  median 69.6 min from first add (n=6, longest 72.1); about 26 min of it was the discarded first build. merge_group Unit
  macOS shard queue time median 15.9 min, longest 41.4 min (26 shards that started); ubuntu unit queue under 2 min, run
  4-7 min; macOS unit run 7-9 min. About 45 macOS jobs (15 group builds x 3 macOS legs) ran or waited for 6 merges,
  about 7.5 per merge. With head-only macOS a build window needs 3 macOS jobs, so the expected critical path is ubuntu
  (about 7-9 min) plus one macOS head (queue a few minutes plus about 9 min run): about 15-20 min against 69.6.
  Coherence: #181 22:40Z-23:06Z (26 min, Unit 22:40-23:06Z); re-queued #178/#180 merged in 8 and 3 min. Measure the same
  figures after both workflow changes and the HEADGREEN switch.
- 2026-12-10T23:27:15Z: PR #182 (holon-coherence), head 381f6aa, consensus approved (3 reviewers, iteration 2; posted as
  COMMENTED review, self-approval restriction), calibrated
  (plans/I-1796944268-coh-macos-group-head-only/P-1796944295-CLA-CO5.5_calibration.md), model claude-opus-5-5, CI 12/12
  SUCCESS, MERGEABLE/CLEAN, not draft
- 2026-12-10T23:59:36Z: PR #794 (HAC) head ce8317122e3d45f2cffb7b56c6a4ba01adb6629f; review approved; calibrated
  (plans/I-1796944089-hac-macos-group-head-only/P-1796944638-CLA-CO5.5_calibration.md); model claude-opus-5-5 via
  claude-agent; CI 18/18 pass; MERGEABLE/CLEAN; not merged
- 2026-12-10T23:59:44Z: PR #182 (holon-coherence) merged 2026-12-10T23:58:31Z as f257bc09 (main CI non-macOS green, MAIN
  GREEN, pr_readiness recorded): gate job skips macOS legs on merge_group unless the entry is the queue build-window
  head (scripts/ci_macos_group_head.py, tests/test_ci_macos_group_head.py on main). Remaining before close: HAC workflow
  change (todo/intent-0935-hac-macos-group-head-only.json, not yet merged), the HEADGREEN + max_entries_to_build 10
  ruleset switch for both repos (after each workflow change is on main; maintainer-owned), before/after ruleset copies,
  and the queue wait measurement. Bean stays in-progress.
- 2026-12-11T00:01:36Z: Coherence: workflow change merged as COH #182 (00:00Z run logged 'head of the build window at
  position 1', so the CI token reads the merge queue). Coherence main ruleset 23978119 switched to grouping_strategy
  HEADGREEN, max_entries_to_build 10, max_entries_to_merge 10 at 2026-12-10T23:59Z; other rules unchanged; before/after
  copies ruleset-holon-coherence-23978119-headgreen-{before,after}.json in the session scratchpad. HAC: PR #794 open;
  HAC ruleset switch follows its merge.
- 2026-12-11T00:12:01Z: HAC: workflow change merged as #794 (2026-12-11T00:09:49Z). HAC main ruleset 12665348 switched
  to grouping_strategy HEADGREEN, max_entries_to_build 10, max_entries_to_merge 10; other rules unchanged; before/after
  copies ruleset-holon-agentic-coder-12665348-headgreen-{before,after}.json in the session scratchpad. Remaining:
  queue-wait measurement in the next audit.
- 2026-12-11T00:12:32Z: PR #794 merged into main (e8d27e31): merge_group macOS legs run only for the queue head
  (scripts/merge_queue_head.py, workflow wiring, tests). Remains: Coherence workflow change (not in this PR); bean stays
  open.

## Acceptance

- In HAC and Coherence, merge_group runs execute the macOS legs only for the head entry of the queue build window, and
  report the same required check names as passed for other entries; push, schedule, workflow_dispatch and ci-macos PR
  runs are unchanged.
- Tests or a workflow lint cover the head detection, including a queue lookup failure (fails closed: macOS runs).
- After each repo's workflow change is on main, its main ruleset uses grouping_strategy HEADGREEN and
  max_entries_to_build 10 (before/after ruleset copies saved).
- The daily scheduled macOS run on main stays.

## Resolution

All four acceptance items delivered, verified on origin/main and via gh api:

- Head-only macOS in the merge queue: HAC #794 (e8d27e31; scripts/merge_queue_head.py, second step of
  .github/actions/macos-relevance-gate on merge_group only, make.yml and test-unit.yml gate wiring) and Coherence #182
  (f257bc0; scripts/ci_macos_group_head.py, gate job in make.yml and test-unit.yml). Skipped legs keep their matrix name
  and required check on ubuntu-latest; the lookup runs only when the event is merge_group, so push, schedule,
  workflow_dispatch and ci-macos PR runs are unchanged. Coherence's first queue run logged 'head of the build window at
  position 1', so the CI token reads the merge queue.
- Tests with fail-closed lookup: HAC apps/sandbox-executor/tests/test_merge_queue_head.py
  (test_every_lookup_failure_runs_the_legs, test_a_missing_token_runs_the_legs_without_a_request,
  test_main_runs_the_legs_when_the_opener_breaks); Coherence tests/test_ci_macos_group_head.py
  (test_transport_failures_keep_macos, test_malformed_response_keeps_macos,
  test_missing_credentials_or_repository_keep_macos).
- Rulesets (gh api, read-only): HAC 12665348 and Coherence 23978119 merge_queue rule both grouping_strategy HEADGREEN,
  max_entries_to_build 10, max_entries_to_merge 10; before/after copies ruleset-*-headgreen-{before,after}.json in the
  session scratchpad differ only in those two fields and updated_at.
- Daily schedule kept: HAC make.yml cron "41 3 * * *", test-unit.yml cron "23 3 * * *"; Coherence make.yml and
  test-unit.yml cron "17 4 * * *".

Follow-up outside acceptance: the next self-improvement audit measures merge-queue wait against the 2026-12-10T23:13:09Z
baseline (HAC median 69.6 min from first add).
