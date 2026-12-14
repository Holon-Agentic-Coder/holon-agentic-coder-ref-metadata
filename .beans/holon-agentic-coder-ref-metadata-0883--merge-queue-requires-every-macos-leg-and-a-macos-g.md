---
# holon-agentic-coder-ref-metadata-0883
title:
  "Merge queue requires every macOS leg and a 'macOS gate' context two workflows share; no merge_group run has been seen
  yet"
status: in-progress
type: bug
priority: high
tags:
  - pipeline
  - ci
  - holon-agentic-coder
  - holon-coherence
created_at: 2026-12-09T21:58:10Z
updated_at: 2026-12-13T13:41:56Z
---

## Notes

Found by the 2026-12-09T21:53:21Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md`). Targets: `holon-agentic-coder` and `holon-coherence`
(`.github/workflows/`, through the Holon flow) and the `main required status checks` rulesets (harness side, as for
`0866`).

### Evidence

- The required-checks rulesets (HAC `29140381`, Coherence `29140384`) were created at `20:55:48Z`. The 22 merges of the
  window (HAC `#716`-`#735`, Coherence `#166`-`#169`) left the queue at `20:47-20:54Z`, before the rule existed, each in
  about `21 s`. `gh run list --event merge_group` is empty in both repositories: no queue entry has yet run the checks
  the rule now requires.
- HAC requires `unit (macos-latest, shard 1 of 2)`, `unit (macos-latest, shard 2 of 2)` and `build (macos-latest)`;
  Coherence requires `unit (macos-latest)` and `make (macos-latest)`. Per the `#721` intent (item 6), the macOS gate
  treats every event other than `pull_request` as "run the full job", so every queue entry runs every macOS leg.
- Both repositories require a context named `macOS gate`, and two workflows produce a job with that name (`make.yml` and
  `test-unit.yml`). One required context stands for two different check runs.
- macOS capacity in the same window: Stage 4 waits record macOS legs queued up to `3,797 s` (`hac-resolver-pass-timing`,
  `unit (macos-latest, shard 2 of 2)`). `14` Stage 4 halts on `PENDING_CI` across `9` HAC flows. `main` at `024f1f52` is
  red because `unit (macos-latest, shard 2 of 2)` was cancelled twice with no runner and `0` steps
  (`20:52:26-21:35:29Z`, `21:36:10-21:51:10Z`). Coherence `31bdab10` is red the same way (`make (macos-latest)`,
  `20:54:30-21:21:18Z`).
- The queue rule has `check_response_timeout_minutes: 60`, `max_entries_to_build: 5` and `grouping_strategy: ALLGREEN`.
  A macOS leg that queues past 60 min, or is cancelled for capacity, fails the group and removes every PR in it.

### Proposed change

1. Before the next merge sweep, queue one PR in each repository and record how long the queue entry took and its
   outcome. Repeat with two entries.
2. Give the two `macOS gate` jobs distinct names (for example `macOS gate (unit)` and `macOS gate (make)`) and require
   both names.
3. Decide with the maintainer whether the queue should require the macOS legs themselves, or a gate job that passes when
   the legs pass or were cancelled for capacity with `0` steps, after one automatic rerun. The same classification is in
   `0872` (main push) and `#725` (flow CI).
4. If the queue runs the macOS legs, drop them from the PR-head `pull_request` runs that the queue makes redundant
   (`0829` item 2), so the hosted macOS pool is not charged twice for one change.

### Expected gain and cost

- Gain: a merge sweep that is not ejected by runner capacity, and one unambiguous required context per check. The
  window's sweep would have put about `54` macOS jobs into the queue (`18` HAC entries x `3` legs), against a measured
  macOS queue of up to `63 min`.
- Cost: one workflow rename per repository and one ruleset edit; item 3 needs the maintainer's word.
- Related: `0866` (completed: the rule), `0869`/`0870` (merge_group triggers), `0872`, `0829`, `0843`.
- 2026-12-10T00:34:13Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): first
  merge_group runs seen. HAC #734, #736-#739 entered the queue 23:59:47-00:00:16Z; #734 merged 00:09:18Z (9.5 min),
  #736+#737 together 00:16:55Z (17.0 min, 16.9 min), none ejected; the shared 'macOS gate' context did not block. #738
  still queued at 00:29Z (29+ min): its group's 'unit (macos-latest, shard 1 of 2)' waited 18.1 min for a runner
  (00:03:42 to 00:21:49Z) while every other job had finished; #739's group was green at 00:24:08Z and waits behind it.
  Queue time is macOS runner wait, so the improvement is to take macOS legs out of the merge_group required set (or run
  them once per batch), large increment: queue median 17 min to under 8 min in one turn.
- 2026-12-10T00:35:10Z: Update: #738 and #739 merged together at 00:30:27Z (30.3 and 30.2 min in queue). Window total: 5
  merged, 0 ejected; queue time median 17.0 min, longest 30.3 min, of which 18.1 min was one macOS shard waiting for a
  runner.
- 2026-12-10T01:02:30Z: First merge-queue result (2026-12-10, HAC): 5 PRs merged through the queue, 0 ejected; each
  queue commit ran all 14 required contexts and they reported success. Enqueue to merge: #734 9m31s, #736 17m00s, #737
  16m54s, #738 30m18s, #739 30m11s. Slowest leg: unit (macos-latest) shards; Run Make on #739 stayed queued from about
  00:02 until its 00:24:08Z completion, no capacity cancel. holon-coherence has no merge_group run yet, so acceptance
  item 1 stays open.
- 2026-12-10T12:12:27Z: Audit 2026-12-10T12:06:21Z (docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md): macOS runner
  queue is now the largest measured slot loss. (1) Flow Stage 4 CI waits since 07:06Z: 26 waits, 7.98 slot-hours in
  total; a macOS leg was the slowest check in 15 of 26, with 7.97 h of macOS runner queue (median 1,662 s); worst
  coh-single-owner-constants make (macos-latest) queued 3,374 s, ran 63 s, and hac unit shard 1 queued 3,302 s. (2)
  Merge queue, 13 HAC PRs #763-#780 enqueue to merge: median 34.2 min, longest 110.2 min (was 19.2 / 24.4 at 07:06Z);
  COH #171/#172 28 min. merge_group jobs since 07:39Z: macOS runner acquisition median about 17 min, longest 58 min,
  macOS run 7-9 min, while every ubuntu job finished in under 10 min. (3) Priority inversion at 12:09Z: 17 macOS jobs
  live (6 from two main pushes, 3 from one flow PR head, 8 from merge groups pr-772/777/779/781), 4 running; #779 sat
  AWAITING_CHECKS 46 min with its shard 1 never given a runner. main-push macOS legs re-test the tree the merge group
  already passed, and PR-head macOS legs are re-run by the queue, so both compete with the required queue checks for the
  same org-wide macOS pool (Coherence flows wait on it too). Large-increment proposal: macOS legs run only on
  merge_group (and the daily schedule); pull_request and push-to-main skip them through the existing macOS gate, and
  Stage 4 does not wait on macOS on a PR head. Expected: Stage 4 CI wait from about 8 to under 2 slot-hours per 5-h
  window, queue median from 34 to about 12 min (ubuntu critical path, Workspace survival 6-9 min). Cost: one workflow
  change per target through the flow, no ruleset change (the legs stay required in the queue). HAC home:
  .github/workflows/test-unit.yml and make.yml gate job in each target; the Stage 4 CI-wait rule in the engine
  (flow/review CI wait).
- 2026-12-10T12:30:57Z: Coherence intent drafted: todo/intent-0883-coh-macos-merge-group-only.json (slug
  coh-macos-merge-group-only). macOS legs of make.yml and test-unit.yml run only on merge_group, a daily schedule and
  workflow_dispatch; the macOS gate redirects them to ubuntu on pull_request and push so every required check name still
  reports; no ruleset change. Prototype todo/prototype-coh-macos-merge-group-only.patch on 2925068: 5 files, +78/-51;
  full suite 2746 passed, 0 failed; actionlint clean; launch_readiness exit 0, no overlap. Acceptance items 1, 2
  (distinct macOS gate contexts need a ruleset change) and 4 excluded as out of scope for this intent.
- 2026-12-10T12:36:39Z: 2026-12-10: maintainer told the coordinator to change the ruleset. Removed the context "macOS
  gate" from the required-status-checks rulesets of holon-coherence (29140384, 11 -> 10 contexts) and
  holon-agentic-coder (29140381, 14 -> 13): both repos define a job named "macOS gate" in make.yml and test-unit.yml.
  The macOS legs stay required and fail closed when the gate fails. Before/after JSON kept in the session scratchpad.
  Acceptance item 2 ruleset half done; the per-repo duplicate-name test is still to land.
- 2026-12-10T12:40:45Z: Intent drafted: todo/intent-0883-hac-macos-merge-group-only.json (11 files, prototype
  todo/prototype-hac-macos-merge-group-only.patch on a80064b5c). macOS legs run in full only on merge_group, schedule
  and workflow_dispatch; pull_request and push-to-main skip through the macOS gate (legs keep check names, report
  success on ubuntu-latest); make.yml gains a daily cron; new test_required_check_names.py pins the 13 required contexts
  to one gating workflow each ('macOS gate' no longer required). Lint green; full suite 14972 passed, 10 skipped.
  Readiness: only overlap .github/workflows/README.md with PR #781 (in merge queue). Acceptance items 1 and 4 excluded
  as out of scope (measurement; maintainer decision).
- 2026-12-10T12:46:45Z: PR #179 https://github.com/Holon-Agentic-Coder/holon-coherence/pull/179, head
  ac908aacae69d10ae5a7bbb61641335c9632f52d (calibrated execution head 3ad627f15935), review consensus approved,
  calibrated (P-1796905971-CLA-CO5.5_calibration.md, in PR diff), model claude-agent claude-opus-5-5, MERGEABLE/CLEAN,
  all 12 checks SUCCESS on final head
- 2026-12-10T13:07:06Z: PR #179 merged 2026-12-10T13:03:13Z (merge e25149d7; main CI green). Delivered: coherence macOS
  legs run on merge_group only (make.yml, test-unit.yml). Still open: acceptance 1 (recorded holon-coherence merge_group
  run, not yet verified), acceptance 2 (ruleset half done; per-repo duplicate-name test not landed), acceptance 3 HAC
  half and the capacity audit window, acceptance 4 (maintainer decision).
- 2026-12-10T15:23:52Z: PR #785 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/785), head
  0ff1c54313d1a856a9f1f948b4f5e1a645fe1929, approved (3/3 reviewers, final iteration, CI 18/18 green), calibrated
  (plans/I-1796908648-hac-macos-merge-group-only/P-1796908855-CLA-CO5.5_calibration.md), model claude-agent
  claude-opus-5-5, MERGEABLE/CLEAN, not draft
- 2026-12-10T15:34:59Z: Audit 2026-12-10T15:28:42Z (docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md): Coherence
  after #179 (merged 13:03:13Z). Stage 4 macOS wait on PR heads is gone: the only later Coherence flow
  (coh-mypy-strict-sweep-final) waited 49 s, on integration (ubuntu-latest), versus 2.28 of 2.33 Stage 4 CI-wait hours
  on macOS earlier in the window (make (macos-latest) queued up to 3,551 s). The macOS queue moved into the merge queue:
  #178 and #180 (queued 14:29Z) were both ejected with failed_checks. Group 9cf6614 (#178): unit (macos-latest) never
  got a runner and was cancelled at 15:05:04Z after 35 min, and Run Make failed at 15:08Z. Regroup 0daeb70 (#180): unit
  (macos-latest) was cancelled with no runner at 15:23:58Z after 18 min. Group d09acff got a macOS runner in 6 min and
  passed. Acceptance item 4 (a capacity-only cancel does not eject) now binds. Acceptance 1 for Coherence: merge_group
  runs d5eda95 and e25149d were green at 12:49Z. HAC queue wait for the 6 PRs merged in the window: median 81.4 min from
  first add (59.4 min from last add), longest 156.7 min, against the target of under 15. HAC Stage 4 CI wait was 2.16 h
  (macOS 2.0 h, 11 waits) until #785 merges.
- 2026-12-10T23:14:49Z: Post-merge (2026-12-10): PR #785 (macOS legs on merge_group only, merge commit adbb947c)
  delivered acceptance 3 only. Still open: recorded merge_group run time/outcome on this bean (1), required-context
  name-collision test per repo (2), capacity-cancel rerun or maintainer decision (4).
- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z: acceptance item 4 bound again in HAC after #785 merged. Queue head
  #782 (added 21:55:26Z) was ejected at 22:21:32Z because build (macos-latest) was cancelled with no runner after 26 min
  (its unit macOS shards never started either), which discarded and rebuilt 4 groups behind it and was re-added by hand
  at 22:40Z. Coherence #178/#180, ejected the same way at 15:05Z/15:24Z, waited about 6.5 h ejected until re-added at
  21:54Z, then merged in 8 and 3 min; the script's Coherence window queue median from first add is 447.8 min for that
  reason (8 min from last add). An automatic re-enqueue of a capacity-only ejection (or bean 0935 head-only macOS)
  removes both costs. Stage 4 CI wait in the window: HAC 3.06 h over 22 waits (macOS 2.67 h, 13 slowest on macOS) before
  #785 merged at 23:04Z; Coherence 0. Acceptance 3's HAC half is measurable from the next window.
- 2026-12-10T23:20:34Z: Verification after HAC #785 (adbb947c8, merged 2026-12-10T23:04:59Z) and COH #179 (e25149d7c).
  Item 1 recorded: HAC merge_group runs and times are in the 01:02:30Z note (#734 9m31s ... #739 30m11s, all green);
  Coherence merge_group for #181 (head 4e0ee51f8) ran 22:40:22Z to 23:06:31Z (26.2 min, slowest Test - Unit), all 8
  workflows success. Item 3 workflow half delivered in both repos (macOS legs gated to merge_group, schedule,
  workflow_dispatch). Remaining: (2) Coherence has no test that fails when a required context is a job name shared by
  two workflows (both make.yml and test-unit.yml still name a job 'macOS gate'; tests/test_workflow_merge_group.py only
  pins that name); rulesets 29140381 and 29140384 no longer require 'macOS gate' and HAC has
  tests/test_required_check_names.py. (3) metric half: audit 2026-12-10T23:13:09Z (HAC 48138c586) still shows HAC
  queue_min 69.6 and Stage 4 macOS wait 2.67 h, a window that ends before #785 merged; needs the next audit window below
  2 slot-hours and 15 min. (4) capacity-cancel rerun once, or the maintainer's recorded decision to keep the macOS legs
  required: awaits the maintainer.
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z: after 0935 (#794 / #182 macos-group-head-only) landed at
  2026-12-11T00:09Z, HAC merge-queue wait dropped from 69.6 min (and pre-0935 #790 81.6m / #791 124.2m with 1 ejection /
  #792 92.1m) to 9.8 min median across #793-#795 and #798-#800 (9.3-13.0 min, 0 ejections); Coherence #182-#183 took 7.4
  min median.

## Acceptance

- One recorded merge_group run in each repository, with its time and outcome, written on this bean before the next
  sweep.
- No required context in either ruleset matches more than one job name across the workflows; a test in each repository
  fails if two workflows define jobs with the same name and that name is a required context.
- macOS legs run on `merge_group` (and the daily schedule) only; `pull_request` and push-to-main runs skip them through
  the macOS gate, and the next audit window shows the Stage 4 CI wait on macOS below 2 slot-hours and the HAC queue
  median below 15 min.
- A queue entry whose only failing check is a no-runner capacity cancel is rerun once, and is not ejected for capacity
  alone; or the maintainer's decision to keep the macOS legs required, with that risk, is recorded here.

## Resolution
