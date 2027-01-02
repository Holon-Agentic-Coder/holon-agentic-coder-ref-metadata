# Self-Improvement Audit Log

This log is written by the self-improvement audit described in `.agents/self-improvement-audit.md`; the newest entry is
first.

**Scoring change, 2026-12-23:** Aspect 8 now scores unlogged broad except handlers (0.5 each) instead of the
`broad_except` count (formerly 0.01 each, capped at 50). Its scores, and the means that include them, show a
discontinuity from this date. Snapshot JSON keeps the former value in `aspect_8_legacy_broad_except_score`.

## Entries

### 2027-01-02T10:27:03Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-02T10-24-21Z.md](../docs/ecosystem-audit-report-2027-01-02T10-24-21Z.md) (HAC
  9.22 (=); COH 9.17 (=); Harness 8.25 (=)).
- **Threshold findings:** 0 filed, 3 deduplicated against open issues.

### 2027-01-02T09:34:41Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-02T09-31-45Z.md](../docs/ecosystem-audit-report-2027-01-02T09-31-45Z.md) (HAC
  9.22 (-0.03); COH 9.17 (-0.01); Harness 8.25 (-0.03)).
- **Threshold findings:** 2 filed, 1 deduplicated against open issues.

### 2027-01-02T08:03:51Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer; 8 `holon-agentic-coder` merges since `2027-01-02T02:09:46Z`:
  `#2386`, `#2419`, `#2420`, `#2421`, `#2431`, `#2434`, `#2435`, `#2436`, with 6 counted by `check_audit_log.py`; 0
  `holon-coherence` merges; harness `#732`, `#733`).
- **Last merged:** `holon-agentic-coder#2434` (`97816e2ae`), `holon-coherence#383` (`d8de2e0e1`),
  `holon-agentic-coder-ref-metadata#733` (`bb8477c52`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-02T08-00-06Z.md](../docs/ecosystem-audit-report-2027-01-02T08-00-06Z.md) (HAC
  9.25 (+0.02); COH 9.18 (+0.01); Harness 8.28 (+0.03)).
- **Scorecard deltas:** Aspect 12 rose across all three repositories (`HAC 5.0 -> 5.2 (+0.2)`, `COH 4.8 -> 5.0 (+0.2)`,
  `Harness 6.5 -> 6.8 (+0.3)`), lifting the 12-aspect means (`HAC 9.23 -> 9.25 (+0.02)`, `COH 9.17 -> 9.18 (+0.01)`,
  `Harness 8.25 -> 8.28 (+0.03)`). All other aspects unchanged (`=`). Window `idle_slot_hours` dropped from
  `149.73/149.73 (100.0%)` to `31.85/47.07 (67.7%)` in HAC (`32.08/47.33 (67.8%)` in COH/Harness), HAC pending fragments
  dropped from `36/318` to `9/260`, HAC patch-to-verdict latency median dropped from `686.0s` to `181.5s`, and
  `orchestrator_tokens_per_merged_pr` measured `in:2899817.5 cache:58833334.5 out:277327.0 (381.5t)` across 2 merged PRs
  in the `pr_timeline` window.
- **Threshold findings:** 0 filed, 3 deduplicated against open issues (`meta#413` / `meta#393` for `harness`
  `idle_slot_hours=31.85/47.07 (67.7%)`; `coh#364` for `holon-coherence` `files_over_350=2`; `meta#350` for
  `holon-agentic-coder-ref-metadata` `files_over_350=1`).

### 2027-01-02T02:09:46Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer; 10 `holon-agentic-coder` merges since
  `2027-01-01T07:27:13Z`: `#2404`, `#2405`, `#2406`, `#2407`, `#2408`, `#2409`, `#2410`, `#2412`, `#2413`, `#2414`; 0
  `holon-coherence` merges; harness `#731`).
- **Last merged:** `holon-agentic-coder#2414` (`9dcd9d4f7`), `holon-coherence#383` (`d8de2e0e1`),
  `holon-agentic-coder-ref-metadata#731` (`235922fe3`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-02T02-06-42Z.md](../docs/ecosystem-audit-report-2027-01-02T02-06-42Z.md) (HAC
  9.23 (+0.01); COH 9.17 (=); Harness 8.25 (=)).
- **Scorecard deltas:** HAC Aspect 11 rose `8.2 -> 8.3 (+0.1)` (`slow_improvements` `13 -> 12`) and Aspect 12 rose
  `4.9 -> 5.0 (+0.1)`, lifting HAC 12-aspect mean `9.22 -> 9.23 (+0.01)`. All COH and Harness aspects unchanged (`=`).
  Pending fragments in HAC rose from `6/86` to `36/318`. Snapshot reports `idle_slot_hours=149.73/149.73 (100.0%)` and
  `orchestrator_tokens_per_merged_pr=NOT_MEASURED` (`0 merged PRs in audit window`) because the window's 10 `feat(agy)`
  merges had no `flow_runs.jsonl`/calibration rows counted by `pr_timeline`.
- **Threshold findings:** 0 filed, 3 deduplicated against open issues (`meta#413` / `meta#393` for `harness`
  `idle_slot_hours=149.73/149.73 (100.0%)`; `coh#364` for `holon-coherence` `files_over_350=2`; `meta#350` for
  `holon-agentic-coder-ref-metadata` `files_over_350=1`).

### 2027-01-01T07:27:13Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-01T07-24-02Z.md](../docs/ecosystem-audit-report-2027-01-01T07-24-02Z.md) (HAC
  9.22 (-0.21); COH 9.17 (-0.21); Harness 8.25 (-0.22)).
- **Threshold findings:** 0 filed, 3 deduplicated against open issues (`meta#413` / `meta#393` for `harness`
  `idle_slot_hours=25.5/29.33 (86.9%)`; `coh#364` for `holon-coherence` `files_over_350=2`; `meta#350` for
  `holon-agentic-coder-ref-metadata` `files_over_350=1`).

### 2027-01-01T03:47:06Z — Fifth-Merge Audit (0-LLM)

- **Trigger:** fifth-merge (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-01T03-44-18Z.md](../docs/ecosystem-audit-report-2027-01-01T03-44-18Z.md) (HAC
  9.43 (+0.23); COH 9.38 (+0.21); Harness 8.47 (+0.22)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues (`coh#364` for `holon-coherence`
  `files_over_350=2`; `meta#350` for `holon-agentic-coder-ref-metadata` `files_over_350=1`).

### 2027-01-01T02:06:08Z — Fifth-merge audit

- **Trigger:** fifth merge (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py --dry-run`), since the
  `2026-12-31T15:29:20Z` entry (7 merges in `holon-agentic-coder`, 0 in `holon-coherence`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2027-01-01T02-03-07Z.md](../docs/ecosystem-audit-report-2027-01-01T02-03-07Z.md) (HAC
  9.20 (-0.02); COH 9.17 (=); Harness 8.25 (=)).
- **Scorecard & deltas:** HAC Aspect 11 fell `8.2 -> 8.0 (-0.2)` (`slow_improvements` 13 -> 15), lowering HAC 12-aspect
  mean `9.22 -> 9.20 (-0.02)`. All other aspects across HAC, COH, and Harness unchanged (`=`). In snapshot metrics, HAC
  pending fragments rose from 70/4801 to 91/5466, HAC orchestrator tokens/PR moved to
  `in:1483591.5 cache:28305798.0 out:157310.3 (233.8t)` (from `in:704327.0 cache:5516488.5 out:98617.5 (71.5t)`), window
  idle slot-hours are 63.15/85.07 (74.2%, cap=8, empty_min=449), and HAC stage-4 CI wait in window is 2.45h over 20
  waits (macOS 0.0, other 2.45, unattributed 0.01).
- **Merges:** holon-agentic-coder#2353, #2385, #2387, #2388, #2389, #2390, #2391; no holon-coherence merge; harness#720,
  #721, #723. Last merged: holon-agentic-coder#2391, holon-coherence#383, harness#723.
- **Measured commits:** hac `6881d7eab`, coherence `d8de2e0e1`, harness `4b3f2effa`, each `origin/main`. Measured in
  `--no-hardlinks` scratch clones under `/tmp/audit-repos-20270101T020258Z` (cleaned up afterwards) so shared worktrees
  and configs stayed untouched; flow logs and state were read from the root harness checkout.
- **Suggestions of the previous audit:** all tracked open items remain open (hac#870, hac#887, hac#888, hac#899,
  meta#350, meta#393, meta#394, meta#554, meta#674, meta#681, meta#699, meta#710, coh#364).
- **Threshold findings:** 3, covered by open meta#393 (wrongly deduplicated against meta#413 per meta#554), coh#364, and
  meta#350. None new; renderer ran with `--dry-run`.
- **Coordinator failures & stoppages:** latest ledger row remains `CF-0378` (2026-12-31T04:18:40Z).
  `check_failure_ledger.py --check` reports 12 uncovered flow halts since 2026-12-31T15:29:20Z
  (`hac-ledger-ahead-ci-evidence`, `hac-timing-gate-helpers`, `hac-installed-stale-images`, `hac-stage5-split-merges`,
  `hac-review-host-acceptance`, `hac-review-stall-diff-size`, `hac-refs-partial-intent`,
  `hac-terminal-gate-stale-text`). `stoppages.py --once` reports 8 unblocked stoppages (`hac#1997`, `#1998`, `#2167`
  with failed `hac-amend-interrupted-resume`, `#2170`, `#2201`, `#2217`, `#2248`, `#2362`), 1 held (`meta#438`), and 4
  waiting (`hac#2000`, `#2001`, `#2365`, `meta#466`).
- **Not measured:** `context_compaction_loss`, `slice_diff_package_dispersion`, `slice_intent_concerns`,
  `slice_merge_queue_wait_median`, `slice_ready_to_queue_median` (all; HAC also `slice_merge_queue_wait_median_all`,
  `slice_ready_to_queue_median_all`); coherence also `target_shallow_wrapper_ratchet`,
  `orchestrator_tokens_per_merged_pr`, `slice_review_iterations_window_median`, `stage4_ci_wait_slot_hours`,
  `stage4_ci_wait_macos_share`; harness also budgets, knowledge, wrapper ratchet, held-out, gh timeline, EV/slice
  economics, tokens, tool failures, stage-4 CI wait, orchestrator tokens. No test suite was run.
- **Issues filed:** none (all 3 threshold triggers already covered by open issues).

### 2026-12-31T15:29:20Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** session start (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py`), since the
  2026-12-31T04:05:11Z entry (2 of 5 merges in HAC/COH).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-31T15-25-32Z.md](../docs/ecosystem-audit-report-2026-12-31T15-25-32Z.md) (HAC
  9.22 (=); COH 9.17 (=); Harness 8.25 (=)).
- **Scorecard & deltas:** All 12 aspects unchanged (=) across all three repositories. In snapshot metrics, HAC
  orchestrator tokens/PR moved from 0.0 to `in:704327.0 cache:5516488.5 out:98617.5 (71.5t)`, pending fragments rose
  from 64/4437 to 70/4801, window idle slot-hours are 80.53/91.47 (88.0%, cap 8, empty_min=123), and stage-4 CI wait in
  window is 0.52h over 6 waits (macOS 0.0, other 0.52).
- **Merges:** holon-agentic-coder#2352, #2375; no holon-coherence merge; harness#711, #712, #714. Last merged:
  holon-agentic-coder#2375, holon-coherence#383, harness#714.
- **Measured commits:** hac `fe99ad1e2`, coherence `d8de2e0e1`, harness `e21ba599f`, each `origin/main`. Measured in
  `--no-hardlinks` scratch clones under `/tmp/audit-repos` so shared worktrees and configs stayed untouched; flow logs
  and state were read from the root harness checkout.
- **Suggestions of the previous audit:** untouched open items remain open (hac#870, hac#887, hac#888, hac#899, meta#393,
  meta#394, meta#554, meta#674, meta#681, meta#699, meta#710, coh#364, meta#350). Child slices meta#715-#719 were opened
  under active meta#91.
- **Threshold findings:** 3, covered by open meta#393 (wrongly deduplicated against meta#413 per meta#554), coh#364, and
  meta#350. None new; renderer ran with `--dry-run`.
- **Coordinator failures & stoppages:** CF-0364 to CF-0378 were recorded in harness#712 (04:18Z). Since then,
  `hac-scoped-unmeasured-review` (hac#2175) has 4 uncovered halts in `check_failure_ledger.py` (08:24:30Z, 11:18:33Z,
  11:21:55Z, 13:57:45Z; last on `claude-opus-5-6` quota reset 2027-01-04T19:00:00Z), and `stoppages.py --once` reports
  `merge-watcher` down since 2026-12-31T15:14:58Z.
- **Not measured:** `context_compaction_loss`, `slice_diff_package_dispersion`, `slice_intent_concerns`,
  `slice_merge_queue_wait_median`, `slice_ready_to_queue_median` (all); harness budgets, knowledge, wrapper ratchet,
  held-out, gh timeline, EV/slice economics, tokens, tool failures, stage-4 CI wait, orchestrator tokens; coherence
  wrapper ratchet, stage-4 CI wait, window review iterations, orchestrator tokens. No test suite was run.
- **Issues filed:** none (all 3 threshold triggers already covered by open issues).

### 2026-12-31T04:05:11Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py`), since the
  2026-12-29T23:41:11Z entry.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-31T03-59-13Z.md](../docs/ecosystem-audit-report-2026-12-31T03-59-13Z.md) (HAC
  9.22 (-0.13); COH 9.17 (-0.13); Harness 8.25 (-0.13)).
- **Fell:** Aspect 12 HAC 5.0 (-1.6), Coherence 4.8 (-1.6), harness 6.5 (-1.6), all from the idle share (90.7% over 28.4
  h, was 35.3% over 8.1 h, cap 8 each time; the penalty is at its limit); HAC Aspect 10 9.9 (-0.1) (pending ledger
  fragments 49 to 64 files). **Rose:** HAC Aspect 11 8.2 (+0.1) (slow-improvement flags 14 to 13). All other aspects
  unchanged.
- **Idle time:** checked against the flow logs and real: no flow ran for 967 minutes in one piece (2026-12-30T09:35Z to
  2026-12-31T01:42Z). hac#2203 and hac#2215 blocked each other through a whole-tree test and waited for a decision:
  added to hac#870.
- **Merges:** holon-agentic-coder#2346 (32 seconds after the last report), #2345, #2315, #2277, #2347 and #2344; no
  holon-coherence merge; harness#697, #700 to #705 and #707 to #709. Last merged holon-agentic-coder#2344,
  holon-coherence#383, harness#709.
- **Measured commits:** hac d3b9639be, coherence d8de2e0e1, harness 4fd6c54be, each `origin/main`. The run used fresh
  clones from GitHub, because the script adds worktrees and runs `git worktree prune`. The configuration files of the
  shared repositories were byte-identical before and after the run. Flow logs and state were read from the root harness
  checkout.
- **Suggestions of the previous audit:** none is done or has an open pull request. hac#888, hac#899 and meta#394 are
  untouched, as are the older meta#699, meta#681, meta#674, meta#554 and meta#393. For hac#888 the situation is better:
  the installed engine is 1 commit behind `origin/main` (17 before), and harness#704, #705, #707 and #708 keep the
  engine of a live flow in place; the report that hac#888 asks for does not exist yet.
- **Threshold findings:** 3, covered by meta#393, coh#364 and meta#350. None new; the renderer still matches them
  wrongly (meta#554), so it ran with `--dry-run`.
- **Coordinator failures:** no new row since CF-0363, although 16 flow runs have stopped since then. The check that
  should notice passes where `flow_runs.jsonl` is missing: filed meta#710 (HAC home: hac#2029, hac#2333).
- **Not measured:** context compaction loss, diff package dispersion, intent concerns, merge-queue and ready-to-queue
  wait in the window (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics,
  tokens, tool failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet, stage-4 CI wait, window
  review iterations and orchestrator tokens; the per-step flow timing table. HAC orchestrator tokens read 0 (meta#370).
  No test suite was run.
- **Issues filed:** meta#710. **Commented on:** hac#870, hac#887, hac#899, meta#393.

### 2026-12-29T23:41:11Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py`): seven
  holon-agentic-coder merges between 23:29:52Z and 23:31:25Z since the 2026-12-29T15:36:15Z entry. No audit was missed
  in between: the count was 0 until the first of them.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-29T23-35-24Z.md](../docs/ecosystem-audit-report-2026-12-29T23-35-24Z.md) (HAC
  9.35 (-0.01); COH 9.30 (-0.03); Harness 8.38 (-0.02)).
- **Fell:** Aspect 12 HAC 6.6 (-0.3), Coherence 6.4 (-0.3), harness 8.1 (-0.4). **Rose:** HAC Aspect 11 8.1 (+0.2)
  (slow-improvement flags 16 to 14); harness Aspect 7 10.0 (+0.2) (the one flaky run left the window). All other aspects
  unchanged.
- **Comparable:** Aspects 1 to 10 yes. Aspect 12 only in part: idle share 35.3% over 8.1 h, against 28.0% over 1.2 h in
  the last report and 79.6% over 64.9 h in the one before (cap 8 each time). Coherence fell without a merge or a code
  change.
- **Merges:** holon-agentic-coder#2194, #2294, #2314, #2339, #2340, #2349 and #2351; no holon-coherence merge. Last
  merged holon-agentic-coder#2351, holon-coherence#383, harness#700.
- **Measured commits:** hac ffd4ea24d, coherence d8de2e0e1, harness c6712d2a3, each `origin/main` when cloned;
  harness#697 and #700 were merged minutes later and are not in the harness column. The run used fresh clones from
  GitHub, because the script adds worktrees and runs `git worktree prune`. The configuration files of the two shared
  target repositories were byte-identical before and after the run. Flow logs and state were read from the root harness
  checkout.
- **Suggestions of the previous audit:** meta#699 is open with no pull request and no comment: untouched. meta#681,
  meta#674, meta#394 and meta#554 are open with no pull request: untouched.
- **Threshold findings:** 3, covered by meta#393, coh#364 and meta#350. None new.
- **Found:** two flows (hac#2269 and hac#1932) stopped on the fault of hac#2311 hours after its fix was merged, because
  the installed engine is 17 commits behind `origin/main`: added to hac#888.
- **Coordinator failures:** no new row since CF-0363.
- **Not measured:** context compaction loss, diff package dispersion, intent concerns (all columns); merge-queue and
  ready-to-queue wait in the window (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and
  slice economics, tokens, tool failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet, stage-4 CI
  wait, window review iterations and orchestrator tokens; the per-step flow timing table and why slots stood idle. HAC
  orchestrator tokens read 0 (meta#370).
- **Issues filed:** none. **Commented on:** hac#888, hac#899, meta#394.

### 2026-12-29T15:36:15Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py`), 72 minutes after the
  2026-12-29T14:19:48Z report.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-29T15-31-34Z.md](../docs/ecosystem-audit-report-2026-12-29T15-31-34Z.md) (HAC
  9.36 (+0.18); COH 9.33 (+0.16); Harness 8.40 (+0.17)).
- **Fell:** no aspect. **Rose:** Aspect 12 HAC 6.9 (+1.8), Coherence 6.7 (+1.9), harness 8.5 (+2.0), from the short
  window only (idle share 28.0% over 1.22 h, was 79.6% over 64.9 h); HAC Aspect 11 7.9 (+0.3) (slow-improvement flags 19
  to 16).
- **Merges:** last merged holon-agentic-coder#2337, holon-coherence#383, harness#696.
- **Measured commits:** hac 8077be08c, coherence d8de2e0e1, harness c6712d2a3 (all `origin/main`), from fresh clones:
  the script adds and prunes worktrees, so the shared repositories were not used. The configuration files of the two
  shared target repositories were byte-identical before and after the run. Flow logs and state were read from the root
  harness checkout.
- **Suggestions of the previous audit:** meta#694, meta#554, meta#393, meta#350, meta#669 and coh#364 are all open with
  no open pull request: untouched.
- **Threshold findings:** 3, covered by meta#393, coh#364 and meta#350. None new.
- **Coordinator failures:** CF-0357 to CF-0363 are new to the audit. `resume-checkpoint` repeats (26 to 32 rows):
  flagged on meta#681. CF-0357 is on meta#680, CF-0360 on hac#2319.
- **Not measured:** context compaction loss, diff package dispersion, intent concerns and merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics, tokens, tool
  failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet, stage-4 CI wait, window review
  iterations and orchestrator tokens; the per-step flow timing table and why slots stood idle. HAC orchestrator tokens
  read 0 (meta#370).
- **Issues filed:** meta#699. **Commented on:** meta#681, meta#674, meta#394, meta#554.

### 2026-12-29T14:24:04Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge, overdue (`0-LLM`; only `ecosystem_audit.py` and `ecosystem_audit_render.py`), since the
  2026-12-26T21:30:48Z entry.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-29T14-19-48Z.md](../docs/ecosystem-audit-report-2026-12-29T14-19-48Z.md) (HAC
  9.18 (+0.01); COH 9.17 (=); Harness 8.23 (-0.04)).
- **Fell:** Aspect 12 HAC 5.1 (-0.2), Coherence 4.8 (-0.1), harness 6.5 (-0.2) (idle share 79.6% at cap 8, was 70.8%);
  harness Aspect 7 9.8 (-0.2) (one flaky hygiene run of 108, fixed by harness#677). **Rose:** Aspect 11 HAC 7.6 (+0.2),
  Aspect 10 HAC and Coherence 10.0 (+0.1).
- **Merges:** 31 into `main` since the previous entry (28 holon-agentic-coder, 3 holon-coherence). Last merged
  holon-agentic-coder#2304, holon-coherence#383, harness#685. The audit was late because only step 7 of post-pr-merge
  runs the due check and nothing else does: filed meta#694.
- **Measured commits:** hac 66e0445be, coherence d8de2e0e1, harness 6fc99b865 (all `origin/main`), from fresh clones:
  the script adds and prunes worktrees, so the shared repositories were not used. Flow logs and state were read from the
  root harness checkout.
- **Threshold findings:** 3, covered by meta#393, coh#364 and meta#350. None new.
- **Coordinator failures:** CF-0353 to CF-0356 are new. `overlap-scheduling` repeats (CF-0353, CF-0355, CF-0356):
  flagged on meta#669.
- **Not measured:** context compaction loss, diff package dispersion, intent concerns, merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, EV and slice economics, tokens, tool failures,
  stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet, window review iterations and orchestrator tokens;
  the per-step flow timing table and why slots stood idle.
- **Issues filed:** meta#694. **Commented on:** meta#554, meta#393, meta#350, meta#669, coh#364.

### 2026-12-26T21:30:48Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge (`0-LLM` deterministic renderer), since the 2026-12-26T13:34:33Z report.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-26T21-26-37Z.md](../docs/ecosystem-audit-report-2026-12-26T21-26-37Z.md) (HAC
  9.17 (-0.21); COH 9.17 (-0.21); Harness 8.27 (-0.20)).
- **Movers:** Aspect 12 HAC 5.3 (-2.5), Coherence 4.9 (-2.6), harness 6.7 (-2.5) (idle share about 71% at cap 8, was
  8.3%); HAC Aspect 11 7.4 (+0.1). All other aspects unchanged.
- **Threshold findings:** 3 from the renderer, covered by coh#364, meta#350 and meta#393; one coherence import cycle
  (coh#380). None new.
- **Merges:** holon-agentic-coder#2193, #2197, #2228, #2232 and #2233 since the previous report; no holon-coherence
  merge. Last merged holon-agentic-coder#2233, holon-coherence#378, harness#648.
- **Measured commits:** hac 9139d4c7f, coherence d97bdc130, harness 53c46c436 (all `origin/main`).
- **Coordinator failures:** CF-0335 to CF-0350 are new in the ledger on `origin/main`. CF-0338 repeats CF-0321; its
  engine issue hac#2209 is closed. CF-0348 had no automatic check: filed meta#656.
- **Not measured:** context compaction loss, diff package dispersion, intent concerns and merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics, tokens, tool
  failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet, stage-4 CI wait, window review
  iterations and orchestrator tokens. HAC orchestrator tokens read 0 (meta#370). Why slots stood idle, and the per-step
  flow timing table, were not measured.
- **Issues filed:** meta#656. **Commented on:** meta#554, meta#393, meta#350, coh#364, coh#380.

### 2026-12-26T13:38:34Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge: holon-agentic-coder#2191, #2195, #2196, #2202 and holon-coherence#378 since the
  2026-12-26T10:52:25Z report (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-26T13-34-33Z.md](../docs/ecosystem-audit-report-2026-12-26T13-34-33Z.md) (HAC
  9.38 (+0.04); COH 9.38 (=); Harness 8.47 (+0.06)).
- **Threshold findings:** 2, both matched to open issues by hand (holon-coherence#364, meta#350); none new. One import
  cycle in coherence, outside the renderer thresholds, has a new issue.
- **Merges:** last merged holon-agentic-coder#2202, holon-coherence#378, harness#631 (harness 2 merges in the window).
- **Measured commits:** hac 376ce02ad, coherence d97bdc130, harness a24739b08 (all `origin/main` at fetch time).
- **Movers:** Coherence Aspect 1 9.3 (-0.5) and Aspect 6 7.9 (-0.2) (import cycle from coh#378); Aspect 10 9.9 (-0.1);
  HAC Aspect 11 7.3 (-0.4) (slow-improvement flags 18 to 22); Coherence Aspect 11 9.4 (+0.1); Aspect 12 HAC 7.8 (+0.8),
  Coherence 7.5 (+0.8), harness 9.2 (+0.8) (idle share 8.3% at cap 8, was 27.6%). HAC patch-to-verdict median 886.0s
  (1018.0s before).
- **Not measured:** context compaction loss, diff package dispersion, intent concerns and merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics, tokens, tool
  failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet. HAC and coherence orchestrator tokens
  read 0 (meta#370).
- **Coordinator failures since the last audit:** none recorded after CF-0334.
- **Issues filed:** coh#380. **Commented on:** coh#364, coh#370, meta#350, meta#553, hac#1624, hac#887.

### 2026-12-26T10:56:19Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge: holon-agentic-coder#2149, #2173, #2182, #2187 and #2190 since the 2026-12-26T05:50:11Z
  report (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-26T10-52-25Z.md](../docs/ecosystem-audit-report-2026-12-26T10-52-25Z.md) (HAC
  9.34 (-0.04); COH 9.38 (-0.06); Harness 8.41 (-0.05)).
- **Threshold findings:** 3, all matched to open issues by hand (holon-coherence#364, meta#350, meta#553); none new.
- **Merges:** last merged holon-agentic-coder#2190, holon-coherence#376, harness#629 (harness 3 merges in the window).
- **Measured commits:** hac 31eef0d61, coherence 6de592585, harness 9c107e3d1 (all `origin/main` at fetch time).
- **Movers:** Aspect 12 HAC 7.0 (-0.6), Coherence 6.7 (-0.7), harness 8.4 (-0.6) (idle share 27.6% at cap 8, was 13.1%);
  Aspect 11 HAC 7.7 (+0.3), Coherence 9.3 (-0.1); Aspect 6 HAC 8.3 (-0.1); Aspect 9 HAC 9.7 (-0.1). HAC patch-to-verdict
  median 1018.0s (770.0s before).
- **Not measured:** context compaction loss, diff package dispersion, intent concerns and merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics, tokens, tool
  failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet and orchestrator tokens. HAC orchestrator
  tokens read 0 (meta#370).
- **Coordinator failures since the last audit:** none recorded after CF-0334.
- **Issues filed:** none. **Commented on:** coh#364, meta#350, meta#553, meta#554, hac#1624, hac#887.

### 2026-12-26T05:55:57Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge: 5 holon-agentic-coder and 1 holon-coherence merges since the 2026-12-25T22:26:07Z report
  (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-26T05-50-11Z.md](../docs/ecosystem-audit-report-2026-12-26T05-50-11Z.md) (HAC
  9.38 (+0.05); COH 9.44 (+0.06); Harness 8.46 (+0.09)).
- **Threshold findings:** 2, both matched to open issues by hand (holon-coherence#364, meta#350).
- **Merges:** last merged holon-agentic-coder#2186, holon-coherence#376, harness#626 (harness 2 merges in the window).
- **Measured commits:** hac 236ff311b, coherence 6de592585, harness d18744341 (all `origin/main` at fetch time).
- **Movers:** Aspect 12 HAC 7.6 (+1.0), Coherence 7.4 (+0.9), harness 9.0 (+1.1) (idle share 13.1% at cap 8, with 147
  over-cap minutes); Aspect 11 HAC 7.4 (-0.3, slow improvements 18 to 21); Aspect 2 Coherence 8.7 (-0.1, lifecycle.py
  388 lines). HAC patch-to-verdict median 770.0s (723.0s before).
- **Not measured:** context compaction loss, diff package dispersion and intent concerns (all columns); merge-queue and
  ready-to-queue wait in the window; harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics,
  tokens, tool failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet. HAC and Coherence
  orchestrator tokens read 0 from 0 conversations (meta#370).
- **Coordinator failures since the last audit:** none recorded after CF-0334.
- **Issues filed:** none. **Commented on:** coh#364, hac#887, hac#1624, hac#899, meta#624, meta#369, meta#350.

### 2026-12-25T22:33:26Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge: 11 holon-agentic-coder and 1 holon-coherence merges since the 2026-12-25T11:27:45Z report
  (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-25T22-26-07Z.md](../docs/ecosystem-audit-report-2026-12-25T22-26-07Z.md) (HAC
  9.33 (=); COH 9.38 (+0.03); Harness 8.37 (+0.04)).
- **Threshold findings:** 3, all matched to open issues by hand (holon-coherence#364, meta#350, meta#553).
- **Merges:** last merged holon-agentic-coder#2165, holon-coherence#371, harness#623 (harness 3 merges in the window).
- **Measured commits:** hac c53b64ad3, coherence 7a140f2b8, harness 33d0e6c4b (all equal `origin/main` at fetch time).
- **Movers:** Aspect 10 HAC 9.9 (-0.1, pending fragment files 33 to 63); Aspect 11 HAC 7.7 (-0.3, slow improvements 15
  to 18); Aspect 12 HAC 6.6 (+0.3), Coherence 6.5 (+0.3), harness 7.9 (+0.4) (idle share 38.9% at cap 8). HAC
  patch-to-verdict median 723.0s (477.0s before).
- **Not measured:** context compaction loss, diff package dispersion, intent concerns and merge-queue and ready-to-queue
  wait (all columns); harness budgets, knowledge, ratchet, held-out, gh timeline, EV and slice economics, tokens, tool
  failures, stage-4 CI wait and orchestrator tokens; coherence wrapper ratchet.
- **Coordinator failures since the last audit:** none recorded after CF-0334.
- **Issues filed:** meta#624. **Commented on:** hac#887, hac#1624, hac#899, coh#364, meta#350, meta#553, meta#369,
  meta#370.

### 2026-12-25T11:31:32Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge: 5 holon-agentic-coder and 2 holon-coherence merges since the 2026-12-25T06:20:54Z report
  (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-25T11-27-45Z.md](../docs/ecosystem-audit-report-2026-12-25T11-27-45Z.md) (HAC
  9.33 (-0.04); COH 9.35 (-0.02); Harness 8.33 (=)).
- **Threshold findings:** 3, all matched to open issues by hand (holon-coherence#364, meta#350, meta#553; the renderer's
  dry run would have refiled the two file-size findings and matched idle slots to meta#413, meta#554).
- **Merges:** last merged holon-agentic-coder#2137, holon-coherence#368, harness#618 (harness 3 merges in the window).
- **Measured commits:** hac 3f8b11378, coherence fdb694d96, harness fb14ff13b (all equal `origin/main` at fetch time).
- **Movers:** Aspect 11 HAC 8.0 (-0.3, slow improvements 12 to 15), Coherence 9.4 (-0.1); Aspect 12 Coherence 6.2
  (-0.2); Aspect 2 Coherence 8.8 (+0.2); Aspect 6 HAC 8.4 (-0.1); Aspect 9 Coherence 9.9 (-0.1). HAC patch-to-verdict
  median 477.0s (284.0s before); idle share 49.3% at cap 8; Coherence test files over 900 lines 0 to 3.
- **Not measured:** harness budgets, knowledge, gh timeline, EV and slice economics, held-out, tokens, tool failures and
  wrapper ratchet; coherence wrapper ratchet; context compaction loss; diff package dispersion; intent concerns;
  merge-queue and ready-to-queue wait in the window. Orchestrator tokens read 0 from 0 conversations (meta#370).
- **Coordinator failures since the last audit:** CF-0317 to CF-0334.
- **Issues filed:** holon-coherence#370. **Commented on:** holon-coherence#364, meta#350, meta#553, meta#370, hac#1624,
  hac#899.

### 2026-12-25T06:24:56Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge, overdue: 38 holon-agentic-coder and 5 holon-coherence merges since the 2026-12-24T00:27:13Z
  report (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-25T06-20-54Z.md](../docs/ecosystem-audit-report-2026-12-25T06-20-54Z.md) (HAC
  9.37 (-0.13); COH 9.37 (-0.11); Harness 8.33 (-0.07)).
- **Merges:** last merged holon-agentic-coder#2116, holon-coherence#361, harness#611 (harness 18 merges in the window).
- **Measured commits:** hac 1b627090c, coherence 1a7067700, harness 8671611d6 (all equal `origin/main` at fetch time).
- **Movers:** Aspect 12 HAC 6.3 (-1.0), Coherence 6.4 (-1.2), harness 7.5 (-0.8), idle share 50.9% at cap 8; Aspect 1
  HAC 9.6 (-0.3); Aspect 11 HAC 8.3 (-0.3); Aspect 2 Coherence 8.6 (-0.2).
- **Not measured:** harness budgets, knowledge, gh timeline, EV and slice economics, held-out, tokens, tool failures and
  wrapper ratchet; coherence wrapper ratchet; context compaction loss; diff package dispersion; intent concerns;
  merge-queue and ready-to-queue wait in the window.
- **Coordinator failures since the last audit:** CF-0294 to CF-0316.
- **Issues filed:** holon-coherence#364. **Commented on:** meta#599, hac#876, hac#1624.

### 2026-12-24T00:30:06Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** routine self-improvement audit after hac#1989 merged; also the Aspect 8 measurement for hac#1571 (`0-LLM`
  deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-24T00-27-13Z.md](../docs/ecosystem-audit-report-2026-12-24T00-27-13Z.md) (HAC
  9.50 (+0.18); COH 9.48 (+0.15); Harness 8.40 (+0.16)). Aspect 8 is not comparable with reports before 2026-12-23
  (formula changed in harness#583).
- **Threshold findings:** 0 filed, 2 matched to open issues (meta#350 for the file over 350 lines; idle slots on
  meta#553, the renderer's meta#413 match being wrong, meta#554).
- **Merges since the 2026-12-23T20:58:35Z snapshot:** holon-agentic-coder 6 (#1980, #1981, #1984 to #1986, #1989),
  holon-coherence 0, harness 9 (#578, #579, #581 to #583, #585, #587 to #589). Last merged: holon-agentic-coder#1989,
  holon-coherence#343, harness#589.
- **Measured commits:** hac 3c5cc5e8e, coherence bcaadd141, harness 12dfa2ea5 (all equal `origin/main`).
- **Movers:** Aspect 8 HAC 10.0 (+0.5), Coherence 10.0 (+0.1), harness 10.0 (+0.1) (new formula, 0 unlogged broad
  handlers); Aspect 12 HAC 7.3 (+1.7), Coherence 7.6 (+1.8), harness 8.3 (+1.8), idle share 29.9% at cap 8 (81.0%
  before).
- **Not measured:** harness budgets, knowledge, gh timeline, EV and slice economics, held-out, tokens, tool failures and
  wrapper ratchet; coherence wrapper ratchet, orchestrator tokens, stage-4 CI wait and window review iterations; context
  compaction loss; merge-queue and ready-to-queue wait in the window.
- **Coordinator failures since the last audit:** CF-0288 to CF-0293.
- **Issues filed:** none. **Commented on:** meta#350, meta#553, hac#1571, hac#1440.

### 2026-12-23T21:01:50Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge since the 2026-12-23T11:38:19Z audit (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-23T20-58-35Z.md](../docs/ecosystem-audit-report-2026-12-23T20-58-35Z.md) (HAC
  9.32 (-0.05); COH 9.33 (-0.05); Harness 8.24 (-0.05)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues (meta#111; the idle-slot match to meta#413 is
  wrong, meta#554, so it is recorded on meta#553 and meta#369).
- **Merges since the 2026-12-23T11:35:35Z snapshot:** holon-agentic-coder 9 (#1948, #1954, #1955, #1959, #1960, #1962,
  #1966, #1968, #1970), holon-coherence 0, harness 4 (#573 to #576). Last merged: holon-agentic-coder#1970,
  holon-coherence#343, harness#576.
- **Measured commits:** hac c4189a124, coherence bcaadd141, harness 4373b3825 (all equal `origin/main`).
- **Movers:** only Aspect 12: HAC 5.6 (-0.6), Coherence 5.8 (-0.6), harness 6.5 (-0.6), from idle share 81.0% at cap 8
  over a 9.38 h window (59.8% / 60.2% / 60.2% before), 227 minutes with no live flow.
- **Not measured:** harness budgets, knowledge, gh timeline, EV and slice economics, held-out, tokens, tool failures and
  wrapper ratchet; coherence wrapper ratchet, orchestrator tokens, stage-4 CI wait and window review iterations; context
  compaction loss; diff package dispersion; intent concerns; merge-queue and ready-to-queue wait in the window. HAC
  orchestrator tokens read 0 from 0 conversations (meta#370).
- **Coordinator failures since the last audit:** CF-0286 (HAC home holon-agentic-coder#1929) and CF-0287 (meta#577).
- **Issues filed:** none. **Commented on:** meta#111, meta#369, meta#370, meta#553, meta#554.

### 2026-12-23T11:38:19Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge since the 2026-12-23T09:56:26Z audit (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-23T11-35-35Z.md](../docs/ecosystem-audit-report-2026-12-23T11-35-35Z.md) (HAC
  9.37 (-0.01); COH 9.38 (-0.03); Harness 8.29 (-0.04)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues (meta#111; the idle-slot match to meta#413 is
  wrong, meta#554, so it is recorded on meta#553 and meta#369).
- **Merges since the 2026-12-23T09:56:26Z audit:** holon-agentic-coder 5 (#1924, #1944 to #1947), holon-coherence 0,
  harness 4 (#569 to #572). Last merged: holon-agentic-coder#1947, holon-coherence#343, harness#572.
- **Measured commits:** hac 86291cd4b, coherence bcaadd141, harness 9fdc20371 (all equal `origin/main`).
- **Movers:** Aspect 12 HAC 6.2 (-0.4), Coherence 6.4 (-0.4), harness 7.1 (-0.4), idle 59.8% / 60.2% / 60.2% at cap 8;
  HAC Aspect 11 8.6 (+0.2, slow improvements 11 to 9); harness Aspect 3 0.0 (-0.3, `max_cc` 194 to 199) and Aspect 7
  10.0 (+0.2).
- **Not measured:** harness budgets, knowledge, gh timeline, EV and slice economics, held-out, tokens, tool failures and
  wrapper ratchet; coherence wrapper ratchet, orchestrator tokens, stage-4 CI wait and window review iterations; context
  compaction loss; diff package dispersion; intent concerns; merge-queue and ready-to-queue wait in the window.
- **Issues filed:** none. **Commented on:** meta#111, meta#369, meta#553, meta#554, hac#887.

### 2026-12-23T09:56:26Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge since the 2026-12-23T07:03:25Z audit (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-23T09-53-30Z.md](../docs/ecosystem-audit-report-2026-12-23T09-53-30Z.md) (HAC
  9.38 (+0.03); COH 9.41 (+0.06); Harness 8.33 (+0.06)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues (meta#111; the idle-slot match to meta#413 is
  wrong, meta#554, so it is recorded on meta#553 and meta#369).
- **Merges since the 2026-12-23T07:03:25Z audit:** holon-agentic-coder 5 (#1926, #1927, #1930, #1942, #1943),
  holon-coherence 0, harness 4 (#562, #566 to #568). Last merged: holon-agentic-coder#1943, holon-coherence#343,
  harness#568.
- **Measured commits:** hac 0c81549d3, coherence bcaadd141, harness 75a071c95 (harness#567 and #568 merged after the
  harness commit was read).
- **Movers:** Aspect 12 HAC 6.6 (+0.8), Coherence 6.8 (+0.7), harness 7.5 (+0.8), idle 49.5% / 49.4% / 49.6% at cap 8;
  HAC Aspect 11 8.4 (-0.3, slow improvements 8 to 11) and Aspect 6 8.5 (-0.1).
- **Not measured:** harness budgets, knowledge, gh timeline, held-out, tokens, tool failures and wrapper ratchet;
  coherence wrapper ratchet, orchestrator tokens and stage-4 CI wait; context compaction loss; diff package dispersion;
  intent concerns; merge-queue and ready-to-queue wait in the window.
- **Issues filed:** none. **Commented on:** meta#111, meta#369, meta#553, meta#554, hac#887.

### 2026-12-23T07:03:25Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** fifth merge since the 2026-12-23T05:25:02Z audit (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-23T07-00-16Z.md](../docs/ecosystem-audit-report-2026-12-23T07-00-16Z.md) (HAC
  9.35 (+0.03); COH 9.35 (+0.02); Harness 8.27 (+0.02)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues (meta#111; the idle-slot match to meta#413 is
  wrong, meta#554, so it is recorded on meta#553 and meta#369).
- **Merges since the 2026-12-23T05:25:02Z audit:** holon-agentic-coder 5 (#1910 to #1913, #1917), holon-coherence 0,
  harness 4 (#558 to #561). Last merged: holon-agentic-coder#1917, holon-coherence#343, harness#561.
- **Measured commits:** hac 6f4d51ad5, coherence bcaadd141, harness 281fc9338 (targets equal `origin/main`).
- **Movers:** Aspect 12 HAC 5.8 (+0.2), Coherence 6.1 (+0.3), harness 6.7 (+0.2), idle 71.6% / 69.2% / 69.2% at cap 8
  over a 1.67 h window; HAC Aspect 10 10.0 (+0.2), pending ledger fragments 187 files to 1 (hac#1917).
- **Not measured:** harness budgets, knowledge, gh timeline, held-out, tokens, tool failures and wrapper ratchet;
  coherence wrapper ratchet, orchestrator tokens and stage-4 CI wait; context compaction loss; diff package dispersion;
  intent concerns; merge-queue and ready-to-queue wait in the window.
- **Issues filed:** none. **Commented on:** meta#111, meta#369, meta#553, meta#554, hac#887.

### 2026-12-23T05:25:02Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness, 0-LLM)

- **Trigger:** maintainer invoked /ecosystem_audit; also due after more than five merges (`0-LLM` deterministic
  renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-23T05-20-20Z.md](../docs/ecosystem-audit-report-2026-12-23T05-20-20Z.md) (HAC
  9.32 (-0.01); COH 9.33 (-0.12); Harness 8.25 (-0.13)).
- **Threshold findings:** 0 filed, 2 deduplicated against open issues. The idle-slot match to meta#413 is wrong
  (meta#554).
- **Merges since the 2026-12-20T23:36:07Z audit:** holon-agentic-coder 33, holon-coherence 0, harness 14. Last merged:
  holon-agentic-coder#1905, holon-coherence#343, harness#552.
- **Measured commits:** hac 8497a8155, coherence bcaadd141, harness a95968b94.
- **Baselines:** score deltas are against the 2026-12-20T23:36:07Z report; its snapshot is missing, so the audit window
  starts at 2026-12-20T13:38:23Z and overlaps that audit (meta#556).
- **Largest movers:** Aspect 12 HAC 5.6 (-1.5), Coherence 5.8 (-1.5), harness 6.5 (-1.4): idle slot-hours 83.8% at cap 8
  (meta#369). HAC Aspect 2 9.9 (+0.9) and Aspect 6 8.6 (+0.6): audit shallow wrappers 268 to 21, ratchet 306 to 0.
- **Not measured:** harness budgets, knowledge, gh timeline, held-out, tokens, tool failures and wrapper ratchet;
  context compaction loss; diff package dispersion; intent concerns; merge-queue and ready-to-queue wait in the window.
- **Issues filed (Project #2, Ready):** meta#553 (P1), meta#554, meta#555, meta#556, meta#557 (P2).
- **Commented on:** meta#369, meta#379, meta#414, hac#887.

### 2026-12-20T23:36:07Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

Trigger: due (37 merges since the 2026-12-20T13:38:23Z audit: hac#1783 to hac#1840, coh#343, meta#532, meta#533). Last
merged PRs: holon-agentic-coder#1860, holon-coherence#343, harness#533. Report:
[ecosystem-audit-report-2026-12-20T23-36-07Z.md](ecosystem-audit-report-2026-12-20T23-36-07Z.md). Mean of 12 aspects:
HAC 9.33 (+0.10), Coherence 9.45 (+0.12), harness 8.38 (+0.11). Largest mover: Aspect 12 HAC 7.1 (+1.4), Coherence 7.3
(+1.5), harness 7.9 (+1.4), with idle slots at 39.3% (31.3 of 79.7 slot-hours) against a cap of 8, not 11. HAC Aspect 2
9.0 (-0.1) and Aspect 10 9.9 (-0.1). Harness Aspect 3 stays 0.3 (`run_flow` CC 194, was 162); harness Aspect 10 stays
7.0.

Run findings: (a) uncommitted harness-root edits (coordinator-failure rows including CF-0275, a `run_holon_flow.py`
edit, files 200 and 250) were lost when the batch-readiness step restored a file to HEAD; (b) post-merge of the 37-PR
batch took 34 minutes because it processes PRs serially while concurrent runs race (meta#529); (c) 7 legacy
Refs-partials remain `unmet-acceptance`: holon-agentic-coder#1440, #901, #850, #860 (open) and #855, #1801, #1502
(closed, which breaks the closed-issue rule).

Issues filed (Project #2, Ready, Priority P1):

- `holon-agentic-coder-ref-metadata#541`: post-merge and batch-readiness must never restore files in the shared root
  checkout (CF-0275).
- `holon-agentic-coder-ref-metadata#542`: batch post-merge in one pass, parallel per repository, one install and one
  ledger append.
- `holon-agentic-coder-ref-metadata#543`: reconcile the seven legacy unmet-acceptance partials into parent and child
  cards.

Commented on existing issues: `holon-agentic-coder-ref-metadata#350`, `#351`, `#379`, `#393`, `#481`, `#499`, `#529`.

NOT_MEASURED: harness budgets, knowledge, gh timeline, held-out and ratchet; context compaction loss; diff package
dispersion; intent concerns; merge-queue and ready-to-queue wait in the window.

### 2026-12-20T13:41:32Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (latest merges hac#1779, hac#1778, hac#1772, meta#523). Measured at
  `holon-agentic-coder` `edc2e5a5b`, `holon-coherence` `95d7f999c` and harness `4fb63580c`, all `origin/main`.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-20T13-38-23Z.md](../docs/ecosystem-audit-report-2026-12-20T13-38-23Z.md) (HAC
  9.23 (+0.04); COH 9.33 (-0.05); harness 8.27 (-0.19), against the 2026-12-19T13:15:47Z report).
- **Headline:** harness Aspect 3 0.3 (-1.3, max CC 194); Aspect 12 HAC 5.7 (-1.1), COH 5.8 (-0.9), harness 6.5 (-1.0),
  idle slot-hours 86.6% against cap 8; Aspect 11 HAC 8.8 (+0.1, 7 slow-improvement keys).
- **Run findings:** install_holon via bare python3 failed on harness_lock (meta#451, recurrence); concurrent post-merge
  runs both closed hac#1540; post-merge prune marked closed hac#1753, #1770, #1771 unresolved.
- **Issues created:** holon-agentic-coder-ref-metadata#529 (concurrent post-merge race), #530 (prune reports closed
  issues unresolved).
- **Commented on:** holon-agentic-coder-ref-metadata#451, #350, #351, #369, #379.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, tokens, tool-call failures; windowed queue wait,
  ready-to-queue; compaction loss; diff package dispersion; intent concerns.

### 2026-12-19T13:15:47Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (15 HAC PRs merged: #1688, #1689, #1690, #1692, #1694, #1700, #1701, #1704, #1705,
  #1706, #1707, #1709, #1710, #1713, #1714; harness #501 to #506; no COH merges). Measured at `holon-agentic-coder`
  `b8df96720`, `holon-coherence` `075c02c32` and harness `90c256f62`, all `origin/main`. Last merged: HAC #1714, harness
  #506.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-19T13-15-47Z.md](../docs/ecosystem-audit-report-2026-12-19T13-15-47Z.md) (HAC
  9.19 (-0.01); COH 9.38 (=); harness 8.46 (+0.02), against the 2026-12-19T10:02:30Z report).
- **Headline:** HAC Aspect 11 8.7 (-0.4; 8 slow-improvement flags, bug drag 23); Aspect 12 HAC 6.8 (+0.3), COH 6.7
  (-0.1), harness 7.5 (+0.2). Patch-to-verdict median HAC 183.0s, no flakes. Idle slot-hours 50.8% (44.88 of 88.4).
  Held-out pass@1 unchanged (41/49, 49/54). Harness `run_flow` CC 168.
- **Coordinator failures reviewed:** CF-0269 to CF-0272 appended (old hygiene run re-run cancelled the labelled run;
  second hac#1693 driver; readiness output piped through `tail -12`; meta#505 reported ready before CI), plus the review
  budget not reset across resumes and the drafter refusal patterns (whole-tree budget-file hold, coverage-half rule with
  harness-side criteria).
- **Issues created:** holon-agentic-coder#1719 (review budget across resumes), #1720 (hygiene run cancelled by an older
  re-run); holon-agentic-coder-ref-metadata#509 (budget-file hold per key), #510 (harness-side exclusion form), #511
  (one live driver per issue), #512 (CI re-run guard), #513 (readiness verdict line), #514 (ready report CI verdict).
- **Already covered, not refiled:** whole-tree overlap refusal (meta#497), idle slot-hours (meta#369, #393), harness
  `run_flow` CC (meta#350), harness NOT_MEASURED gaps (meta#351), unlogged broad excepts (meta#431), held-out pass@1
  (meta#371), slow-improvement keys (meta#379), stale budget overrides (hac#1578), wrappers (hac#890), module split
  (hac#892).
- **Commented on:** holon-agentic-coder-ref-metadata#350, #371, #379, #497; holon-agentic-coder#857.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue;
  context compaction loss; diff package dispersion; intent concerns; COH wrapper ratchet.

### 2026-12-19T02:12:58Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (16 HAC PRs merged: #1616, #1617, #1619, #1627, #1628, #1629, #1631, #1632, #1633,
  #1636, #1639, #1642, #1643, #1644, #1646, #1648; harness #482, #483; no COH merges). Measured at `holon-agentic-coder`
  `e3e83fe6c`, `holon-coherence` `075c02c32` and harness `43ef3041a`, all `origin/main`. Last merged: HAC #1648, harness
  #483.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-19T02-12-58Z.md](../docs/ecosystem-audit-report-2026-12-19T02-12-58Z.md) (HAC
  9.29 (+0.11); COH 9.47 (+0.10); harness 8.53 (+0.10), against the 2026-12-18T22:14:37Z report).
- **Headline:** every mean moved through Aspect 12 only (HAC 7.6 +1.4, COH 7.8 +1.2, harness 8.3 +1.2) because idle
  slot-hours fell from 60.9% to 29.1% (9.25 of 31.73), not through target changes; HAC Aspect 10 9.8 (-0.1, pending
  fragments 151 / 1,405 to 157 / 1,457). HAC patch-to-verdict median 323.5s (224.5s before), no flakes (0/864). Held-out
  pass@1 unchanged (41/49, 49/54). Harness `run_flow` CC 166 (Aspect 3 1.7). Shallow wrappers HAC 188 (ratchet
  211/5,877).
- **Shared Stage 3 suite-slot wait (`tests:slot-wait`, measured by hand from `todo/flow-*.log` since
  2026-12-18T02:00Z):** 144 waits, 2.89 slot-hours (about 9% of the window), median 0 s, 11 waits of 300 s or more, 3 of
  840 s or more, longest 1,774 s.
- **Issues created:** holon-agentic-coder#1657 (self-doc behavior check re-runs on PR body edits and flashes BLOCKED),
  holon-agentic-coder-ref-metadata#484 (audit measures `tests:slot-wait`), #485 (launch readiness refuses a partial
  intent on a non-child issue; drafters create the child first).
- **Already covered, not refiled:** amended resume opens a new PR (hac#1655), acceptance-box forms (meta#479, #480),
  engine child creation (hac#1561), host suite limit (hac#898), patch-to-verdict latency (hac#1624), harness `run_flow`
  CC (meta#350), harness NOT_MEASURED gaps (meta#351, #383, #413), slow-improvement flag keys (meta#379), held-out
  pass@1 (meta#371), pending fragments (hac#887), HAC module split (hac#892), wrappers (hac#890).
- **Commented on:** holon-agentic-coder-ref-metadata#379, #383, #350, #371; holon-agentic-coder#1624, #887.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue;
  context compaction loss; diff package dispersion; intent concerns; COH wrapper ratchet.

### 2026-12-18T22:14:37Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (8 PRs merged: HAC #1603, #1606, #1608, #1609, #1610; COH #338; harness #476,
  #477). Measured at `holon-agentic-coder` `282f59696`, `holon-coherence` `075c02c32` and harness `70ec0217a`, all
  `origin/main`. Last merged: HAC #1620, COH #338, harness #477.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-18T22-14-37Z.md](../docs/ecosystem-audit-report-2026-12-18T22-14-37Z.md) (HAC
  9.18 (+0.12); COH 9.37 (+0.04); harness 8.43 (+0.01)).
- **Headline:** HAC Aspect 1 9.9 (+1.0), Aspect 6 8.0 (+0.4), Aspect 12 6.2 (+0.4), Aspect 2 7.5 (-0.3); COH Aspect 12
  6.6 (+0.5); harness Aspect 3 1.7 (-0.2, `run_flow` CC 166, nesting 7) and Aspect 12 7.1 (+0.3). Idle slot-hours 60.9%
  (62.4 of 102.5). HAC patch-to-verdict median 224.5s (129.0s before), one CI flake (1/872). Held-out pass@1 unchanged
  (41/49, 49/54).
- **Issues created:** holon-agentic-coder#1623 (engine PR body closes the parent named by a child intent; hac#1598
  closed hac#874), #1624 (HAC patch-to-verdict latency); holon-agentic-coder-ref-metadata#478 (merged flows' leftover
  intent files read as holders), #479 (post-merge-verifiable acceptance boxes), #480 (acceptance-box checkable-form
  lint; hac#1595 box 1), #481 (wrapper dirties the main harness checkout through batch-readiness.jsonl).
- **Already covered, not refiled:** harness `run_flow` CC (meta#350), harness NOT_MEASURED gaps (meta#351, #383, #413),
  unlogged broad excepts (meta#431), idle slot-hours (meta#369, #393), held-out pass@1 identical (meta#371), halt-rate
  watch (meta#414), HAC module split (hac#892).
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue;
  context compaction loss; diff package dispersion; intent concerns; COH wrapper ratchet.

### 2026-12-18T09:25:24Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** requested audit via the ecosystem-audit skill; overdue (10 harness merges since the
  `2026-12-18T03:52:05Z` entry). Measured at `holon-agentic-coder` `73c58a2b6`, `holon-coherence` `65e021ae7` and
  harness `8525a1295`, all `origin/main`. Last merged: HAC #1556 (after measurement) and #1555, COH #330, harness #450.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-18T09-25-24Z.md](../docs/ecosystem-audit-report-2026-12-18T09-25-24Z.md) (HAC
  9.06 (-0.17); COH 9.33 (-0.19); harness 8.42 (-0.20)).
- **Headline:** the means moved through Aspect 12 only (HAC 5.8, COH 6.1, harness 6.8; -2.3 to -2.4) because idle
  slot-hours rose from 2.2 to 30.03 of 44.4 (67.6%) with three pi flows live; HAC Aspect 11 +0.3 (9.3). HAC halt rate
  0.308 (small band 0.25). Held-out pass@1 unchanged (41/49, 49/54). Harness `run_flow` is still CC 162.
- **Issues created:** holon-agentic-coder-ref-metadata#451 (post_pr_merge uses bare python3; ModuleNotFoundError
  harness_lock), #452 (intent_coverage --check-closure with two merged PRs), #453 (transient recovery always resumes
  --from-stage review; CF-0247), holon-agentic-coder#1558 (bare pre-flight "Connection error" without HOLON_LOCAL_LLM=1;
  CF-0247).
- **Commented on:** holon-agentic-coder-ref-metadata#440, #81, #393, #369, #350, #111, #432, #371;
  holon-agentic-coder#873, #887, #843.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue and
  review iterations; context compaction loss; diff package dispersion; intent concerns; COH wrapper ratchet.

### 2026-12-18T03:52:05Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (6 merges since the `2026-12-18T02:49:09Z` entry). Measured at
  `holon-agentic-coder` `dd35ad90b`, `holon-coherence` `3ad9b8bd6` (no merges since the last audit) and harness
  `b3201487a`. Last merged HAC: feat(hac): flow guide concepts (#1533); harness #437.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-18T03-52-05Z.md](../docs/ecosystem-audit-report-2026-12-18T03-52-05Z.md) (HAC
  9.23 (-0.05); COH 9.52 (-0.06); harness 8.62 (-0.03)).
- **Headline:** every mean moved only through Aspect 12 (HAC 8.2 -0.4, COH 8.4 -0.7, harness 9.2 -0.3) and HAC Aspect 11
  (9.0, -0.1); all other aspects unchanged. HAC import cycles fell from the 14-module cycle to 2 cycles but Aspect 1
  holds at 8.9. HAC halt rate 0.294 (small band 0.238), COH EV per slot-hour -0.178 (#400). Slow-improvement flags:
  hac#1448 (11 attempts, 7.86 slot-hours, 0 merged; CF-0241/CF-0242), hac#818, hac#1514. Held-out pass@1 unchanged
  (41/49, 49/54).
- **Issues created:** holon-agentic-coder-ref-metadata#439 (launch readiness fails on a scoped module carrying a budget
  override; CF-0243; HAC home: `holon admission-check`), #440 (launch guard against a running install_holon rebuild;
  CF-0239; HAC home: `holon launch-check` / slot orchestrator, coordinate with meta#438).
- **Commented on:** holon-agentic-coder-ref-metadata#414; holon-agentic-coder#873. Not duplicated: epic hac#1535 and
  meta#438, #431, #432, #400, #350, #351.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue and
  review iterations; context compaction loss; diff package dispersion; intent concerns.

### 2026-12-18T02:49:09Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (7 merges since the `2026-12-18T00:31:38Z` entry). Measured at
  `holon-agentic-coder` `6febbd2a0`, `holon-coherence` `3ad9b8bd6` and harness `49ba9fd1e`. Last merged: HAC #1531
  (promotion) and #1526, COH none since the last audit, harness #428.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-18T02-46-02Z.md](../docs/ecosystem-audit-report-2026-12-18T02-46-02Z.md) (HAC
  9.28 (-0.05); COH 9.58 (+0.01); harness 8.65 (=)).
- **Headline:** HAC Aspect 1 fell to 8.9 (-0.5) on a new 14-module import cycle through `entrypoint.executor`/`planner`;
  the new `unlogged_broad_except` signal reads HAC 1, COH 0, harness 3. HAC halt rate 0.278 (small band 0.254) is above
  the 0.25 watch line (COH 0.182). Two scope-omission halts today (CF-0242, hac#1448 v3 and hac#1514, about 3.5
  slot-hours) have only a prose rule. Held-out pass@1 unchanged (41/49, 49/54).
- **Issues created:** holon-agentic-coder-ref-metadata#431 (harness unlogged broad except handlers), #432 (launch
  readiness fails on scope that omits import-graph neighbours; CF-0242).
- **Commented on:** holon-agentic-coder#873, #1439; holon-agentic-coder-ref-metadata#414, #369, #383, #351.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue and
  review iterations; context compaction loss; diff package dispersion; intent concerns.

### 2026-12-18T00:31:38Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** requested audit; check_audit_log reported it due only because the `2026-12-17T23:31:27Z` entry was not
  counted. Root cause: uv's stderr was pasted above that entry, turning its heading into `### Using CPython ...` and
  fusing the stamped title into a paragraph, so the entry was invisible to `--check-due`; repaired in this PR (now 1 of
  5 merges since it). Measured at `holon-agentic-coder` `0a165d4bc`, `holon-coherence` `3ad9b8bd6` and harness
  `eb13a1a10`. Last merged: HAC #1513 and later, harness #411.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-18T00-29-00Z.md](../docs/ecosystem-audit-report-2026-12-18T00-29-00Z.md) (HAC
  9.33 (+0.11); COH 9.57 (+0.11); harness 8.65 (+0.12)).
- **Headline:** the means moved through Aspect 12 (HAC 8.6, COH 9.0, harness 9.5; +1.3 to +1.4) once flow state was
  read; Aspect 11 HAC 9.0 (-0.1). HAC halt rate 0.286 (small band 0.294) is above the 0.25 watch threshold; COH EV per
  slot-hour -0.237 (#400). A first run with `--harness-root` at the audit worktree found no `.subagent` and scored
  Aspect 12 at 6.5 on every column; it was discarded and re-run against the main checkout. Held-out pass@1 unchanged
  (41/49, 49/54).
- **Issues created:** holon-agentic-coder-ref-metadata#412 (check_audit_log rejects non-heading entries and tool noise),
  #413 (`--harness-root` at a worktree silently scores 100% idle), #414 (flag size-band halt rate above 0.25).
- **Commented on:** holon-agentic-coder-ref-metadata#369, #394, #400, #351.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out, ratchet; windowed queue wait, ready-to-queue and
  review iterations (2 h window); context compaction loss; diff package dispersion; intent concerns.

### 2026-12-17T23:31:27Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (5 merges since the `2026-12-17T22:49:31Z` entry: hac#1504, #1508, #1510, #1512,
  #1513, all within 10 min). Measured at `holon-agentic-coder` `ae16b32f7`, `holon-coherence` `3ad9b8bd6` and harness
  `bb23620af`. Last merged: HAC #1513, COH none since the last audit.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-17T23-28-14Z.md](../docs/ecosystem-audit-report-2026-12-17T23-28-14Z.md) (HAC
  9.22 (-0.05); COH 9.46 (-0.07); harness 8.53 (-0.09)).
- **Headline:** the three means moved only through Aspect 12 (HAC 7.2, COH 7.7, harness 8.1; -0.8 to -1.0), because the
  window since the last snapshot held 1.3 slot-hours (idle share 32.1%) and every queue, ready-to-queue and
  review-iteration signal was NOT_MEASURED. Aspect 2 HAC rose to 7.8 (+0.3); Aspect 11 HAC 9.1 (-0.1); harness Aspect 3
  stays 1.9 (`run_flow` CC 162). Held-out pass@1 unchanged (41/49, 49/54). Idle slots are a coordinator failure, not a
  target-repository regression (maintainer, 2026-12-17).
- **Issues created:** holon-agentic-coder-ref-metadata#400 (holon-coherence risk-adjusted EV per slot-hour is negative,
  -0.237: trace to a real negative-EV merge or a credit defect; HAC home: the engine calibration report).
- **Commented on:** holon-agentic-coder-ref-metadata#394 (back-to-back audits give a 1.3 h window; add a
  minimum-slot-hours fallback), #379, #351, #371, #350; holon-agentic-coder#1439, #873.
- **NOT_MEASURED:** harness gh timeline, budgets, knowledge, held-out, ratchet; context compaction loss; diff package
  dispersion; intent concerns; windowed merge-queue wait, ready-to-queue and review iterations.

### 2026-12-17T22:49:31Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth-merge count due (8 merges since the `2026-12-17T07:09:00Z` entry). The `##`-form entries logged
  after it (`2026-12-17T13:56`, `14:00` and `22:52`) are not parsed by `check_audit_log.py`, so the check kept reporting
  due. Measured at `holon-agentic-coder` `bb0f0f0a7`, `holon-coherence` `3ad9b8bd6` and harness `2a2f6b185`. Last
  merged: HAC #1511, COH #328.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-17T22-49-31Z.md](../docs/ecosystem-audit-report-2026-12-17T22-49-31Z.md) (HAC
  9.27 (+0.22); COH 9.53 (+0.21); harness 8.62 (new)).
- **Headline:** Aspect 12 rose to HAC 8.0 (+2.7) and COH 8.6 (+2.6) as the window idle share fell from 80.2% to 10.3%
  (1.83 of 17.77 slot-hours); Aspect 11 HAC 9.2 (-0.1); harness Aspect 3 stays 1.9 (`run_flow` CC 162).
- **Issues created:** holon-agentic-coder-ref-metadata#393 (report idle slots once as a coordinator line, not in each
  repository's Aspect 12), #394 (fixed trailing window so merge-queue, ready-to-queue and review-iteration signals stop
  being `NOT_MEASURED`).
- **Commented on:** holon-agentic-coder-ref-metadata#369, #371, #383, #351, #350; holon-agentic-coder#895, #1448.
- **NOT_MEASURED:** harness budgets, knowledge, gh timeline, held-out and ratchet; context compaction loss; diff package
  dispersion; intent concerns; merge-queue wait in the window.

### 2026-12-17T07:09:00Z — Self-Improvement Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** session start (`2026-12-17` UTC). Measured at `holon-agentic-coder` `41bf6d816`, `holon-coherence`
  `3ad9b8bd6` and harness `b896e83ea`. Last merged: HAC #1497, COH none since the last audit, harness #373.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-17T07-05-00Z.md](../docs/ecosystem-audit-report-2026-12-17T07-05-00Z.md) (HAC
  9.09 (-0.08); COH 9.38 (-0.09); harness 8.46 (-0.09)).
- **Headline:** Aspect 12 fell 1.1 on every column, driven by a 6.27 h window (idle share 58.0% against 30.9%) and thin
  data (COH EV per slot-hour over 10 flows), not by a change in behaviour; Aspects 4, 5, 7 stay 10.0.
- **Issues created:** holon-agentic-coder-ref-metadata#379 (slow-improvement flags key unresolved refs, Aspect 11), #380
  (shared agent-runner registry, Aspect 6; HAC home: the `holon` CLI runner registry, epic #353).
- **Issues extended:** holon-agentic-coder-ref-metadata#369, #370, #350, #351; holon-agentic-coder#1439, #1430.

### 2026-12-14T04:45:17Z — Routine Audit (0-LLM)

- **Trigger:** routine (`0-LLM` deterministic renderer).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-14T04-44-03Z.md](../docs/ecosystem-audit-report-2026-12-14T04-44-03Z.md) (HAC
  8.91 (-0.25); COH 9.38 (+0.05); local-llm-eval 8.43 (new)).
- **Threshold findings:** 0 filed, 0 deduplicated against open issues.

### 2026-12-13T21:45:48Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge (`2026-12-13` UTC). Since the `2026-12-13T13:42:31Z` entry, HAC `#801`–`#804`, `#806`–`#808`
  and COH `#185`, `#186` merged (9). Measured at `HAC #808` (`b20be12b1`), `COH #186` (`8ca090809`), and `harness HEAD`
  (`1361b959b`). Last merged at this entry: `HAC #808`, `COH #186`. The count of five restarts here.
- **Evidence weighed:**
  `ecosystem_audit.py --repo apps/holon-agentic-coder --repo apps/holon-coherence --repo . --ref HEAD --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
  (`todo/ecosystem-audit-report-2026-12-13T21-41-32Z.json`); 17 window flow runs across 13 slugs since
  `2026-12-13T13:37:52Z`, `.subagent/flow_runs.jsonl`, `todo/slot-keeper.log`, `.agents/ledger/batch-readiness.jsonl`;
  `gh` PR and merge-queue timelines; `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py`,
  `.agents/scripts/check_slot_utilisation.py`, `.agents/skills/holon_flow/scripts/run_holon_flow.py`;
  `CF-0219`–`CF-0223`.
- **Headline:** `mypy` is now retired across all 3 repositories (`HAC #806`, `COH #186`, harness `b9ad8920`) with
  `ty==1.4.0` as the sole blocking type checker (`check_ty_pins.py` green), and HAC `>350L` modules fell `9 -> 6`
  (`#802`/`#803`) while harness `noqa` fell `92 -> 11`. `slot_keeper` kept local 2-slot utilisation at `98.8%`
  (`15.95 / 16.14` local slot-hours, only `3` empty min) and HAC/COH merge queues stayed fast (`12.4 min` / `6.2 min`
  median, `0` ejections). However: (1) `verify:batch-readiness` held live flow slots for `484.5 s` median (`666.9 s`
  max) across 5 flows (~40.5 slot-min); (2) `gh_ci_fetch.py` GraphQL `CI_QUERY` hit
  `Resource limits for this query exceeded.` on HAC and Coherence, leaving
  `flake_rate`/`patch_to_verdict_seconds_median` `NOT_MEASURED`; (3) `check_slot_utilisation` measured `idle_slot_h`
  against hardcoded cap `8` (`75.3%` artifact) instead of local `cap=2`; (4) `CF-0222` (`.holon/` heartbeat mutation,
  fixed in `c22df56`) and `CF-0223` (`helpers.py` scope) halted 3 flows; and `run_holon_flow.py` grew to
  `2,018 LOC / CC=157`.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-13T21-41-32Z.md](../docs/ecosystem-audit-report-2026-12-13T21-41-32Z.md).
  - HAC mean **9.16** (`+0.01`): Clean code `+0.1` (`ty` sole gate), Resilience `+0.1`, Security `+0.1`, Verification
    `-0.1` (`gh` GraphQL limit), Loop `-0.1` (`verify:batch-readiness` slot holds & `CF-0222`/`CF-0223` halts);
    Modularity `=` (`>350L` `9 -> 6`, stale `14 -> 17`, `ratchet_wrappers` `111 -> 113`).
  - Coherence mean **9.33** (`+0.01`): Clean code `+0.1` (`mypy` retired), Observability `+0.1`
    (`chrono_bad=0, chrono_hist=16`), Verification `-0.1` (`gh` GraphQL limit).
  - Harness mean **7.99** (`+0.10`): Modularity `-0.1` (`run_holon_flow.py` `1,431 -> 2,018L`), Clean code `+0.1` (`ty`
    sole gate), Extensibility `+0.1`, Verification `+0.2` (`flake_rate=0.0` / `28.0s`), Resilience `+0.2` (`c22df56` +
    `CF-0219`), Security `+0.1`, Self-improvement `+0.2`, Loop `+0.4` (`98.8%` local 2-slot utilisation).
- **Slice economics:** EV per slot-hour HAC `34.628` (normalised `0.614`; was `35.884`), COH `2.683` (normalised
  `1.659`; was `2.746`). Halt rate HAC `0.396` (wrapper `0.344`, ledger `0.150`), COH `0.313` (wrapper `0.226`, ledger
  `0.123`). Merge-queue median HAC `12.4 min` (`n=7`, `0` ejections), COH `6.2 min` (`n=2`, `0` ejections).
- **Timing summary (since `2026-12-13T13:37:52Z`; count / median / longest):** pre-flight ok `15 / 29.1s / 52.2s`,
  stopped `2 / 0.9s / 1.4s`; S1 ok `12 / 8.2s / 65.6s`, failed `1 / 0.0s / 0.0s`; S2 ok `12 / 531.1s / 1054.4s`, failed
  `1 / 207.4s / 207.4s`; S3 ok `8 / 2565.8s / 3504.4s`, failed `5 / 1440.9s / 6584.2s` (tests `10 / 303.1s / 3718.1s`);
  S4 approved `7 / 676.3s / 1171.7s`, failed `2 / 1506.8s / 1591.9s` (review turns `8 / 543.0s / 864.0s`, resolver
  `3 / 454.2s / 1004.3s`); S5 calibrate `7 / 242.3s / 250.2s`; CI wait `6 / 98.4s / 146.4s` (COH `16.1s`); verify
  `7 / 3.5s / 3.7s`; `verify:batch-readiness` `5 / 484.5s / 666.9s`.
- **Issues created:**
  - `0948` (high): `gh_ci_fetch.py` GraphQL `CI_QUERY` exceeds resource limits on HAC and Coherence, leaving
    `flake_rate`/`patch_to_verdict_seconds_median` `NOT_MEASURED` (HAC home:
    `apps/sandbox-executor/src/sandbox_executor/audit/`).
  - `0949` (normal): `check_slot_utilisation.py` measures `idle_slot_h` against hardcoded cap `8` instead of effective
    runtime cap `2`/`8` (HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` + `holon status`).
  - `0950` (high): `run_holon_flow.py` holds live flow slot during `verify:batch-readiness` (`484.5 s` median) after
    Stage 5 completes (HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/`).
- **Open issues confirmed:** `holon-agentic-coder-ref-metadata#111` (`run_holon_flow.py` `2,018L / CC=157`),
  `holon-agentic-coder#892` (`review_ensemble.py` `925L` blocking `0945`), `0537` (HAC stale overrides `14 -> 17`),
  `0636` (pending fragments `1,380 / 357`), `0927` (PR `#809` `CF-0223`, `v2` running), `0904` (running).

### 2026-12-13T13:42:31Z — Session-Start Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** session start (`2026-12-13` UTC). Since the `2026-12-10T23:21:52Z` entry, HAC `#790`–`#795`,
  `#798`–`#800` and COH `#182`, `#183` merged (11; `todo/ecosystem-audit-report-2026-12-12T14-03-06Z.json` / untracked
  report also captured `HAC 16b391166`). Measured at `HAC #800` (`ea2e94202`), `COH #183` (`d568ad7d9`), and
  `harness HEAD` (`7f3578e99`). Last merged at this entry: `HAC #800`, `COH #183`. The count of five restarts here.
- **Evidence weighed:**
  `ecosystem_audit.py --repo apps/holon-agentic-coder --repo apps/holon-coherence --repo . --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
  (`todo/ecosystem-audit-report-2026-12-13T13-37-52Z.json`); window flow logs since `2026-12-10T23:07:00Z`,
  `.subagent/flow_runs.jsonl`, `todo/slot-keeper.log`, `todo/slot-queue.json`; `gh` PR and merge-queue timelines;
  `.agents/scripts/slot_keeper.py` & `slot_keeper_holds.py`, HAC `attribution_check.py` & `review_ensemble.py`;
  `CF-0209`–`CF-0218`.
- **Headline:** `0935` (`#794` / `#182` `macos-group-head-only`) cut HAC merge-queue wait from `69.6 min` to
  **`9.8 min`** median across `#793`–`#795`, `#798`–`#800` (`0` ejections; COH `7.4 min`). Meanwhile `slot_keeper` lost
  ~40+ slot-hours across `CF-0217`/`CF-0218` (~18h crash), a live cross-repo PR overlap bug (COH `#185` blocking HAC
  `0933` across 30 passes, ~4 slot-hours idle), and re-launching already-merged `0928` (`545.6 s`) and `0933`
  (`693.7 s`). Three Stage 4 local-reviewer blips burned ~27 min on `0938` (`CF-0215`), and `attribution_check.py`
  failed to catch `Co-authored-by: Holon ...` on COH `#184` (`CF-0216`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-13T13-37-52Z.md](../docs/ecosystem-audit-report-2026-12-13T13-37-52Z.md).
  - HAC mean **9.15** (`+0.02`): Modularity `+0.1` (`>350L` `10 -> 9`, stale overrides `13 -> 14`), Clean code `+0.1`
    (`ty` blocking in `#793`), Resilience `-0.1`, Security `-0.1`, Loop `+0.2` (`queue_min` `9.5` / `9.8` post-`#794`).
  - Coherence mean **9.32** (=): Architecture `-0.1` (`unimported` `0 -> 2`), Loop `+0.1` (`queue_min` `7.4`).
  - Harness mean **7.89** (`-0.04`): Resilience `-0.1`, Loop `-0.3` (`slot_keeper` outage & cross-repo overlap).
- **Slice economics:** EV per slot-hour HAC `35.884` (normalised `0.630`; was `35.482`), COH `2.746` (normalised
  `1.659`; was `2.974`). Halt rate HAC `0.397` (wrapper `0.341`, ledger `0.154`), COH `0.308` (wrapper `0.215`, ledger
  `0.108`). Merge-queue median post-`#794` HAC `9.8 min` (`0` ejections), COH `7.4 min`.
- **Timing summary (since `2026-12-10T23:07:00Z`; count / median / longest):** pre-flight `27 / 16.0s / 45.8s`; S1 ok
  `20 / 15.8s / 50.8s`; S2 ok `19 / 218.0s / 792.2s`; S3 ok `11 / 915.4s / 2094.4s`, failed `7 / 128.8s / 438.7s`; S4
  approved `9 / 862.9s / 1759.7s`, failed `4 / 689.2s / 915.9s`; S5 calibrate `9 / 170.0s / 224.2s`; CI wait
  `12 / 98.1s / 162.0s`; verify `9 / 3.8s / 4.3s`.
- **Issues created:**
  - `0943` (high): `slot_keeper` scopes open-PR overlap by target repository and skips fulfilled or `own_pr` queue
    entries (HAC home `launcher/admission` + `holon status`).
  - `0944` (high): Stage 3 `attribution_check.py` enforces all forbidden trailer prefixes and fails closed before push
    (`CF-0216`).
  - `0945` (high): `review_ensemble.py` retries a single failed reviewer on transient provider or tool errors before
    halting Stage 4 (`CF-0215`).
- **Issues extended:** `holon-agentic-coder-ref-metadata#303` (Dec 12–13 idle slots),
  `holon-agentic-coder-ref-metadata#113` (`CF-0213` exit 125), `holon-agentic-coder#1383` (`#793` merged, `ty` audit
  detector), `0636` (pending fragments `1,359 / 351`), `0537` (stale overrides `14`), `0883` (queue wait `9.8 min` /
  `7.4 min`), `0887` (`CF-0209..CF-0218` + `0943`–`0945` HAC homes).

### 2026-12-10T23:21:52Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge. Since the `15:35:57Z` entry, HAC `#783`, `#785`, `#786`, `#787`, `#788`, `#789` and COH
  `#178`, `#180`, `#181` merged (9). Measured at `HAC #789` (`48138c586`) and `COH #181` (`4e0ee51f8`). Last merged at
  this entry: HAC `#789`, COH `#181`. The count of five restarts here.
- **Evidence weighed:**
  `ecosystem_audit.py --repo <HAC> --repo <COH> --ref origin/main --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
  (`todo/ecosystem-audit-report-2026-12-10T23-13-09Z.json`) and a harness run at `HEAD` `2192cb188`; 12 window flow logs
  and `.subagent/flow_runs.jsonl`; HAC and COH PR and merge-queue timelines, merge_group job queue times and the main
  rulesets (gh); a replay of the 0746 v1 intent through the current `launch_readiness`; the compatibility check over all
  385 drafted intents; CF-0207, CF-0208.
- **Headline:** the HAC merge queue took 69.6 min (median) for its first batch after macOS moved to merge_group: the
  queue head `#782` was ejected when `build (macos-latest)` got no runner for 26 min, which discarded 4 group builds;
  about 7.5 macOS jobs ran or waited per merge (baseline for issue holon-coherence#321). Idle slots rose to 88% (at most
  3 live flows, 2 h 7 min with none). Of 4 window halts, 2 were GitHub 5xx (one now covered in the harness, one by HAC
  `#791` in the queue) and 1 was the 0746 v1 waiver, which the new moved-name gate still only warns on.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T23-13-09Z.md](../docs/ecosystem-audit-report-2026-12-10T23-13-09Z.md).
  - HAC mean **9.13** (=): Clean code `+0.1` (mypy 0), Loop `-0.1`.
  - Coherence mean **9.32** (=): Clean code `+0.1` (strict mypy done), Loop `-0.1`.
  - Harness mean **7.93** (=): Clean code, Verification, Resilience, Security `+0.1` each; Modularity and Complexity
    `-0.1`; Loop `-0.2`.
- **Slice economics:** EV per slot-hour HAC 35.5 (normalised 0.62; was 35.1), window 28.6 (355.9 EV / 12.45 h); COH 2.97
  (normalised 1.75; was 3.02), window -0.47. Halt rate HAC 0.380 (wrapper 0.322, ledger 0.154), COH 0.283 (wrapper
  0.183, ledger 0.117); window HAC 4 of 10 attempts (2 GitHub 5xx, 2 the 0746 v1 waiver), COH 0 of 1. Queue median
  (window, first add) HAC 69.6 min, COH 447.8 min (8 min from last add; two capacity-ejected PRs waited 6.5 h to be
  re-added). Maintainer ready-to-queue HAC 375.5 min, COH 57.3 min. Review iterations HAC 2.5, COH 1.0. Stage 4 CI wait
  HAC 3.06 h (macOS 2.67, other 0.19), COH 0. Idle slots 88%.
- **Gates (brief item 2):** 0746 v1 replay gives a "waived references" warning, not a refusal; 0926 (504) is covered
  only once HAC `#791` merges; 0916 (verify 503) is covered by harness `4f0ef32`; 0933 (stale prototype) was refused at
  pre-flight in about 30 s. 0 base-CI halts (pre-flight base CI median 11 s) and 0 reserved-path incidents.
- **Compatibility check (brief item 3):** 9 of 385 intents trigger, 7 refused (pre-principle); 2 false positives (0820,
  0748); 2 false negatives since the principle (the HAC ty intent, the HAC 0935 intent).
- **ty (brief item 4):** harness done; Coherence drafted, not launched; HAC re-cut launched 23:15:05Z; the audit does
  not detect ty.
- **Issues created:** `holon-agentic-coder-ref-metadata#325` (high): Stage 4 reviews a branch with no PR when the PR
  create fails (holon-agentic-coder#892 v1 ran 4 iterations with no PR). HAC home: `flow/review/loop_iteration.py`.
- **Issues extended:** `holon-coherence#321` (merge-queue baseline); `holon-coherence#196` (capacity ejection of the
  queue head, 6.5 h re-queue wait); `0886` (idle 88%, no ledger row); `0931` (full-path waiver still waives the 0746
  shape); `0934` (compatibility check false positives and negatives); `0933` (ty state; audit detector).

### 2026-12-10T15:35:57Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge. Since the `12:13:40Z` entry, HAC `#772`, `#777`, `#778`, `#779`, `#781`, `#784` and COH
  `#173`, `#175`, `#177`, `#179` merged (10; COH `#174`, 12:08:16Z, also falls in the window). Measured at `HAC #784`
  (`884764995`, merged 15:18:51Z) and `COH #179` (`e25149d7c`). Last merged at this entry: HAC `#784`, COH `#179`. The
  count of five restarts here.
- **Evidence weighed:**
  `ecosystem_audit.py --repo <HAC> --repo <COH> --ref origin/main --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
  (`todo/ecosystem-audit-report-2026-12-10T15-28-42Z.json`) and a harness run at `HEAD` `1d7c88e`; 19 window flow logs
  and `.subagent/flow_runs.jsonl`; 16 PR and merge-queue timelines and the `merge_group`/`push` check runs (gh); the
  engine and wrapper base-CI gate code; CF-0203 to CF-0206.
- **Headline:** the launch gates added today held: 0 halts and 0 scope halts in 5 launches and 3 resumes since 13:00Z.
  The window's only HAC halts were three Stage 2 base-CI refusals at 12:24Z on a queue-tested SHA whose `push` re-run
  waited for macOS runners; the wrapper had passed the same SHA. Coherence PR-head macOS wait went to 0 after `#179`,
  but two Coherence PRs were ejected from the queue by macOS legs with no runner.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md](../docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md).
  - HAC mean **9.13** (=): Clean code `+0.1`, Self-improvement `+0.1`, Loop `-0.1`.
  - Coherence mean **9.32** (`+0.02`): Clean code `+0.1` (now 9.5 on aspects 1-9), Extensibility `+0.1`.
  - Harness mean **7.93** (`+0.04`): Self-improvement `+0.3`, Extensibility `+0.2`, Verification `+0.1`, Modularity
    `-0.1`, Loop `-0.1`.
- **Slice economics:** EV per slot-hour HAC 35.1 (normalised 0.61; was 36.0), COH 3.02 (normalised 1.70; was 3.41). Halt
  rate HAC 0.381 (wrapper 0.322, ledger 0.153), COH 0.293 (wrapper 0.19, ledger 0.121); window HAC 3 of 8 (all base CI),
  COH 1 of 5 (exit -9). Queue median (window) HAC 81.4 min from first add (59.4 from last add), COH 17.4 min. Review
  iterations (window, flow logs) HAC 1.5, COH 2.0. Stage 4 CI wait HAC 2.16 h (macOS 2.00), COH 2.33 h (macOS 2.28; 49 s
  and no macOS after `#179`). Idle slots 35%.
- **Issues created:**
  - `0928` (high): engine base-CI gate refuses on queued push-run legs of a queue-tested SHA (3 halts, about 2.5
    slot-hours). HAC home: `base_ci_gate.py`.
  - `0929` (high): reserved paths are brief-only; launch readiness gets a reserved-path refusal. HAC home:
    `holon intent-check`.
- **Issues extended:** `holon-coherence#196` (Coherence queue ejections of `#178`/`#180`, merge_group runs recorded, HAC
  queue 81.4 min); `0886` (idle 35%); `0636` (fragments 1,311 / 336 after `#781`); `0537` (13 stale overrides); `0872`
  (push re-run of `a80064b` caused the base-CI halts).

### 2026-12-10T12:13:40Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge. Since the `07:13:28Z` entry, HAC `#763`-`#768`, `#770`, `#771`, `#773`-`#776`, `#780` and
  COH `#171`, `#172` merged (15). Measured at `HAC #776` (`a80064b5c`, last HAC merge 12:01:55Z) and `COH #172`
  (`e16dd73b7`). Last merged at this entry: HAC `#776`, COH `#172`. The count of five restarts here.
- **Evidence weighed:**
  `ecosystem_audit.py --repo <HAC> --repo <COH> --ref origin/main --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
  (`todo/ecosystem-audit-report-2026-12-10T12-06-21Z.json`) and a harness run at `HEAD` `8d8c516b7`; 28 window flow
  logs; 13 HAC and 2 COH PR timelines and merge_group job timings (gh); the live macOS job queue at 12:09Z; CF-0194 to
  CF-0202; the four prototype patches of the scope-halt intents.
- **Headline:** macOS runner queue cost 7.98 slot-hours of Stage 4 CI wait in 5 h and doubled the merge-queue median
  (19.2 to 34.2 min); four Stage 4 out-of-touch-set halts were the window's only review failures, and no drafter gate
  reads the prototype for them; the HAC wrapper ratchet fell to 106 and env reads halved.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md](../docs/ecosystem-audit-report-2026-12-10T12-06-21Z.md).
  - HAC mean **9.13** (=): Modularity `+0.2`, Clean code `+0.2`, Verification `+0.1`, Knowledge `-0.1` (fragments
    1,293), Self-improvement `-0.2`, Loop `-0.2`.
  - Coherence mean **9.30** (`-0.02`): Extensibility `+0.1`, Self-improvement `-0.1`, Loop `-0.2`.
  - Harness mean **7.89** (`-0.03`): Self-improvement `-0.2`, Loop `-0.1`.
- **Slice economics (corrected, per attempt):** EV per slot-hour HAC 36.0 (normalised 0.63; s/m/l 43.4 / 32.1 / 33.8),
  COH 3.41 (normalised 1.76). Halt rate HAC 0.374 (wrapper 0.313, ledger 0.152), COH 0.286 (wrapper 0.179, ledger
  0.125); resume 0.359 / 0.304; re-cut 0.037 / 0.040. Window by hand: queue median 34.2 min, ready-to-queue 11.7 min,
  review-iteration median 1.
- **Issues created:** `holon-agentic-coder-ref-metadata#322` (high): audit queue-wait and review-iteration figures
  misread the window; add Stage 4 CI wait. HAC home: executions-ledger run rows and `holon status` (with 0887).
- **Issues extended:** `holon-coherence#196` (macOS legs only on merge_group; 7.98 slot-hours, queue 34 min);
  `holon-agentic-coder-ref-metadata#301` (raised to high; prototype-patch checks for private names, checker dodges and
  scope designed around a running flow; HAC home `holon intent-check`); `0898` (exit -9 under 8 flows); `0906` (CF-0201,
  mergedAt-based detection).

### 2026-12-10T07:13:28Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge. Since the `04:13:54Z` entry, HAC `#744`, `#746`, `#752`, `#753`, `#754`, `#755`, `#757`,
  `#758`, `#759`, `#760`, `#761` and `#762` merged (two queue runs, `04:24-05:18Z` and `06:30-07:03Z`). Measured at
  `HAC #762` (`b493beacb`) and `COH #169` (`ec459ee17`). Last merged at this entry: `HAC #763` (07:06:50Z) and
  `COH #170` (07:07:16Z), seconds after the run; they are not measured here. The count of five restarts here.
- **Evidence weighed:**
  - `ecosystem_audit.py --repo <HAC> --repo <COH> --ref origin/main --baseline todo/ecosystem-baseline-hac.json --out-dir docs --snapshot-dir todo`
    (`todo/ecosystem-audit-report-2026-12-10T07-06-42Z.json`), plus a second run `--repo <harness root> --ref HEAD`
    (scratchpad snapshot, harness `3817b3bf5`).
  - 18 window flow logs; 12 PR and merge-queue timelines (gh GraphQL); `Review-Iteration` trailers; CF-0193; the 0908
    EV/entropy/risk audit for comparison.
- **Headline:**
  - The harness wave (0890-0895) raised the harness mean from 7.02 to 7.92.
  - The HAC wrapper ratchet fell from 218 to 141.
  - Idle slots rose from 8% to 22%; one flow was live from 06:43Z.
  - Stage 5 merged-head CI waits took 2.5 slot-hours in 3 hours.
  - The new slice-economics metrics undercount halts (0.012 vs 0.14-0.18 from gh).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md](../docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md).
  - HAC mean **9.13** (=): Architecture `-0.1` (dead `flow/review/workspace.py`), Modularity `+0.3`, Clean code `+0.1`,
    Resilience `+0.1`, Knowledge `-0.1` (fragments 1,254), Loop economics `-0.3`.
  - Coherence mean **9.32** (=; no commit measured).
  - Harness mean **7.92** (`+0.90`): Modularity and Complexity `+2.5`, Clean code `+2.3`, Self-improvement `+0.8`, Loop
    `-0.2`.
- **Slice economics:** HAC EV per slot-hour 54.6 (small 59.5 / medium 38.9 / large 26.1); COH 6.2. Entropy-risk
  correlation 0.19 / 0.20. Halt rate 0.012 / 0.0; resume rate 0.335 / 0.286. By hand from gh: review-iteration median 2,
  queue median 19.2 min, maintainer ready-to-queue median 9.7 min, 1 re-cut in 12.
- **Timing summary (window; count / median / longest):**
  - Preflight `11 / 137s / 676s` (`base-ci` 125 s median); S1 `10 / 42.5s / 61.5s`; S2 `11 / 210s / 753s`.
  - S3 completed `13 / 1,715s / 2,459s`; S4 approved `16 / 1,919s / 4,078s`; S5 `15 / 696s / 1,351s`.
  - Verify to queue `10 / 9.7 min / 61.3 min`; queue `12 / 19.2 min / 24.4 min`.
- **Issues created:**
  - `0911` (high): slice economics reads only the latest wrapper run per slug. HAC home: an executions-ledger run row
    per attempt and `holon status`.
  - `0912` (normal): 26 harness `sys.path` inserts and 76 `noqa: E402`. HAC home: packages as the scripts are ported
    (0887).
- **Issues extended:** `holon-agentic-coder#1161` (Stage 5 CI wait, 2.5 slot-hours); `holon-agentic-coder#897`
  (`base-ci` 125 s median); `holon-agentic-coder-ref-metadata#303` (idle 22%, holon-agentic-coder#1377 unlaunched after
  unblock; raised to high); `0902` (CF-0193 repeats CF-0190; raised to high); `0909` (EV scale differs by target);
  `0537` (8 stale overrides, dead `review/workspace.py`); `0636` (fragments 1,254).

### 2026-12-10T04:13:54Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** fifth merge. Since the `02:29:09Z` entry, HAC `#742`, `#743`, `#745`, `#748`, `#749`, `#750` and `#751`
  merged (one queue run, `03:48:38-04:07:35Z`). Last merged: `HAC #751` (`d6a458669`); Coherence none (last `COH #169`,
  `ec459ee17`). The count of five restarts here.
- **Evidence weighed:**
  - `ecosystem_audit.py --repo <HAC> --repo <COH> --ref origin/main --out-dir docs --snapshot-dir todo --baseline todo/ecosystem-baseline-hac.json`
    (`todo/ecosystem-audit-report-2026-12-10T04-08-38Z.json`), plus a second run `--repo <harness root> --ref HEAD`
    (scratchpad snapshot).
  - 17 window flow logs; PR and merge-queue timelines; `merge_group` and `main` push runs; `CF-0184` to `CF-0192`.
- **Headline:**
  - Idle slot share fell from 50% to 8%, but 9 flows were live for 29 minutes (CF-0187).
  - Seven PRs merged, each approved at review iteration 1; queue median `15.0 min` for 7 PRs in 6 groups.
  - The background-launch rule was broken four more times (CF-0186, 0188, 0189, 0191): two wrappers were killed at 2 h.
  - `#744` ran 5 full re-reviews on an unchanged diff and halted on a nit that adjudication had already suppressed.
  - The HAC wrapper ratchet fell from `253` to `218`.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md](../docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md).
  - HAC mean **9.13** (`+0.05`): Modularity `+0.2` (wrapper ratchet), Loop economics `+0.3` (idle slots 50% to 8%).
    Pending fragments are at `1,218` (still the one latched-baseline regression).
  - Coherence mean **9.32** (=; no commit).
  - Harness mean **7.02** (`-0.02`): Self-improvement `6.5 -> 6.2` (the launch rule was broken four more times). The
    harness code is unchanged.
- **Timing summary (window; count / median / longest):**
  - Preflight `16 / 22.1s / 378.4s`; S1 `11 / 59.5s / 77.0s`; S2 `12 / 233.5s / 272.7s`.
  - S3 completed `13 / 1,899s / 6,839s` (was 1,347s); S4 approved `9 / 884s / 3,506s`; S5 `7 / 196s / 317s`.
  - Verify to queue `7 / 17.5 min / 48.1 min`; queue `7 / 15.0 min / 26.2 min`.
- **Issues created:** `holon-agentic-coder#1376` (high: Stage 4 halts when a reviewer's only finding was already
  suppressed by adjudication; HAC home `flow/review/`).
- **Issues extended:**
  - `0605`: CF-0186, 0188, 0189 and 0191 repeat the launch rule.
  - `0886`: idle 8%, plus a new acceptance item to refuse a ninth live flow (CF-0187).
  - `0648` (CF-0192 scope); `0791` (CF-0190, new acceptance item); `0872` (5 duplicate main-push CI sets); `0898` (Stage
    3 1,899 s, resolver pass 1,618 s).
  - `0409` (`#744` churn); `0713` (ratchet 218); `0636` (fragments 1,218); `0887` (homes for CF-0186 to 0192); `0888`
    (0409 third cut).

### 2026-12-10T02:29:09Z — Maintainer-Invoked Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** maintainer `/ecosystem-audit` at `2026-12-10T02:22:19Z`. Since the `00:35:32Z` entry: HAC `#740`, `#741`
  merged (`01:41:52Z`, one merge-queue group; `#738`/`#739` merged at `00:30:27Z` were counted there). Last merged
  `HAC #741` (`c44abf491`); Coherence none (last `COH #169`, `ec459ee17`). 2 merges toward the next count of five; the
  count is not restarted by this maintainer-invoked run.
- **Evidence weighed:**
  `ecosystem_audit.py --ref origin/main --out-dir docs --snapshot-dir todo --baseline todo/ecosystem-baseline-hac.json`
  (`todo/ecosystem-audit-report-2026-12-10T02-23-24Z.json`) plus a second run `--repo <harness root> --ref HEAD`
  (scratchpad snapshot); 8 window flow logs; PR and merge-queue timelines; `merge_group` and `main` push runs;
  `CF-0183`-`CF-0185`; live host load at `02:24Z`.
- **Headline:**
  - Verify to queue under 1 min and queue 9.6 min for `#740`/`#741` (was 60-102 min plus 17 min); both approved 0/0/0 at
    iteration 1.
  - Host oversubscription (CF-0185: ten 0713 prototype suites beside 6 flows, load 48-63): three live flows held in
    Stage 3 for 58-101 min against 1,145-1,549 s for the two that finished; issue holon-agentic-coder#835 lost two Stage
    3 attempts to a git timeout and a stale `index.lock` (CF-0184).
  - Idle slots 50% of slot-hours since `00:27Z`; three drafted intents unlaunched with no recorded reason.
  - Harness self-doc and pins fixed in one turn each (`0889`, `0893`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md](../docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md).
  - HAC mean **9.08** (`-0.02`): Resilience `-0.1` (CF-0184), Loop economics `-0.1` (Stage 3 under load). Wrapper
    ratchet `257 -> 253 / 4,710`; pending fragments `1,197` (the one latched-baseline regression, `423 -> 1,197`).
  - Coherence mean **9.32** (=; no commit).
  - Harness mean **7.04** (`+0.54`): Self-doc `4.0 -> 9.5`, Security `7.5 -> 8.5`.
- **Timing summary (window; count / median / longest):** preflight `11 / 34.7s / 744.5s`; S1 `8 / 20.0s / 211.0s`; S2
  `7 / 203.0s / 642.0s`; S3 completed `2 / 1,347s / 1,549s`, in flight `3 / 98 min / 101 min`; S4 `2 / 1,840s / 2,103s`;
  S5 `2 / 593.5s / 613.0s`; queue `2 / 9.6 min`; verify to merge `2 / 9.5 min / 10.2 min`.
- **Issues created:** `holon-agentic-coder#898` (high: host-wide limit of two concurrent full-suite runs, CF-0185; HAC
  home `flow/` local test runner).
- **Issues extended:** `holon-agentic-coder#1373` (three flows on `git status` under load now),
  `holon-agentic-coder-ref-metadata#303` (idle 50%, unlaunched intents), `holon-agentic-coder#897` (main push re-ran
  `c44abf491`), `0887` (CF-0182 to CF-0185 name no HAC home), `0636` (pending fragments).

### 2026-12-10T00:35:32Z — Maintainer-Invoked Audit (`holon-agentic-coder` + `holon-coherence` + harness)

- **Trigger:** maintainer `/ecosystem_audit` at `2026-12-10T00:26:01Z`; the first audit with the harness as a third
  target and idle slot-hours under Aspect 12. Since the `22:01:08Z` entry: HAC `#734`, `#736`, `#737` merged at
  measurement time and `#738`, `#739` at `00:30:27Z` (last merged `HAC #739`); Coherence none (last `COH #169`,
  `ec459ee17`). The count of five restarts here.
- **Evidence weighed:** `ecosystem_audit.py --out-dir docs --snapshot-dir todo` on both apps at `origin/main`
  (`todo/ecosystem-audit-report-2026-12-10T00-27-27Z.json`) plus a second run `--repo <harness root> --ref HEAD` (the
  script's `--ref` is global); the window flow logs; `merge_group` and `main` push runs; PR merge-queue timelines;
  `CF-0181`, `CF-0182`.
- **Headline:**
  - First merge-queue run under the required checks: 5 HAC PRs merged, 0 ejected, queue median `17.0 min`, longest
    `30.3 min` (one macOS shard waited `18.1 min` for a runner). Main push CI re-ran the SHAs the queue had just tested.
  - Idle slots: `46%` of slot-hours on 2026-12-09 had fewer than 8 live flows; `86%` since the last audit; all 8 empty
    `23:01Z-00:14Z`.
  - 4 of 5 window flows ran launch to verify in `31-39 min`, all approved at review iteration 1.
  - `CF-0181` repeats `CF-0177` (unawaited wrapper launch).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md](../docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md).
  - HAC mean **9.10** (`+0.02`): Security `+0.1` (queue exercised the required checks), Loop economics `+0.1`.
  - Coherence mean **9.32** (=).
  - Harness mean **6.50** (first score): Self-doc 4.0 (158 docstrings, 142 prose comments), Complexity 4.5 (max CC 105),
    Modularity 5.5 (4 files over 900 lines), Loop economics 5.5 (idle slots).
- **Issues created (one improvement each, sized for large increments):** `holon-agentic-coder-ref-metadata#305` (harness
  docstrings and prose 300 to 0 with a gate), `0890` (harness max CC 105 to 15, C901), `0891` (harness return typing to
  100% with mypy), `0892` (harness ruff BLE/S110/TID251: 18 findings to 0), `0893` (4 unpinned actions/FROM to 0),
  `0894` (15 harness files over 350 lines to 0, port `run_holon_flow.py`), `0895` (18 duplicate git/gh helpers to 0).
- **Issues extended:** `holon-coherence#196` (queue timings), `holon-agentic-coder#897` (duplicate main push CI),
  `holon-agentic-coder-ref-metadata#303` (idle slot-hour figures, per-repo ref), `0605` (`CF-0181` repeat), `0887`
  (harness ledger repeat rate, port candidates), `0713`, `0746`, `0636`, `0620` (large-increment targets).

### 2026-12-10T00:14:47Z — Rule change: merges never hold flow slots

- **Trigger:** maintainer rule of 2026-12-10, recorded as a self-improvement to flow efficiency (hard rule "Merges never
  hold slots" in `AGENTS.md`; full text in `.agents/coordination.md`; `CF-0182`: all 8 slots idle for about an hour).
- **Change:** the audit now measures idle slot-hours and ready-intent merge waits under Aspect 12, reads the
  coordinator-failure ledger since the last audit and adds a measured rubric signal for each failure class that costs
  flow time, and scores the harness repository as an extra target with a third report column.
- **Missed before:** the 2026-12-09 audits missed idle slot time because the rubric measured time inside flows only.
  Harness code (`.agents/scripts/`, `.agents/skills/*/scripts/`, `tests/`) was previously unaudited.
- **Scope:** harness auditing is temporary, until the harness operations are ported into `holon-agentic-coder`; each
  harness finding and ledger rule names its HAC home (hard rule "Port harness learnings into HAC").
- **Issues created:** `holon-agentic-coder#1372` (inventory of harness learnings and their HAC home),
  `holon-agentic-coder-ref-metadata#303` (check for fewer than 8 live flows with no drafter running, and idle slot-hour
  measurement).

### 2026-12-09T22:01:08Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth-merge audit run by the maintainer through the ecosystem-audit skill. The brief named the
  `12:42:32Z` report and HAC `#712`-`#717`, but those five were already covered by the `14:44:17Z` entry, so this audit
  covers the `22` PRs merged since then in one sweep (`20:47:55-20:54:31Z`). HAC `#716`, `#718`-`#726`, `#728`-`#733`,
  `#735`: last merged `HAC #735` (`024f1f520`). Coherence `#166`-`#169`: last merged `COH #169` (`ec459ee17`). `#727`
  (parked) and `#734` (running) are open. The next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run (`NPM_CONFIG_OFFLINE=true`) at
  `origin/main` in throwaway detached worktrees (`todo/ecosystem-audit-report-2026-12-09T21-53-21Z.json` against the
  `12-42-32Z` and `14-37-43Z` snapshots). Also:
  - the 23 window flow logs;
  - `main` push runs and their job records, and `merge_group` runs (none);
  - both repositories' rulesets and PR merge-queue timelines;
  - `CF-0175`-`CF-0180`.
- **Headline:**
  - macOS runner capacity caused `14` Stage 4 `PENDING_CI` halts across `9/17` HAC flows (Stage 4 median
    `1,195 -> 3,341 s`), followed by `219 min` idle after the repeat halts. `#730` addresses this but landed at the end
    of the window.
  - HAC `main` is red at `024f1f52` from a macOS no-runner cancel (twice).
  - The required-checks rulesets landed after the sweep and have never seen a `merge_group` run. They require every
    macOS leg and a `macOS gate` name that two workflows share (`0883`).
  - `CF-0179` and `CF-0180` repeat rules written the same day.
  - `16/17` HAC and `3/4` Coherence PRs were approved `0/0/0` at iteration 1.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md](../docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md).
  - HAC mean **9.08** (= vs 12:42, `-0.01` vs 14:37): Security `+0.1` (required checks), Observability `+0.1` (review
    and resolver timing), Loop economics `-0.3`. EV error `11.535`; the target's wrapper script counts `256/4,708`.
  - Coherence mean **9.32** (=): Security `+0.1`, Self-improvement `+0.1` (held-out `49/54`, five real open defects
    added), Loop economics `-0.2`.
- **Timing summary (17 merged HAC flows; count / median / longest):**
  - S1 `17 / 19.8s / 171.3s`; S2 opus 5.5 `17 / 141.8s / 458.8s`; S3 `17 / 1,367.8s / 3,386.3s` (was `677.7s`).
  - S4 `17 / 3,340.9s / 8,863.0s`; first review iteration `17 / 7.6 min / 12.2 min`.
  - S5 `17 / 205.5s / 2,762.4s`; flow end to merge `17 / 152 min / 391 min`.
  - `preflight:runner-image`: `35` checks, `0` rebuilds, waits or refusals.
- **Issues created:**
  - `0883` (high): exercise the merge queue's required checks before the next sweep; give the `macOS gate` jobs unique
    names; handle capacity cancels in the queue.
  - `0884` (normal): `launch_readiness` lists callers of a changed shared helper outside the touch set (`CF-0178`).
- **Extended:** `0829` (macOS queue, `14` halts), `0872` (red `main` after the sweep; cancel superseded push runs),
  `0580` (`CF-0179` repeat), `0775` (`CF-0180` repeat: `coverage_refusal` and full-suite verdict), `0630` (idle after
  repeat `PENDING_CI` halts), `0867` (Stage 3 contention).

### 2026-12-09T14:44:17Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth-merge audit run by the maintainer through the ecosystem-audit skill. `5` PRs merged since the
  `2026-12-09T12:48:21Z` entry: HAC `#712` (`0603`), `#714` (`0861`), `#717` (`0428`), `#715` (`0861`), `#713` (`0460`).
  Last merged `HAC #713` (`e66753a8b`); Coherence none (last merged `COH #165`, `95b68f27f`). Six HAC flows and one
  Coherence flow were running and `#716` was open. The next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run (`NPM_CONFIG_OFFLINE=true`) at
  `origin/main` in throwaway detached worktrees (`todo/ecosystem-audit-report-2026-12-09T14-37-43Z.json` against the
  `12-42-32Z` snapshot). Also: the five window flow logs and the later launch logs, check runs and run attempts on every
  PR head and `main` push, PR merge-queue timelines, both `main` rulesets, and `CF-0175`/`CF-0176`.
- **Headline:** `main` green at `e66753a8b` only after two hand reruns of a macOS leg cancelled with no runner (`0872`).
  `#713` was merged through the queue `81 s` before its Stage 5 final-head verdict (`0871`, `0866`).
  `preflight:runner-image` removed the stale-image refusals (one `55.7 s` rebuild, `0` refusals). `CF-0175` cost `0449`
  `~90 min` (`0775`); `CF-0176` cost `~30 min` (`0580`). `#716`'s Stage 5 failed closed on a capacity cancel (`0843`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md](../docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md).
  - HAC mean **9.09** (`+0.01`): Self-improvement `+0.1`; all other aspects unchanged. EV error `11.77 -> 11.72`; the
    target's wrapper script counts `256/4,688`.
  - Coherence mean **9.32** (=; no commit).
- **Timing summary (`5` window flows; count / median / longest):** S1 `5 / 17.1s / 22.4s`; S2 opus
  `5 / 158.5s / 165.7s`; S3 `5 / 677.7s / 1081.1s`; S4 `5 / 1195.1s / 4736.2s`; review iterations
  `9 / 8.5 min / 13.2 min`; resolver turns `4 / 13.0 min / 13.3 min`; S5 `5 / 655.3s / 1046.3s` (final-head CI
  `5 / 596.7s / 960.6s`); approval to merge `5 / 24.7 min / 28.5 min`; flow end to merge `5 / 11.1 min / 24.0 min`.
- **Issues created:** `holon-agentic-coder#1369` (high: flow PR stays draft until Stage 5 ends; Stage 4 stops saying
  ready to merge) and `0872` (normal: main-push macOS legs cancelled with no runner are rerun automatically and read as
  capacity). **Extended:** `0866`, `0775` (CF-0175 check), `0843` (Stage 5 path), `0580` (CF-0176), `0383`, `0439`,
  `0390`.

### 2026-12-09T12:48:21Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth-merge audit run by the maintainer through the ecosystem-audit skill. `5` PRs merged since the
  `2026-12-09T12:03:49Z` entry: HAC `#709` (`0424`), `#707` (`0856`), `#708` (`0383`), `#710` (`0829`), `#711` (`0857`).
  Last merged `HAC #711` (`fb5e8073b`); Coherence none (last merged `COH #165`, `95b68f27f`). Five HAC flows were
  running and `#712` was open. The next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run (`NPM_CONFIG_OFFLINE=true`) at
  `origin/main` in throwaway detached worktrees (`todo/ecosystem-audit-report-2026-12-09T12-42-32Z.json` against the
  `11-58-40Z` snapshot). Also: the five window flow logs and six later launch logs, GitHub check runs on every approved
  and final head, the `main` rulesets of both repositories, and `coordinator-failures.jsonl` (`175` rows; `CF-0174`
  reviewed).
- **Headline:** `main` is green. `4/5` PRs were approved `0/0/0` at iteration 1, and `#707` took one real nit. Stage 3
  measured tests on every flow (`0856` delivered).
  - Stage 5 overran on `5/5`, each time one CI wait of `10-20 min` on a head with an unchanged PR-own diff (`0383`).
  - Review iterations took `~17.5 min` with five flows in Stage 4 at once, against `7.4 min` alone (`0867`).
  - `#707` was merged while a macOS check on its head was still running. Neither repository has required status checks
    on `main` (`0866`), and no batch-ready verdict was recorded (`0864`).
  - Three launches were refused on a stale image after the merges, repeating `CF-0143`/`CF-0144` (`0696`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T12-42-32Z.md](../docs/ecosystem-audit-report-2026-12-09T12-42-32Z.md).
  - HAC mean **9.08** (`-0.02`): Verification `+0.1`, Resilience `+0.1`, Guardrails `-0.2`, Self-improvement `-0.1`,
    Loop `-0.1`. EV error `11.84 -> 11.77`; the target's wrapper script counts `255/4,672`.
  - Coherence mean **9.32** (Guardrails `-0.2`; no commit).
- **Timing summary (`5` window flows; count / median / longest):** S1 `5 / 38.1s / 43.9s`; S2 opus
  `5 / 184.8s / 198.6s`; S3 `5 / 1282.9s / 1385.6s`; S4 `5 / 1090.2s / 2634.1s`; review iterations
  `6 / 17.1 min / 18.1 min`; S5 `5 / 828.5s / 1283.7s` (final-head CI `5 / 761s / 1216s`); approval to merge
  `5 / 20.6 min / 21.4 min`; flow end to merge `5 / 7.0 min / 9.8 min`.
- **Issues created:** `holon-agentic-coder-ref-metadata#299` (high: required status checks on `main` in both
  repositories, plus a harness check) and `0867` (normal: concurrent review iterations 2.3x slower; review container log
  buffered). **Extended:** `0696` (repeat; recommend high), `0383`, `0864`, `0829`, `0865`.

### 2026-12-09T12:03:49Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth-merge audit run by the maintainer through the ecosystem-audit skill; `3` PRs merged since the
  `2026-12-09T11:06:44Z` entry: HAC `#704` (`0846`), `#706` (`0826`), `#705` (`0858`) (last merged `HAC #705`
  `f1b8ee97f`); coherence none (last merged `COH #165` `95b68f27f`). Five HAC flows were running. The next count of five
  starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run (`NPM_CONFIG_OFFLINE=true`) at
  `origin/main` in throwaway detached worktrees (`todo/ecosystem-audit-report-2026-12-09T11-58-40Z.json` vs the
  `2026-12-09T11-01-04Z` snapshot), the three window flow logs, the running and dead flow logs, the flow branches in the
  HAC common git directory, `21` `main` runs since `11:01Z` (all green) and `coordinator-failures.jsonl` (`174` rows;
  `CF-0172`, `CF-0173` reviewed).
- **Headline:** `main` green; `3/3` PRs approved `0/0/0` at iteration 1 with `0` churn; approval to merge median
  `11.7 min`. Two sleep resumes adopted their unrecorded execution branches, one needed a hand push (`0861`), and
  `0857`'s resume was lost to an execution-id mismatch (`CF-0173`, re-cut v2). A driver halted on a stale memory note
  (`0411`). Hung `docker run` clients at `9/21` role exits (`0865`). Stage 5 overran on `2/3` after a post-approval sync
  of `main` (`0383`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T11-58-40Z.md](../docs/ecosystem-audit-report-2026-12-09T11-58-40Z.md). HAC
  mean **9.10** (`+0.01`): Loop `7.8 -> 7.9`; EV error `11.91 -> 11.84`; target wrapper script `253/4,660`. Coherence
  mean **9.33** (=, no commit).
- **Timing summary (`3` window flows; count / median / longest):** S1 `3 / 41.7s / 48.3s`; S2 opus
  `3 / 171.4s / 215.7s`; S3 active `3 / 1164.2s / 1400.4s` (two resumed); S4 `3 / 604.3s / 1464.2s`; reviewer turns
  `3 / 7.0 min / 7.6 min`; S5 `3 / 640.2s / 665.6s`; approval to merge `3 / 11.7 min / 12.3 min`.
- **Issues created:** `holon-agentic-coder#1366` (normal, hung `docker run` client at role exit; out-of-band removal
  always fails). **Extended:** `0861`, `0862`, `0411`, `0829`, `0383`.

### 2026-12-09T11:06:44Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `6` PRs merged since the `2026-12-09T03:53:42Z` entry: HAC `#698` (`0383`), `#696` (`0843`),
  `#697` (`0842`), `#699` (`0829`), `#700` (`0424`), `#703` (`0545`) (last merged `HAC #703` `9011e8961`); coherence
  none (last merged `COH #165` `95b68f27f`). Five HAC flows were running. The next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run (`NPM_CONFIG_OFFLINE=true`) at
  `origin/main` in throwaway detached worktrees (`todo/ecosystem-audit-report-2026-12-09T11-01-04Z.json` vs the
  `2026-12-09T03-41-32Z` snapshot), the `6` window `todo/flow-hac-*.log` files and the five running flows' logs, the
  window PR commits, HAC runs since `03:41Z` (`151` green, `35` cancelled, `0` failed), `batch-readiness.jsonl` and
  `coordinator-failures.jsonl` (`173` rows; `CF-0171`, `CF-0172` reviewed).
- **Headline:** `main` green. The host slept about `06:05-11:00Z` on battery with the lid closed: every subagent and
  four Stage 3 flows died with no exit record (`~19.6` flow-hours), and the first resume failed on an unpushed execution
  branch (`0861`). The batch readiness check took `~70 min`, landed `52 min` after the merges and gave a false red. Opus
  plans in `~3 min` against `~14 min` on fable. Resolver turns have a median of `52.5 min`. HAC Stage 3 tests still time
  out at `900 s` (`6/6`, `0856` in flight).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T11-01-04Z.md](../docs/ecosystem-audit-report-2026-12-09T11-01-04Z.md). HAC
  mean **9.09** (`-0.02`): Resilience `9.6 -> 9.5`, Loop `7.9 -> 7.8`; target wrapper script `253/4,657`. Coherence mean
  **9.33** (=, no commit).
- **Timing summary (`6` window flows; count / median / longest):** pre-flight `6 / 12.4s / 15.1s`; S1
  `6 / 19.4s / 23.0s`; S2 fable `6 / 826.3s / 1072.6s` (opus `4 / 185.0s / 215.7s`); S3 `6 / 2545.9s / 2763.1s`; S4
  `6 / 7293.4s / 10519.5s`; resolver turn `8 / 52.5 min / 81.8 min`; quota-failed iterations `5 / 15.5 min / 23.6 min`;
  S5 `6 / 629.5s / 814.3s`; approval to merge `6 / 34.2 min / 54.9 min`.
- **Issues created:** `holon-agentic-coder-ref-metadata#297` (high, host sleep on battery kills flows unrecorded; detect
  sleep, resume on wake), `holon-agentic-coder-ref-metadata#298` (high, batch readiness combined check: `70 min` on the
  host, after the merge, red with no failing ids). `0863` scrapped as a duplicate of `0861`. **Extended:** `0396`,
  `0460`, `0425`, `0646`.

### 2026-12-09T03:53:42Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `10` PRs merged since the `2026-12-08T22:20:37Z` entry: HAC `#694` `8a937b513` (`0747` slice
  5b), `#695` `c7c6e1f9d` (`0854`), `#701` `f4f7773bb` (`0418`), `#702` `bbf2d2213` (`0825`) (last merged `HAC #702`
  `bbf2d2213`); coherence `#160` (`0837`), `#161` (`0833`), `#162` (`0850`), `#163` (`0852`), `#164` (`0849`), `#165`
  (`0851`) (last merged `COH #165` `95b68f27f`). Six HAC flows were running. The next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py --out-dir docs --snapshot-dir todo` run at `origin/main` in throwaway
  detached worktrees (`todo/ecosystem-audit-report-2026-12-09T03-41-32Z.json` vs the `2026-12-08T22-10-34Z` snapshot),
  `8` window `todo/flow-*.log` files plus the two wrong-repository logs and the quota sections of the six running flows,
  the `8` window pull requests, GitHub runs since `22:20Z` (`HAC` `200`, `191` green, failures only on flow branches;
  `COH` `90`, `0` failed) and `coordinator-failures.jsonl` (`171` rows; `CF-0167`-`CF-0170` reviewed).
- **Headline:** both `main` heads green; approval to merge median `389.7 -> 44.7 min`. `claude-fable-5-2` hit its
  monthly spend limit at about `02:09Z`: all `8` HAC flows in review stepped down to `claude-opus-5-5` on their own, but
  each failed iteration ran `14-16 min` after reviewers failed in `3 s`, one flow went back to fable for a later
  iteration, and `7` failed iterations pushed ledger-only heads. HAC Stage 3 test measurement times out at `900 s` on
  `7/7` flows since `bc9eec7d`. Four Coherence plans were lost to the role-image Prettier pin (`CF-0169`) and re-planned
  from scratch; two Coherence runs went to HAC (`CF-0168`). Coherence held-out `0.897959 (44/49)`, `open_tasks 5` =
  floor `5`.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md](../docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md). HAC
  mean **9.11** (`-0.02`): Complexity `9.4 -> 9.5`, Verification `9.5 -> 9.3`, Resilience `9.7 -> 9.6`, Observability
  `8.5 -> 8.7`, Loop `8.1 -> 7.9`; max nesting `5 -> 4`, files over `200` `122 -> 123`, target wrapper script
  `252/4,618`, `tool_call_failure_rate` `0.0` (first measurement). Coherence mean **9.33** (`+0.02`): Modularity
  `9.3 -> 9.5`, Complexity `9.5 -> 9.6`, Security `9.7 -> 9.8`, Observability `7.8 -> 8.0`, Self-improvement
  `9.5 -> 9.4`, Loop `8.8 -> 8.6`; files over `350` `3 -> 0`.
- **Timing summary (`8` window flows; count / median / longest):** pre-flight `8 / 11.5s / 13.2s`; S1
  `8 / 17.7s / 22.7s`; S2 HAC `4 / 771.0s / 1345.4s`, COH halted `4 / 835.5s / 917.9s` then re-planned
  `4 / 608.7s / 936.2s`; S3 HAC `4 / 2520.6s / 3827.8s` (each with a `900s` timed-out test task), COH
  `4 / 314.3s / 324.9s`; S4 HAC `4 / 2523.0s / 3625.2s`, COH `4 / 443.8s / 573.5s`; quota-failed iterations
  `14.0-53.4 min`; S5 HAC `211.9s`, COH `127.0s` median; approval to merge `8 / 44.7 min / 71.3 min`.
- **Issues created:** `holon-agentic-coder#895` (high, HAC Stage 3 test task times out at `900 s`),
  `holon-agentic-coder#1362` (high, quota-failed review iteration ends only after `15 min`), `0858` (high, quota
  step-down not sticky within a flow), `0859` (normal, plan lost to an environment gate failure is re-planned from
  scratch).
- **Issues extended:** `holon-agentic-coder#1336` (ledger-only heads from quota aborts, `25.6 min` wait on `#701`),
  `holon-agentic-coder-ref-metadata#292` (spend limit with no reset time; launches still name fable), `0441` (`#164`
  final head not verified yet exit 0), `0847` (Coherence at its open-task floor).

### 2026-12-08T22:20:37Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `6` PRs merged since the `2026-12-08T12:47:30Z` entry: HAC `#689` `e400dc519` (`0810` v3),
  `#690` `0f83e58a1` (`0832`), `#691` `4fc6925aa` (`0819` slice 2), `#692` `b9650fe81` (`0825`), `#693` `bc9eec7d9`
  (`0383` slice 1) (last merged `HAC #693` `bc9eec7d9`); coherence `#159` `c58132cf8` (`0831`) (last merged `COH #159`
  `c58132cf8`). Open in window: coherence `#160` (`0837`) and `#161` (`0833`), approved, calibrated and batch-ready. The
  next count of five starts here.
- **Evidence weighed:** one `ecosystem_audit.py` run at `origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-08T22-10-34Z.json` vs the `2026-12-08T12-40-36Z` snapshot and
  `todo/ecosystem-baseline-hac.json`), `7` window `todo/flow-*.log` files, the `8` pull requests, GitHub workflow runs
  since `12:47:30Z` (`HAC` `190`, `4` failed; `COH` `63`, `0` failed), `.agents/ledger/batch-readiness.jsonl` (`40`
  rows) and `coordinator-failures.jsonl` (`167` rows; `CF-0164`-`CF-0166` new, `CF-0156`-`CF-0166` reviewed).
- **Headline:** `COH main@c58132cf8` green (`7/7`); `HAC main@bc9eec7d9` not settled at writing (`5/7` green,
  `Test - Unit` queued for a macOS runner). All `7` flows finished five stages; `3` needed a second wrapper run: two
  parked on an account-wide `antigravity-agent` quota error (`CF-0164`, `CF-0165`) and one was refused at Stage 3 on a
  base job cancelled for runner capacity (`CF-0166`). macOS capacity is the main churn: all `4` failed HAC runs are
  cancelled macOS shards, `#693` lost `41.5 min` after a `3/3` approval, `#690` `13.4 min` in the base gate, `#691`
  `964.3 s` in pre-flight. `readiness-check` rows `17 -> 20`. The `CF-0162` rule held (batch readiness rows before both
  sweeps). Stage 4 on HAC took `2-4` iterations (median `59.9 min`) on `claude-fable-5-2` reviewers with real findings;
  resolver passes `9.9-24.5 min`. HAC approval to merge `5.6-7.6 h`. No Stage 5 merged-head wait occurred (`#693`, the
  fix, merged at the end of the window). Coherence pass@1 de-saturated: `41/41 -> 41/49`, `8` open tasks.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md](../docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md). HAC
  mean **9.13** (`-0.01`): Modularity `8.7 -> 8.6`, Security `9.5 -> 9.6`, Loop `8.3 -> 8.1`; shallow wrappers
  `215 -> 217`, files over `200` lines `119 -> 122`, `ev_error_median` `12.095 -> 12.07`, `diff_lines_median`
  `474.5 -> 482.0`, `tokens_median` `147,191.5` (`n=76/606`), `pass@1` `0.836735 (41/49)`, other static signals
  unchanged. Coherence mean **9.31** (`+0.01`): Self-improvement `9.3 -> 9.5`, Loop `8.9 -> 8.8`; `pass@1`
  `1.0 (41/41) -> 0.836735 (41/49)`, `tokens_median` `63,482.0 -> 66,009.0` (`n=17/117`). At or above 9.5: HAC Self-doc,
  Verification, Resilience, Security; COH Architecture, Complexity, Self-doc, Verification, Resilience, Security,
  Self-improvement.
- **Timing summary (`7` window logs; count / median / longest):** pre-flight on a green base `5 / 10.2s / 11.9s`, on a
  pending base `2 / 242.5s / 277.3s`, on resume `3 / 6.0s / 964.5s`; S1 `7 / 16.3s / 17.9s`; S2 on `gemini-4-neon`
  `3 / 226.9s / 236.8s`, on `claude-fable-5-2` `4 / 586.6s / 910.2s`, re-plans `0`; S3 ok `7 / 1161.7s / 1471.8s`,
  failed `2` (`145.8s` quota, `803.9s` base gate); S4 failed `1 / 160.3s` (quota), approved `7 / 2634.1s / 8214.2s` (COH
  `1`, `1`, `2` iterations; HAC `2`, `2`, `3`, `4`); full review turn COH `3 / 4.9m / 5.7m`, HAC `4 / 17.9m / 25.3m`;
  scoped re-review `6 / 12.7m / 20.4m`; resolver pass `6 / 14.6m / 24.5m`; S5 `7 / 171.8s / 561.0s` (no `main`-moved
  case); final-head settle `7 / 100s / 505s`; verify `7 / 4.3s / 5.1s`; `holon-run` ok COH `885.6-1454.8s`, HAC
  `4656.8-10795.0s`, failed `399.0s`, `698.0s`, `1067.2s`; idle stop -> resume `3 / 235s / 380s`; approval -> merge
  `6 / 389.7m / 455.6m`; PR open -> merge `6 / 483.5m / 511.9m`; `22` CI heads for `13` code changes. `NOT_MEASURED`:
  parts of the resolver pass and of the planner turn, per-reviewer turn, CI queue time per check, post-merge run time.
- **Issues created:** **holon-agentic-coder#1357** (high: the base CI gate re-runs a capacity-cancelled base job instead
  of refusing), **0843** (normal: the Stage 4 CI-noise rerun is not dispatched while a job is pending, so a capacity
  cancel reaches the resolver), **0844** (high: the wrapper probes runner quota and honours an account-wide quota marker
  before Stage 1), **0845** (low: skill says `600 s`, code waits `1200 s`), **0846** (low: bare `npx prettier` fallback
  and stale `# why:` in `review_markdown_gate.py`), **holon-agentic-coder-ref-metadata#103** (low: the held-out floor
  file cites closed issue `holon-coherence#301`; floor unconfirmed).
- **Issues extended:** `holon-agentic-coder#827` (pre-flight waits on a pending base ahead of Stages 1-2),
  `holon-agentic-coder#837` (resolver pass and planner turn have no internal timing), `0713` (audit wrapper count
  `215 -> 217`). `0383`, `0819`, `0825`, `0832` and `0841` were being edited by the post-merge agent and were left
  alone.
- **Ranked suggestions:** `0844` (high, new: two rows of the same repeat category seven minutes apart), `0842` (high,
  new: about `30 min` and one wrapper run in this window), `0843` (new: `41.5 min` on `#693`; a concrete slice of the
  `0813` residue), `0838`, `0839`, `0412` (time the resolver pass before trying to shorten it), `0394`, `0847`, `0846`,
  `holon-agentic-coder-ref-metadata#293`, `holon-agentic-coder#890`, `holon-agentic-coder-ref-metadata#290`,
  `holon-agentic-coder#1355`, `holon-agentic-coder-ref-metadata#283`, `holon-agentic-coder-ref-metadata#287`, then the
  open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`, `holon-agentic-coder#876`,
  `holon-agentic-coder#1215`, `holon-agentic-coder#816`, `0270`, `0636`, `0759`, `0812`).
- **Examined and in order:** `0` overlap or admission refusals, re-plans, touch-set violations or stall kills in `7`
  flows; every park and halt resumed from its checkpoint with no rework, including a runner switch mid-flow; batch
  readiness rows precede both sweeps; `0` CI failures on coherence and no HAC failure on a code defect of an approved
  head; scoped re-reviews and the DiffGate hold worked; the one HAC guardrail touch (`#690`) is the Prettier pin; tokens
  on all `6` new calibration rows; `0` reverts, `0` `--skip-review`; `100.0%` return-typed.

### 2026-12-08T12:47:30Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `6` PRs merged since the `2026-12-08T11:48:43Z` entry: HAC `#683` `9f071fa54` (`0820`),
  `#684` `5ef90b913` (`0819` slice 1), `#685` `3f7b22ee3` (`0817`), `#688` `4aa9dc527` (`0713` s14) (last merged
  `HAC #688` `4aa9dc527`); coherence `#157` `d14692ccb` (`0826` coherence slice), `#158` `3d050163d` (`0824`) (last
  merged `COH #158` `3d050163d`). Open in window: HAC `#689` (`0810` v3) approved and calibrated. The next count of five
  starts here.
- **Evidence weighed:** `ecosystem_audit.py` at `origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-08T12-40-36Z.json` vs the `2026-12-08T11-41-21Z` snapshot and
  `todo/ecosystem-baseline-hac.json`), `4` window `todo/flow-*.log` files, the `7` pull requests, GitHub workflow runs
  since `11:48:43Z` (`HAC` `55`, `COH` `44`, `0` failures), `.agents/ledger/batch-readiness.jsonl` (`37` rows) and
  `coordinator-failures.jsonl` (`164` rows, `CF-0162` and `CF-0163` new).
- **Headline:** both `main` branches green (`HAC` `4aa9dc527` `7/7`, `COH` `3d050163d` `6/6`). No flow run was wasted:
  `4/4` Stage 4 reviews approved at iteration `1`, `0` failed runs, `0` refusals, `0` re-plans; the `0810` re-cut
  (`#689`) passed in `53.9 min`. Both new ledger rows repeat a recorded rule: `CF-0162` (two HAC merge sweeps, six PRs,
  no `BATCH READY` row; the tenth audit since `2026-12-07` to find merges without a row; `#683`-`#685` merged on two
  `main` commits their CI never saw) and `CF-0163` (a third measurement inside a `main` worktree, after `CF-0120` and
  `CF-0153`, with the rule in the brief). Stage 5 on HAC took `909.8 s` median against `126.9 s` on coherence because of
  the merged-head wait (`776 s`, `696 s`), which certified heads that were stale again at merge (**0383**). HAC approval
  to merge `51.1-88.4 min`; coherence `3.2-3.3 min`. Coherence pass@1 is saturated again at `41/41` (**0831**, flow in
  preparation). Wrapper inlining has run out of single-call wrappers (**0713**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md](../docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md). HAC
  mean **9.14** (`+0.02`): Verification `9.4 -> 9.5`, Observability `8.4 -> 8.5`, Loop `8.2 -> 8.3`; `ev_error_median`
  `12.12 -> 12.095`, `diff_lines_median` `479.0 -> 474.5`, `tokens_median` `142,099.0` (`n=71/601`), `pass@1`
  `0.836735 (41/49)`, shallow wrappers `217 -> 215`, other static signals unchanged. Coherence mean **9.30** (`+0.02`):
  Resilience `9.5 -> 9.6`, Loop `8.8 -> 8.9`; `pass@1` `0.97561 (40/41) -> 1.0 (41/41)`, `tokens_median`
  `72,944.5 -> 63,482.0` (`n=16/116`). At or above 9.5: HAC Self-doc, Verification, Resilience, Security; COH
  Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`4` window logs; count / median / longest):** pre-flight ok `3 / 8.4s / 11.3s`, stopped `0`; S1
  `3 / 15.9s / 16.3s`; S2 `3 / 125.4s / 210.7s`, re-plans `0`; S3 ok `3 / 268.0s / 979.9s`, failed `0`; S4 approved
  `3 / 333.6s / 1144.9s` (`1` iteration each); reviewer ensemble `3 / 5.0m / 9.9m`; S4 CI wait after reviewers
  `3 / 32.7s / 506.5s`; S5 without a `main` merge `2 / 126.9s / 134.8s`, with one `2 / 909.8s / 949.8s` (merged-head
  wait `2 / 736s / 776s`); final-head settle `4 / 89.5s / 99.3s`; verify `4 / 3.75s / 4.0s`; `holon-run` COH `747.5s`,
  `872.8s`, HAC `3234.0s` (`40%` of it CI wait); idle stop -> resume `0`; approval -> merge `6 / 65.6m / 88.4m`; PR open
  -> merge `6 / 78.2m / 100.5m`; `7` CI heads for the `3` flows of the window. `NOT_MEASURED`: per-reviewer turn, S3
  agent/pytest split, pushes, CI queue time per check, post-merge run time.
- **Issues created:** **holon-agentic-coder-ref-metadata#288** (high: the flow driver records the batch readiness row
  itself), **holon-agentic-coder-ref-metadata#289** (high: the command guard refuses scripts run with a `main` worktree
  as cwd or project), **0840** (normal: `ecosystem_audit` reports the target's own shallow-wrapper count).
- **Issues extended:** `holon-agentic-coder-ref-metadata#273` (`CF-0162`, `6` merges, `0` rows),
  `holon-agentic-coder#1161` (two more merged-head waits; stale at merge), `0713` (slice cost and the seam decision),
  `0821` (`#683` merged, still `NOT_MEASURED`), `0829` (`506.5 s`), `0830` (second run again).
- **Ranked suggestions:** `0838` (high, new: repeat ledger rule, tenth audit), `0839` (high, new: third repeat), `0383`
  (`12-13 min` per HAC flow for a check that is stale at merge), `0791`, `0831` (in preparation), `0713` (ask the
  maintainer for the seam decision before slice 15), `0840` (normal, new), `0829`, `0821`, `0830`, `0825`, `0418`,
  `holon-agentic-coder#1222`, then the open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#876`, `holon-agentic-coder#1215`, `holon-agentic-coder#816`, `holon-agentic-coder#820`,
  `holon-agentic-coder#887`, `holon-agentic-coder#1323`, `holon-agentic-coder#893`).
- **Examined and in order:** both `main` branches green; `0` failed or cancelled runs in `99`; `0` reruns, resolver
  passes or CI-noise events in the review loop; `0` pre-flight stops, admission refusals, re-plans or touch-set
  violations; the second concurrent coherence flow is admitted since `#157`; the one HAC guardrail touch (`#685`) is the
  Prettier pin; tokens on all `6` new calibration rows; `0` reverts, `0` `--skip-review`; `100.0%` return-typed.

### 2026-12-08T11:48:43Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `6` PRs merged since the `2026-12-08T10:16:16Z` entry: HAC `#682` `dc6692f90` (`0816` v2),
  `#686` `f9446c093` (`0424` slice), `#687` `438fa532e` (`0814` v2) (last merged `HAC #687` `438fa532e`); coherence
  `#154` `df6a9c7c9` (`0790`), `#155` `0f9b3b332` (`0822`), `#156` `a105ef4f2` (`0823`) (last merged `COH #156`
  `a105ef4f2`). Open in window: HAC `#683` (`0820`), `#684` (`0819`), `#685` (`0817`) approved and calibrated, `#688`
  (`0713` s14) in Stage 5; `#681` closed (superseded by `#687`); `0810` v2 halted with no PR. The next count of five
  starts here.
- **Evidence weighed:** `ecosystem_audit.py` at `origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-08T11-41-21Z.json` vs the `2026-12-08T10-08-58Z` snapshot and
  `todo/ecosystem-baseline-hac.json`), `12` window `todo/flow-*.log` files, GitHub workflow runs since `10:16:16Z`
  (`HAC` `257`, `COH` `66`, `0` failures) and the jobs of run `48043869920`, `.agents/ledger/batch-readiness.jsonl`
  (`37` rows) and `coordinator-failures.jsonl` (`162` rows, `CF-0156`..`CF-0161` new).
- **Headline:** both `main` branches green (`HAC` `438fa532e` `7/7`, `COH` `a105ef4f2` `6/6`). `10/10` Stage 4 reviews
  approved at iteration `1` with `0` reruns; approval to merge `3.7 min` median (was `228.7 min`). `110.0 min` of
  `holon-run` time produced nothing: `0810` v2 `73.9 min` (`CF-0161`: `3` green executions discarded on one in-scope
  file the re-plan never added, **0418**), the `0814` resume `33.5 min` (`CF-0159`: no-convergence after a salvage
  commit, **0825**; `#681` closed and re-cut), `0823` `2.7 min` plus `23.5 min` parked (`CF-0160`, **0826**). `3` driver
  sessions launched no flow (`CF-0157`, `CF-0158` repeating `CF-0137`, `CF-0160`): `overlap-scheduling` `24` and
  `readiness-check` `16` of `162` rows (**0545**, ranked high). With `8` flows in flight a macOS unit shard queued
  `13.2 min` and the Stage 4 CI wait reached `814.6 s` (**0829**); `4` flows paid a `687-838 s` merged-head wait in
  Stage 5 (**0383**). All `3` post-merge runs narrowed `post_merge_prune.py` with a scratch `--harness-root` (**0828**).
  No batch-readiness row for any of the `6` merges (**0791**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md](../docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md). HAC
  mean **9.12** (`+0.02`): Resilience `9.6 -> 9.7`, Loop `8.1 -> 8.2`; `ev_error_median` `12.20 -> 12.12`,
  `diff_lines_median` `481.0 -> 479.0`, `tokens_median` `138,359.0` (`n=67/597`), `pass@1` `0.836735 (41/49)`, static
  signals unchanged (`files_over_200` `118 -> 119`). Coherence mean **9.28** (`+0.03`): Security `9.6 -> 9.7`,
  Self-improvement `9.1 -> 9.3`, Loop `8.7 -> 8.8`; `pass@1` `1.0 (35/35) -> 0.97561 (40/41)`, `tokens_median`
  `84,217.0 -> 72,944.5` (`n=14/114`). At or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture,
  Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`12` window logs; count / median / longest):** pre-flight ok `11 / 8.9s / 176.7s` (one `172.5s`
  `base-ci` wait), stopped `0`; S1 `10 / 16.8s / 18.9s`; S2 first plan `10 / 3.2m / 4.6m`, re-plan
  `2 / 277.8s / 297.7s`; S3 ok `10 / 13.7m / 21.1m` (HAC `16.8m` median, COH `4.5m`), S3 failed on touch set
  `3 / 19.6m / 22.4m`, admission refused `1`; S4 approved `10 / 11.1m / 22.1m` (`1` iteration each), S4 failed
  `1 / 33.2m`; S4 CI wait after reviewers `7 / 294.3s / 814.6s`; S5 without a `main` merge `5 / 135.3s / 250.4s`, with
  one `4 / 15.8m / 17.1m` (merged-head wait `4 / 762.5s / 838s`); final-head settle `9 / 82.2s / 180.8s`; verify
  `9 / 3.8s / 4.2s`; `holon-run` success HAC `6 / 47.3m / 62.2m`; idle stop -> resume `1 / 23.5m`; approval -> merge
  `6 / 3.7m / 16.4m`; PR open -> merge `6 / 13.3m / 38.3m`; `13` CI heads for `6` merged code changes. `NOT_MEASURED`:
  per-reviewer turn, S3 agent/pytest split, pushes, CI queue time per check (one run read by hand), post-merge run time.
- **Issues created:** **holon-agentic-coder-ref-metadata#286** (high: `post_merge_prune.py` flag to limit its sweep),
  **holon-agentic-coder#1355** (high: macOS unit shard queue under `8` flows, record queue time), **0830** (normal:
  `ecosystem_audit --out-dir` writes the JSON snapshot and reads history from snapshots), **0831** (normal: coherence
  held-out floor of open-defect tasks).
- **Issues extended:** `holon-agentic-coder#1222` (`CF-0157`, `CF-0158`, `CF-0160`; ranked high),
  `holon-agentic-coder#1161` (merged-head waits `3,050 s`), `0523` (`CF-0156`), `0791` (`6` merges, `0` readiness rows),
  `0403` (`13` heads for `6` changes).
- **Ranked suggestions:** `0418` (high: `73.9 min` lost in one flow), `0825` (high: `33.5 min` and a closed PR), `0545`
  (high: repeat ledger categories), `0826` (unblocks concurrent coherence flows), `0829` (high, new), `0383`, `0828`
  (high, new), `holon-agentic-coder-ref-metadata#273`, `holon-coherence#301` and `holon-agentic-coder-ref-metadata#287`
  (normal, new), `holon-agentic-coder-ref-metadata#283`, `holon-agentic-coder#831`, `holon-agentic-coder#1214`, then the
  open aspect issues (`holon-agentic-coder#873`, `0746`, `0537`, `0533`, `0223`, `0270`, `0636`, `0759`, `0812`).
- **Examined and in order:** both `main` branches green at every merge commit; `0` failed, cancelled or
  `startup_failure` runs in `323`; `0` reruns and `0` non-defect churn inside the review loop; pre-flight `0` stops; `0`
  Stage 2 stall kills; no stage failed on Prettier TLS, host sleep or DNS; tokens on all `6` new calibration rows; `0`
  reverts, `0` HAC guardrail touches, `0` `--skip-review`; `100.0%` return-typed; `0` new shallow wrappers.

### 2026-12-08T10:16:16Z — Session-Start Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** session start; `4` PRs merged since the `2026-12-07T20:58:40Z` entry: HAC `#664` `c7206a51` (`0802`),
  `#672` `0d691825` (`0747` s5), `#679` `5898bbab` (`0767` v2), `#680` `f238db02` (`0815`) (last merged `HAC #680`
  `f238db021`); `holon-coherence` had `0` new merges (last merged `COH #153` `d64ba5740`). Open or parked HAC flows in
  window: `#681` (`0814`, draft, halted Stage 4), `0816` and `0810` (halted Stage 2 re-plan, no PR). The count of five
  continues from the `2026-12-07T20:58:40Z` entry plus these `4` merges.
- **Evidence weighed:** `ecosystem_audit.py` at `origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-08T10-08-58Z.json` vs the `2026-12-07T20-51-56Z` snapshot and
  `todo/ecosystem-baseline-hac.json`), `5` window `todo/flow-*.log` files, `94` GitHub workflow runs since `20:58Z`
  (`93` success, `1` failure, `0` `startup_failure`), the host power log (`pmset -g log`), ledger rows read from
  `origin/main`, `.agents/ledger/batch-readiness.jsonl` (`37` rows) and `coordinator-failures.jsonl` (`156` rows).
- **Headline:** both `main` branches green (`HAC` `f238db021` `7/7`, `COH` `d64ba5740`). `#679` and `#680` reached
  `3/3 APPROVED` in `1` iteration with `0` reruns and `0` non-defect churn. `3` of `5` window flows parked, none on a
  defect in its own change: (1) the host slept `53.1 min` (`21:17:33Z-22:10:41Z`) with `5` flows in flight, costing
  `0810` its Stage 3 push and hiding behind monotonic step timers (`1505.1 s` logged vs `4,561 s` wall; **0818**); (2)
  `#681` halted Stage 4 after `30.7 min` on a test the engine itself classified `pre-existing`, while `#680` was
  approved with the same failure (**0819**); (3) runtime `prettier@latest` behind TLS inspection failed `2` re-plans,
  `1` pre-push run and the host combined check (**0817**). Tool-call telemetry is live in execution summary rows (`107`
  calls, `0` failures, `n = 2`) but the calibration reads the wrong key (**0820**) and the audit script drops those rows
  (**0821**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md](../docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md). HAC
  mean **9.10** (=): Resilience `9.7 -> 9.6`, Observability `8.3 -> 8.4`; `max_nesting` `6 -> 5`, `shallow_wrappers`
  `215 -> 217`, `ev_error_median` `12.23 -> 12.20`, `diff_lines_median` `483.0 -> 481.0`, `tokens_median` `140,229.0`
  (`n=64/594`), `pass@1` `0.836735 (41/49)`. Coherence unchanged at mean **9.25** (`pass@1` `1.0 (35/35)` -> `0790`). At
  or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc, Verification, Resilience,
  Security.
- **Timing summary (`5` window flows; count / median / longest):** pre-flight ok `6 / 12.3s / 13.1s`, stopped `0`; S1
  `5 / 21.8s / 28.2s`; S2 ok `5 / 4.1m / 4.9m`, S2 re-plan failed `2 / 5.7m / 6.2m` (Prettier TLS); S3 ok
  `3 / 25.1m / 26.1m` (wall up to `77.1m` across the host sleep), S3 failed `3 / 24.5m / 35.2m`; S4 approved
  `2 / 13.4m / 15.6m` (`1` iteration each), S4 failed `1 / 30.7m`; ensemble turn `3 / 14.7m / 15.1m`; resolver
  `1 / 15.3m`; S5 `2 / 3.0m / 3.2m` (CI settle `99.1s`, `115.0s`); verify `2 / 4.4s / 5.0s`; host suspended `5 x 53.1m`;
  idle stop -> resume `1 / 46.4m`; approval -> merge `2 / 228.7m / 243.4m`; `3/6` PR heads bookkeeping-only across `60`
  PR runs. `NOT_MEASURED`: per-reviewer turn, S3 LLM/pytest split, pushes, S1 pre-dispatch, S4 CI waits inside the
  review container.
- **Issues created:** **holon-agentic-coder-ref-metadata#282** (high: wrapper holds a host power assertion and logs
  wall-clock drift), **holon-agentic-coder#1352** (high: Stage 4 resolver pre-push must not halt on a `pre-existing`
  test failure), **0820** (normal: calibration reads `tool_call_failure_count`), **0821** (normal: `ecosystem_audit`
  counts pending execution summary rows).
- **Issues extended:** `holon-agentic-coder#1351` (no TLS marker in `test_formatting.py:452`; `3` flows parked),
  `holon-agentic-coder#893` (`215 -> 217`), `0791` (`4` merges after a `not-ready` row), `0794` (`CF-0154`/`CF-0155`,
  `intent-scope` `58/156`), `0412` (timers exclude host sleep), `0403` (`3/6` bookkeeping heads), `0424` (push retry `3`
  attempts in `3 s`).
- **Ranked suggestions:** `0817` (high: unblocks `0810`, `0814`, `0816`), `0819` (high, new), `0818` (high, new),
  `0794` + `0791` (high: repeat ledger categories), `0810` + `0813`/`0816` (high, parked), `0820` + `0821` (normal, new:
  make tool telemetry readable), `holon-agentic-coder#893`, `holon-agentic-coder#837`, `holon-agentic-coder#831`,
  `holon-agentic-coder#1177`, then the open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#876`, `0533`, `0223`, `0270`, `0636`, `0759`, `0790`).
- **Examined and in order:** both `main` branches green at every batch-merge commit; `0` `startup_failure` runs and `0`
  macOS cancels on `main`; pre-flight `12.0s-13.1s` with `0` `base-ci`/`intent-coverage` stops; `0` Stage 2 stall kills;
  no leftover flow containers; `0` reverts, `0` guardrail touches, `0` `--skip-review`; `100.0%` return-typed; runner
  image label matches `f238db021`.

### 2026-12-07T20:58:40Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `9` PRs merged since the `2026-12-07T16:06:19Z` entry: HAC `#668` `d2b5d9f9` (`0384` s1c
  v2), `#670` `75341dff` (`0713` s12), `#671` `76aac2ee` (`0713` s13), `#673` `b0ece79a` (`0713` s11), `#674` `e327d1b1`
  (`0392` v3), `#675` `52af21e4` (`0739`), `#676` `6af8259b` (`0809`), `#677` `1aec9bb3` (`0811`), `#678` `38b54c43`
  (`0420`) (last merged `HAC #678` `38b54c436`); `holon-coherence` had `0` new merges (last merged `COH #153`
  `d64ba5740`). Open/active HAC flows in window: `#664` (`0802`, `READY`), `#672` (`0747` s5, `READY`), `#669` (`0392`
  v2, closed superseded), `0810` (`s4-diffgate-reuse`), `0767` v2 (`replan-scope-stale-error-v2`). The next count of
  five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T20-51-56Z.json` vs `todo/ecosystem-baseline-hac.json`),
  `scripts/check_shallow_wrappers.py` diff (`e5ee26ef5` vs `38b54c436`), `9` merged `todo/flow-*.log` files (`HAC #668`,
  `#670`, `#671`, `#673`–`#678`) plus `5` open/superseded/active window logs (`#664`, `#672`, `#669`, `0810`, `0767v2`),
  GitHub PR/check-run/workflow-run records (`795` check runs across `143` unique PR heads on `#668`–`#678`, `#664`,
  `#672`, plus `100` recent Actions runs incl. `11` `startup_failure` runs on `#677`/`#678`),
  `.agents/ledger/batch-readiness.jsonl` (`36` rows), and `coordinator-failures.jsonl` (`153` rows).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`38b54c436`, `7/7` workflows;
  intermediate `d2b5d9f9`/`76aac2ee` hit macOS `Test - Unit` cancels) landed `9` PRs, and `COH main` (`d64ba5740`)
  stayed green. `shallow_wrappers` dropped **`224 -> 215` (`4.8%`)** in `ecosystem_audit.py` and **`266 -> 247`
  (`5.45%`)** in `check_shallow_wrappers.py`; `9/9` merged PRs completed Stage 5 in `148.4s–239.5s` and recorded tokens
  (`60/590` = `10.2%`), lowering `ev_error_median` **`12.37 -> 12.23`**, `diff_lines_median` **`488.5 -> 483.0`**,
  `hot_files` **`2 -> 0`**, `guardrail_touch_count` **`1 -> 0`**, and `skip_review_commit_mentions` **`7 -> 0`**.
  `holon/agent-antigravity` rebuilt from `38b54c436` (`20:33:40Z`), so live `0811` `tool_call_failure_rate` awaits the
  first post-`#677` merge. However: (1) `11` GitHub Actions `startup_failure` runs (`0` jobs / `0` check-runs) on `#677`
  (`ac548f90`) and `#678` (`5dabcda5`) went unseen by `ci_final_head.py`/`ci_head_checks.py`, wasting `181.0 s` each and
  yielding `final head CI: unknown` (**0814**); (2) `21/579` (`3.6%`) PR check runs were pre-step `macos-latest` cancels
  (`0` fails), and `rerun_noise_once`'s 1-rerun cap sent `#675`–`#678` to the resolver (`70.7m–140.7m` Stage 4, `244.3m`
  med open->merge; **0813**); (3) `check_shallow_wrappers.py` retains `310` ceiling and `47`-function drift vs audit
  `215` (**0812**); (4) `#677`/`#678` merged without `batch-readiness.jsonl` rows (**0791**); and COH `pass@1` stays
  `1.0 (35/35)` (**0790**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md](../docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md). HAC
  mean **9.10** (=): Modularity `8.6 -> 8.7` (`shallow_wrappers` `224 -> 215`), Loop `8.2 -> 8.1` (`70.7m–140.7m` S4
  churn), `ev_error_median` `12.37 -> 12.23`, `diff_lines_median` `488.5 -> 483.0`, `touch_set_recall_mean`
  `0.906 -> 0.908`, `tokens_median` `141,246.5` (`n=60/590 = 10.2%`), `pass@1` `0.836735 (41/49)`. Coherence unchanged
  at mean **9.25** (`tokens_median` `84,217.0` `n=11/111 = 9.9%`, `pass@1` `1.0 (35/35)` -> `0790`). At or above 9.5:
  HAC Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`9` merged + `5` open/superseded/active window flows):** Pre-flight ok `22 / 15.0s / 93.9s`;
  pre-flight stopped `10 / 93.6s / 10.3m`; S1 `14 / 18.3s / 20.1s`; S2 ok `15 / 4.0m / 5.6m`; S3 ok
  `12 / 19.9m / 29.2m`, S3 failed `3 / 10.1m / 24.4m`; S4 approved `11 / 43.9m / 140.7m`, S4 failed `5 / 42.8m / 143.9m`
  (`ens` `49 / 10.0m / 15.2m`, S4 reg `13 / 1.0s / 2.0s`, S4 settle `19 / 9.6m / 20.1m`); S5 merged-head CI `1 / 33.3m`
  (`#668`), S5 reg `8 / 18.0s / 181.0s` (`#677`/`#678` `startup_failure`), S5 settle `9 / 98.5s / 131.7s`; S5 total
  `11 ok / 3.0m / 4.0m`, `1 failed / 33.3m`; verify `11 / 4.0s / 4.4s`; idle `18 / 22.3m / 69.9m`; open-to-merge
  `9 / 244.3m / 445.4m`; `77/113` (`68.1%`) bookkeeping/sync across `579` merged-PR check runs (`558` pass, `21` cancel,
  `0` fail; `795` incl. `#664`/`#672`) + `11` `startup_failure` runs; `NOT_MEASURED`: S1 pre-dispatch, S3 LLM/pytest
  split, pushes, per-reviewer turn.
- **Issues created:** **holon-agentic-coder#1348** (high: detect GitHub Actions `startup_failure` zero-check-run runs in
  `ci_final_head.py` & `ci_head_checks.py`).
- **Issues extended:** `holon-agentic-coder#894` (`21/579` macOS capacity cancels + `rerun_noise_once` cap -> resolver
  on `#675–#678`), `0812` (`266 -> 247` vs `310` ceiling & `215` audit drift + `#674` `plan_paths.py` wrappers), `0791`
  (`#677`/`#678` uncertified merges + `hac-measure-s2`), `0790` (COH `1.0` saturation; rec `high`), `0759` (`795` runs +
  `11` `startup_failure`), `0383` (`11/11` S5 `<=4.0m`, `#677/#678` `181.0s`), `0403` (`77/113` `68.1%`
  bookkeeping/sync), `0412` (per-reviewer turn logs still omitted in `#674–#678`).
- **Ranked suggestions:** `0813` (high: capacity-cancel auto-continue + hold-cleared PR comments), `0814` (high, new:
  `startup_failure` zero-check-run detection in `ci_final_head.py`/`ci_head_checks.py`), `0810` (high, in-flight: Stage
  4 `diff_gate_holds` reuse), `0790` (rec `high`: Coherence `1.0` saturation), `0791` + `0794` + `0685` + `0775` +
  `0696` (high readiness/launch/image guards), `0812` (normal: tighten `check_shallow_wrappers.py` `310` ceiling),
  `holon-agentic-coder#1161` + `holon-agentic-coder#831` + `holon-agentic-coder#1323` + `holon-agentic-coder#837`, then
  open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`, `holon-agentic-coder#876`,
  `holon-agentic-coder#1215`, `holon-agentic-coder#816`, `holon-agentic-coder#820`, `holon-agentic-coder#887`).
- **Examined and in order:** Both `main` branches green (`HAC` `38b54c436` 7/7, `COH` `d64ba5740` 6/6);
  `shallow_wrappers` dropped (`224 -> 215` / `266 -> 247`); `9/9` Stage 5 `148.4s–239.5s` with `100%` token recording
  (`60/590`), `ev_error_median` `12.37 -> 12.23`, `diff_lines_median` `488.5 -> 483.0`, `hot_files` `0`,
  `guardrail_touch` `0`, `skip_review_mentions` `0`; `0` Stage 2 `90s` stall kills; `0` reverts; `0` failed PR check
  runs; `100.0%` return-typed.

### 2026-12-07T16:06:19Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `5` PRs merged since the `2026-12-07T12:35:48Z` entry: HAC `#662` `792a4086` (`0795`),
  `#663` `93fa1065` (`0713` s9), `#665` `a3b02765` (`0803`), `#666` `2d257319` (`0801`), `#667` `e5ee26ef` (`0713` s10)
  (last merged `HAC #667` `e5ee26ef5`); `holon-coherence` had `0` new merges (last merged `COH #153` `d64ba5740`).
  Active/halted HAC flows in window: `0802` (`#664`), `0384` v1 & v2 (`#668`), `0392` v2 (`#669`) & v3, `0747` s5
  (`#672`), `0713` s11–s13 (`#673`, `#670`, `#671`). The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T15-57-19Z.json` vs `todo/ecosystem-baseline-hac.json`), `5` merged
  `todo/flow-*.log` files (`HAC #662`, `#663`, `#665`, `#666`, `#667`) plus `9` halted/re-cut/active flow logs
  (`0802/#664`, `0384v1`, `0384v2/#668`, `0392v2/#669`, `0392v3`, `0747s5/#672`, `0713s11/#673`, `0713s12/#670`,
  `0713s13/#671`), GitHub PR/commit/check-run/workflow-run records (`234` check runs across `13` CI heads on
  `#662`–`#667` plus `e5ee26ef` `47830993575` `push` & `47835136401` `schedule` runs),
  `.agents/ledger/batch-readiness.jsonl` (`30` rows; `2` new rows `29`–`30`), and `coordinator-failures.jsonl` (`153`
  rows; `2` new `CF-0151`–`CF-0152`).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`e5ee26ef5`) landed `5` resilience,
  CI-noise, and modularity PRs (`#662`, `#663`, `#665`, `#666`, `#667`), and `COH main` held at `d64ba5740`. `5/5`
  merged PRs completed Stage 5 in `149.9s–197.7s` (`2.8m` median) and recorded `tokens` (`51/581` = `8.8%`), pulling HAC
  `ev_error_median` **`12.43 -> 12.37`**, `diff_lines_median` **`492.0 -> 488.5`**, `touch_set_precision_mean`
  **`0.945 -> 0.946`**, and `hot_files` **`4 -> 2`**. However: (1) delayed `schedule` `Test - Unit` (`47835136401`, `3`
  pre-step `macos-latest` `steps: []` cancels) overwrote/masked passing `push` `Test - Unit` (`47830993575`) on
  `e5ee26ef`, triggering false-positive critical `0806` (`~93m` freeze) and `43.2m` of `preflight:base-ci` blocks
  (**0807**, **0809**); (2) `0803` (`#665`) closed without updating harness `flow_base_ci.py`
  (`DEFAULT_TIMEOUT_SECONDS = 600`), still aborting `#673` (`615.1s`, `617.6s`) and `#664` (`616.3s`) (**0808**); (3)
  `4` flows (`#664`, `#671`, `#672`, `#673`) hit `1800 s` Stage 4 CI wait budget after `3/3 APPROVED` and re-ran full
  3-reviewer passes on resume alongside `#670`/`#664` CI-cancel retries (`~72m` churn; **0810**); (4) `0/5` post-`#655`
  runs recorded `tool_call_count` (**0811**); (5) `shallow_wrappers` ticked up `222 -> 224` (**0812**); and
  `CF-0151`/`CF-0152` lifted `intent-scope` to `56/153` (`92.8%` repeat rate; `0794`, `0685`), while `#667` merged
  outside `batch-readiness.jsonl` row 30 (`0791`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md](../docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md). HAC
  mean **9.10** (=; `ev_error_median` `12.43 -> 12.37`, `diff_lines_median` `492.0 -> 488.5`, `touch_set_precision_mean`
  `0.945 -> 0.946`, `shallow_wrappers` `222 -> 224`, `tokens_median` `132,132.0` `n=51/581 = 8.8%`, `pass@1`
  `0.836735 (41/49)`). Coherence unchanged at mean **9.25** (`tokens_median` `84,217.0` `n=11/111 = 9.9%`, `pass@1`
  `1.0 (35/35)` -> `0790`). At or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc,
  Verification, Resilience, Security.
- **Timing summary (`5` merged + `9` active/halted window flows):** Pre-flight init `14 / 13.2s / 43.6s`; pre-flight
  resume `14 / 62.6s / 8.2m`; pre-flight stopped `12 / 31.6s / 10.3m` (`6` `base-ci` `62.8s–617.6s` + `6` `0.0s–0.5s`
  `intent-cov`); S1 `14 / 19.1s / 37.6s`; S2 ok `16 / 4.1m / 6.1m` (`0` `90s` stall kills); S3 ok `12 / 17.1m / 29.2m`,
  S3 failed `9 / 10.1m / 20.2m` (`605s` `base_ci_gate`, `70s` `11:59Z` quota, `CF-0151` `885s–1212s`); S4 approved
  `8 / 34.7m / 95.2m`, S4 failed `5 / 42.8m / 143.9m` (`ens` `23 / 11.0m / 14.8m`, `res` `7 / 13.1m / 15.9m`, S4 reg
  `11 / 2.0s / 3.0s`, S4 settle `13 / 11.5m / 30.0m`); S5 merged-head CI `2 / 16.5m / 33.0m` (`#668` `1982s` + `1s`), S5
  push/reg `8 / 33.0s / 35.0s`, S5 final settle `7 / 97.8s / 2.2m`; S5 total `7 ok / 2.8m / 3.3m`, `1 failed / 33.3m`
  (`#668`); verify `7 / 4.0s / 4.4s`; idle `26 / 2.2m / 69.9m`; open-to-merge `5 / 68.6m / 87.7m`; `37/57` (`64.9%`)
  bookkeeping/sync across `13` CI heads and `234` check runs (`229` passed, `4` failed, `1` cancelled); `NOT_MEASURED`:
  S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn.
- **Issues created:** **holon-agentic-coder-ref-metadata#280** (high: `main_ci_check` + `flow_base_ci` `schedule` &
  capacity-cancel false-positive `main-red` / `0806`), **0808** (high: `flow_base_ci.py` still hardcodes `600 s` after
  `0803` closed without harness half), **0809** (high: HAC `ci_head_checks.py` excludes `schedule` suites on
  `origin/main`), **0810** (high: Stage 4 `loop_iteration.py` skips re-running 3-reviewer ensemble when
  `diff_gate_holds` on `PENDING_CI` resume + configurable CI wait budget), **0811** (normal: capture `agy 1.5.25`
  stream-JSON lines so `0799` `tool_call_count` goes live), **0812** (normal: tighten `check_shallow_wrappers.py` `310`
  ceiling after `222 -> 224`).
- **Issues extended:** `holon-agentic-coder-ref-metadata#275` (`CF-0151` `forwarded_env()` ->
  `test_*characterisation*.py`), `holon-agentic-coder-ref-metadata#244` (`CF-0152` `flow -> entrypoint` ratchet +
  `test_agent_runner.py` `900/900L`), `0791` (`#667` omitted from `batch-readiness.jsonl` row 30
  - `3` leftover worktrees), `0775` (`6/14` `intent-cov` stops + `intent-scope` `54 -> 56`), `0790` (COH `1.0`
    saturation; rec `high`), `0759` (`234` checks + `4` `1800s` S4 backlog timeouts), `0383` (`5/5` merged S5 `<=3.3m`
    vs `#668` `33.3m`), `0403` (`37/57` `64.9%` bookkeeping/sync), `0696` (`3` pre-rebuild stale-image aborts; rec
    `high`), `holon-agentic-coder-ref-metadata#255` (`5/5` S5 finished pre-merge; rec `high`). _(Active flow issues
    `holon-agentic-coder#1162`, `holon-agentic-coder#1166`, `holon-agentic-coder#1342`,
    `holon-agentic-coder-ref-metadata#101`, `holon-agentic-coder#890` observed read-only without editing the retired
    task-file directory.)_
- **Ranked suggestions:** `0807` + `0808` (high, new: `main_ci_check`/`flow_base_ci` `schedule` + capacity-cancel +
  `1200s` harness fix), `0810` (high, new: Stage 4 skip re-review when `diff_gate_holds` + configurable CI wait), `0809`
  (high, new: HAC `ci_head_checks` `schedule` suite exclusion), `0790` (rec `high`: Coherence `pass@1` `1.0`
  saturation), `0794` + `0685` + `0791` + `0775` + `0696` + `0739` (high launch/merge/Stage 5 guards), `0811` (new: live
  `agy 1.5.25` `tool_call_count`), `0812` (new: tighten `check_shallow_wrappers.py` `310` ceiling), `0383` + `0403` +
  `holon-agentic-coder#1323`, then open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#876`, `holon-agentic-coder#1215`, `holon-agentic-coder#816`, `holon-agentic-coder#820`,
  `holon-agentic-coder#887`).
- **Examined and in order:** Both `main` branches green (`HAC` `e5ee26ef5`, `COH` `d64ba5740`); `5/5` Stage 5
  `149.9s–197.7s` with `100%` token recording (`51/581`) and `ev_error_median` `12.43 -> 12.37`; `0` Stage 2 `90s` stall
  kills; `0` reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-07T12:35:48Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `8` PRs merged since the `2026-12-07T11:03:12Z` entry: HAC `#655` `1e6aa04b` (`0799`),
  `#656` `a38c8fa3` (`0713` s5), `#657` `50b55496` (`0713` s6), `#658` `9d933e61` (`0713` s7), `#659` `f830ab12`
  (`0771`), `#660` `e7fbb107` (`0713` s8), `#661` `791ef018` (`0772`) (last merged `HAC #658` `9d933e61d`);
  `holon-coherence` had `1` merge: `COH #153` `d64ba574` (`0530`) (last merged `COH #153` `d64ba5740`). Active HAC flows
  launched at `11:53Z`: `0801`, `0802`, `0803`, `0713` s9 (`#663`) & s10, `0392` v2, `0747`, `0685`. The next count of
  five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T11-55-38Z.json` vs `todo/ecosystem-baseline-hac.json`), `8` merged
  `todo/flow-*.log` files (`HAC #655`–`#661`, `COH #153`) plus `4` halted/re-cut/active flow logs
  (`resolver-historical-plans`, `resolver-hist-plans-v2`, `halted-pr-draft-on-hold`, `container-agent-stall-env`) and
  `11:53Z` launch-stop logs (`s9`, `s10`, `0801`–`0803`), GitHub PR/commit/check-run records (`336` check runs across
  `21` CI heads), `.agents/ledger/batch-readiness.jsonl` (`28` rows; `2` new rows `27`–`28`), and
  `coordinator-failures.jsonl` (`151` rows; `0` new).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`9d933e61d`, `13/13` checks `success`)
  landed `7` PRs (`#655`–`#661`), and `COH main` (`d64ba5740`, `6/6` workflows) landed `#153`. `0713` Slices 5–8
  (`#656`–`#658`, `#660`) cut `shallow_wrappers` **`242 -> 222` (`5.4% -> 5.0%`)**; `#655` (`0799`) wired per-turn
  stream-JSON tool-call counting (awaiting image rebuild + live calibrations); `#659` (`0771`), `#661` (`0772`), and
  `COH #153` (`0530` `experimental/` split) landed cleanly; `6/8` merged PRs completed Stage 5 in `122s–216s`, with all
  `6` calibrated rows emitting `tokens` (`46/576` HAC, `11/111` COH) and pulling HAC `ev_error_median`
  **`12.62 -> 12.43`**, `diff_lines_median` **`498.0 -> 492.0`**, and COH `tokens_median` **`88,117 -> 84,217`**.
  However: (1) `main_ci_check.py --pr 658 --pr 661` hung polling superseded `791ef0185` (`0` check runs) instead of
  `main` HEAD `9d933e61d` because `#658` and `#661` shared `merged_at: 2026-12-07T11:32:04Z` (**0804**); (2) `HAC #655`
  and `#658` merged mid-Stage 5 (`calib: []`), crashing `#655` in `calibrate_sync.py:62` (**0739**) while
  `post_merge_prune.py` deleted `#658`'s stranded `/calibrated` branch (**0805**); (3) `5/8` PRs merged without
  pre-merge `BATCH READY` rows (**0791**); (4) pre-fix `600s` `base_ci_gate` aborts (`0803`) and `5` stale-image crashes
  (`0696`) recurred; and `#656` (`Timing gate`) + `#658` (`unit macos-latest shard 2` cancel) forced `~20m` churn each.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T11-55-38Z.md](../docs/ecosystem-audit-report-2026-12-07T11-55-38Z.md). HAC
  mean **9.10** (+0.02): Modularity `8.5 -> 8.6` (`shallow_wrappers` `242 -> 222`, `5.0%`), Loop `8.1 -> 8.2` (`6/8` S5
  `122s–216s`, `diff_med` `498 -> 492`), `ev_error_median` `12.62 -> 12.43`, `touch_set_recall` `0.904 -> 0.905`,
  `tokens_median` `130,310.0` (`n=46/576 = 8.0%`), `pass@1` `0.836735 (41/49)`. Coherence unchanged at mean **9.25**
  (`tokens_median` `88,117.0 -> 84,217.0`, `n=11/111 = 9.9%`, `duration_median` `250.3s -> 246.1s`, `pass@1`
  `1.0 (35/35)`). At or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc,
  Verification, Resilience, Security.
- **Timing summary (`8` merged flows + `4` halted/re-cut window logs):** Pre-flight init `16 / 13.2s / 8.3m`; pre-flight
  resume `11 / 1.3s / 8.2m`; pre-flight stopped `6 / 8.4m / 10.4m` (+ `5` `0.0s–0.5s` `11:53Z` `intent-cov` stops); S1
  `13 / 19.5s / 43.9s`; S2 ok `13 / 3.9m / 6.3m` (`0` `90s` stall kills), S2 failed `3 / 2.4m / 8.5m`; S3 ok
  `9 / 20.4m / 26.0m`, S3 failed `9 / 10.1m / 14.8m` (`605s` `base_ci_gate` + `stall-env` `885s`); S4 approved
  `8 / 13.5m / 38.6m` (`ens` `10 / 10.8m / 13.7m`, `res` `1 / 15.8m` real + `2` CI-only `~6.4m`/`~8.0m`, S4 reg
  `2 / 1.0s`, S4 settle `2 / 2.5m / 4.9m`); S5 merged-head CI `2 / 15.1m / 21.1m` (`#655` `544s`, `#658` `1268s`), S5
  final reg `5 / 18.0s / 18.0s`, S5 final settle `5 / 83.0s / 2.2m`; S5 total `7 ok / 3.3m / 21.9m` (`6/8` `<= 3.6m`),
  `1 failed / 9.4m` (`#655`); verify `7 / 3.8s / 4.9s`; idle `15 / 83.0s / 33.5m`; open-to-merge `8 / 31.5m / 55.4m`;
  `33/88` (`37.5%`) bookkeeping/sync across `21` CI heads and `336` check runs (`334` passed, `1` failed, `1`
  cancelled); `NOT_MEASURED`: S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn (`#651` landed after
  `#656`–`#661` images built).
- **Issues created:** **holon-agentic-coder-ref-metadata#278** (high: `main_ci_check.py` breaks shared `merged_at` ties
  by CLI `--pr` order instead of commit topology, hanging `900s` on superseded `0`-check-run `791ef0185`), **0805**
  (high: `post_merge_prune.py` deletes unmerged `.../calibrated` branches when a PR merges mid-Stage 5, destroying
  `#658`'s stranded calibration).
- **Issues extended:** `holon-agentic-coder-ref-metadata#255` (`#655` `calibrate_sync.py:62` `CalibrationSyncError` on
  deleted `origin/.../_` after merge + `#658` `calib: []`; recommend `high`), `0696` (`5` stale-image aborts in window;
  recommend `high`), `0791` (`5/8` PRs merged without pre-merge `BATCH READY` rows), `0775` (`5` `11:53Z`
  `intent-coverage` stops, `stall-env` `touch_set_violation`, `historical-plans` missing Touch Set), `0790` (COH
  `pass@1` `1.0` saturation persists; recommend `high`), `0759` (`336` check runs, `#656` Timing gate flake, `#658`
  cancel), `0383` (`6/8` S5 `<=3.6m` vs `#658` `21.8m` & `#655` `9.4m` fail), `holon-agentic-coder#831` (`33/88` `37.5%`
  bookkeeping/sync, `336` check runs). _(Active issues `0713`, `0801`, `0802`, `0803`, `0392`, `0685`, `0747`, `0531`,
  `0412` observed read-only without editing the retired task-file directory.)_
- **Ranked suggestions:** `0804` (high, new: `main_ci_check.py` topology tie-break), `0805` (high, new:
  `post_merge_prune.py` preserve unmerged `/calibrated`), `0739` (recommend bump to `high`: check PR `MERGED` on
  `calibrate_sync` fetch error), `0696` (recommend bump to `high`: pre-wait image freshness check + auto-rebuild),
  `0791` (high: enforce pre-merge `BATCH READY`), `0790` (recommend bump to `high`: Coherence `pass@1` `1.0`
  saturation), `holon-agentic-coder-ref-metadata#270`, `holon-agentic-coder#1161` + `holon-agentic-coder#831`,
  `holon-agentic-coder#1323`, then open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#876`, `holon-agentic-coder#1215`, `holon-agentic-coder#816`, `holon-agentic-coder#820`, `0636`).
- **Examined and in order:** Both `main` branches green (`HAC` `9d933e61d`, `COH` `d64ba5740`); `shallow_wrappers`
  `242 -> 222` (`5.0%`); `6/8` Stage 5 `122s–216s` with `100%` token recording on calibrated rows and `ev_error_median`
  `12.62 -> 12.43`; `0` Stage 2 `90s` stall kills; `0` reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%`
  return-typed.

### 2026-12-07T11:03:12Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `14` PRs merged since the `2026-12-07T07:29:11Z` entry: HAC `#641` `85164a08` (`0629`),
  `#642` `de54ca82` (`0531`), `#643` `92c171aa` (`0721`), `#644` `f680c46b` (`0386`), `#645` `c0099752` (`0703`), `#646`
  `d417af94` (`0420`), `#647` `8d2247de` (`0397`), `#648` `78c513e2` (`0625`), `#649` `188bbebd` (`0384` s2), `#650`
  `059a6a8e` (`0713` s3), `#651` `98aa0409` (`0412` v2), `#652` `cac3c059` (`0798`), `#653` `fa2620e3` (`0713` s4),
  `#654` `76dcaa48` (`0797`) (last merged `HAC #654` `76dcaa48`); `holon-coherence` had `0` merges (last merged
  `COH #152` `20a311a7`; `COH #153` `0530` open and calibrated). Active HAC PRs/flows: `#655` (`0799`), `#656`–`#658` +
  s8 (`0713`), `#659` (`0771`), `0772`, `0392`. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T10-54-44Z.json` vs `todo/ecosystem-baseline-hac.json`), `16` completed/halted
  `todo/flow-*.log` files (`HAC #641`–`#654`, `0412` v1 halt, `COH #153`, plus active launch logs `#655`–`#659`, `0772`,
  `0392`), GitHub PR/commit/check-run/workflow-run records (`400` runs across `#641`–`#654`),
  `.agents/ledger/batch-readiness.jsonl` (`26` rows; `4` new rows `23`–`26`), and `coordinator-failures.jsonl` (`151`
  rows; `CF-0150` new).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`76dcaa48`, `7/7` workflows) landed `14`
  PRs including `#642` (`ExecutionRun` mixin -> collaborator composition), `#650`/`#653` (`shallow_wrappers`
  **`254 -> 242`**), `#641` (token/duration `CalibrationReport`, `14/14` new rows with tokens, `tokens_median`
  **`132,132 -> 121,822`**, `ev_error_median` **`12.825 -> 12.62`**), `#651` (per-reviewer timing logs), `#649`
  (eliminated `90s` Stage 2 stall kills: `0` post-`#649`), and `#652` (`redaction.py` Docker `-v` path fix); `COH main`
  (`20a311a7`) stays `6/6` green. However, `6/14` HAC PRs overran the `10m` Stage 5 budget (`#642`, `#643`, `#644`,
  `#647`, `#652`, `#653`): `#652` hit a Stage 4 cancelled-CI rerun race forcing `18.5m` Stage 5 `Test - Unit`, and
  `#653` wasted `~20.5m` routing a pre-step macOS capacity cancel through resolver + iter-2 (**0801**); `#644` & `#647`
  waited `24–33m` before Stage 5 re-triggered cancelled `build (macos-latest)` and immediately aborted (**0802**);
  `#655`/`#656`/`#659` hit `600s` `base_ci_gate` pending aborts mid-merge-wave (**0803**); `0772`/`0392` waited
  `493.8s`/`124.6s` in `preflight:base-ci` before crashing in `2.2s` on stale `holon/agent-antigravity` image (`0696`);
  `0412` v1 burned `73.4m` (`CF-0150`, `0685`); `batch-readiness.jsonl` row 23 failed `git fetch` on merged `#645`
  (`0791`); Coherence `pass@1` stays `1.0 (35/35)` (`0790`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T10-54-44Z.md](../docs/ecosystem-audit-report-2026-12-07T10-54-44Z.md). HAC
  mean **9.08** (+0.04): Architecture `8.9 -> 9.0` (`#642`), Modularity `8.4 -> 8.5` (`#650`/`#653` `shallow_wrappers`
  `254 -> 242`), Extensibility `8.9 -> 9.0` (`#642/#643/#648/#649/#654`), Observability `8.1 -> 8.3` (`#641` tokens
  `41/571`, `#651` per-reviewer timing, `#647`), `ev_error_median` `12.825 -> 12.62`, `tokens_median`
  `132,132.0 -> 121,822.0` (`n=41/571 = 7.2%`), `pass@1` `0.836735 (41/49)`. Coherence unchanged at mean **9.25**
  (`tokens_median` `88,117.0`, `n=10/110 = 9.1%`, `pass@1` `1.0 (35/35)`). At or above 9.5: HAC Self-doc, Resilience,
  Security; COH Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`16` logged flows + active launch anomalies):** Pre-flight init `18 / 7.1s / 23.1s`; pre-flight
  resume `6 / 1.4s / 2.6s` (`1` `1.1s` stop); S1 `17 / 17.7s / 94.4s`; S2 ok `18 / 4.1m / 5.8m` (`1` `90s` salvage), S2
  failed `3 / 5.3m / 9.4m`; S3 ok `15 / 17.2m / 31.2m`, S3 failed `3 / 22.7m / 22.8m` (`0412` v1 `CF-0150` `73.4m`
  total); S4 approved `16 / 15.1m / 50.4m` (`ens` `20 / 10.7m / 14.7m`, `res` `5 / 7.6m / 13.8m`, S4 reg
  `7 / 1.0s / 2.0s`, S4 settle `11 / 6.3m / 12.8m`), S4 failed `1 / 20.0m` (`#650` `redaction.py`); S5 merged-head CI
  `8 / 8.9m / 33.0m`, S5 final reg `14 / 18.0s / 18.0s`, S5 final settle `15 / 98.3s / 1112.5s` (`#652` `18.5m`), S5
  total `15 / 3.4m / 19.9m` (`6/14` > `10m`; `1` skipped `148.9s`, `2` failed `1463.9s` / `1997.0s`); verify
  `15 / 3.9s / 5.3s`; idle `9 / 1.7m / 37.9m`; open-to-merge `14 / 53.4m / 130.8m`; `62/165` (`37.6%`) bookkeeping/sync
  across `46` CI heads and `400` runs (`6` failed, `4` cancelled); `NOT_MEASURED` in `#641`–`#654` logs: S1
  pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn (`#651` shipped for post-rebuild flows).
- **Issues created:** **holon-agentic-coder#1341** (high: Stage 4 cancelled-CI rerun stale-check approval race +
  pre-step capacity cancels routed as defects), **0802** (high: Stage 5 `Merged-head CI` polls full `1800s` budget
  before re-triggering cancelled runs and aborts immediately), **0803** (high: Stage 3 `base_ci_gate` `600s` pending
  timeout aborts running flows mid-flight during `main` merge waves).
- **Issues extended:** `holon-agentic-coder-ref-metadata#244` (`CF-0150`: add `tests/` `900L` `<120L` headroom check),
  `holon-agentic-coder#1300` (`holon-agentic-coder#1327`/`holon-agentic-coder#1166` `493.8s`/ `124.6s` `base-ci` wait
  before `2.2s` stale-image crash; recommend `high`), `0383` (`6/14` Stage 5 budget overruns, `8` Merged-head CI waits),
  `0403` (`62/165` `37.6%` bookkeeping/sync, `400` runs `6` fail/`4` cancel, `#648` ratchet catch), `0790` (COH `pass@1`
  `1.0` saturation persists; recommend `high`), `0791` (`batch-readiness.jsonl` row 23 deleted `#645` ref failure + `5`
  uncertified merges), `0775` (`15/16` clean `intent-coverage` + `CF-0150`/`0696`), `holon-agentic-coder#1323` (`400` CI
  runs, `6` fail/`4` cancel, `#648` timing-gate flake). _(Active issues `holon-agentic-coder#1340`,
  `holon-agentic-coder#890`, `holon-agentic-coder#1326`, `holon-agentic-coder#1327`, `holon-agentic-coder#1166`,
  `holon-coherence#256`, `holon-agentic-coder#873`, `holon-agentic-coder-ref-metadata#101`, `holon-agentic-coder#837`
  observed read-only without editing the retired task-file directory.)_
- **Ranked suggestions:** `0801` (high, new: Stage 4 cancel rerun race & capacity-cancel routing), `0802` (high, new:
  Stage 5 `Merged-head CI` early cancel rerun), `0803` (high, new: Stage 3 `base_ci_gate` `pending` vs `red` during
  merge waves), `0696` (recommend bump to `high`: check image freshness before `base-ci` wait + auto-rebuild), `0685`
  (high: add `tests/` `900L` headroom check for `CF-0150`), `0790` (recommend bump to `high`: break Coherence `1.0`
  `pass@1` saturation), `0791` + `0792` + `0793` + `0794` + `0795` + `0796`, `0383` + `0403` (skip `Analyze (python)` on
  cal heads
  - COH `ubuntu-latest` gate), `holon-agentic-coder-ref-metadata#101` + `holon-agentic-coder-ref-metadata#277` +
    `holon-agentic-coder#1323` + `holon-agentic-coder-ref-metadata#270`, then open aspect issues
    (`holon-agentic-coder#873`, `holon-agentic-coder#1215`, `holon-agentic-coder#892`, `0713`, `0537`, `0636`/`0620`,
    `0223`, `0270`).
- **Examined and in order:** Both `main` branches green (`HAC` `7/7`, `COH` `6/6`); `14/14` merged PRs recorded tokens
  (`41/571`, `tokens_median` `132,132 -> 121,822`) and pulled `ev_error_median` `12.825 -> 12.62`; `0` Stage 2 `90s`
  stall kills post-`#649`; `0` reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-07T07:29:11Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `6` PRs merged since the `2026-12-07T02:41:35Z` entry: HAC `#635` `42a0a752` (`0705`),
  `#636` `3f0f9ec6` (`0733`), `#637` `d3206da2` (`0704`), `#638` `8cd3911d` (`0533`), `#639` `48ecba05` (`0747` s4),
  `#640` `7984828a` (`0384` s1) (last merged `HAC #640` `7984828a`); `holon-coherence` had `0` merges (last merged
  `COH #152` `20a311a7`). Halted/draft: `HAC 0767` (Stage 2 halt from `01:34Z`), draft/on-hold `HAC #622`, `COH #148`,
  `COH #149`. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T07-21-49Z.json` vs `todo/ecosystem-baseline-hac.json`), all `6`
  `todo/flow-*.log` files active/completed in the window (`HAC #635`–`#640`), GitHub PR/commit/check-run/workflow-run
  records (`150` runs across the `6` merged PRs), `.agents/ledger/batch-readiness.jsonl` (`22` rows; `4` new rows
  `19`–`22`), and `coordinator-failures.jsonl` (`150` rows; `0` new, `0` new coordinator repeats post-`02:35Z`).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`7984828a`, `7/7` workflows) landed
  `#635` (`ConsensusVerdict.PENDING_CI`, lifting HAC `pass@1` **`40/49 -> 41/49` = `0.836735`**), `#636` (bounded
  container-exit detach, verified live in `#640` Stage 3), `#637` (`test_ledger_lock` fake clock), `#638` (scoped env
  - `UP036` removal, `env_reads` `76 -> 75`, `noqa` `23 -> 22`), `#639` (`scripts/` CC decomposition, `max_cc`
    **`18 -> 15`**), and `#640` (`300s` default stall scaling + stream liveness); `COH main` (`20a311a7`) stays `6/6`
    green. Stage 4 push batching + `PENDING_CI` produced **`0` cancellations** across all `150` runs, dropped
    bookkeeping/sync commit share **`42.6% -> 34.8%` (`24/69`)**, kept `6/6` Stage 5 runs `<= 3.25m`, and `6/6` PRs
    certified in `batch-readiness.jsonl` BEFORE merge. However, `PR #636` `0dd7030c` hit a `1/150` flaky failure from
    `redaction.py:249` matching `mkdtemp` suffixes (**0798**), `0/8` recent `antigravity-agent` ledgers emitted
    `tool_call_count` (**0799**), `measure_agent_loop.py:269` counted `7` stale `--skip-review` commits outside
    `window=50` (**0800**), `4` `scripts/*.py` files remain at `nesting=5..6` (`0747` AC1 reopened), Stage 5 still waits
    `81.7s–130.7s` on `CodeQL` `Analyze (python)` (`0383`/`0403`), and Coherence `pass@1` stays `1.0 (35/35)` (`0790`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md](../docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md). HAC
  mean **9.04** (+0.06): Clean code `8.8 -> 8.9` (`#638`), Extensibility `8.8 -> 8.9` (`#635/#636/#638/#640`),
  Resilience `9.6 -> 9.7` (`#636/#640`), Self-improvement `9.3 -> 9.4` (`pass@1` `40->41/49`, `ev_err`
  `13.01 -> 12.825`, `6/6` batch-certified), Loop `7.7 -> 8.1` (`0` cancels, bookkeeping `42.6% -> 34.8%`, `6/6` S5
  `<=3.25m`), `max_cc` `18 -> 15`, `noqa` `23 -> 22`, `tokens_median` `132,132.0` (`n=27/557 = 4.8%`, `6/6` new flows).
  Coherence unchanged at mean **9.25** (`tokens_median` `88,117.0`, `n=10/110 = 9.1%`). At or above 9.5: HAC Self-doc,
  Resilience, Security; COH Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`6` logged flows):** Pre-flight init `7 / 7.5s / 8.9s` (`1` `0.0s` `intent-coverage` stop on
  `#636`); pre-flight resume `4 / 1.3s / 1.7s`; S1 `6 / 18.0s / 21.0s` (pre-dispatch `5.5s` med / `6.0s` max); S2 ok
  `6 / 5.2m / 10.7m` (`3` single `90s` stall-salvages), S2 failed `1 / 5.0m / 5.0m` (`#639` `90s` x2 -> fixed by
  `#640`); S3 ok `6 / 19.2m / 22.6m`, S3 refused `2 / 36.5s / 42.0s` (`0705`, `0733` vs `#634` -> `34.7m` idle); S4
  approved `6 / 11.3m / 36.2m` (`ens` `9 / 9.1m / 13.1m`, `res` `2 / 13.4m / 15.9m`, S4 settle `2 / 57.4s / 65.4s`), S4
  failed `1 / 13.7m / 13.7m` (`#636` Reviewer 3 `90.1s` stall); S5 `6 / 171.5s / 195.0s` (`2.9m` med / `3.25m` max, `0`
  overruns, reg `19.3s` med, settle `106.4s` med / `130.7s` max gated by `Analyze (python)` `93s–132s`); verify
  `6 / 3.7s / 3.8s`; idle `intent-cov` `1 / 25.0s`, `90s` stall `2 / 68.5s / 70.0s`, `#634` park `2 / 34.7m / 34.8m`;
  open-to-merge `6 / 96.9m / 160.3m`; `24/69` (`34.8%`) bookkeeping/sync across `15` CI heads and `150` runs (`1` flake,
  `0` cancelled); `NOT_MEASURED`: S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn, merges (`0412`).
- **Issues created:** **holon-agentic-coder#1339** (high: `redaction.py:249` masks `-v` container paths on
  keyword-ending `mkdtemp` suffixes, `PR #636` `0dd7030c` flake), **0799** (normal: count per-turn stream-JSON
  tool-call/error events in `turns.py` / `turn_telemetry.py` so `tool_call_failure_rate` is live on
  `antigravity-agent`), **0800** (normal: restrict `measure_agent_loop.py:269` `skip_review_commit_mentions` `--grep`
  scan to `window` commits).
- **Issues extended:** `holon-agentic-coder-ref-metadata#101` (reopened AC1: `4` `scripts/*.py` files remain
  `nesting=5..6` + `test_complexity_gate.py` excludes `scripts/`), `0384` (pre-`#640` `90s` stall evidence on `5/6`
  flows; Slice 2 remains), `0383` (`6/6` S5 `<=3.25m`, `Analyze (python)` `93s–132s`), `0403` (`24/69` `34.8%`
  bookkeeping/sync, `0` cancels across `150` runs), `0790` (COH `pass@1` `1.0` saturation persists), `0791` (`6/6` PRs
  batch-certified rows `19`–`22`, `hac-measure-s2` remains), `0796` (`0705`/`0733` pre-`0796` overlap park vs clean
  post-`02:35Z` launches), `0775` (`1/6` initial `intent-coverage` stop; `4/4` post-`02:35Z` clean),
  `holon-agentic-coder#1323` (`PR #636` `0dd7030c` `1/150` flake). _(Do-not-touch issues `holon-agentic-coder#837`,
  `holon-agentic-coder#885`, `holon-agentic-coder#873`, `holon-agentic-coder#1314` observed read-only without editing
  the retired task-file directory.)_
- **Ranked suggestions:** `0790` (recommend bump to high: break Coherence `pass@1` `1.0` saturation), `0798` (high, new:
  `redaction.py` Docker `-v` path flake), `0796` + `0792` + `0793` + `0794` + `0795` + `0791` (high, existing), `0384`
  s2 (high: Stage 4 stall non-iteration-counting), `0383` + `0403` (skip `Analyze (python)` on cal heads + COH
  `ubuntu-latest` gate), `0747` (`4` scripts `nesting=5..6` + `scripts/` complexity gate + 22 `PLR` `noqa`), `0799` +
  `0800` (new: live `tool_call_failure_rate` + `skip_review_mentions` window fix), `0759` + `0775` + `0412`, then open
  aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#1215` remaining, `holon-agentic-coder#892`,
  `holon-agentic-coder#890`, `holon-agentic-coder#876`, `holon-agentic-coder#887`/`holon-coherence#190`,
  `holon-agentic-coder#816`, `holon-agentic-coder#820`).
- **Examined and in order:** Both `main` branches green (`HAC` `7/7`, `COH` `6/6`); `6/6` flows kept UTC-stamped
  `todo/flow-*.log` (`100%`) and `6/6` PRs certified in `batch-readiness.jsonl` before merge (`100%`); `0` cancelled CI
  runs across `150` workflow runs; `6/6` Stage 5 runs `<=3.25m` (`0` overruns); `6/6` new calibrations recorded tokens;
  `0` reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-07T02:41:35Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `5` PRs merged since the `2026-12-07T01:56:20Z` entry: COH `#152` `20a311a7` (`0786` COH)
  (last merged `COH #152` `20a311a7`); HAC `#632` `ef283ab1` (`0533`), `#633` `3fba28d8` (`0701`), `#634` `5d7e1ec1`
  (`0747` s3), `#631` `473d98b1` (`0443` v2) (last merged `HAC #631` `473d98b1`). Active/halted: `HAC 0733` (`s3`
  resumed), `HAC 0705` (`s3` resumed), `HAC 0767` (Stage 2 halt), draft/on-hold `HAC #622`, `COH #148`, `COH #149`. The
  next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T02-34-54Z.json` vs `todo/ecosystem-baseline-hac.json`), all `7`
  `todo/flow-*.log` files active/completed in the window (`5` merged PRs `COH #152`, `HAC #631`–`#634`; `2`
  active/resumed flows `0733`, `0705`), GitHub PR/commit/check/workflow-run records (`156` runs across the `5` merged
  PRs), `.agents/ledger/batch-readiness.jsonl` (`18` rows; `1` new), and `coordinator-failures.jsonl` (`150` rows; `0`
  new, `3` unrecorded repeat patterns).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`473d98b1`, `7/7` workflows) landed
  `#632` (`HOLON_AGENT_EFFORT` metadata alignment), `#633` (`intent_scope_check` comment-guard companions), `#634`
  (emptied `ORIGINAL_FROZEN_FUNCTION_LIMITS` `3 -> 0`, `noqa` `24 -> 23`), and `#631` (Stage 4 resolver push batching);
  `COH main` (`20a311a7`, `6/6` workflows) landed `#152` (Coherence `whole_tree_ratchets.json`). However,
  `launch_readiness.py` does not check `whole_tree_ratchets.json`, so `0733` and `0705` both passed `preflight:overlap`
  and burned `11.1m` in Stage 1–2 before Stage 3 refused both on `PR #634` (**0796**), Stage 3's whole-tree ratchet
  refusal listed unrelated in-scope files as overlapping (**0797**), `2/3` new launches hit `0.0s` `intent-coverage`
  stops (`0775`), Stage 5 waited `82.7s–131.5s` on `Analyze (python)` for calibration-only heads (`#631` `676.5s` /
  `11.3m > 10m` budget with `464s` merged-head CI; `0383`, `0403`), `#631` & `#152` merged outside
  `batch-readiness.jsonl` (`0791`), and Coherence `pass@1` stays saturated at **`1.0` (`35/35`, `0790`)**.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md](../docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md). HAC
  mean **8.98** (+0.04): Extensibility `8.7 -> 8.8` (`#632/#633/#631`), Verification `9.3 -> 9.4` (`7/7` green, `+23`
  tests, `0` failed PR runs), Loop `7.5 -> 7.7` (`#631` landed, bookkeeping `70.0% -> 42.6%`, `#632–#634` 1-iter
  `26.7m–27.0m`), Complexity `9.4` (`noqa` `24 -> 23`, `ORIGINAL_FROZEN_FUNCTION_LIMITS` `3 -> 0`), `tokens_median`
  `132,132.0` (`n=21/551 = 3.81%`). Coherence mean **9.25** (+0.03): Self-improvement `9.0 -> 9.1` (`#152`,
  `ev_error_med` `0.56 -> 0.555`), Loop `8.5 -> 8.7` (`#152` `14.7m` open-to-merge, `dur_med` `254.95 -> 250.3s`),
  `tokens_median` `88,117.0` (`n=10/110 = 9.09%`). At or above 9.5: HAC Self-doc, Resilience, Security; COH
  Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`7` logged flows):** Pre-flight init `7 / 4.1s / 8.9s` (`2` `0.0s` `intent-coverage` stops);
  pre-flight resume `2 / 1.6s / 1.7s`; S1 `7 / 17.1s / 20.9s` (pre-dispatch `5.0s` med / `6.0s` max); S2
  `7 / 4.0m / 6.0m` (`0` `90s` stalls); S3 ok `5 / 16.5m / 31.7m`, S3 refused `2 / 40.8s / 46.3s` (`0733`, `0705` vs
  `#634` -> `11.1m` S1–S2 + `34.7m` idle); S4 approved `5 / 11.4m / 43.3m` (`ensemble` `7 / 9.6m / 13.0m`, `resolver`
  `1 / 16.8m`, `#631` i1 `429` `5.2m` + `limit-wait` `16.5m`); S5 `5 / 3.4m / 11.3m` (`#631` `676.5s` w/ `464s`
  merged-head CI; reg `18.0s` med; settle `98.3s` med / `131.5s` max gated by `Analyze (python)`); verify
  `5 / 3.9s / 4.3s`; open-to-merge `5 / 26.9m / 77.0m`; `26/61` (`42.6%`) bookkeeping/sync across `16` CI heads and
  `156` runs (`20` cancelled on `#631`); `NOT_MEASURED`: S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer
  turn, merges (`0412`).
- **Issues created:** **holon-agentic-coder-ref-metadata#276** (high: `launch_readiness.py` checks
  `whole_tree_ratchets.json` before Stage 1 launch for `0733`/`0705` vs `#634`), **0797** (normal: Stage 3 whole-tree
  ratchet refusal labels ratchet path vs scan root instead of listing unrelated in-scope files as overlap).
- **Issues extended:** `holon-agentic-coder#1161` (`#631` `676.5s` Stage 5 overrun + `Analyze (python)` `82.7s–131.5s`
  bottleneck), `holon-agentic-coder#831` (`26/61` `42.6%` bookkeeping/sync + `Analyze (python)` vs `8s–12s` skipped test
  jobs), `0791` (row 18 timing + `#631`/ `COH #152` uncertified; `combined-check-*` cleaned, `hac-measure-s2` remains),
  `0790` (COH `pass@1` `1.0` saturation persists), `0782` (HAC `21/551 = 3.81%`, COH `10/110 = 9.09%`), `0775` (`2/3`
  `intent-coverage` stops + `0733`/`0705` ratchet blind spot), `holon-agentic-coder#837` (`7/7` logs kept; inner splits
  missing). _(Do-not-touch active/about-to-run issues `holon-agentic-coder#1318`, `holon-agentic-coder#1308`,
  `holon-agentic-coder#1337`, `holon-agentic-coder#1307`, `holon-agentic-coder-ref-metadata#274`,
  `holon-agentic-coder#1336`, `holon-agentic-coder-ref-metadata#275` observed read-only without editing the retired
  task-file directory.)_
- **Ranked suggestions:** `0790` (recommend bump to high: break Coherence `pass@1` `1.0` saturation), `0796` (high, new:
  `launch_readiness.py` `whole_tree_ratchets.json` check), `0792` + `0793` + `0794` (high, existing), `0791` + `0775`,
  `0403` + `0383` (skip `Analyze (python)` / engine wait on pure calibration heads + Coherence `ubuntu-latest` gate),
  `holon-agentic-coder#1338` (normal, new: Stage 3 ratchet refusal clarity), `holon-agentic-coder-ref-metadata#271` +
  `holon-agentic-coder#837`, then open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`, `0713`,
  `0537`, `0759`, `0636`/`0620`, `0637`, `0223`, `0270`).
- **Examined and in order:** Both `main` branches green (`HAC` `7/7`, `COH` `6/6`); `7/7` flows kept UTC-stamped
  `todo/flow-*.log` (`100%`); `5/5` merged PRs had `0` failed CI runs (`#632`–`#634` and `#152` approved in 1 iter);
  `HAC #634` emptied `ORIGINAL_FROZEN_FUNCTION_LIMITS`; `#622`/`#148`/`#149` marked draft with on-hold comments; `0`
  reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-07T01:56:20Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `7` PRs merged since the `2026-12-07T00:20:19Z` entry: HAC `#626` `fcc79e0b` (`0379`),
  `#627` `39b5dd5c` (`0534`), `#628` `bfcb8ee9` (`0789`), `#629` `f8ac0a92` (`0736`), `#630` `83ccf7d5` (`0786`) (last
  merged `HAC #630` `83ccf7d5`); coherence `#151` `e3cbfe3a` (`0530` v2), `#150` `97201a6e` (`0608` s12 v2) (last merged
  `COH #150` `97201a6e`). Halted/active: `COH #148` (`0530` v1), `COH #149` (`0608` v1), `HAC 0767` (Stage 2 halt),
  `HAC #631` (`0443` v2), `HAC #632` (`0533`), `HAC #633` (`0701`), `HAC 0747` s3. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T01-48-29Z.json` vs `todo/ecosystem-baseline-hac.json`), all `14`
  `todo/flow-*.log` files active/completed in the window (`7` merged, `3` halted, `4` active Stage 4), GitHub
  PR/commit/workflow-run records (`168` runs across the `7` merged PRs + `62` across `#148/#149/#631`),
  `.agents/ledger/batch-readiness.jsonl` (`17` rows, `0` new), and `coordinator-failures.jsonl` (`150` rows; `CF-0148`,
  `CF-0149` new).
- **Headline:** Both target `main` branches remain **100% green**: `HAC main` (`83ccf7d5`, `7/7` workflows) landed
  `#626` (`runners/__init__.py` logic cleared), `#627` (last library `sys.exit()` removed, `63 -> 61`), `#628`
  (`NOT_LOGGED_IN` preflight retry), `#629` (Stage 3 completed-branch adoption), and `#630` (whole-tree ratchet Stage 3
  admission guard); `COH main` (`97201a6e`, `6/6` workflows) landed `#151` (retired `proxy/steps/_compat.py` +
  `sys.modules` probes, `src.files` `116 -> 115`) and `#150` (restored `# why:` rationale comments across `7` test
  modules). However, Coherence held-out `pass@1` stays saturated at **`1.0` (`35/35`, `0790`)**, `post_merge_prune.py`
  refused superseded open PR `#148` and missed renamed `-v2` slug `#149` (**0792**), Stage 4 `429` quota aborts pushed
  wasted `chore(review)` CI heads (`adebd226`, `62100d13`, `a20b67fd`, `d3dfcd61`) and re-ran already-`APPROVED`
  Reviewer 1 on resume (**0793**), `CF-0146..0149` logged `4` consecutive `intent-scope` halts (`72.9m` lost; **0794**),
  `90s` Stage 2 planner stall kills hit `3` `gemini-4-neon` runs (`0384`), and both merge sweeps bypassed
  `batch-readiness.jsonl` (`0791`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md](../docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md). HAC
  mean **8.94** (+0.05): Architecture `8.8 -> 8.9` (`#626`), Clean code `8.7 -> 8.8` (`#627` `sys_exit` `63 -> 61`),
  Extensibility `8.6 -> 8.7` (`#626/#627/#630`), Resilience `9.5 -> 9.6` (`#628/#629`), Self-improvement `9.2 -> 9.3`
  (`#630`, `ev_error_med` `13.09 -> 13.05`), Loop `7.4 -> 7.5`, `tokens_median` `152,568.0` (`n=17/547 = 3.11%`).
  Coherence mean **9.22** (-0.01): Architecture `9.5 -> 9.6` (`#151`), Extensibility `9.3 -> 9.4` (`#151`),
  Self-improvement `9.1 -> 9.0` (`pass@1` `1.0` saturation, unpruned `#148/#149`), Loop `8.7 -> 8.5` (`#148/#149` halts,
  `80%` bookkeeping, `429` wasted CI/re-reviews), `tokens_median` `92,017.0` (`n=9/109 = 8.26%`). At or above 9.5: HAC
  Self-doc, Resilience, Security; COH Architecture, Complexity, Self-doc, Verification, Resilience, Security.
- **Timing summary (`14` logged flows):** Pre-flight init `14 / 3.2s / 5.8s` (`0` `intent-coverage` stops); pre-flight
  resume `2 / 2.0s / 2.5s`; S1 ok `14 / 17.2s / 25.5s` (`COH #148` `0.0s` `A3` schema abort + `27.0s` idle); S2 ok
  `13 / 3.8m / 6.0m`, S2 failed `2 / 6.2m / 7.8m` (`90s` stall kills on `#630` a1, `0767`); S3 ok `13 / 18.1m / 31.7m`;
  S4 approved `7 / 11.5m / 13.2m`, S4 failed `6 / 6.3m / 9.1m` (`rev iter wall` `14 / 6.4m / 12.8m`, `ens turn`
  `14 / 6.2m / 12.6m`, `7/7` 1-cycle approved); S5 `7 / 3.5m / 5.2m` (`0` overruns, `17.5s` med reg wait, settle
  `130.3s` med HAC vs `179.2s` / `260.5s` COH); `limit-wait` `4 / 21.3m / 21.8m`; verify `7 / 3.7s / 4.5s`;
  open-to-merge `7 / 29.6m / 49.5m`; `49/70` (`70.0%`) commits bookkeeping/sync across `18` CI heads and `168` runs (`2`
  cancelled on `#630`); `NOT_MEASURED`: S1 pre-dispatch, S3 LLM/pytest split, pushes, per-reviewer turn, merges
  (`0412`).
- **Issues created:** **holon-agentic-coder-ref-metadata#274** (high: `post_merge_prune.py` `--supersedes` / renamed
  `-v2` slug matching + `--close-superseded` for `#148`/`#149`/`#622`), **0793** (high: skip `chore(review)` push on
  Stage 4 `FAILED` quota aborts & reuse surviving approved reviewer verdicts on resume), **0794** (high:
  `launch_readiness.py` Stage 1 `assumption_*` schema check + `Proposed companions` & split-sibling symbol verification
  for `CF-0146..0149`).
- **Issues extended:** `holon-agentic-coder#1162` (`3` `gemini-4-neon` Stage 2 `90s` stall kills: `#630` a1, `COH #150`,
  `holon-agentic-coder#1325`), `holon-agentic-coder-ref-metadata#273` (both window sweeps bypassed
  `batch-readiness.jsonl`; `2` `combined-check-*` temp worktrees still leaked), `0790` (COH `pass@1` `1.0` saturation
  persists), `0782` (HAC `17/547 = 3.11%`, COH `9/109 = 8.26%`), `0775` (`14/14` clean `intent-coverage`, `COH #148`
  `A3` abort, `CF-0146..0149`), `0403` (`49/70` `70.0%` bookkeeping/sync across `168` runs; COH `24` runs / `179s–260s`
  S5 waits), `0383` (`7/7` S5 `<= 5.2m`, `179.2s–260.5s` COH S5 settle), `0412` (`14/14` logs kept; `limit-wait` timed;
  inner splits missing). _(Do-not-touch active/in-flight issues `holon-agentic-coder#1186`, `holon-agentic-coder#1215`,
  `holon-coherence#273`, `holon-agentic-coder-ref-metadata#101`, `holon-agentic-coder#1325` observed without editing the
  retired task-file directory.)_
- **Ranked suggestions:** `0790` (recommend bump to high: break Coherence `pass@1` `1.0` saturation with new real open
  defects on `97201a6e+`), `0792` (high, new: `post_merge_prune` `--supersedes` + `--close-superseded` for `#148/#149`),
  `0793` (high, new: skip `FAILED` quota `chore(review)` CI push + reuse approved reviewer turns), `0794` (high, new:
  `launch_readiness` `Proposed companions` + split-sibling + `assumption_*` guard for `CF-0146..0149`), `0384` (high:
  raise/scale `90s` stall budget for `gemini-4-neon` Stage 2), `0791` (high: `--verify-sweep` open-PR omission +
  `combined-check-*` prune + `4 -> 8` doc), `0403` + `0383` (extend `ubuntu-latest` gate to Coherence to cut `70.0%`
  bookkeeping & `179s–260s` S5 waits), `holon-agentic-coder-ref-metadata#270` + `holon-agentic-coder-ref-metadata#271` +
  `holon-agentic-coder#837`, then open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#890`, `holon-agentic-coder#876`, `0759`, `0636`/`0620`, `0637`).
- **Examined and in order:** Both `main` branches green (`HAC` `7/7`, `COH` `6/6`); `14/14` flows kept UTC-stamped
  `todo/flow-*.log` (`100%`) and passed `intent-coverage`; `limit-wait` auto-recovered `4/4` quota-hit flows; `7/7`
  merged PRs cleared Stage 4 in 1 review cycle with `0` failed CI runs; `7/7` Stage 5 runs `<= 5.2m`; `0` reverts; `0`
  `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-07T00:20:19Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `5` PRs merged since the `2026-12-06T23:38:55Z` entry: HAC `#625` `ef28e340` (`0787`) (last
  merged `HAC #625` `ef28e340`); coherence `#143` `f6a64636` (`0743`), `#145` `a15fdc84` (calib `#124`), `#146`
  `09c9ebed` (`0762` v2), `#147` `5cc09778` (`0763`) (last merged `COH #147` `5cc09778`). Open/active: `HAC #622`
  (`0443` s2, halted). The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-07T00-14-33Z.json` vs `todo/ecosystem-baseline-hac.json`), all `4`
  `todo/flow-*.log` files active in the window (`HAC #625`, `COH #143` resume/S5, `COH #146`, `COH #147`), GitHub
  PR/commit/workflow-run records (`92` runs across the `5` merged PRs + `30` on `HAC #622`),
  `.agents/ledger/batch-readiness.jsonl` (`17` rows), and `coordinator-failures.jsonl` (`148` rows).
- **Headline:** Both target `main` branches are **100% green**: `HAC #625` (`ef28e340`, `0787`) split `test_children.py`
  (`914L -> <800L`), restoring `tests.files_over_900` (`1 -> 0`) and `7/7` HAC CI workflows; `COH main` (`5cc09778`)
  stayed `6/6` green across `#143/#145/#146/#147`. `COH #143` (`0743`) zeroed `SYS_EXIT_ALLOWANCE = {}` (`sys_exit`
  `13 -> 11`), `COH #146` (`0762` v2) closed all `4` wire-log redaction gaps in `scrubbing.py`, and `COH #147` (`0763`)
  fixed `merge_consecutive_roles` dropping `tool_calls`. However, `#146 + #147` pushed Coherence held-out `pass@1` to
  **`1.0` (`35/35` saturation, `0790`)**, `COH #145` merged alongside the `#143/#146/#147` sweep despite being omitted
  from `batch-readiness.jsonl` row 17 (**0791**), two orphaned `combined-check-*` temp worktrees remain in
  `apps/holon-agentic-coder`, and `.agents/pr-merging.md:94-95` still contradicts line 92 (`4` vs `8` concurrent flows).
  All `4` window flow runs approved 3/3 in 1 iter with `0` failed/cancelled CI runs and `0` `intent-coverage` stops.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md](../docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md). HAC
  mean **8.89** (+0.06): Verification `8.8 -> 9.3` (`#625` green `main`, `files_over_900` `1 -> 0`), Self-improvement
  `9.0 -> 9.2` (`0788` landed, `ev_error_med` `13.105 -> 13.09`), `tokens_median` `185,832.5` (`n=12/542 = 2.21%`).
  Coherence mean **9.23** (+0.04): Clean code `9.2 -> 9.4` (`#143` `sys_exit` `13 -> 11`), Extensibility `9.2 -> 9.3`
  (`#143`/`#146`), Verification `9.4 -> 9.5` (green `main`, `+15` tests), Security `9.5 -> 9.6` (`#146`), Loop
  `8.6 -> 8.7`, Self-improvement `9.2 -> 9.1` (`pass@1` `1.0` saturation, `#145` omitted from batch check),
  `tokens_median` `92,017.0` (`n=7/107 = 6.54%`). At or above 9.5: HAC Self-doc, Resilience, Security; COH Architecture,
  Complexity, Self-doc, Verification (new), Resilience, Security.
- **Timing summary (`4` logged + `COH #145`):** Pre-flight init `4 / 7.2s / 8.4s` (`0` `intent-coverage` stops; `0787`
  `45.3s` `NOT_LOGGED_IN` abort); pre-flight resume `1 / 1.2s`; S1 `3 / 16.7s / 134.2s` (`COH #146` spent `123.0s`
  before container dispatch); S2 `3 / 2.6m / 2.7m`; S3 `3 / 5.0m / 12.4m`; S4 approved `4 / 4.5m / 8.5m` (rev iter wall
  `3.5m` med, rev turn `3.4m` med, `4/4` 1-iter approved); S5 `4 / 2.0m / 2.8m` (`0` overruns, `0` merged-head waits;
  final-head CI settle `65.7s` med / `98.0s` max + reg `18.0s` med); verify `4 / 4.0s / 5.2s`; idle
  `2 / 60.3m / 117.8m`; open-to-merge `5 / 29.0m / 163.2m`; `19/34` (`55.9%`) commits bookkeeping/sync across `92` CI
  runs (`0` cancels); `NOT_MEASURED`: S1 pre-dispatch wait, S3 inner LLM/pytest split, pushes, per-reviewer turn,
  `COH #145` (`0412`).
- **Issues created:** **holon-agentic-coder-ref-metadata#273** (high: `pr_readiness.py --verify-sweep` open-PR omission
  check for `COH #145`, prune leaked `combined-check-*` worktrees in `combined_check.py`, fix `.agents/pr-merging.md`
  `4 -> 8` concurrency doc drift).
- **Issues extended:** `holon-coherence#297` (confirmed `holon-coherence@5cc09778` `pass_at_1 = 1.0 (35/35)`
  saturation), `holon-agentic-coder-ref-metadata#271` (HAC `12/542 = 2.21%`, COH `7/107 = 6.54%`), `0775` (`3/3` clean
  initial `intent-coverage` launches, `COH #145` batch gap), `0403` (`19/34` `55.9%` bookkeeping/sync, COH still lacks
  `ubuntu-latest` gate), `0412` (`123.0s` unlogged S1 pre-dispatch on `COH #146` + S3/reviewer splits), `0383` (`4/4` S5
  `<=2.8m`, still `65.7s` med final-head CI wait). _(Do-not-touch active/in-flight issues `holon-agentic-coder#1186`,
  `holon-agentic-coder#1335`, `holon-coherence#296`, `holon-agentic-coder-ref-metadata#101`, `holon-agentic-coder#1244`,
  `holon-agentic-coder#1157` observed without editing the retired task-file directory.)_
- **Ranked suggestions:** `0790` (recommend bump to high: break Coherence `pass@1` `1.0` saturation with new real open
  defects on `5cc09778+`), `0791` (high, new: `--verify-sweep` open-PR omission check + `combined-check-*` prune +
  `pr-merging.md` `4 -> 8`), `0786` (high: whole-tree ratchet Stage 3 guard), `0443` (high: `#622` v2 Stage 4 push
  batching), `0403` + `0383` (extend `ubuntu-latest` gate to Coherence to cut `55.9%` bookkeeping & `65.7s` Stage 5 CI
  wait), `0789` (`preflight.py` transient `NOT_LOGGED_IN` retry), `0775` (`org.holon.source-commit` + batch checks),
  `0782` (`n/total` token coverage guard), `0412` (log S1 pre-dispatch, S3 LLM/pytest, per-reviewer splits), then open
  aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`, `holon-agentic-coder-ref-metadata#101` s3,
  `holon-agentic-coder#890`, `holon-agentic-coder#876`, `holon-agentic-coder#1323`,
  `holon-agentic-coder#887`/`holon-coherence#190`, `holon-coherence#192`).
- **Examined and in order:** Both `main` branches green (`HAC` `7/7`, `COH` `6/6`); `4/4` flow-driven runs kept
  `todo/flow-*.log`, passed `intent-coverage`, and cleared Stage 4 in 1 iter with `0` failed and `0` cancelled CI runs;
  `4/4` Stage 5 runs `<= 2.8m`; `0` reverts; `0` `--skip-review`; `0` test files `>900L`; `100.0%` return-typed.

### 2026-12-06T23:38:55Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; `9` PRs merged since the `2026-12-06T21:45:06Z` entry: HAC `#616` `9fba42b6` (`0780`),
  `#617` `a2eae914` (`0754` s2), `#618` `903904a2` (`0779`), `#619` `b0e03ce6` (`0762` hac), `#620` `ca004c7b` (`0781`),
  `#621` `f11e4da0` (`0770`), `#623` `1f83cc66` (`0784`), `#624` `debd441f` (`0785`) (last merged `HAC #624`
  `debd441f`); coherence `#144` `94e7b768` (`0783`) (last merged `COH #144` `94e7b768`). Open/active: `HAC #622` (`0443`
  s2), `0787` (repair), `COH #143` (`0743`, approved iter 2), `COH #145` (calib), `0762` v2. The next count of five
  starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-06T23-29-16Z.json` vs `todo/ecosystem-baseline-hac.json`), all `14`
  `todo/flow-*.log` files active/completed in the window (`9` merged + `5` other), GitHub PR/commit/workflow-run records
  (`216` runs across the `9` merged PRs + `54` across `HAC #622` and `COH #143`), `.agents/ledger/batch-readiness.jsonl`
  (`15` rows), and `coordinator-failures.jsonl` (`148` rows; `CF-0146`, `CF-0147` new).
- **Headline:** `COH main` (`94e7b768`) is **green** (`6/6` workflows via `#144`), unblocking `COH #143` (`3/3 APPROVED`
  iter 2) and `0762` v2. `HAC main` (`a2eae914..debd441f`) turned **RED** on `Test - Hygiene`, `Test - Stress`, and
  `Test - Unit` (`test_children.py` `914L > 900L`, `0787` active) because `HAC #617` merged at `23:04:49Z` (`18s` after
  `#616` added `TEST_MODULE_MAX_LINES = 900`) **despite** `batch-readiness.jsonl` row 14 (`22:42:28Z`) explicitly
  flagging `#617` as `not-ready` (`"adding PR #617 turns the combined suites red"`) and row 15 (`22:50:36Z`) certifying
  ONLY `#616 #618 #619 #620`; `#621/#623/#624` (`23:14Z`) also merged without a `batch-readiness.jsonl` row (**0788**).
  Meanwhile, HAC landed a major Resilience & Loop wave (`0779`, `0781`, `0770`, `0784`, `0785`, `0762h`, `0780` cutting
  `tests.files_over_900` `2 -> 1`), `7/9` merged PRs approved 3/3 in 1 iter with `0` cancels, bookkeeping churn dropped
  `55.7% -> 33.3%`, and Stage 5 ran `2.9m` med (`0` overruns). `0787` also hit a `45.3s` `NOT_LOGGED_IN` preflight abort
  under concurrent `antigravity-agent` probes (**0789**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-06T23-29-16Z.md](../docs/ecosystem-audit-report-2026-12-06T23-29-16Z.md). HAC
  mean **8.83** (-0.04): Resilience `9.3 -> 9.5` (`#618/#620/#623/#624`), Loop `7.1 -> 7.4` (`7/9` 1-iter clean,
  bookkeeping `55.7% -> 33.3%`), Verification `9.3 -> 8.8` (`main` RED `a2eae914..debd441f`, `files_over_900` `2 -> 1`),
  Self-improvement `9.4 -> 9.0` (`#616+#617` collision; `ev_error_med` `13.415 -> 13.105`); `tokens_median` jumped
  `84,755 -> 195,371` (`n=11/541 = 2.03%`). Coherence mean **9.19** (+0.06): Verification `8.9 -> 9.4` (`#144` green
  `main`), Self-improvement `9.0 -> 9.2`, `tokens_median` `102,738` (`n=4/103 = 3.88%`). At or above 9.5: HAC Self-doc,
  Resilience, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.
- **Timing summary (9 merged / 5 other):** Pre-flight init med `0.1 / 0.1m` (`9` `0.0s` `intent-coverage` stops; `0787`
  `45.3s` `NOT_LOGGED_IN` abort); S1 med `0.3 / 0.3m`; S2 ok med `4.4 / 2.6m` (`0779`, `0770`, `0443s2` stall-salvaged
  without `## Touch Set` -> `46.7m` lost before `#624` landed); S3 ok med `18.6 / 17.2m`; S3 failed `0.4 / 2.6m` (`0779`
  `27.3s`, `0770` `19.0s`, `0443s2` `20.0s`, `0762` v1 `4.9m`); S4 approved med `11.1 / 5.2m` (reviewer med
  `9.8 / 4.4m`, resolver med `16.1 / 9.6m`, `7/9` 1-iter clean); S4 halted `#622` `31.1m` (`CF-0146`), `#143` i1 `7.9m`;
  S5 med `2.9m` (`3.3m` max, `0` overruns, `0` merged-head CI); idle gaps `0.5 / 0.8m` (`#143` `117.8m`); `30/90`
  (`33.3%`) bookkeeping/sync across `216` runs (`18` cancelled); `NOT_MEASURED`: S3 inner LLM/pytest split, pushes,
  per-reviewer turn, target merges (`0412`).
- **Issues created:** **holon-agentic-coder-ref-metadata#272** (high: enforce pre-merge sweep gate against
  `batch-readiness.jsonl`; block `not-ready` `#617` & uncertified sweeps), **0789** (normal: retry transient
  `NOT_LOGGED_IN` once in `preflight.py` when `antigravity` session dir exists).
- **Issues extended:** `holon-coherence#296` (`#616` + `#617` second whole-tree ratchet collision),
  `holon-agentic-coder-ref-metadata#271` (HAC `+130%` `tokens_median` jump on `11/541` `2.03%`; COH `4/103` `3.88%`),
  `0775` (`0785`/`0781`/`0443s2` `intent-coverage` stops + `#621/#623/#624` uncertified sweep), `0403` (`30/90` `33.3%`
  bookkeeping/sync, `18` cancelled), `0412` (`14/14` logs kept; inner splits still `NOT_MEASURED`). _(Active/in-flight
  do-not-touch issues `holon-agentic-coder#1334`, `holon-agentic-coder#1186`, `holon-coherence#290`,
  `holon-coherence#285`, `holon-agentic-coder#1322` observed without editing the retired task-file directory.)_
- **Ranked suggestions:** `0787` (critical, running: restore green HAC `main`), `0788` (high, new: pre-merge
  `batch-readiness.jsonl` enforcement), `0786` (high: whole-tree ratchet Stage 3 admission guard), `0443` (high, v2
  running: Stage 4 resolver push batching), `0775` (high: `intent-coverage` & launch-readiness automation), `0789`
  (normal, new: `preflight.py` transient `NOT_LOGGED_IN` retry), `0782` (`n/total` token coverage guard), `0403` +
  `holon-agentic-coder#1161` + `holon-agentic-coder#837`, then open aspect issues (`holon-agentic-coder#873`,
  `holon-agentic-coder#892`, `holon-agentic-coder-ref-metadata#101` s3, `holon-agentic-coder#890`,
  `holon-agentic-coder#876`, `holon-agentic-coder#1323`, `holon-agentic-coder#887`/`holon-coherence#190`,
  `holon-coherence#290` v2, `0763`, `0637`).
- **Examined and in order:** `14/14` flows kept UTC-stamped `todo/flow-*.log` (`100%`); `COH main` (`94e7b768`) `6/6`
  green; `7/9` merged PRs approved 3/3 in 1 iter with `0` failed and `0` cancelled CI runs; `9/9` Stage 5 runs stayed
  within budget (`2.9m` med); `0` reverts; `0` `--skip-review`; `100.0%` return-typed in both targets.

### 2026-12-06T21:45:06Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 5 PRs merged since the `2026-12-06T21:19:52Z` entry: coherence `#140` `630ab413` (`0608`),
  `#141` `4ebb4eff` (`0776` v2), `#142` `12617509` (`0719`) (last merged `COH #142` `12617509`); HAC `#615` `3ce07ecf`
  (`0747` s2), `#609` `82456afc` (`0739`) (last merged `HAC #609` `82456afc`). Open PRs: `COH #143` (halted Stage 4 on
  red `main`), `COH #144` (`0783`, calibrated and ready). The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-06T21-38-10Z.json` vs `todo/ecosystem-baseline-hac.json`), all `11`
  `todo/flow-*.log` files active/completed since `2026-12-06T21:19:52Z`, GitHub PR/commit/workflow-run records (`241`
  runs across the `5` merged PRs + `32` across `COH #143–#144`), `.agents/ledger/batch-readiness.jsonl`, and
  `coordinator-failures.jsonl` (`146` rows; unrecorded repeats on batch check & `intent-coverage`).
- **Headline:** HAC `main` (`82456afc`) is **green** (`7/7` workflows), and `HAC #615` dropped `max_cc` `19 -> 18`.
  Coherence `main` (`12617509`) turned **RED** on `Test - Unit` (`test_shallow_wrapper_ratchet.py`, `2` failed) because
  `COH #141` (`4ebb4eff`) + `COH #142` (`12617509`) merged at `21:22:40Z` without a recorded `pr_readiness.py` batch
  check (`batch-readiness.jsonl` empty since `2026-12-05T14:16:34Z`), halting `0762` (`21:24:41Z`) and `COH #143`
  (`21:31:07Z`); `COH #144` (`0783`, `11.3m`) is ready to restore green `main`. Two new HAC engine bugs found in live
  logs: `review_report_dispositions.py:164` truncates `evidence` at 500 chars before `out_of_touch_set_evidence` parses
  paths (`tests/test_shallo` on `COH #143`, **0784**), and Stage 2 accepts stall-salvaged plans missing `## Touch Set`
  (`touch_set: null`) before Stage 3 immediately refuses (`0779`, ~`13m` lost, **0785**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-06T21-38-10Z.md](../docs/ecosystem-audit-report-2026-12-06T21-38-10Z.md). HAC
  mean **8.87** (+0.01): Complexity `9.3 -> 9.4` (`#615` `max_cc` `19 -> 18`), `tokens_median` `84,755.0` (`n=3/533`).
  Coherence mean **9.13** (-0.01): Modularity `9.0 -> 9.3` (`#142` `files_over_400` `1 -> 0`, `>350` `4 -> 3`; `#141`
  `shallow_wrappers` `60 -> 49`), Self-doc `9.5 -> 9.6` (`#140` restored 8 test files), Observability `7.7 -> 7.8`
  (`tokens_median` `107,878.0`, `n=3/102`), Verification `9.4 -> 8.9` (`main` RED at `12617509`), Self-improvement
  `9.1 -> 9.0`. At or above 9.5: HAC Self-doc, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.
- **Timing summary (5 merged / 6 other):** Pre-flight init med `0.1 / 0.1m` (`6` `0.0s` `intent-coverage` stops); S1 med
  `0.3 / 0.3m`; S2 ok med `3.3 / 3.9m` (`0779` stall-salvage `4.5m` + re-plan `9.7m`; `0762` failed `1.6m`); S3 ok med
  `8.1 / 11.7m` (`#609` `33.0m`, `0780` `18.6m`; failed S3 `0762` `4.9m`, `0779` `0.5m`); S4 approved med `7.7 / 3.9m`
  (reviewer med `6.9 / 3.7m`, resolver med `3.5 / 1.3m`, `1` no-change iter `#141` `3.8m`); S4 halted `#609` `43.1m`,
  `#140` `14.1m`, `#141` `9.6m`, `#143` `7.9m`; S5 med `4.5 / 1.7m` (`#615` `10.88m` & `#609` `11.05m` both `>10m`
  budget on `7.43m` / `8.52m` merged-head CI); idle gaps `5,229.2m` / `4.9m`; `39/70` (`55.7%`) merged commits Stage 4/5
  bookkeeping/sync; `NOT_MEASURED`: S3 inner LLM/pytest split, pushes, per-reviewer turn, merges (`0412`).
- **Issues created:** **holon-agentic-coder#1332** (high: preserve `requires out-of-touch-set edit:` paths past 500c
  `evidence` cap), **0785** (high: Stage 2 fail-closed when stall-salvaged plan omits `## Touch Set`), **0786** (high:
  `0725` Options 1/3 Stage 3 guard & ratchet keys for whole-tree ratchets vs splits).
- **Issues extended:** `holon-agentic-coder-ref-metadata#271` (COH `n=3/102`, HAC `n=3/533`),
  `holon-agentic-coder-ref-metadata#270` (`5/5` `21:14Z` `intent-coverage` misses + skipped `batch-readiness.jsonl`),
  `0383` (`HAC #609` S5 `11.05m`), `0403` (`39/70` bookkeeping/sync commits across `241` runs),
  `holon-agentic-coder#837` (`11/11` logs kept; inner splits still `NOT_MEASURED`). _(Do-not-touch
  active/launching/parked issues `0443`, `0698`, `0739`, `0743`, `0747`, `0754`, `0762`, `0770`, `0779`, `0780`, `0781`,
  `0783` observed and reported to parent without editing the retired task-file directory.)_
- **Ranked suggestions:** `0783` (`COH #144` merge restores green `main`), `0784` (high, new: 500c evidence path clip),
  `0785` (high, new: Stage 2 missing `## Touch Set`), `0786` (high, new: whole-tree ratchet collision guard), `0775`
  (high: `intent-coverage` + batch check enforcement), `0779` + `0770` + `0781` + `0443` (already in flight), `0383` +
  `holon-agentic-coder#831` (Stage 5 merged-head CI & bookkeeping churn), `holon-agentic-coder-ref-metadata#271`,
  `holon-agentic-coder#837`, then open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#890`, `0537`, `0759`, `0762`, `0763`, `0636`/`0620`).
- **Examined and in order:** `11/11` flows kept UTC-stamped `todo/flow-*.log`; `COH #142` (`17.3m`), `HAC #615`, and
  `COH #144` (`11.3m`) approved 3/3 in 1 iter with `0` failed and `0` cancelled CI runs; `HAC main` (`82456afc`) `7/7`
  green; `0` reverts; `0` `--skip-review`; `100.0%` return-typed in both targets.

### 2026-12-06T21:19:52Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 5 PRs merged since the `2026-12-06T13:50:04Z` entry: HAC `#613` `f0381695`, `#611`
  `19a515ee`, `#612` `d551403c`, `#614` `d617f4b0` (last merged `HAC #614` `d617f4b0`); coherence `#135` `39d62330`
  (last merged `COH #135` `39d62330`). Also closed: `COH #139` (`CF-0145`); open: `COH #140–#142`, `HAC #609`,
  `HAC #615`. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-06T21-09-56Z.json` vs `todo/ecosystem-baseline-hac.json`), all `11`
  `todo/flow-*.log` files active since `13:43Z`, GitHub PR/commit/workflow-run records (`350` runs across the `5` merged
  PRs + `232` across the `6` open/closed flows), and `coordinator-failures.jsonl` (`146` rows; `CF-0145` new).
- **Headline:** both `main` branches are **green** (`HAC #613` fixed the hardcoded TTL seed in
  `test_calibrate_full_stage5.py`, `7/7` workflows green on `d617f4b0`; `COH` `6/6` green on `39d62330`). `COH #135`
  lifted Coherence return typing `98.8% -> 100.0%` (`865/865`) and cut `sys_exit_calls` `30 -> 13`. `HAC #614` grew
  `test_agent_runner.py` (`894L -> 926L`), regressing `tests.files_over_900` `1 -> 2` (reported to `0780`), and
  populated `tokens_median` (`71,654.5`) from `n=2/531` Antigravity rows (**0782**). `COH #135` exposed a new Stage 4
  bug: `_clear_stale_ci_finding` skipped `18` carried `FIND-CI-*` findings (`len != 1`) and `resolve_carried_first` left
  `"applied"` with `commit_sha=None`, blocking a `3/3 APPROVED + green CI` exit at iter 18 (**0781**, high). `0770`
  (`prettier@3.8.4`) halted `COH #140` (`14.1m`) and `COH #141` (`9.6m`), and `0443` Slice 2 cancelled `26` CI runs
  across `#611` (`9`) and `#609` (`17`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-06T21-09-56Z.md](../docs/ecosystem-audit-report-2026-12-06T21-09-56Z.md). HAC
  mean **8.86** (+0.03): Verification `9.1 -> 9.3` (green `main` `#613` + `base_ci_gate` `#611`, minus `files_over_900`
  `1 -> 2`), Observability `8.0 -> 8.1` (`#614` token usage shipped), Self-improvement `9.3 -> 9.4` (`#612` EV bias
  correction). Coherence mean **9.14** (+0.06): Clean code `8.6 -> 9.2` (`#135` `100.0%` typing, `sys_exit` `30 -> 13`),
  Extensibility `9.1 -> 9.2` (`CommandExit`), Verification `9.3 -> 9.4`, Loop `8.7 -> 8.6` (`#139` closed, `#140`/`#141`
  `0770` halts). At or above 9.5: HAC Self-doc, Security; COH Architecture, Complexity, Self-doc, Resilience, Security.
- **Timing summary (5 merged / 6 other):** S1 med `0.3 / 0.3m`; S2 med `3.5 / 3.3m`; S3 ok med `15.9 / 7.1m` (plus
  `44.5m` / `5.0m` failed S3); S4 approved med `13.4 / 7.7m` (reviewer med `4.2 / 5.7m`, resolver med `2.9 / 3.0m`, `16`
  `full (no reviewable change)` iters); S5 med `3.1 / 3.5m` (`#615` `10.88m > 10m` budget); idle gaps `8,103m` /
  `6,568m`; `53/91` (`58.2%`) merged commits Stage 4/5 bookkeeping/sync; `NOT_MEASURED`: S3 tool/model split, git push
  times, per-reviewer turn breakdown (`0412`).
- **Issues created:** **holon-agentic-coder#1331** (high: multi-CI carried finding clearing + clean-tree `applied` exit
  in Stage 4), **holon-agentic-coder-ref-metadata#271** (normal: `tokens_median` `n/total` coverage & `NOT_MEASURED`
  guard in `ecosystem_audit.py`).
- **Issues extended:** `holon-agentic-coder-ref-metadata#267` (bumped to high; `COH #140`/`#141` halts),
  `holon-agentic-coder#1186` (`26` Stage 4 cancellations), `holon-coherence#189`, `0409`, `0383` (`HAC #615` Stage 5
  `10.88m`), `0403` (`53/91` bookkeeping/sync commits), `0412` (`11/11` logs kept; inner splits still missing).
  _(Do-not-touch active issues `holon-agentic-coder#1330`, `holon-agentic-coder#1329`, `holon-coherence#285`,
  `holon-agentic-coder#1322`, `holon-agentic-coder-ref-metadata#101`, `holon-coherence#294`, `holon-agentic-coder#1244`,
  `holon-coherence#279` observed and reported to coordinator without editing the retired task-file directory.)_
- **Ranked suggestions:** `0779` (high: org quota stop), `0770` (high: `prettier@3.8.4` + `plans/` resolver), `0781`
  (high, new: Stage 4 carried-finding exit), `0443` (high: Slice 2 push batching), `0775` (high: launch-readiness
  script), `0497` + `0409` + `0383` + `0403`, `0780` (include `test_agent_runner.py` `926L`), `0782` (new), `0412`, then
  open aspect issues (`holon-agentic-coder#873`, `holon-agentic-coder#892`, `holon-agentic-coder#890`,
  `holon-agentic-coder#876`, `holon-agentic-coder#1323`, `holon-coherence#290`, `holon-coherence#291`,
  `holon-agentic-coder#887`/`holon-coherence#190`).
- **Examined and in order:** `11/11` flows kept UTC-stamped `todo/flow-*.log`; `HAC #613`, `#614`, `#615`, `COH #142`
  approved in 1 iter with `0` failed CI runs (`#142` `17.3m` total); both `main` branches green; `0` reverts; `0`
  `--skip-review`.

### 2026-12-06T13:50:04Z — Session-Start Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** session start; 4 PRs merged since the `2026-12-05T15:00:21Z` entry: HAC `#608` `1f76813bc`, `#610`
  `aac09d5f9` (last merged `HAC #610` `aac09d5f9`); coherence `#137` `f5be0be`, `#138` `62c5c14` (last merged `COH #138`
  `62c5c14`). Open PRs: `HAC #592`, `#609`, `#611`, `#612`; `COH #135`. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py --ref origin/main` in throwaway detached worktrees
  (`todo/ecosystem-audit-report-2026-12-06T13-42-54Z.json` vs `todo/ecosystem-baseline-hac.json`), the 12
  `todo/flow-*.log` files active since `14:54Z`, GitHub PR/commit/workflow-run records (incl. `2026-12-06` scheduled
  `Test - Unit` and `Test - Stress` failures on `aac09d5f9`), and `coordinator-failures.jsonl` (145 rows;
  `CF-0142..CF-0144` new).
- **Headline:** HAC `main` (`aac09d5f9`) turned **red** on `2026-12-06` scheduled `Test - Unit` (`12:13:46Z`) and
  `Test - Stress` (`12:36:11Z`) via `test_calibrate_full_stage5.py` crossing the 14-day TTL on its hardcoded
  `2026-11-22` timestamp (Issue `holon-agentic-coder#1328`, `in-progress`, untouched). Coherence `main` (`62c5c14`) is
  green and Coherence Self-doc reached **`9.5`** (`why_comments` `30 -> 37`). Two major loop-efficiency defects appeared
  in the `15:22Z–15:37Z` logs: `review_failure.py` misses `QuotaScope.PROVIDER` on `"org's monthly spend limit"`,
  causing container + wrapper `opus -> sonnet -> haiku` step-down waste across 5 flows (**0779**), and `COH #135` burned
  **105.3 min / 17 iterations** on unchanged diffs (`FIND-CI-001..017`) due to the Prettier version mismatch (`0770`,
  `0497`, `0409`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-06T13-42-54Z.md](../docs/ecosystem-audit-report-2026-12-06T13-42-54Z.md). HAC
  mean **8.83** (-0.04): Complexity `9.2 -> 9.3` (`#610`, `noqa` `25 -> 24`), Verification `9.4 -> 9.1` (red `main`
  - `tests.files_over_900` regressed `0 -> 1` on `test_url_credential_redaction.py` `911L`, **0780**), Resilience
    `9.5 -> 9.3` (**0779**), Loop `7.2 -> 7.1` (`#608` Stage 5 `10.97m` > 10m budget, quota step-down retries).
    Coherence mean **9.08** (-0.02): Self-doc `9.4 -> 9.5` (`#137`, `#138`), Loop `9.0 -> 8.7` (`#135` 17-iter loop). At
    or above 9.5: HAC Self-doc, Security; coherence Architecture, Complexity, Self-doc (new), Resilience, Security.
- **Issues created:** **holon-agentic-coder#1329** (high: `review_failure.py` uses `classify_quota_scope` for
  `account_wide`, stop `run_holon_flow.py` step-down on provider cap), **0780** (normal: split
  `test_url_credential_redaction.py` `<800L` and enforce `900L` ceiling on `tests/**/*.py`).
- **Issues extended:** `holon-coherence#189` (`COH #135` 17-iter `105.3m` `FIND-CI-001..017` loop),
  `holon-agentic-coder#835` (`#135` 16 full re-reviews with no reviewable change), `0383` (`HAC #608` Stage 5 `10.97m` >
  10m budget), `0403` (`18/45` merged commits and `20/26` `#135` commits bookkeeping/sync), `0412` (`12/12` logs kept;
  inner Stage 4/Stage 3 splits still missing).
- **Ranked suggestions:** `0778` (restore green HAC `main`), `0779` (high, new: provider-wide quota stop), `0775` (high:
  launch-readiness + `CF-0142..0144` image/overlap checks), `0770` + `0497` + `0409` (stop `#135`-style
  Prettier/no-change loops), `0780` (new: restore `tests.files_over_900 == 0`), `0383` + `0403` (Stage 5 & bookkeeping
  churn), `holon-agentic-coder#837`, then open aspect issues `holon-agentic-coder#873`, `holon-agentic-coder#892`,
  `holon-agentic-coder#890`, `holon-agentic-coder-ref-metadata#101`, `holon-coherence#285`, `holon-coherence#279`,
  `holon-coherence#294`, `holon-agentic-coder#1323`, `holon-agentic-coder#891`, `holon-coherence#290`, `0763`,
  `0636`/`0620`.
- **Examined and in order:** `12/12` flows retained UTC-stamped `todo/flow-*.log` files; `HAC #610`, `COH #137`,
  `COH #138` each passed Stage 4 in 1 review iteration with 0 failed and 0 cancelled CI runs; `0` reverts; `0`
  `--skip-review`; `tests/test_knowledge.py` uses relative `time.gmtime()` for TTL tests.

### 2026-12-05T15:00:21Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 15 PRs since the `2026-12-05T12:40:21Z` entry: HAC #599-#607 (last merged `HAC #607`
  `a1223b390`); coherence #130-#134, #136 (last merged `COH #136` `50f52d0`; #135 still open). The next count of five
  starts here.
- **Evidence weighed:** `ecosystem_audit.py` in throwaway detached `origin/main` worktrees (JSON
  `todo/ecosystem-audit-report-2026-12-05T14-54-27Z-hac.json` vs `todo/ecosystem-baseline-hac.json`,
  `todo/ecosystem-audit-report-2026-12-05T14-54-27Z-coh.json`), the 15 flow logs of the merged PRs, PR commits and
  workflow runs, `batch-readiness.jsonl`, the coherence post-merge transcript, `coordinator-failures.jsonl` (142 rows;
  CF-0130..CF-0141 new).
- **Headline:** both `main` branches green; 0 failed CI runs across 15 PRs; coherence 6/6 first-pass approvals. Held-out
  pass@1 measured in both repos (HAC 40/49 after #606 added open-defect tasks; coherence 30/35, new). The remaining
  waste is pre-launch coordination: 8 of 9 new CF rows are mechanically checkable (0775).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md](../docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md).
  Coherence mean **9.10** (+0.17): Architecture 9.3 -> 9.5 (#134), Complexity 9.3 -> 9.5 (#131), Self-doc 9.0 -> 9.4
  (#133, #136), Self-improvement 8.6 -> 9.1 (#132), Loop 8.5 -> 9.0, Modularity 8.9 -> 9.0, Extensibility 8.9 -> 9.1,
  Observability 7.8 -> 7.7. HAC mean **8.87** (+0.03): Loop 6.8 -> 7.2, Self-improvement 9.2 -> 9.3 (#606), Modularity
  8.5 -> 8.4, Observability 8.1 -> 8.0. At or above 9.5: HAC Self-doc, Resilience, Security; coherence Architecture,
  Complexity, Resilience, Security.
- **Issues created:** **holon-agentic-coder-ref-metadata#269** (`main_ci_check` batch warning false positive on a green
  subset; unnamed #606 gap), **0775** (high: launch-readiness script for CF-0133..CF-0141), **0776** (coherence
  shallow-wrapper ratchet, 53 -> 60).
- **Issues extended:** holon-agentic-coder#835 (#603, #606 full re-reviews after all-rejected resolver passes),
  holon-agentic-coder#883 (churn counter prints 0), 0403 (22 of 37 heads bookkeeping-only), 0762 and 0763 (the 5 failing
  coherence held-out tasks).
- **Ranked suggestions:** 0775, 0409, 0403, 0774, 0762 + 0763, 0770 (#135 Prettier loop), 0776, then the open aspect
  issues holon-agentic-coder#873, holon-agentic-coder#892, holon-agentic-coder#890,
  holon-agentic-coder-ref-metadata#101, holon-coherence#285, holon-coherence#279, holon-agentic-coder#891,
  holon-agentic-coder#1323, holon-agentic-coder-ref-metadata#102; holon-agentic-coder#887 / holon-coherence#190 need
  `HOLON_LEDGER_BOT_TOKEN`.
- **Examined and in order:** the coherence prune's removal of HAC intent files 0697/0702/0715/0717 at 14:51:31Z was
  correct (issues set `completed` on disk at 14:48:55Z-14:48:57Z, PRs merged by 14:40:37Z); resumes re-adopted plans in
  0.2-0.3 min; scoped re-reviews approved in one pass on #599, #604, #606; 0 reverts; every flow kept a log; no
  `--skip-review`.

### 2026-12-05T12:40:21Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 7 PRs since the `2026-12-05T11:53:27Z` entry: coherence `#125` `cff1cd0`, `#126` `b41971a`,
  `#127` `2695b18`, `#128` `b04a929`, `#129` `5b3e6ef` (last merged `COH #129` `5b3e6ef`); HAC `#597` `268a5962e`,
  `#598` `d2c8d6a52` (last merged `HAC #598` `d2c8d6a52`). The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py` in throwaway detached `origin/main` worktrees (JSON
  `todo/ecosystem-audit-report-2026-12-05T12-35-30Z-hac.json` vs `todo/ecosystem-baseline-hac.json`,
  `todo/ecosystem-audit-report-2026-12-05T12-35-30Z-coh.json`), the 7 flow logs of the merged PRs, PR and `main`
  workflow runs, `batch-readiness.jsonl`, the coherence git config, `coordinator-failures.jsonl` (129 rows; CF-0128,
  CF-0129 new).
- **Headline:** both `main` branches green (HAC `d2c8d6a52`: all workflows passed, one Stress run still running at audit
  time). Coherence +0.12 with Resilience and Security now at 9.5. The largest waste was HAC #597: 4 full review
  iterations (47.5 min, 4 CI runs) on a base canary failure the resolver could not fix in scope, then a halt. The
  coherence `pull --ff-only` failure is the shared `FETCH_HEAD` race (0595), not a config bug: the config has one
  `branch.main.merge`.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-05T12-35-30Z.md](../docs/ecosystem-audit-report-2026-12-05T12-35-30Z.md).
  Coherence mean **8.93** (+0.12): Resilience 9.1 -> 9.5 (#129), Security 9.3 -> 9.5 (#126), Complexity 8.9 -> 9.3
  (#128), Verification 8.9 -> 9.3 (#127), Modularity 8.7 -> 8.9 (#125), Self-doc 8.9 -> 9.0, Observability 7.9 -> 7.8,
  Loop 8.6 -> 8.5. HAC mean **8.84** (+0.05): Verification 9.2 -> 9.4 (green `main`), Loop 6.4 -> 6.8 (0740 gate, #598
  first-pass); code unchanged. At or above 9.5: HAC Self-doc, Resilience, Security; coherence Resilience, Security.
- **Issues created:** **holon-coherence#288** (high: coherence per-scope self-doc test forbids `# why:`),
  **holon-coherence#289** (coherence root `__init__` eager imports, hub 136), **0759** (flake rate and patch-to-verdict
  latency, both repos), **0760** (high: the retired task-file checker validates acceptance layout at commit;
  `stamp.py note`; CF-0128/CF-0129).
- **Issues extended:** holon-coherence#189 (#597 recurrence), holon-agentic-coder#835 (#129),
  holon-agentic-coder-ref-metadata#231 (coherence recurrence; five skills), holon-agentic-coder#887 and
  holon-coherence#190 (pending 780 / 204), 0719 (`ci_timing_gate.py` 486), 0741 (nesting 5), 0412 (spurious pre-flight
  step).
- **Ranked suggestions:** holon-coherence#189 + holon-agentic-coder#1322, holon-agentic-coder-ref-metadata#263,
  holon-coherence#288, holon-agentic-coder#1310, holon-agentic-coder-ref-metadata#231, holon-agentic-coder#1323,
  holon-coherence#289, holon-agentic-coder#835, then the open aspect issues holon-agentic-coder#892,
  holon-agentic-coder-ref-metadata#101, 0743, 0719, 0745, 0748; 0636 / 0620 need the maintainer to set
  `HOLON_LEDGER_BOT_TOKEN`.
- **Examined and in order:** batch readiness verdict recorded for the #126-#129 sweep and `main` stayed green; 0
  launches on red `main` after 0740; 0 reverts; every flow kept a log; no `--skip-review`; coherence CLI already uses
  per-command handler registration.

### 2026-12-05T11:53:27Z — Fifth-Merge Audit (`holon-coherence`; HAC unchanged)

- **Trigger:** fifth merge; 8 coherence PRs since the `2026-12-05T10:03:30Z` entry: `#117` `f7dff01`, `#118` `a58dc6d`,
  `#119` `609bd03`, `#120` `eb322c1`, `#121` `51e7096`, `#122` `d8295c2`, `#123` `f8e80b4`, `#124` `55c0576` (last
  merged `COH #124` `55c0576`). No HAC merge (last merged `HAC #596` `9935ff189`); HAC `main` still red pending #597
  (issue holon-agentic-coder#1317, not touched). The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py` in throwaway detached `origin/main` worktrees (JSON
  `todo/ecosystem-audit-report-2026-12-05T11-47-50Z-hac.json` vs `todo/ecosystem-baseline-hac.json`,
  `todo/ecosystem-audit-report-2026-12-05T11-47-50Z-coh.json`; unimported count fixed by 0738), 9 `todo/flow-coh-*.log`
  and 8 HAC flow logs active since 10:03Z, coherence `main` CI per sweep head, `coordinator-failures.jsonl` (128 rows,
  `intent-scope` 43, repeat rate 91.4%; CF-0116..CF-0127 new since the last entry).
- **Headline:** coherence green and cheap (8/8 first-pass approvals with 0 findings, median Stage 4 3.5 min); HAC lost
  255.6 min of executor and planner time when five flows were launched or resumed on red `main`, each patched the red
  test out of scope and parked on overlap with #597 (CF-0121..CF-0127). #124 was merged 14 s into Stage 5, so its
  calibration was refused and never published.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md).
  Coherence mean **8.81** (+0.23): Loop 7.6 -> 8.6, Modularity 8.4 -> 8.7 (>400 5 -> 3), Extensibility 8.5 -> 8.9
  (#123), Verification 8.6 -> 8.9 (green,
  > 900L 0), Architecture 9.1 -> 9.3, Clean code 8.4 -> 8.6 (#121), Resilience 8.9 -> 9.1. HAC mean **8.79** (-0.03):
  > code unchanged at `9935ff189`; Verification 9.3 -> 9.2, Loop 6.6 -> 6.4. At or above 9.5: HAC Self-doc, Resilience,
  > Security; coherence none (Architecture and Security 0.2 short).
- **Issues created:** **holon-agentic-coder-ref-metadata#256** (high: flow pre-flight refuses launch or resume on red
  target `main`), **holon-coherence#283** (coherence CC 16 / nesting 7), **0742** (high: coherence proxy container
  hardening), **0743** (coherence typing and `sys.exit`), **0744** (coherence 13 broad excepts), **0745** (coherence
  held-out benchmark), **0746** (HAC 17 modules >350L), **0747** (HAC four CC 19 functions, 25 noqa), **0748** (Claude
  runner tokens null), **0749** (low: batch readiness verdict not recorded).
- **Issues extended:** holon-agentic-coder-ref-metadata#100 (236 min red-`main` executor waste),
  holon-agentic-coder#1308 (6/8 coherence flows), holon-agentic-coder-ref-metadata#240 (CF-0118 repeat),
  holon-coherence#192 (5 stale overrides), 0709 (hotspot resolved, candidate to close), 0716 (#124 merged mid-Stage 5).
  Not edited because the post-merge subagent is updating them: 0719, 0706, 0527, 0530.
- **Ranked suggestions:** 0740 + 0735, 0742, 0716, 0746, 0741 / 0747, 0743 / 0744, 0745 / 0748, 0648, 0637 / 0719,
  0705, 0749.
- **Examined and in order:** 0 reverts in both repos; coherence `main` green from #117 and on every completed job of the
  #119–#124 sweep; every flow kept a log; no `--skip-review` use; touch-set precision/recall 0.991 / 0.989 in coherence.

### 2026-12-05T10:03:30Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 30 target PRs since the `2026-12-04T05:26:20Z` entry, merged in one sweep 2026-12-05T09:53Z
  to 10:00Z (coherence #108–#110 earlier, 2026-12-04T05:43Z): HAC `#568`, `#571`, `#577`–`#591`, `#593`–`#596` (last
  merged `HAC #596` `9935ff189`); coherence `#108`–`#116` (last merged `COH #116` `ad42272`). Scope frozen at those
  heads. The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py` in throwaway detached `origin/main` worktrees (JSON
  `todo/ecosystem-audit-report-2026-12-05T10-01-22Z-hac.json` vs `todo/ecosystem-baseline-hac.json`,
  `todo/ecosystem-audit-report-2026-12-05T09-55-08Z-coh.json`), 27 `todo/flow-*.log` (every flow kept a log), PR
  create/merge times, 136 coherence PR workflow runs and the push-to-`main` runs after the sweep,
  `coordinator-failures.jsonl` (116 rows, `intent-scope` 40, repeat rate 90.5%).
- **Headline:** the sweep turned **both `main` branches red**. Coherence `Test - Unit` from `5f19bae` (#115): #111 moved
  a silent pass into new `host_addresses.py` while #115 pinned the ratchet allowance to `host_local.py`. HAC
  `Test - Integration` from `1808a58` (#581): #579 deleted `flow/lazy_exports_review.py` while #581 added a test that
  imports it. All PRs were green on their own base; median wait for the human merge 26.7 h. Reported to the coordinator
  at once; fix flows were launched on 0724 and 0727.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-05T10-01-22Z.md](../docs/ecosystem-audit-report-2026-12-05T10-01-22Z.md). HAC
  mean **8.82** (+0.14): Self-doc 9.4 -> 9.8 (docstrings 286 -> 9), Resilience 9.4 -> 9.5 (#582, #583), Security 9.3 ->
  9.5 (#589), Architecture 8.5 -> 8.8 (SCCs 3 -> 1), Modularity 8.2 -> 8.5 (>900L 2 -> 0), Clean code 8.4 -> 8.7,
  Verification 9.7 -> 9.3 (red `main`), Loop 6.6 (=). Coherence mean **8.58** (+0.35): Complexity 8.0 -> 8.9 (CC 24 ->
  16), Security 8.7 -> 9.3 (0 unpinned actions), Resilience 8.4 -> 8.9, Architecture 8.7 -> 9.1 (0 SCC), Loop 7.0 ->
  7.6, Verification 8.8 -> 8.6 (red `main`). Latch: 11 improved, 4 unchanged, 1 regressed (`pending_fragment_files`
  774). Held-out pass@1 0.952 (40/42), no longer saturated.
- **Timing (HAC 21 / COH 6 flows):** Stage 3 median 19.3 / 8.4 min; Stage 4 median 27.7 / 6.4 min (longest 95.0 / 20.6);
  49 / 8 review iterations, 7/21 and 4/6 first-pass; 11 HAC iterations on an unchanged head; 60.1 min of HAC executions
  discarded for touch-set breaches (#580, #581, #596) plus one 94.1 min Stage 4 halt (#568 resolver flake); calibration
  of #573 needed its own PR #578. NOT_MEASURED: per-reviewer and resolver turns vs CI, halt-to-resume idle (0412).
- **Issues created:** **holon-coherence#280** (critical: coherence `main` red, silent-pass ratchet; body written by the
  fix flow's driver), **0725** (high: batch-merged PRs green on their own base break `main` through path-keyed guards;
  combined pre-merge check), **0726** (high: `post-pr-merge` verifies `main` CI and bisects a sweep), **0727**
  (critical: HAC `main` red, `lazy_exports_review` import).
- **Issues extended:** holon-agentic-coder#839 (60 min discarded executions), holon-agentic-coder#835 (11 no-head
  re-reviews), holon-agentic-coder#1310 (#578 calibration PR), holon-agentic-coder#1307 (#568 94 min halt), 0537 and
  0637 (splits leave stale overrides: `loop.py` 164/950, `evaluation.py` 36/644), 0636 (pending 774 / 165), 0648
  (intent-scope repeat, high).
- **Ranked suggestions:** 0724/0727 (restore green `main`), 0725, 0726, 0414/0648, 0409, 0704, 0716, 0537/0637, 0636,
  then open quality issues holon-coherence#274 (5 unittest left), holon-coherence#253 (2 unimported coherence packages),
  holon-coherence#277, holon-coherence#275, holon-agentic-coder#890, 0714.
- **Examined and in order:** 0 reverts in both repos; coherence 0 failed CI runs on 136 PR runs; HAC held-out benchmark
  now discriminates (40/42); all 27 flows kept a wrapper log; no `--skip-review` use.

### 2026-12-04T05:26:20Z — Fifth-Merge Audit (`holon-agentic-coder` + `holon-coherence`)

- **Trigger:** fifth merge; 10 target PRs since the `2026-12-04T02:54:32Z` entry: HAC `#566` `b058d067f`, `#569`
  `94dee40a8`, `#570` `26c43928a`, `#572` `8d7073b41`, `#573` `d8afb5aa3`, `#574` `3d29f5509`, `#575` `2f8ed67c0`,
  `#576` `6e62edc5e` (last merged `HAC #576`); coherence `#106` `c0d7d04`, `#107` `74d5864` (last merged `COH #107`).
  The next count of five starts here.
- **Evidence weighed:** `ecosystem_audit.py` in throwaway detached `origin/main` worktrees of both targets (JSON
  `todo/ecosystem-audit-report-2026-12-04T05-24-59Z-hac.json` / `-coh.json`, HAC vs `todo/ecosystem-baseline-hac.json`),
  9 `todo/flow-*.log` (no log for #566), PR commit times and 468 GitHub workflow runs, `coordinator-failures.jsonl`
  (CF-0105..CF-0107 new).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md](../docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md). HAC
  12-aspect mean **8.68** (+0.01): Clean Code 7.9 -> 8.4 (mypy CI gate #572), Extensibility 8.3 -> 8.4, Security 9.2 ->
  9.3 (#574), Observability 7.9 -> 8.0, Self-improvement 8.9 -> 9.1 (held-out pass@1 measured, 8/8), Resilience 9.6 ->
  9.4 (4 quota step-down halts, 3 driverless idles), Loop efficiency 7.2 -> 6.6 (median flow wall 45 -> ~114m, 21.2%
  cancelled runs, 5/8 PRs needed review fixes). Coherence mean **8.23** (+0.03): Verification 8.6 -> 8.8 (#107), Loop
  6.8 -> 7.0, Security 8.8 -> 8.7 (29 unpinned actions). Only HAC Verification (9.7) is at or above 9.5. Latch: 11
  improved, 4 unchanged, 1 regressed (`pending_fragment_files` 714).
- **Issues created:** **holon-coherence#276** (high: coherence max CC 24 is `normalize_anthropic_request`, not
  evaluation.py which holon-coherence#275 targets), **0710** (flow log doubles every line after a wrapper resume),
  **0711** (coherence tests >900L), **0712** (coherence silent/broad excepts), **0713** (HAC 260 shallow wrappers),
  **0714** (HAC EV error median 13.4), **0715** (held-out benchmark saturated at 8/8, absent for coherence).
- **Issues extended:** holon-agentic-coder#886 (~6h driverless idle across coh #106/#107 and HAC #569),
  holon-agentic-coder#1306 (#570 post-calibration Nit cost 12m and 27 cancelled runs), 0413 (5/8 first-pass review
  defects), 0443 (89/420 cancelled), 0636 (714 pending), 0648 (intent-scope repeats CF-0106, CF-0107 and unlogged #573
  halt — high), 0669 (29 unpinned), 0478 (review iteration 1 median 27m, max 52m). Not edited because another session
  holds uncommitted edits: 0697 (4 flows halted at 03:10-03:12Z on the argon step-down) and 0707.
- **Ranked suggestions:** 0697/0640, 0630, 0443/0478/0703/0413, 0709+0707, 0531/0543/0152/0684/0537/0713,
  0636/0620/0682/0710, 0669/0532, 0706/0711/0712/0527/0530, 0714/0715, 0153/0608/0533/0223/0534.
- **Examined and in order:** 0 reverts in both repos; coherence #106/#107 took 1 review iteration each with 0 CI
  failures and 0 cancelled runs; #575 and #576 took 1 review iteration each.

### 2026-12-04T02:54:32Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge + post-merge `/ecosystem-audit` (`21` target PRs merged in `holon-agentic-coder` since the
  `2026-12-03T23:08:37Z` entry / `063d0f67dc`: `#542` `274ce1970`, `#546` `1bde66292`, `#547` `808f05121`, `#549`
  `05d050fad`, `#550` `b7995ecaa`, `#551` `ac6b64a6d`, `#552` `3e35e9d60`, `#553` `8ffa6e624`, `#554` `5b55d367a`,
  `#555` `5574ad58d`, `#556` `06c56380c`, `#557` `34d044d47`, `#558` `70c0647ba`, `#559` `c40b9e7cf`, `#560`
  `54d18c1e3`, `#561` `7cd3350e9`, `#562` `2992aea1a`, `#563` `6acefd660`, `#564` `602040651`, `#565` `9c134ece1`,
  `#567` `693f81789`; last merged `HAC #567`, `COH #105` / `COH #104` unchanged at `28507d433` on `origin/main`). The
  next count of five starts here.
- **Evidence weighed:** `todo/ecosystem-audit-report-2026-12-04T02-43-59Z.json` (and
  `todo/ecosystem-audit-latest-hac.json`, `holon-agentic-coder@693f817890` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a` and prior `063d0f67dc`), `measure_agent_loop.py` inside throwaway detached worktree, GitHub PR / commit /
  check-run / workflow-run / review API records (`#542`, `#546`, `#547`, `#549`–`#565`, `#567`),
  `todo/flow-0176-b24.log`..`b26.log`, `scripts/ci_bookkeeping_chain.py`,
  `apps/sandbox-executor/src/sandbox_executor/flow/github/ci.py`, `apps/sandbox-executor/tests/loopback_http.py`,
  `.agents/invariants.yml`, `.agents/scripts/staged_validation.py`, `tests/test_invariant_registry.py`, and
  `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0104`).
- **Coordinator ledger check (`CF-0001`..`CF-0104`, 105 rows incl. legacy `CF-0028` duplicate, `89.5%` repeat rate):**
  `0` new rows added since `CF-0104`. Operational repeat observed: `PR #563` (`hac-pytest-migrate-unittest-b25`) hit the
  `90s` Stage 3 stall timeout (`E-1796342283` failed at `00:01:45Z` after `4.5m`) and required manual resume at
  `00:02:48Z` (`+1.05m` idle) with `HOLON_TURN_STALL_SECONDS=600` (extended Issue **`holon-agentic-coder#1162`**).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-04T02-53-39Z.md](../docs/ecosystem-audit-report-2026-12-04T02-53-39Z.md) created
  for `holon-agentic-coder@693f817890`: **`8.7 / 10`** (raw 12-aspect mean **`8.51 -> 8.67`**, `+0.16`; `8.8` on
  10-aspect prior basis): Aspect 2 Modularity `7.9 -> 8.2` (`files_over_350` **`19 -> 18`**, `files_over_900`
  **`3 -> 2`** via `#567` `env_registry`), Aspect 3 Complexity `8.8 -> 9.2` (**`max_cc` `23 -> 19`**, **`0` functions
  `CC >= 20`** via `#547` + `#552`), Aspect 6 `8.2 -> 8.3`, Aspect 7 Verification `9.4 -> 9.7` (**above `9.5+` bar**,
  `unittest` **`33 -> 1`**, `tests.files_over_900` **`2 -> 0`**), Aspect 8 Resilience `9.4 -> 9.6` (**above `9.5+`
  bar**, `silent_except_pass` **`2 -> 0`** via `#550`), Aspect 9 `9.1 -> 9.2`, Aspect 11 `8.8 -> 8.9` (`ev_err_med`
  `13.94 -> 13.415`), and Aspect 12 `6.8 -> 7.2` (`duration_seconds_median` `1019.2s -> 933.45s`, flow wall
  `106.4m -> 45.4m`, cancelled `11.9% -> 8.0%`, `make.yml` macOS gated via `#554`). Baseline latch remains **11
  improved, 4 unchanged, 1 regressed** (`pending_fragment_files` `627 -> 690`).
- **Issues created:** **`holon-agentic-coder#1298`** (high: walk past coalesced missing-run intermediate bookkeeping
  commits in `ci_bookkeeping_chain.py` under `walk_cancelled=True` — `5` PRs `#560`/`#562`/`#563`/`#565`/`#567` spent
  **`84.42m`** on full `18/18` Stage 5 CI after `<35s` double pushes omitted `chore(review)` workflow runs), **`0694`**
  (high: prevent Stage 4 `_wait_for_ci_registration` / `ci_policy` from accepting CodeQL-only `total=3`
  `all_passed=True` when core `unit`/`hygiene`/`build` checks have not registered yet, as seen on `#567`), **`0695`**
  (high: update `.agents/invariants.yml` `intent-scope-lists-files-only` after Issue `holon-agentic-coder#1232` closed —
  `tests/test_invariant_registry.py` currently fails `2/25` — and run `invariant_registry` checks inside
  `staged_validation.py` + `post-pr-merge`).
- **Issues extended:** **`holon-agentic-coder#1007`** (`tests.unittest_imports` `33 -> 1`; remaining
  `loopback_http.py:22` `serve_on_loopback` has zero callers), **`0384`** (`PR #563` `90s` Stage 3 stall timeout),
  **`0412`** (`3/21` `todo/flow-*.log` kept, `18/21` missing; `duration_seconds_median` `933.45s`), **`0443`**
  (`60/81 = 74.1%` bk/sync heads, `100/1,248 = 8.0%` cancelled, `+28–32s` S4->5 double pushes + coalesced missing runs),
  **`0537`** (`5` stale overrides after `env_registry` `32/931L`), **`0636`** (`pending_fragment_files` `627 -> 690` /
  `8,335` rows, `+267` vs base), **`0687`** (`6` PRs `#542` 2x, `#546`, `#547`, `#549`–`#551` ran `sync: merge target`
  at S4/5 exit; `0` post-S5 merges).

#### 1. Per-step timing table (`21` HAC flows `#542`, `#546`, `#547`, `#549`–`#565`, `#567`)

| Step                                                          | Count |   Median (min) |  Longest (min) | Class                                                                                    |
| :------------------------------------------------------------ | ----: | -------------: | -------------: | :--------------------------------------------------------------------------------------- |
| Pre-flight (wrapper startup before `Pipeline run initiated`)  |     0 | `not measured` | `not measured` | `not measured` (`3/21` logs carry no pre-flight UTC timestamps; `0412`)                  |
| Stage 1 intent turn                                           |     3 |           0.40 |           0.40 | working (`#562` `0.3m`, `#563` `0.4m`, `#564` `0.4m`; `18/21` unlogged `not measured`)   |
| Stage 2 plan stage (intent commit -> plan commit)             |    21 |           3.15 |           5.17 | working (`#542` longest; range `2.48–5.17m`)                                             |
| Stage 3 admission & sync (plan -> first S3 step commit)       |    21 |           1.82 |           4.57 | working (`#563` `4.57m` incl. partial-fail turn; range `1.30–4.57m`)                     |
| Stage 3 executor LLM turn (first S3 step -> last S3 step)     |    21 |           7.85 |          15.00 | working (`#558` `15.00m`; `#563` includes `1.05m` `90s`-stall stop/resume idle)          |
| Stage 3 executor pre-push (last S3 step -> `execute` commit)  |    21 |           4.48 |           8.20 | working (`#542` `8.20m`; range `4.17–8.20m`)                                             |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)  |    21 |           0.95 |           4.25 | unsplit/`not measured` (`#563` `4.25m`, `#564` `2.73m`; `19/21` `0.53–1.83m`)            |
| Stage 4 CI registration wait (PR open -> Exec CI first start) |    21 |           0.10 |           0.27 | waiting on CI (`#567` CodeQL registered in `0.10m` while `unit` lagged `>25m`)           |
| Stage 4 Exec CI span (PR open CI start -> end)                |    21 |           9.77 |          38.02 | waiting on CI (`#546` `38.02m`, `#547` `35.45m`, `#549` `27.85m`; range `2.47–38.02m`)   |
| Stage 4 total (`PR open` -> last S4 review/fix commit)        |    21 |          13.80 |         118.52 | work + CI (`#542` `118.5m` 5c/FIND-CI-001..003; `#546` `38.6m`, `#547` `36.1m`)          |
| Stage 5 calibration work (S4 exit -> contiguous `chore(cal)`) |    21 |           0.52 |          27.25 | working + S4->5 sync CI (`#551` `27.2m`, `#546` `24.8m`, `#542` `14.2m`; `15/21` ~0.5m)  |
| Stage 5 final-head CI reg wait (final commit -> CI start)     |    21 |           0.25 |           1.70 | waiting on CI (`#564` `1.70m`, `#563` `0.43m`, `#567` `0.42m` CodeQL / `15.0m` `unit`)   |
| Stage 5 final-head CI wait (`chore(calibration)` span)        |    21 |           2.05 |          28.97 | waiting on CI (`16/21` `1.40–3.68m`; `#560`/`#562`–`#565`/`#567` `11.68–28.97m`, `0693`) |
| Final CI end -> Merge (human wait)                            |    21 |         148.22 |         190.65 | waiting on a human (batch merges `02:21Z–02:26Z`; `#550` `190.65m`, `#567` `58.97m`)     |
| Total wall excl. human merge wait (`intent` -> final CI end)  |    21 |          45.37 |         164.60 | `28.28m` (`#554`) to `164.60m` (`#542`; `#546` `83.6m`, `#547` `67.4m`, `#560` `62.6m`)  |

**Not measured (`0412`, `0680`, `0682`, `0683`):** `18/21` (`85.7%`) flows left no `todo/flow-*.log` on disk;
pre-flight, Stage 1 turn (`18/21`), `execute -> PR open` inner split, per-reviewer latencies, resolver inner splits
(`#560`), and container `ci_wait` vs LLM time remain `NOT_MEASURED`; `tokens` stays `null` (`0682`),
`tool_call_failure_rate` awaits `0680` AC 2, and `held_out_pass_at_1` stays `NOT_MEASURED` (`0683`).

#### 2. Per-flow CI heads, cancellations, and churn (`21` PRs `#542`, `#546`, `#547`, `#549`–`#565`, `#567`)

| PR (slug, model=Neon)                  | CI heads / bk-sync | Checks / canc (`mac`) | Fail | Rev (`c+f`) | `cal / sync` | Wall (excl. merge) | Observations                                                   |
| :------------------------------------- | :----------------: | :-------------------: | :--: | :---------: | :----------: | -----------------: | :------------------------------------------------------------- |
| `HAC #542` (`hac-pytest-migrate-unit`) |      `9 / 9`       |    `144 / 18 (8)`     | `0`  |   `5c+0f`   |   `2 / 2`    |           `164.6m` | `FIND-CI-001..003` (`48.1m` CI + `33.6m` + `13.4m` 2nd sync)   |
| `HAC #546` (`hac-walk-inprog-prematr`) |      `5 / 4`       |     `73 / 10 (2)`     | `0`  |   `2c+0f`   |   `2 / 1`    |            `83.6m` | `0443` S4->5 triple push (`24.0m` carry-over CI after `sync`)  |
| `HAC #547` (`hac-decompose-ledger-sy`) |      `5 / 4`       |     `73 / 9 (2)`      | `0`  |   `2c+0f`   |   `2 / 1`    |            `67.4m` | `0443` S4->5 triple push (`12.5m` carry-over CI after `sync`)  |
| `HAC #549` (`hac-pytest-migrate-unit`) |      `5 / 4`       |     `75 / 7 (3)`      | `0`  |   `2c+0f`   |   `2 / 1`    |            `61.4m` | `0443` S4->5 triple push (`10.4m` carry-over CI after `sync`)  |
| `HAC #550` (`hac-zero-silent-except-`) |      `5 / 4`       |     `72 / 10 (2)`     | `0`  |   `2c+0f`   |   `2 / 1`    |            `45.2m` | `0443` S4->5 triple push (`9.1m` carry-over CI after `sync`)   |
| `HAC #551` (`hac-stub-test-preflight`) |      `5 / 4`       |     `72 / 11 (2)`     | `0`  |   `2c+0f`   |   `2 / 1`    |            `61.6m` | `0443` S4->5 triple push (`26.5m` carry-over CI after `sync`)  |
| `HAC #552` (`hac-decompose-children-`) |      `3 / 2`       |     `54 / 4 (2)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `39.3m` | Clean `1+0` review; `1.78m` `finalCI`; `children.py` `CC<=6`   |
| `HAC #553` (`hac-split-test-planner`)  |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `36.9m` | Clean `1+0` review; `1.57m` `finalCI`; split `test_planner.py` |
| `HAC #554` (`hac-make-yml-macos-rele`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `28.3m` | Clean `1+0` review; `1.48m` `finalCI`; fastest in batch        |
| `HAC #555` (`hac-split-test-turns`)    |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `29.6m` | Clean `1+0` review; `2.13m` `finalCI`; `tests >900L -> 0`      |
| `HAC #556` (`hac-antigravity-omit-ef`) |      `3 / 2`       |     `54 / 2 (1)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `28.5m` | Clean `1+0` review; `1.65m` `finalCI`; `--effort` cap check    |
| `HAC #557` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `53 / 10 (3)`     | `0`  |   `1c+0f`   |   `2 / 0`    |            `35.9m` | Clean `1+0` review; `3.68m` `finalCI`                          |
| `HAC #558` (`hac-inloop-clear-stale-`) |      `3 / 2`       |     `54 / 2 (1)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `34.6m` | Clean `1+0` review; `1.42m` `finalCI`; `FIND-CI` in-loop clear |
| `HAC #559` (`hac-no-init-logic-cli-e`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `34.0m` | Clean `1+0` review; `2.12m` `finalCI`; `test_no_init_logic.py` |
| `HAC #560` (`hac-pytest-migrate-unit`) |      `5 / 3`       |     `60 / 0 (0)`      | `2`  |   `2c+1f`   |   `2 / 0`    |            `62.6m` | `FIND-CI-001` (`unit`/`Workspace` fail) + `11.68m` S5 (`0693`) |
| `HAC #561` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `35.4m` | Clean `1+0` review; `2.72m` `finalCI`                          |
| `HAC #562` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `39 / 0 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `52.9m` | `chore(review)` got 3 CodeQL only -> `12.70m` S5 (`0693`)      |
| `HAC #563` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `39 / 0 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `53.3m` | S3 `90s` stall (`0384`) + `chore(review)` 3 CodeQL -> `14.40m` |
| `HAC #564` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `53 / 12 (3)`     | `0`  |   `1c+0f`   |   `2 / 0`    |            `51.2m` | Pre-`#546` `chore(review)` cancelled (`12`) -> `17.30m` S5     |
| `HAC #565` (`hac-stage1-refuse-dir-s`) |      `3 / 2`       |     `39 / 0 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `45.4m` | `chore(review)` got 3 CodeQL only -> `16.67m` S5 (`0693`)      |
| `HAC #567` (`hac-split-env-registry`)  |      `3 / 2`       |     `24 / 0 (0)`      | `0`  |   `1c+0f`   |   `2 / 0`    |            `58.7m` | CodeQL-only S4 (`0694`) + `28.97m` S5 (`0693`)                 |

- **Totals across the 21 flows:** `60/81` (`74.1%`) CI-tested heads were bookkeeping/sync commits, `100/1,248` (`8.0%`,
  down from `11.9%`) check-runs were cancelled (`29` on `macos-latest`), `2/1,248` failed (`#560` iter 1), and **`20/21`
  (`95.2%`) PRs had zero code defects** (`21/21` `3/3 APPROVED` on every reviewer pass).

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10` & harness stability)

1. **`holon-agentic-coder-ref-metadata#245`** (high, **new**): Update `.agents/invariants.yml`
   (`intent-scope-lists-files-only`, Issue `holon-agentic-coder#1232` closed) so `tests/test_invariant_registry.py`
   passes (`25/25`) and wire `invariant_registry` checks into `staged_validation.py` and `post_pr_merge/SKILL.md`.
2. **`0443` Slice 2** (high, extended) & **`0693`** (high, **new**): Batch Stage 4 `chore(review)` pushes with
   `fix(review)` / Stage 5 calibration (`74.1%` churn heads, `8.0%` cancelled checks) AND teach
   `ci_bookkeeping_chain.py` (`walk_cancelled=True`) to walk past coalesced missing-run intermediate bookkeeping commits
   (`84.42m` full S5 CI across `#560`, `#562`, `#563`, `#565`, `#567`).
3. **`0694`** (high, **new**): Require core PR checks (`unit` / `hygiene` / `build`) in Stage 4
   `_wait_for_ci_registration` / `ci_policy` before accepting CodeQL-only `total=3` `all_passed=True` (`#567`).
4. **`0636`** (high, extended), **`0682`** (high, open), & **`0680` AC 2** (normal, in-progress): Configure
   `HOLON_LEDGER_BOT_TOKEN` to drain the `690` pending fragments (`8,335` rows — sole baseline latch regression) and
   emit/parse JSON token & tool-call telemetry (`tokens_median` and `tool_call_failure_rate` off `NOT_MEASURED`).
5. **`0384`** (high, extended), **`0685`** (high, open), **`0533`** (high, in-progress), **`0692`** (normal, open): Fix
   the `90s` stall timeout (`#563`), wire `run_holon_flow.py` preflight checks (`0685`), add CI `mypy`/`pyright`
   (`0533`), and fix `measure_codebase.py` `.mypy_cache` false match (`0692`).
6. **`0176`** (high, extended), **`0537`** (normal, extended), **`0684` S2** (`in-progress`), **`0531`**
   (`in-progress`), **`0412`** (`extended`), **`0683`** (`open`): Delete dead `serve_on_loopback` + `unittest` in
   `loopback_http.py` + add hygiene guard (`33 -> 1 -> 0`), clean `5` stale + `1` orphaned budget overrides (`0537`),
   split `entrypoint/review_loop.py` (`904L`, `0684` S2), break remaining `3` SCCs (`0531`), persist `todo/flow-*.log`
   (`0412`), and wire `PassAtOneReport` (`0683`).

#### 4. Examined and found in order

- All `21/21` PRs merged cleanly (`0/50` reverts, `0` unpinned GitHub Actions, `0` functions `CC >= 20`, `0`
  `silent_except_pass`, `0` test files `>900L`, `1` `unittest` import left) and pushed **11/16** latched metrics past
  the `c176d4a3a` baseline: `src.files_over_350` **`18`** (`-3`), `max_cc` **`19`** (`-203`), `silent_except_pass`
  **`0`** (`-9`), `tests.unittest_imports` **`1`** (`-183`), `return_typed_pct` **`100.0%`**, `hot_files` **`0`**,
  `ev_error_median` **`13.415`**, `touch_set_precision_mean` **`0.948`**, `touch_set_recall_mean` **`0.883`**, and
  `duration_seconds_median` **`933.45s`**.
- `check_main_worktrees.py` exited `0` (`apps/holon-agentic-coder/main` clean at `693f817890`,
  `apps/holon-coherence/main` clean at `28507d433`).

### 2026-12-03T23:08:37Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge + post-merge `/ecosystem-audit` (`12` target PRs merged in `holon-agentic-coder` since the
  `2026-12-03T21:57:34Z` entry / `37380da37f`: `#518` `98a8d21a3`, `#520` `a32573205`, `#535` `d010387c6`, `#537`
  `9581c8715`, `#538` `bdf62850e`, `#539` `ae2375138`, `#540` `7bc2c68b3`, `#541` `5f46c984d`, `#543` `16484ff6c`,
  `#544` `a91ffcbca`, `#545` `4a7e18a79`, `#548` `063d0f67d`; last merged `HAC #548`, `COH #105` / `COH #104` unchanged
  at `28507d433` on `origin/main`). The next count of five starts here.
- **Evidence weighed:** `todo/ecosystem-audit-report-2026-12-03T23-08-37Z.json` (and
  `todo/ecosystem-audit-latest-hac.json`, `holon-agentic-coder@063d0f67dc` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a` and prior `37380da37f`), `measure_agent_loop.py` on detached `apps/holon-agentic-coder/audit-063d0f67d`,
  GitHub PR / commit / check-run / review API records (`#518`, `#520`, `#535`, `#537`–`#541`, `#543`–`#545`, `#548`),
  `.github/workflows/{make,test-unit}.yml`, `.github/actions/macos-relevance-gate/action.yml`, `Makefile`,
  `holon-config/hygiene/module_budgets.json`, `.agents/skills/ecosystem_audit/scripts/measure_codebase.py`, and
  `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0104`).
- **Coordinator ledger check (`CF-0001`..`CF-0104`, 105 rows incl. legacy `CF-0028` duplicate, `89.5%` repeat rate):**
  `1` new repeat row since `CF-0103` (`intent-scope`: `33`):
  - **`CF-0104`** (`intent-scope`, Issue `holon-agentic-coder#1294`, `2026-12-03T22:14:45Z`): Stage 2 aborted
    (`plan_touch_set_out_of_scope` after `3.7 min`, plus two Stage-2 worktrees to prune) because
    `test_ci_bookkeeping_gate_macos.py:335` asserted `status=in_progress` stops `walk_cancelled=True` and the intent
    slug exceeded `32` chars (`hac-walk-in-progress-prematrix-cancelled`).
  - Extended high-priority Issue **`holon-agentic-coder-ref-metadata#244`** to reject `len(slug) > 32` in
    `run_holon_flow.py` pre-flight and reinforce companion-test assertion grepping before behavioral changes.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-03T23-08-37Z.md](../docs/ecosystem-audit-report-2026-12-03T23-08-37Z.md) created
  for `holon-agentic-coder@063d0f67dc`: **`8.5 / 10`** (raw 12-aspect mean **`8.37 -> 8.51`**, `+0.14`; `8.7` on
  10-aspect prior basis): Aspect 1 Architecture `8.2 -> 8.5` (`import_cycle_count` **`4 -> 3`** via `#518`
  `agent_id.py`), Aspect 2 Modularity `7.6 -> 7.9` (`files_over_350` **`21 -> 19`**, `files_over_400` `17 -> 16`),
  Aspect 3 Complexity `8.1 -> 8.8` (**`max_cc` `51 -> 23`** via `#545` + `#548`, `noqa` `27 -> 25`), Aspect 6
  `8.1 -> 8.2`, Aspect 7 Verification `9.1 -> 9.4` (`unittest_imports` **`89 -> 33`**, `tests.files_over_900`
  **`3 -> 2`** via `#544`), Aspect 11 `8.6 -> 8.8` (`hot_files` `1 -> 0`, `ev_error_median` `14.22 -> 13.94`); offset
  slightly by Aspect 10 `8.0 -> 7.9` (`pending_fragment_files` `591 -> 627`) and Aspect 12 `6.9 -> 6.8`
  (`111/935 = 11.9%` cancelled checks, `106–254m` `build (macos-latest)` queues). Baseline latch moved to **11 improved,
  4 unchanged, 1 regressed** (`pending_fragment_files` only; `src.files_over_350` now beats baseline!).
- **Issues created:** **`holon-agentic-coder#1296`** (high: add `./.github/actions/macos-relevance-gate` to
  `.github/workflows/make.yml` `macOS gate` so `build (macos-latest)` — which only runs `uname -m` and `make help` —
  stops queuing `106–254 min` on macOS runners for non-platform PRs/merges as seen on `#518`, `#520`, and `#535`),
  **`0692`** (normal: tighten `_MYPY_TOOL_RE`/`_PYRIGHT_TOOL_RE` in
  `.agents/skills/ecosystem_audit/scripts/measure_codebase.py` so `.mypy_cache` in `pyproject.toml:28` stops falsely
  reporting `static_typecheckers_configured: ["mypy"]`).
- **Issues extended:** **`holon-agentic-coder-ref-metadata#244`** (`CF-0104` `len(slug) <= 32` pre-flight check +
  companion-test grep), **`holon-agentic-coder#876`** (`4` stale budget overrides — `agent_defaults` `294/494L` &
  `planner` `181/655L` joined `flow/__init__` & `ci_timing_noise`, plus `1` orphaned and `12` shrinkable), **`0636`**
  (`pending_fragment_files` `591 -> 627` / `7,928` rows, `+204` vs baseline), **`0443`** (`111/935 = 11.9%` cancelled
  checks, `41` macOS; `#537`/`#539`/`#540`/`#541` triple pushes), **`0412`** (`0/12` `todo/flow-*.log` / `0/68` across 7
  batches; `duration_seconds_median` `1019.2s`), **`0687`** (`#518` `243.2m` & `#520` `253.7m` post-Stage-5
  `Merge origin/main`, plus `5` S4/5 `sync: merge target`).

#### 1. Per-step timing table (`12` HAC flows `#518`, `#520`, `#535`, `#537`–`#541`, `#543`–`#545`, `#548`)

| Step                                                          | Count |   Median (min) |  Longest (min) | Class                                                                                            |
| :------------------------------------------------------------ | ----: | -------------: | -------------: | :----------------------------------------------------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                              |     0 | `not measured` | `not measured` | `not measured` (`0/12` `todo/flow-*.log`, `0412`)                                                |
| Stage 2 plan stage (intent commit -> plan commit)             |    12 |           3.81 |           5.12 | working (range `2.73–5.12m`)                                                                     |
| Stage 3 admission & sync (plan -> first S3 step commit)       |    12 |           3.01 |           4.15 | working (range `1.45–4.15m`)                                                                     |
| Stage 3 executor LLM turn (first S3 step -> last S3 step)     |    12 |          12.27 |          14.45 | working (range `6.18–14.45m`)                                                                    |
| Stage 3 executor pre-push (last S3 step -> `execute` commit)  |    12 |           4.81 |           7.20 | working (range `4.07–7.20m`)                                                                     |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)  |    12 |           0.64 |           1.28 | unsplit/`not measured` (`0/12` logs; range `0.55–1.28m`)                                         |
| Stage 4 CI registration wait (PR open -> Exec CI first start) |    11 |           0.10 |           0.13 | waiting on CI (`#543` opened on `chore(sync)`)                                                   |
| Stage 4 Exec CI span (PR open CI start -> end)                |    11 |          27.12 |          49.03 | waiting on CI (`7.83–49.03m`)                                                                    |
| Stage 4 total (`PR open` -> last S4 review/fix commit)        |    12 |          53.70 |         154.78 | work + CI + idle (`#518` `154.8m`, `#535` `153.3m`, `#520` `146.8m`; `#544` `9.4m`)              |
| Stage 5 calibration work (S4 exit -> contiguous `chore(cal)`) |    12 |           0.50 |          49.02 | working + S4->5 CI wait (`#537` `41.7m`, `#539` `49.0m`, `#540` `21.8m`, `#541` `13.4m`)         |
| Stage 5 calibration CI reg wait (`chore(cal)` -> CI start)    |    12 |           0.25 |           0.38 | waiting on CI                                                                                    |
| Stage 5 calibration CI wait (`chore(calibration)` span)       |    12 |           2.96 |         106.43 | waiting on CI (`#535` `106.4m` `build (macos-latest)` queue, `#538` `36.9m`, `#545` `18.4m`)     |
| Final CI end -> Merge (human wait)                            |    12 |          34.86 |          96.22 | waiting on a human (batch merges `22:49Z–22:54Z`; `#518` `94.0m`, `#520` `57.5m`, `#548` `1.1m`) |
| Total wall excl. human merge wait (`intent` -> final CI end)  |    12 |         106.42 |         422.83 | `30.78m` (`#544`) to `422.83m` (`#520`; `#518`/`#520` incl. `243–254m` post-S5 `Merge main`)     |

**Not measured (`0412`, `0680`, `0682`, `0683`):** `0/12` flows kept `todo/flow-*.log` (`0/68` across seven batches);
pre-flight, Stage 1 turn, `execute -> PR open` inner split, per-reviewer latencies, resolver inner splits (`#539`,
`#541`), and container `ci_wait` vs LLM time remain `NOT_MEASURED`; `tokens` stays `null` (`0682`),
`tool_call_failure_rate` awaits `0680` AC 2, and `held_out_pass_at_1` stays `NOT_MEASURED` (`0683`).

#### 2. Per-flow CI heads, cancellations, and churn (`12` PRs `#518`, `#520`, `#535`, `#537`–`#541`, `#543`–`#545`, `#548`)

| PR (slug, model=Neon)                  | CI heads / bk-sync | Checks / canc (`mac`) | Fail | Rev (`c+f`) | `cal / Merge main` | Wall (excl. merge) | Observations                                                    |
| :------------------------------------- | :----------------: | :-------------------: | :--: | :---------: | :----------------: | -----------------: | :-------------------------------------------------------------- |
| `HAC #518` (`hac-split-agent-default`) |      `5 / 4`       |     `90 / 8 (4)`      | `0`  |   `2c+0f`   |      `3 / 1`       |           `416.4m` | `243.2m` post-S5 `Merge main` (`build (macos-latest)` 4h queue) |
| `HAC #520` (`hac-pytest-migrate-unit`) |      `4 / 3`       |     `72 / 4 (2)`      | `0`  |   `1c+0f`   |      `3 / 1`       |           `422.8m` | `253.7m` post-S5 `Merge main` (`build (macos-latest)` 4h queue) |
| `HAC #535` (`hac-pytest-migrate-unit`) |      `6 / 5`       |     `108 / 7 (4)`     | `0`  |   `2c+0f`   |      `3 / 1`       |           `189.3m` | `106.4m` S5 `build (macos-latest)` queue + approval invalidated |
| `HAC #537` (`hac-pytest-migrate-unit`) |      `6 / 5`       |     `91 / 10 (3)`     | `0`  |   `3c+0f`   |      `2 / 1`       |           `168.7m` | `0443` S4->5 triple push + `41.0m` carry-over CI after `sync`   |
| `HAC #538` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `54 / 7 (4)`      | `0`  |   `1c+0f`   |      `2 / 0`       |            `92.8m` | `execute` + `chore(review)` cancelled -> `36.9m` S5 `unit`      |
| `HAC #539` (`hac-pytest-migrate-unit`) |      `7 / 5`       |    `108 / 20 (5)`     | `0`  |   `3c+1f`   |      `2 / 1`       |           `142.6m` | `fix->chore` canc + S4->5 triple push (`48.3m` carry-over CI)   |
| `HAC #540` (`hac-pytest-migrate-unit`) |      `6 / 5`       |     `90 / 12 (3)`     | `0`  |   `3c+0f`   |      `2 / 1`       |            `95.1m` | S4->5 triple push + `21.2m` carry-over CI after `sync`          |
| `HAC #541` (`hac-pytest-migrate-unit`) |      `7 / 5`       |    `106 / 23 (5)`     | `0`  |   `3c+1f`   |      `2 / 1`       |           `117.7m` | `fix->chore` canc + S4->5 triple push (`12.6m` carry-over CI)   |
| `HAC #543` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `54 / 5 (3)`      | `0`  |   `1c+0f`   |      `2 / 0`       |            `72.2m` | Clean `1+0` review (`chore(sync)` opened PR); `2.12m` `finalCI` |
| `HAC #544` (`hac-split-test-turn-sup`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |      `2 / 0`       |            `30.8m` | Clean `1+0` review; `1.78m` `finalCI`; split `test_turn_sup.`   |
| `HAC #545` (`hac-decompose-planner-m`) |      `3 / 2`       |     `54 / 9 (5)`      | `0`  |   `1c+0f`   |      `2 / 0`       |            `61.2m` | `execute` + `chore(review)` cancelled -> `18.4m` S5 `unit`      |
| `HAC #548` (`hac-decompose-merge-gat`) |      `3 / 2`       |     `54 / 5 (3)`      | `0`  |   `1c+0f`   |      `2 / 0`       |            `31.3m` | Clean `1+0` review; `3.80m` `finalCI`; decomposed `_relation_`  |

- **Totals across the 12 flows:** `42/56` (`75.0%`) CI-tested heads were pure bookkeeping or post-open sync commits
  (excluding `#543`'s PR-open `chore(sync)`), `111/935` (`11.9%`, up from `7.5%`) check-runs were cancelled (`41` on
  `macos-latest`), `0/935` failed, and **`12/12` (`100%`) PRs achieved `3/3 APPROVED` on their first review pass**.

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10`)

1. **`0691`** (high, **new**): Add `./.github/actions/macos-relevance-gate` to `.github/workflows/make.yml` `macOS gate`
   so `build (macos-latest)` skips on `ubuntu-latest` for non-platform PRs/merges instead of queuing `106–254 min` for
   `make help` (`#518`, `#520`, `#535`).
2. **`0443` Slice 2** (high, extended) & **`0689`** (high, in-progress `PR #546`): Batch Stage 4 `chore(review)` pushes
   with `fix(review)` / `sync: merge target` / Stage 5 (`111/935 = 11.9%` cancelled checks; triple pushes on
   `#537`/`#539`/`#540`/`#541`) and land `#546` (`walk_cancelled` past `in_progress`/pre-matrix runs).
3. **`holon-agentic-coder-ref-metadata#244`** (high, extended — `CF-0100`..`CF-0104`): Enforce `len(slug) <= 32`,
   issue-ref refusal, `<40L` budget headroom, unverified ratchets, and `BASELINE_CYCLE_EDGE_COUNTS` / companion-test
   assertions in `run_holon_flow.py`.
4. **`0636`** (high, extended) & **`0682`** (high, open) & **`0680` AC 2** (normal, in-progress): Configure
   `HOLON_LEDGER_BOT_TOKEN` to drain the `627` pending fragments (`7,928` rows — sole baseline latch regression) and
   emit/parse JSON token & tool-call telemetry (`tokens_median` and `tool_call_failure_rate` off `NOT_MEASURED`).
5. **`0537`** (normal, extended), **`0692`** (normal, **new**), **`0533`** (high, in-progress), **`0687`** (normal,
   extended), **`0412`** (normal, extended): Clean up the `4` stale + `1` orphaned budget overrides (`0537`), fix
   `measure_codebase.py` `.mypy_cache` false match (`0692`), wire `mypy`/`pyright` in CI (`0533`), fix
   `kb/failure_modes` add/add conflicts (`0687`), and persist `todo/flow-*.log` (`0/68`, `0412`).
6. **`0176`** (high, in-progress), **`0679`** (normal, in-progress), **`0684` S2** (in-progress), **`0690`**
   (in-progress), **`0531`** (high, in-progress), **`0683`** (normal, open): Finish `unittest` `33 -> 0`
   (`#542`/`#549` + remaining 22), split `test_turns.py`/`test_planner.py` (`0679`) & `entrypoint/review_loop.py`
   (`0684` S2), decompose remaining `2` `CC >= 20` functions (`0690`), break remaining `3` SCCs (`0531`), and wire
   `PassAtOneReport` (`0683`).

#### 4. Examined and found in order

- All `12/12` PRs merged with `0/50` reverts (`0/935` CI check failures, `12/12` `3/3 APPROVED` on first review) and
  drove **11/16** latched metrics past the `c176d4a3a` baseline: `src.files_over_350` **`19`** (`-2` vs base), `max_cc`
  **`23`** (`-199` vs base), `import_cycle_count` **`3`** (`-7` vs base), `unittest_imports` **`33`** (`-151` vs base),
  `return_typed_pct` **`100.0%`**, `hot_files` **`0`**, `ev_error_median` **`13.94`**, `touch_set_precision_mean`
  **`0.945`**, and `touch_set_recall_mean` **`0.877`**.
- `check_main_worktrees.py` exited `0` (`apps/holon-agentic-coder/main` clean at `063d0f67dc`).

### 2026-12-03T21:57:34Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge + post-merge `/ecosystem-audit` (`24` target PRs merged in `holon-agentic-coder` since the
  `2026-12-03T13:35:03Z` entry / `ca57b27f07`: `#504` `a2db73ae5`, `#510` `ed6adc0f4`, `#512` `351766792`, `#513`
  `1cd11e860`, `#514` `8c506ffbc`, `#515` `6cab63f35`, `#516` `c36c09fee`, `#517` `128675ef6`, `#519` `4095bc45a`,
  `#521` `bc730146b`, `#522` `31a74b1fb`, `#523` `db509f25e`, `#524` `38416ff5f`, `#525` `590e288d0`, `#526`
  `6b5a5cb07`, `#527` `90d04a079`, `#528` `c2675b023`, `#529` `b40c14538`, `#530` `c011a9704`, `#531` `23032afe0`,
  `#532` `13ba6aa2d`, `#533` `4e54708b1`, `#534` `68d98eaba`, `#536` `37380da37`; last merged `HAC #536`, `COH #105` /
  `COH #104` unchanged at `28507d433` on `origin/main`). The next count of five starts here.
- **Evidence weighed:** `todo/ecosystem-audit-report-2026-12-03T21-57-34Z.json` (and
  `todo/ecosystem-audit-latest-hac.json`, `holon-agentic-coder@37380da37f` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a` and prior `ca57b27f07`), `measure_agent_loop.py` on detached `apps/holon-agentic-coder/audit-37380da37f`,
  GitHub PR / commit / check-run / comment API records (`#504`, `#510`, `#512`–`#517`, `#519`, `#521`–`#534`, `#536`),
  `scripts/{ci_bookkeeping_chain,ci_bookkeeping_gate,ci_bookkeeping_api,pre_commit_check}.py`,
  `.github/workflows/test-unit.yml`, `pyproject.toml`, `holon-config/hygiene/module_budgets.json`,
  `apps/sandbox-executor/src/sandbox_executor/{turn_telemetry,turns}.py`, and
  `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0103`).
- **Coordinator ledger check (`CF-0001`..`CF-0103`, 104 rows incl. legacy `CF-0028` duplicate, `89.4%` repeat rate):**
  `1` new repeat row since `CF-0102` (`intent-scope`: `32`):
  - **`CF-0103`** (`intent-scope`, Issue `holon-agentic-coder#1291` Slice 1): Stage 2 aborted
    (`plan_touch_set_out_of_scope` after `4.4 min`) because `agent_defaults.py` participates in pre-existing SCC
    `{agent_defaults, runners, local_llm, claude_credential}` in `tests/test_import_cycle_ratchet.py`
    (`BASELINE_CYCLE_EDGE_COUNTS`) via `local_llm.py:92`.
  - Extended high-priority Issue **`holon-agentic-coder-ref-metadata#244`** to inspect `BASELINE_CYCLE_EDGE_COUNTS`
    incoming edges in pre-flight when splitting a cycle-listed module.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-03T21-57-34Z.md](../docs/ecosystem-audit-report-2026-12-03T21-57-34Z.md) created
  for `holon-agentic-coder@37380da37f`: **`8.4 / 10`** (raw 12-aspect mean **`8.09 -> 8.37`**, `+0.28`; `8.5` on
  10-aspect prior basis): Aspect 1 Architecture `7.4 -> 8.2` (`import_cycle_count` **`7 -> 4`** via
  `#512`/`#519`/`#524`, `unimported` **`1 -> 0`**), Aspect 2 Modularity `7.2 -> 7.6` (`files_over_350` **`22 -> 21`**,
  `files_over_400` `19 -> 17`, `shallow_wrappers` **`278 -> 260`**), Aspect 3 Complexity `7.6 -> 8.1` (`#514` closed
  `0677`), Aspect 4 Clean Code `7.7 -> 7.9` (`return_typed_pct` **`99.9% -> 100.0%`**, `#529` closed `0678`), Aspect 5
  Self-Doc `9.1 -> 9.4` (`docstrings` **`400 -> 290`**, `other_prose` `52 -> 43`), Aspect 6 `7.8 -> 8.1`, Aspect 7
  Verification `8.7 -> 9.1` (`unittest_imports` **`173 -> 89`**, `tests.files_over_900` **`9 -> 3`**), Aspect 8
  Resilience `9.2 -> 9.4` (`silent_except_pass` **`8 -> 2`** via `#515`/`#530`), Aspect 9 `9.0 -> 9.1`, Aspect 11
  `8.3 -> 8.6` (`hot_files` `7 -> 1`, `ev_error_median` `14.325 -> 14.22`); offset slightly by Aspect 10 `8.1 -> 8.0`
  (`pending_fragment_files` `519 -> 591`) and Aspect 12 `7.0 -> 6.9` (`3` Stage 5 calibration CI invalidations + `8`
  `origin/main` merges). Baseline latch moved to **10 improved, 5 unchanged, 1 regressed** (`pending_fragment_files`
  only; `files_over_350` and `shallow_wrappers` regressions cleared!).
- **Issues created:** **`holon-agentic-coder#1294`** (high: walk past `in_progress`/`queued` concurrent-cancelling runs
  and pre-matrix-expansion `cancelled` jobs `unit (${{ matrix.os }}...)` in `scripts/ci_bookkeeping_chain.py` so Stage 5
  `chore(calibration)` stops triggering `holon-approval-invalidated` + `~30–47m` macOS unit reruns seen on `#528`,
  `#530`, `#536`), **`0690`** (normal: decompose the 3 remaining non-planner `CC >= 20` functions —
  `knowledge/ledger_sync.py:index_row` `23`, `flow/stages/children.py:_run_one_child` `20`, and
  `scripts/ci_merge_push_gate.py:_relation_check` `20` — down to `CC <= 15`).
- **Issues extended:** **`holon-agentic-coder-ref-metadata#244`** (`CF-0103` `BASELINE_CYCLE_EDGE_COUNTS` pre-flight
  check), **`holon-agentic-coder#1286`** (`test_turns.py` grew to `966L` via `#513`, making `files_over_900 == 3`),
  **`0534`** (last 2 `silent_except_pass` sites at `turns.py:199` and `scripts/pre_commit_check.py:89`), **`0537`** (`1`
  orphaned `calibration.py`, `2` stale `flow/__init__.py` `27/522L` & `scripts/ci_timing_noise.py` `312/434L`, `14`
  shrinkable overrides), **`0636`** (`pending_fragment_files` `519 -> 591` / `7,641` rows), **`0687`** (`8` PRs merged
  `origin/main` in Stage 4/5 with `finalCI` up to `119.75m`), **`0443`** (`173/2,319` cancelled checks, `73` macOS),
  **`0412`** (`0/24` `todo/flow-*.log` / `0/56` across 6 batches; `duration_seconds_median` `1006.85s`, `tokens`
  `null`).

#### 1. Per-step timing table (`24` HAC flows `#504`, `#510`, `#512`–`#517`, `#519`, `#521`–`#534`, `#536`)

| Step                                                           | Count |   Median (min) |  Longest (min) | Class                                                                                      |
| :------------------------------------------------------------- | ----: | -------------: | -------------: | :----------------------------------------------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                               |     0 | `not measured` | `not measured` | `not measured` (`0/24` `todo/flow-*.log`, `0412`)                                          |
| Stage 2 plan stage (intent commit -> plan commit)              |    24 |           4.46 |           7.50 | working (`#528` longest; range `2.90–7.50m`)                                               |
| Stage 3 admission & sync (plan -> first S3 step commit)        |    24 |           2.99 |         456.58 | working + park/idle (`#504` `456.58m`, `#525`–`#527` `76.2–84.7m` admission/resume)        |
| Stage 3 executor LLM turn (first S3 step -> last S3 step)      |    24 |          13.00 |          24.93 | working (`#527` longest; range `5.95–24.93m`)                                              |
| Stage 3 executor pre-push (last S3 step -> `execute` commit)   |    24 |           4.72 |          15.25 | working (`#527` `15.25m`, `#528` `14.78m`; `test_turns`/`pipeline` suites)                 |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)   |    24 |           0.63 |           2.98 | unsplit/`not measured` (`#504` `2.98m`, `#525` `1.95m`; `22/24` `0.53–1.17m`)              |
| Stage 4 CI registration wait (PR open -> Exec CI first start)  |    24 |           0.10 |           0.42 | waiting on CI                                                                              |
| Stage 4 Exec CI span (PR open CI start -> end)                 |    24 |          24.91 |          43.33 | waiting on CI (`#526` `43.33m`, `#528` `42.52m` under macOS runner queue load)             |
| Stage 4 total (`PR open` -> last S4 review/fix commit)         |    24 |          42.16 |         287.35 | work + CI + idle (`#513` `287.35m` `0686`, `#517` `236.63m`, `#521` `227.02m`)             |
| Stage 5 calibration work (last S4 -> last `chore(cal)` commit) |    24 |           0.53 |         116.85 | working + reruns (`#528` `34.5m`, `#530` `46.7m`, `#536` `26.8m` via `0689`; `#510` sync)  |
| Stage 5 final-head CI reg wait (final commit -> CI start)      |    24 |           0.25 |          10.33 | waiting on CI (`#514` `10.33m` reg lag)                                                    |
| Stage 5 final-head CI wait (final head CI span)                |    24 |           2.45 |         119.75 | waiting on CI (`14/24` `1.55–2.58m`; `8` `Merge main` PRs `25.33–119.75m`; `#536` `9.35m`) |
| Final CI end -> Merge (human wait)                             |    24 |         157.14 |         262.42 | waiting on a human (`#536` `26.18m`; batch merges at `16:05Z` & `20:44Z–21:13Z`)           |
| Total wall excl. human merge wait (`intent` -> final CI end)   |    24 |         167.11 |         676.40 | `57.30m` (`#529`) to `676.40m` (`#504`; includes S3 parks & post-PR `Merge main` waits)    |

**Not measured (`0412`, `0680`, `0682`, `0683`):** `0/24` flows kept `todo/flow-*.log` (`0/56` across six batches);
pre-flight, Stage 1 turn, `execute -> PR open` inner split, per-reviewer latencies, resolver inner splits (`#504`,
`#512`, `#513`, `#533`), and container `ci_wait` vs LLM time remain `NOT_MEASURED`; `tokens` stays `null` (`0682`),
`tool_call_failure_rate` awaits runner JSON + `measure_agent_loop.py` (`0680` AC 2), and `held_out_pass_at_1` stays
`NOT_MEASURED` (`0683`).

#### 2. Per-flow CI heads, cancellations, and churn (`24` PRs `#504`, `#510`, `#512`–`#517`, `#519`, `#521`–`#534`, `#536`)

| PR (slug, model=Neon)                  | CI heads / bk-sync | Checks / canc (`mac`) | Fail | Rev (`c+f`) | `cal2` / `Merge main` | Wall (excl. merge) | Observations                                             |
| :------------------------------------- | :----------------: | :-------------------: | :--: | :---------: | :-------------------: | -----------------: | :------------------------------------------------------- |
| `HAC #504` (`hac-stage2-plan-prettie`) |     `12 / 10`      |    `213 / 24 (11)`    | `0`  |   `8c+1f`   |        `1 / 0`        |           `676.4m` | `456.6m` S3 park; `191.4m` S4 (`8c+1f`)                  |
| `HAC #510` (`hac-split-test-prefligh`) |      `7 / 6`       |    `120 / 23 (5)`     | `0`  |   `2c+0f`   |        `1 / 1`        |           `334.7m` | `0687` KB conflict; `119.75m` `Merge main` `finalCI`     |
| `HAC #512` (`hac-break-calibration-s`) |      `9 / 7`       |    `141 / 22 (5)`     | `0`  |   `4c+1f`   |        `1 / 1`        |           `259.3m` | `0687` KB conflict; `62.37m` `finalCI`; broke `cal` SCC  |
| `HAC #513` (`hac-turn-tool-call-tele`) |     `13 / 11`      |     `219 / 4 (3)`     | `0`  |   `8c+1f`   |        `1 / 0`        |           `309.6m` | Hit `0686` `test_preflight_cooldown` + stale `FIND-CI`   |
| `HAC #514` (`hac-decompose-review-ho`) |      `6 / 6`       |     `90 / 7 (3)`      | `0`  |   `2c+0f`   |        `1 / 1`        |           `248.1m` | `0687` KB conflict; `37.45m` `finalCI`; closed `0677`    |
| `HAC #515` (`hac-containers-silent-e`) |      `4 / 4`       |     `67 / 6 (3)`      | `0`  |   `1c+0f`   |        `1 / 1`        |           `214.3m` | `0687` KB conflict; `34.43m` `finalCI`; `1+0` review     |
| `HAC #516` (`hac-shallow-wrapper-lin`) |      `4 / 3`       |     `72 / 1 (0)`      | `0`  |   `1c+0f`   |        `1 / 1`        |           `274.7m` | `42.72m` `Merge main` `finalCI`; closed `0675`           |
| `HAC #517` (`hac-pytest-migrate-unit`) |      `5 / 3`       |     `90 / 4 (2)`      | `0`  |   `2c+0f`   |        `1 / 0`        |           `299.2m` | `39.78m` `finalCI`; migrated 10 test modules (`0176` B3) |
| `HAC #519` (`hac-break-config-env-pr`) |      `4 / 3`       |     `72 / 4 (2)`      | `0`  |   `1c+0f`   |        `1 / 1`        |           `222.0m` | `79.03m` `Merge main` `finalCI`; broke `config_env` SCC  |
| `HAC #521` (`hac-intent-check-lazy-b`) |      `6 / 5`       |     `108 / 9 (5)`     | `0`  |   `2c+0f`   |        `2 / 1`        |           `255.0m` | `2` cal pushes + `Merge main`; `2.45m` `finalCI`         |
| `HAC #522` (`hac-self-doc-ci-timing-`) |      `4 / 3`       |     `72 / 3 (1)`      | `0`  |   `1c+0f`   |        `1 / 1`        |           `153.0m` | `25.33m` `Merge main` `finalCI`; `-106` docstrings       |
| `HAC #523` (`hac-split-sandbox-ci-ga`) |      `6 / 5`       |     `108 / 8 (6)`     | `0`  |   `3c+0f`   |        `1 / 0`        |            `97.1m` | `1.85m` `finalCI`; split 2 `>900L` tests (`0679` S2)     |
| `HAC #524` (`hac-break-flow-stage-sc`) |      `9 / 8`       |     `162 / 6 (5)`     | `0`  |   `6c+0f`   |        `1 / 0`        |           `178.8m` | Hit `0688` (`gemini-4-argon --effort`); broke 2 SCCs     |
| `HAC #525` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `54 / 2 (0)`      | `0`  |   `1c+0f`   |        `1 / 0`        |           `142.8m` | `76.2m` S3 wait; `1+0` review; `2.45m` `finalCI`         |
| `HAC #526` (`hac-split-ci-wait-rerun`) |      `4 / 3`       |     `72 / 2 (2)`      | `0`  |   `2c+0f`   |        `1 / 0`        |           `200.4m` | `81.2m` S3 wait; `43.3m` Exec CI; `1.90m` `finalCI`      |
| `HAC #527` (`hac-split-flow-loop-pip`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |        `1 / 0`        |           `148.8m` | `84.7m` S3 wait; `1+0` review; `1.55m` `finalCI`         |
| `HAC #528` (`hac-pytest-migrate-unit`) |      `5 / 4`       |     `90 / 9 (6)`      | `0`  |   `2c+0f`   |        `2 / 0`        |           `155.4m` | **`0689`** Stage 5 invalidation (`+34.45m` cal rerun)    |
| `HAC #529` (`hac-annotate-planner-10`) |      `3 / 2`       |     `54 / 2 (0)`      | `0`  |   `1c+0f`   |        `1 / 0`        |            `57.3m` | Clean `1+0` review; **`100.0%` typing** (closed `0678`)  |
| `HAC #530` (`hac-fix-silent-except-p`) |      `5 / 4`       |     `88 / 7 (3)`      | `0`  |   `2c+0f`   |        `2 / 0`        |           `132.1m` | **`0689`** Stage 5 invalidation (`+46.70m` cal rerun)    |
| `HAC #531` (`hac-pytest-migrate-unit`) |      `5 / 4`       |     `90 / 3 (1)`      | `0`  |   `3c+0f`   |        `1 / 0`        |           `100.2m` | `2.38m` `finalCI`; migrated 10 test modules (`0176` B8)  |
| `HAC #532` (`hac-pytest-migrate-unit`) |      `3 / 2`       |     `54 / 1 (0)`      | `0`  |   `1c+0f`   |        `1 / 0`        |            `63.5m` | Clean `1+0` review; `2.37m` `finalCI` (`0176` B7)        |
| `HAC #533` (`hac-pytest-migrate-unit`) |      `5 / 3`       |     `87 / 15 (4)`     | `0`  |   `2c+1f`   |        `1 / 0`        |            `69.8m` | `15` cancelled checks (`2c+1f`); `2.43m` `finalCI`       |
| `HAC #534` (`hac-pytest-migrate-unit`) |      `4 / 3`       |     `72 / 3 (2)`      | `1`  |   `2c+0f`   |        `1 / 0`        |            `81.0m` | `1` transient `integration` fail on `execute`; `1.68m`   |
| `HAC #536` (`hac-pytest-migrate-unit`) |      `4 / 3`       |     `70 / 7 (4)`      | `0`  |   `1c+0f`   |        `2 / 0`        |            `87.6m` | **`0689`** Stage 5 invalidation (`+26.78m` cal rerun)    |

- **Totals across the 24 flows:** `106/133` (`79.7%`) CI-tested heads were pure bookkeeping/sync commits; `173/2,319`
  (`7.5%`) check-runs were cancelled (`73` on `macos-latest`), only `1` check failed across all `2,319` checks (`#534`
  transient `integration`), and `12/24` flows (`#515`, `#516`, `#519`, `#522`, `#525`, `#527`, `#529`, `#532`, `#536`
  etc.) finished Stage 4 in `1` review pass (`1c+0f`).

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10`)

1. **`0689`** (high, **new**): Fix `scripts/ci_bookkeeping_chain.py` (`walk_cancelled=True`) to walk past
   `in_progress`/`queued` concurrent-cancelling runs and pre-matrix cancelled jobs (`unit (${{ matrix.os }}...)`),
   eliminating the `~30–47m` Stage 5 calibration invalidations seen on `#528`, `#530`, and `#536` (`~108m` saved).
2. **`0685`** (high, extended — `CF-0100`..`CF-0103`) & **`0688`** (high, open): Add pre-flight guards in
   `run_holon_flow.py` (issue refs, `<40L` budget headroom, unverified ratchets, and `BASELINE_CYCLE_EDGE_COUNTS`
   incoming edges) and omit `--effort` when stepping down to models like `gemini-4-argon`.
3. **`0686`** (high, open) & **`0687`** (normal, extended): Stub `check_image_source_commit` in
   `test_preflight_cooldown.py` + auto-clear mixed `FIND-CI` in-loop (`#513`), and teach `resolve_known.py` the
   `kb/failure_modes/` add/add union rule (or stop committing per-flow failure modes in PRs; `4` PRs conflicted on
   `KB-failure-34da5cc5f2b1c0b9.json`).
4. **`0682`** (high, open) & **`0680` AC 2** (normal, in-progress): Emit structured JSON token/tool-call usage from
   `AntigravityAgentRunner` and wire `measure_agent_loop.py` to compute `tokens_median` and `tool_call_failure_rate` off
   `NOT_MEASURED`.
5. **`0636`** (high, extended) & **`0533`** (high, in-progress): Configure `HOLON_LEDGER_BOT_TOKEN` to drain the `591`
   pending fragments (`7,641` rows — sole remaining baseline latch regression) and wire `mypy`/`pyright` into HAC CI.
6. **`0443` Slice 2** (high, in-progress) & **`0412`** (normal, extended): Batch Stage 4 `chore(review)` commits with
   `fix(review)` and Stage 5 (`173` cancelled checks), and persist `todo/flow-*.log` (`0/56` across 6 batches).
7. **`0690`** (normal, **new**), **`0684` S2** (normal, in-progress), **`0679`** (normal, extended), **`0176`** (high,
   in-progress), **`0534`** (normal, extended), **`0537`** (normal, extended), **`0683`** (normal, open): Decompose the
   3 remaining non-planner `CC >= 20` functions (`0690`) + `entrypoint/review_loop.py` (`0684` S2), split the 3 `>900L`
   test files incl. `test_turns.py` (`0679`), finish `89 -> 0` `unittest` imports (`0176`), clear the last 2
   `silent_except_pass` sites (`0534`) + 3 orphaned/stale budget overrides (`0537`), and wire `PassAtOneReport` into
   `measure_agent_loop.py` (`0683`).

#### 4. Examined and found in order

- `24` PRs merged cleanly (`0/50` reverts) and drove **10/16** latched metrics past the `c176d4a3a` baseline:
  `return_typed_pct` **`100.0%`**, `import_cycle_count` **`4`** (`-6` vs base), `unimported_module_count` **`0`**,
  `shallow_wrappers` **`260`** (`-6` vs base), `docstrings_total` **`290`** (`-116` vs base), `silent_except_pass`
  **`2`** (`-7` vs base), `tests.unittest_imports` **`89`** (`-95` vs base), `tests.files_over_900` **`3`**, `hot_files`
  **`1`**, `ev_error_median` **`14.22`**, `touch_set_precision_mean` **`0.943`**, and `touch_set_recall_mean`
  **`0.872`**.
- `check_main_worktrees.py` exited `0` (`apps/holon-agentic-coder/main` clean at `37380da37f`).

### 2026-12-03T13:35:03Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge (`8` target PRs merged in `holon-agentic-coder` since the `2026-12-03T11:43:42Z` entry /
  `3fdece020`: `#495` `0785a9832`, `#502` `711747069`, `#505` `7cc452a7a`, `#506` `18ae7d8cb`, `#507` `73540f2ce`,
  `#508` `66be41166`, `#509` `fff00c4f0`, `#511` `ca57b27f0`; last merged `HAC #511`, `COH #105` / `COH #104` unchanged
  at `28507d433` on `origin/main`). The next count of five starts here.
- **Evidence weighed:** `todo/ecosystem-audit-report-2026-12-03T13-29-15Z.json` (and
  `todo/ecosystem-audit-latest-hac.json`, `holon-agentic-coder@ca57b27f07` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a` and prior `3fdece020`), `holon-knowledge/ledger/pending/{plans,executions}/*.jsonl` on `origin/main`,
  GitHub PR / commit / check-run API records (`#495`, `#502`, `#505`–`#509`, `#511`), `.subagent/flow_hac-*_state.json`,
  `apps/sandbox-executor/src/sandbox_executor/benchmark/__main__.py`, `.agents/skills/ecosystem_audit/scripts/`,
  `.agents/skills/holon_flow/scripts/run_holon_flow.py`, and `.agents/ledger/coordinator-failures.jsonl`
  (`CF-0001`..`CF-0102`).
- **Coordinator ledger check (`CF-0001`..`CF-0102`, 103 rows incl. legacy `CF-0028` duplicate, `89.3%` repeat rate):**
  `3` new repeat rows since `CF-0099` (`intent-scope`: `31`, `brief`: `20`):
  - **`CF-0100`** (`brief`, Issue `holon-agentic-coder#1285` Slice 1): Intent `goal`/`rationale` cited
    `'issue holon-agentic-coder#1266'`, passing host pre-flight and aborting in Stage 1 container validation.
  - **`CF-0101`** (`intent-scope`, Issues `holon-agentic-coder#1284` Slice 2 & `holon-agentic-coder#1287`): Stage 2
    aborted twice (`plan_touch_set_out_of_scope`, `~10 min` wasted) because `resolver.py` (`350/350L`),
    `review_report.py` (`803/803L`), and `turns.py` (`873/892L`) had `< 40L` headroom vs `module_budgets.json`, forcing
    sibling extractions outside `intent.scope`.
  - **`CF-0102`** (`brief`, Issue `holon-agentic-coder#1282` / `PR #503`): Wasted `76.0 min` (`3.9m` plan + `15.0m`
    execute + `57.1m` Stage 4) halting on `no-convergence` because the intent required `DEFAULT_MAX_WRAPPER_COUNT < 266`
    while expanding `check_shallow_wrappers.py` from `src/` (`298`) to `src/+scripts/` (`351`, unreachable 3-file floor
    `332`).
  - Logged high-priority Issue **`holon-agentic-coder-ref-metadata#244`** and extended **`holon-agentic-coder#1223`**.
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-03T13-29-15Z.md](../docs/ecosystem-audit-report-2026-12-03T13-29-15Z.md) created
  for `holon-agentic-coder@ca57b27f07`: **`8.1 / 10`** (raw 12-aspect mean **`7.98 -> 8.09`**, `+0.11`; `8.2` on
  10-aspect prior basis): Aspect 3 Complexity `7.0 -> 7.6` (`max_nesting` **`10 -> 6`**, `# noqa` **`29 -> 27`** via
  `#507`+`#509`), Aspect 4 Clean Code `7.5 -> 7.7` (`return_typed_pct` **`99.6% -> 99.9%`** via `#506`), Aspect 5
  Self-Doc `9.0 -> 9.1` (`docstrings` `402 -> 400`, `other_prose` **`64 -> 52`**), Aspect 6 `7.7 -> 7.8`, Aspect 7
  Verification `8.5 -> 8.7` (`tests.unittest_imports` **`183 -> 173`** via `#511` + `LedgerLock` fixed via `#505`),
  Aspect 8 `9.1 -> 9.2` (`#508` stale `FIND-CI` clear), Aspect 11 `8.2 -> 8.3`, Aspect 12 `6.9 -> 7.0`; offset by Aspect
  2 `7.3 -> 7.2` (`files_over_350` **`21 -> 22`**, `agent_defaults.py` `352L` via `#495`; `files_over_900` `2 -> 3`,
  `review_loop.py` `904L` via `#507`) and Aspect 10 `8.2 -> 8.1` (`pending_fragment_files` `495 -> 519`). Baseline latch
  moved to **9 improved, 4 unchanged, 3 regressed** (`files_over_350`, `shallow_wrappers`, `pending_fragment_files`).
- **Issues created:** **`holon-agentic-coder#1290`** (normal: wire `sandbox_executor.benchmark` `PassAtOneReport` into
  `ecosystem_audit.py` `measure_agent_loop.py` — `0672` closed without wiring the reader), **`0684`** (normal: split
  `agent_defaults.py` `352L -> <= 300L` and `entrypoint/review_loop.py` `904L -> <= 650L`),
  **`holon-agentic-coder-ref-metadata#244`** (high: reject issue refs, `< 40L` budget headroom, and unverified numeric
  ratchets in `run_holon_flow.py` pre-flight from `CF-0100`..`CF-0102`).
- **Issues extended:** **`holon-agentic-coder#1186`** (`45/603` cancelled checks across `#495`, `#502`, `#505`–`#511`),
  **`holon-agentic-coder#837`** (`0/8` `todo/flow-*.log` / `0/32` across 5 batches; `3.47–10.32m` `execute->PR` spike
  across `#505`–`#508`), **`0636`** (`pending_fragment_files` `495 -> 519` / `6,891` rows), **`0546`** (`CF-0101`
  `< 40L` budget headroom in `intent-check`).

#### 1. Per-step timing table (`8` HAC flows `#495`, `#502`, `#505`–`#509`, `#511`)

| Step                                                            | Count |   Median (min) |  Longest (min) | Class                                                                                          |
| :-------------------------------------------------------------- | ----: | -------------: | -------------: | :--------------------------------------------------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                                |     0 | `not measured` | `not measured` | `not measured` (`0/8` `todo/flow-*.log`, `0412`)                                               |
| Stage 2 plan stage (intent commit -> plan commit)               |     8 |           3.57 |           5.00 | working (`#509` longest; range `3.05–5.00m`)                                                   |
| Stage 3 admission & sync (plan/sync -> exec summary start)      |     8 |           0.76 |           0.89 | working (`#502` also parked `243.91m` between plan and sync)                                   |
| Stage 3 executor LLM turn (exec start -> last step commit)      |     8 |           9.80 |          15.13 | working (`#495` longest; `#505`–`#511` `6.44–11.20m`)                                          |
| Stage 3 executor pre-push (last step -> `execute` commit)       |     8 |           4.50 |          10.80 | working (`#507` `10.68m`, `#508` `10.80m`; `#495` `0.28m`)                                     |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)    |     8 |           2.11 |          10.32 | unsplit/`not measured` (`#505`–`#508` `3.47–10.32m`; `#495`/`#502`/`#509`/`#511` `0.53–0.75m`) |
| Stage 4 CI registration wait (PR open -> Exec CI first start)   |     8 |           0.11 |           0.22 | waiting on CI                                                                                  |
| Stage 4 Exec CI span (PR open CI start -> end)                  |     8 |          10.68 |          18.63 | waiting on CI (`#506` `18.63m`, `#511` `18.05m`)                                               |
| Stage 4 total (`PR open` -> last `chore(review)` commit)        |     8 |          16.85 |         505.38 | work + CI + idle (`#505`–`#511` `9.72–19.12m`; `#502` `54.83m`; `#495` `505.38m` OOM park)     |
| Stage 5 calibration work (last `chore(review)` -> `chore(cal)`) |     8 |           0.53 |           0.62 | working                                                                                        |
| Stage 5 final-head CI reg wait (`chore(calibration)` -> CI)     |     8 |           0.27 |           0.37 | waiting on CI                                                                                  |
| Stage 5 final-head CI wait (`chore(calibration)` span)          |     8 |           2.39 |           5.82 | waiting on CI (`6/8` `1.55–2.50m`; `#505` `4.85m`, `#508` `5.82m` queue latency)               |
| Stage 5 total (last `chore(review)` -> final CI end)            |     8 |           3.17 |           6.65 | work + CI (`0` Stage 5 sync carry-over across `8/8` PRs)                                       |
| Final CI end -> Merge (human wait)                              |     8 |          40.94 |          57.75 | waiting on a human (`#511` `2.92m`; batch merge `13:16Z–13:20Z`)                               |
| Total wall (Intent -> Stage 5 CI end)                           |     8 |          47.48 |         528.88 | `#505`–`#511` `34.77–56.52m` (`42.45m` med); `#502` `319.33m` (park); `#495` `528.88m` (OOM)   |

**Not measured (`0412`, `0682`, `0683`):** `0/8` flows kept `todo/flow-*.log` (`0/32` across five batches); pre-flight,
Stage 1 turn, `execute -> PR open` inner split (`30.31 min` across `#505`–`#508`), per-reviewer latencies, resolver
inner splits (`#495`, `#502`), and container `ci_wait` vs LLM time remain `NOT_MEASURED`; `tokens` stays `null` across
`423` `ACT-CAL` rows (`0682`), and `held_out_pass_at_1` remains `NOT_MEASURED` (`0683`).

#### 2. Per-flow CI heads, cancellations, and churn (`#495`, `#502`, `#505`–`#509`, `#511`)

| PR (issue, model)            | CI heads / pure bk-sync | Total checks / cancelled (`macos`) | Failed | Review iters (full+scoped) | Observations                                                                                      |
| :--------------------------- | :---------------------: | :--------------------------------: | :----: | :------------------------: | :------------------------------------------------------------------------------------------------ |
| `HAC #495` (`0647`, Neon)    |        `10 / 7`         |           `174 / 23 (4)`           |  `6`   |    `3` + `2` resolvers     | `CF-0098` `4g` OOM park (`430m` wait for `#498`); `22` `fix->chore` canc; `agent_defaults` `352L` |
| `HAC #502` (`0672`, Neon)    |         `6 / 4`         |           `105 / 12 (2)`           |  `1`   |     `3` + `1` resolver     | `243.9m` S3 park; `11` `fix->chore` canc + `1` S4->5; `measure_agent_loop` left unwired (`0683`)  |
| `HAC #505` (`0676`, Neon)    |         `3 / 2`         |            `54 / 3 (1)`            |  `0`   |           `1+0`            | `40.27m` wall (`3.47m` `exec->PR`); `3` S4->5 canc; S5 `4.85m`; `LedgerLock` flake fixed          |
| `HAC #506` (`0678 s1`, Neon) |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `44.43m` wall (`6.82m` `exec->PR`); `return_typed_pct` `99.6 -> 99.9%`; `1` S4->5 canc            |
| `HAC #507` (`0677 s1`, Neon) |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `50.53m` wall (`9.70m` `exec->PR`); cut `review_loop.py` CC `29->17` (`904L`, `0684`)             |
| `HAC #508` (`0681`, Neon)    |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `56.52m` wall (`10.32m` `exec->PR`); S5 `5.82m`; green-CI stale `FIND-CI` auto-clear              |
| `HAC #509` (`0192 s2`, Neon) |         `3 / 2`         |            `54 / 3 (1)`            |  `0`   |           `1+0`            | `34.77m` wall (`0.67m` `exec->PR`); cut `_run_review_stage_body` CC `49-> <=15`, `N=10->6`        |
| `HAC #511` (`0176 b2`, Neon) |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `40.48m` wall (`0.60m` `exec->PR`); S5 `1.55m`; `unittest_imports` `183 -> 173` (`-10`)           |

- **Totals across the 8 flows:** `23/34` (`67.6%`) CI-tested heads were pure bookkeeping/sync, `45/603` (`7.5%`, down
  from `9.1%`) check-runs were cancelled (`8` on `macos-latest`), and `6/6` fresh Neon flows (`#505`–`#509`, `#511`)
  finished in `1+0` review iterations with `0` CI failures.

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10`)

1. **`holon-agentic-coder-ref-metadata#244`** (high, **new** — `CF-0100`..`CF-0102`): Reject harness issue refs, `< 40L`
   `module_budgets.json` headroom without `(new)` sibling modules, and unverified post-expansion numeric ratchets in
   `run_holon_flow.py` pre-flight (prevents `76m` Stage 4 impossible-ratchet halts and `~10m` Stage 2 aborts).
2. **`0682`** (high, open): Enable `--output-format json` in `AntigravityAgentRunner` so Stage 3 / `ACT-CAL` populate
   non-null `tokens` (`tokens_per_verified_merge` moves off `NOT_MEASURED`).
3. **`0684`** (normal, **new**): Split `agent_defaults.py` (`352L -> <= 300L`) and `entrypoint/review_loop.py`
   (`904L -> <= 650L`) to clear the `src.files_over_350` baseline regression (`21 -> 22`) and reduce `files_over_900`
   (`3 -> 2`).
4. **`0683`** (normal, **new**): Wire `sandbox_executor.benchmark` (`PassAtOneReport`) execution/reader into
   `ecosystem_audit.py` (`measure_agent_loop.py`) so `held_out_pass_at_1` moves off `NOT_MEASURED` (`0672` skipped AC2).
5. **`0443` Slice 2** (high, in-progress): Batch Stage 4 `chore(review)` ledger commits with `fix(review)` and Stage 5
   (`45` cancelled checks across this batch, incl. `22` on `#495` and `11` on `#502`).
6. **`0636`** (high, extended) & **`0533`** (high, in-progress): Configure `HOLON_LEDGER_BOT_TOKEN` to drain `519`
   pending fragments (`6,891` rows, `+96` vs baseline) and wire `mypy`/`pyright` into HAC CI.
7. **`0412`** (normal, extended) & **`0546`** (high, extended): Persist `todo/flow-*.log` (`0/32` across 5 batches),
   instrument the `3.47–10.32m` `execute -> PR open` concurrency spike, and warn on `< 40L` budget headroom in
   `intent-check`.
8. **`0675`** (normal, in-progress), **`0677` S2** (high, in-progress), **`0678` S2** (normal, in-progress), **`0176`
   B3+** (high, in-progress), **`0679`** (normal, in-progress): Complete the active decomposition, typing,
   wrapper-ratchet, and `unittest`-removal waves already in flight.

#### 4. Examined and found in order

- `#509` (`max_nesting` `10 -> 6`, `# noqa` `29 -> 27`), `#507` (`review_loop.py` CC `29 -> 17`), `#506`
  (`return_typed_pct` `99.6% -> 99.9%`), `#511` (`unittest_imports` `183 -> 173`), `#505` (`0` `LedgerLock` flakes
  post-merge), `#508` (green-CI stale `FIND-CI` clear), `#502` (`held_out_suite.py`), and `#495` (lazy `agy` discovery)
  all merged with `0` reverts (`0/50`) and improved `ev_error_median` (`14.415 -> 14.325`), `diff_lines_median`
  (`595.0 -> 588.5`), and `touch_set_recall_mean` (`0.858 -> 0.861`).
- `HAC/main` (`ca57b27f07`) passed `Test - Hygiene`, `Test - Integration`, `Docker Build`, and `CodeQL`, with
  `Test - Unit`, `Test - Stress`, and `Run Make` running/queued cleanly at audit time.

### 2026-12-03T11:43:42Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge (`6` target PRs merged in `holon-agentic-coder` since the `2026-12-03T07:24:40Z` entry /
  `f009800b7`: `#482` `69a6be173`, `#496` `d17425568`, `#498` `a6532ed97`, `#499` `dbc6cf9a3`, `#500` `2021b96f6`,
  `#501` `3fdece020`; last merged `HAC #501`, `COH #105` / `COH #104` unchanged at `28507d433` on `origin/main`). The
  next count of five starts here.
- **Evidence weighed:** `todo/ecosystem-audit-report-2026-12-03T11-43-42Z.json` (and
  `todo/ecosystem-audit-latest-hac.json`, `holon-agentic-coder@3fdece020` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a` and prior `f009800b7`), `holon-knowledge/ledger/pending/executions/*.jsonl` + `plans/*_calibration.md` on
  `origin/main`, GitHub PR / commit / check-run API records (`#482`, `#496`, `#498`–`#501`),
  `.subagent/flow_hac-*_state.json`,
  `apps/sandbox-executor/src/sandbox_executor/{agent_runner.py,turns.py,execution_notes_format.py,entrypoint/executor/outcome.py}`,
  `agy --help`, and `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0099`).
- **Coordinator ledger check (`CF-0001`..`CF-0099`, 100 rows incl. legacy `CF-0028` duplicate, `89.0%` repeat rate):**
  `1` new entry since `CF-0098`:
  - **`CF-0099`** (`resume-checkpoint`, `PR #496`, `0531` Slice 3): Stage 4 halted at iter 4 with `no-convergence`
    (`44.0 min` wasted across `3/3 APPROVED` iters 2–4 + `18/18` green CI) because stale `FIND-CI-001` stayed open in
    `carried_findings.py` with `rejection_reason=null`; already filed as Issue **`holon-agentic-coder#1288`** (`todo`).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-03T11-43-42Z.md](../docs/ecosystem-audit-report-2026-12-03T11-43-42Z.md) created
  at `2026-12-03T11:43:42Z`: `holon-agentic-coder` **`8.0 / 10`** (raw 12-aspect mean **`7.77 -> 7.98`**, `+0.21` real
  gain, rounded `8.0 / 10`; `8.1` on 10-aspect prior basis): Aspect 1 Architecture `6.9 -> 7.4` (`import_cycle_count`
  **`10 -> 7`** via `#500` + `flow/github -> launcher` broken via `#496`), Aspect 6 `7.5 -> 7.7`, Aspect 7 Verification
  `8.3 -> 8.5` (`tests.unittest_imports` **`191 -> 183`** via `#501`, beating baseline `184`!), Aspect 8 `9.0 -> 9.1`
  (`#498` `12g` memory limit), Aspect 9 `8.8 -> 9.0` (`#482` `org.holon.source-commit` provenance + preflight gate),
  Aspect 10 `8.1 -> 8.2`, Aspect 11 `8.0 -> 8.2`, Aspect 12 `6.8 -> 6.9`. Baseline latch moved to **8 improved, 6
  unchanged, 2 regressed** (`shallow_wrappers` `266 -> 278` via `#499` `turns.py` `+2`, `pending_fragment_files`
  `423 -> 495` / `6,689` rows; `unittest_imports` cleared its prior regression).
- **Issue created:** **`holon-agentic-coder#1289`** (high: emit structured JSON token usage from
  `AntigravityAgentRunner` via `--output-format json` + assistant text decoding so `0629` Slice 1+2 and `0665` actually
  populate non-null `tokens` in `executions.jsonl` and `ACT-CAL`).
- **Issues extended:** **`holon-agentic-coder#1286`** (`test_preflight.py` `870L -> 999L` via `#482` pushed
  `tests.files_over_900` `8 -> 9`), **`0675`** (`shallow_wrappers` `276 -> 278` via `#499` `turns.py`), **`0636`**
  (`pending_fragment_files` `477 -> 495` / `6,689` rows), **`0412`** (`0/6` `todo/flow-*.log`, `0/24` across 4
  consecutive batches; `duration_seconds_median` `743.7s` across 12 rows, `tokens` `null`), **`0443`** (`#482` `79`
  cancelled `fix->chore` checks across 7 passes + `#498`–`#501` `7` Stage 4->5 cancelled checks; `#488` `walk_cancelled`
  held `1.78–2.38 min` Stage 5 CI across `6/6` PRs), **`0408`** (`#496`
  `execution_notes_format.py:_warn_prettier_skipped` committed unformatted `E-1796268608`, causing `3` `hygiene` CI
  failures + `CF-0099`).

#### 1. Per-step timing table (`6` HAC flows `#482`, `#496`, `#498`–`#501`)

| Step                                                            | Count |   Median (min) |  Longest (min) | Class                                                                             |
| :-------------------------------------------------------------- | ----: | -------------: | -------------: | :-------------------------------------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                                |     0 | `not measured` | `not measured` | `not measured` (`0/6` `todo/flow-*.log`, `0412`)                                  |
| Stage 2 plan stage (intent commit -> plan commit)               |     6 |           4.95 |           7.85 | working (`#496` longest; `#498`–`#501` `3.07–4.97m`)                              |
| Stage 3 admission & sync (plan commit -> exec summary start)    |     6 |           0.80 |           1.68 | working (`#496` longest)                                                          |
| Stage 3 executor LLM turn (exec start -> last step commit)      |     6 |           9.95 |          52.37 | working (`#496` hit `CF-0097` `--pids-limit=512`; `#498`–`#501` `7.00–12.18m`)    |
| Stage 3 executor pre-push (last step -> `execute` commit)       |     6 |           4.54 |           8.58 | working (`#482` Opus longest)                                                     |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)    |     6 |           1.29 |           8.85 | unsplit/`not measured` (`0/6` logs; `#482` concurrent Opus burst `8.85m`)         |
| Stage 4 CI registration wait (PR open -> Exec CI first start)   |     6 |           0.10 |           1.10 | waiting on CI                                                                     |
| Stage 4 Exec CI span (PR open CI start -> end)                  |     6 |           6.78 |          22.28 | waiting on CI (`#498`–`#501` `6.42–6.88m`; `#482` `22.28m`)                       |
| Stage 4 total (`PR open` -> last `chore(review)` commit)        |     6 |           9.28 |         515.77 | work + CI + idle (`#498`–`#501` `7.95–9.32m`; `#482` `515.77m`, `#496` `223.38m`) |
| Stage 5 calibration work (last `chore(review)` -> `chore(cal)`) |     6 |           0.45 |           0.55 | working                                                                           |
| Stage 5 final-head CI reg wait (`chore(calibration)` -> CI)     |     6 |           0.24 |           0.25 | waiting on CI                                                                     |
| Stage 5 final-head CI wait (`chore(calibration)` span)          |     6 |           1.83 |           2.38 | waiting on CI (`6/6` macOS skipped via `#488`)                                    |
| Stage 5 total (last `chore(review)` -> final CI end)            |     6 |           2.59 |           3.05 | work + CI (`0` Stage 5 sync carry-over across all `6/6` PRs)                      |
| Final CI end -> Merge (human wait)                              |     6 |         206.50 |         223.67 | waiting on a human (batch merge at `11:25Z–11:27Z`)                               |
| Total wall (Intent -> Stage 5 CI end)                           |     6 |          34.81 |         550.10 | `#498`–`#501` `27.02–34.97m` (`33.41m` med); `#496` `290.98m`; `#482` `550.10m`   |

**Not measured (`0412`, `0629`, `0682`):** `0/6` flows kept `todo/flow-*.log` (`0/24` across four batches); pre-flight,
Stage 1 turn, `execute -> PR open` inner split, per-reviewer latencies, resolver inner splits, and container `ci_wait`
vs LLM time remain `NOT_MEASURED`; `tokens` stays `null` across `415` `ACT-CAL` rows until `0682` enables JSON output on
`AntigravityAgentRunner` and flows execute on `#499`+.

#### 2. Per-flow CI heads, cancellations, and churn (`#482`, `#496`, `#498`–`#501`)

| PR (issue, model)                 | CI heads / pure bk-sync | Total checks / cancelled (`macos`) | Failed | Review iters (full+scoped) | Observations                                                                                 |
| :-------------------------------- | :---------------------: | :--------------------------------: | :----: | :------------------------: | :------------------------------------------------------------------------------------------- |
| `HAC #482` (`0652`, Opus -> Neon) |        `44 / 36`        |          `759 / 93 (25)`           |  `0`   |    `25 Opus + 1+4 Neon`    | `79` canc on `7` `fix->chore` double pushes (`0443`); `test_preflight` `870->999L` (`0679`)  |
| `HAC #496` (`0531 s3`, Neon)      |         `9 / 7`         |           `162 / 3 (2)`            |  `3`   |     `1+4` (2nd resume)     | `52.37m` S3 (`CF-0097`), `3x` `hygiene` on `E-1796268608` (`0408`), `44m` `CF-0099` (`0681`) |
| `HAC #498` (`0674`, Neon)         |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `27.02m` wall; S5 `1.80m` via `#488`; `1` canc on S4->5 double push (`0443`)                 |
| `HAC #499` (`0629 s2`, Neon)      |         `3 / 2`         |            `54 / 3 (1)`            |  `0`   |           `1+0`            | `32.17m` wall; S5 `2.32m` via `#488`; `3` canc on S4->5 double push; `turns.py` `+2` wrap    |
| `HAC #500` (`0531 s4`, Neon)      |         `3 / 2`         |            `54 / 1 (0)`            |  `0`   |           `1+0`            | `34.65m` wall; S5 `1.78m` via `#488`; broke `3` two-module cycles (`10 -> 7` SCCs)           |
| `HAC #501` (`0176 b1`, Neon)      |         `3 / 2`         |            `54 / 2 (1)`            |  `0`   |           `1+0`            | `34.97m` wall; S5 `2.38m` via `#488`; `unittest_imports` `191 -> 183` (below `184` base)     |

- **Totals across the 6 flows:** `51/65` (`78.5%`) CI-tested heads were pure bookkeeping/sync (`15/21 = 71.4%` excluding
  `#482`), `103/1,137` (`9.1%`, down from `13.7%`) check-runs were cancelled (`29` on `macos-latest`), and `6/6` Stage 5
  `chore(calibration)` heads finished in `1.78–2.38 min` (`1.83 min` med) via `#488`.

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10`)

1. **`0682`** (high, **new**): Enable `--output-format json` (and clean assistant-text decoding) in
   `AntigravityAgentRunner` (`agent_runner.py` / `turns.py`) so `0629` Slice 1+2 and `0665` actually record non-null
   `tokens` across live `gemini-4-neon` flows instead of remaining `NOT_MEASURED`.
2. **`0681`** (high, todo — `CF-0099`): Auto-clear stale `FIND-CI-*` carried findings in `carried_findings.py` when head
   CI is green before/after pre-iteration resolver passes (`44.0 min` saved on PRs like `#496`).
3. **`0408`** (high, todo — extended): Fail closed in Stage 3 (`execution_notes_format.py` / `outcome.py`) when Prettier
   fails rather than warning and committing unformatted `executions/E-*.md` (`3` CI `hygiene` failures on `#496`).
4. **`0675`** (normal, in-progress): Wire `scripts/check_shallow_wrappers.py` across all source trees into `task lint`
   and reduce `shallow_wrappers` below the `266` baseline (now `278` after `#499` `turns.py` `+2`).
5. **`0676`** (high, todo): Eliminate remaining `LedgerLock(timeout=10.0)` contention flake in
   `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave`.
6. **`0443` Slice 2** (high, in-progress): Batch Stage 4 `chore(review)` ledger commits with `fix(review)` and Stage 5
   (`79` cancelled checks on `#482` + `7` across `#498`–`#501`).
7. **`0679`** (normal, todo — extended): Split all `9` `>900L` test files (now including `test_preflight.py` `999L` from
   `#482`) below `800L` and migrate off `unittest`.
8. **`0636`** (high, todo — extended): Configure `HOLON_LEDGER_BOT_TOKEN` and drain `495` pending ledger fragments
   (`6,689` rows, `+72` files vs baseline `423`).
9. **`0412`** (normal, todo — extended) & **`0629` Slice 3** (normal, in-progress): Preserve `todo/flow-*.log` (`0/24`
   across 4 batches), record inner Stage 1/4 timings, and persist Stage 2/4/5 token totals in `FlowContext` /
   `P-*_calibration.md`.

#### 4. Examined and found in order

- `PR #498`–`#501` proved the `gemini-4-neon` + `#488` `walk_cancelled` steady state: `4/4` flows finished in
  `27.02–34.97 min` (`33.41 min` med) with `1+0` review passes, `0` CI failures, and `1.78–2.38 min` Stage 5 CI waits.
- `PR #500` (`10 -> 7` SCCs), `PR #496` (`flow/github -> launcher` broken), `PR #501` (`unittest_imports` `191 -> 183`,
  clearing baseline `184`), `PR #482` (`org.holon.source-commit` provenance), `PR #498` (`DEFAULT_MEMORY_LIMIT="12g"`),
  and `PR #499` (`AuthoringOutcome` + Stage 3 token ledger wiring) all merged cleanly with `0` reverts and improved
  `touch_set_precision_mean` (`0.939`), `touch_set_recall_mean` (`0.858`), and `ev_error_median` (`14.415`).
- the retired task-file checker, `check_failure_ledger.py`, and `check_main_worktrees.py` all passed cleanly (`0`
  chronological or malformed ledger errors; legacy `CF-0028` duplicate at row 38 remains documented in
  `KNOWN_LEGACY_DUPLICATES`).

### 2026-12-03T07:24:40Z — Fifth-Merge Audit (`holon-agentic-coder`)

- **Trigger:** fifth merge (`6` target PRs merged in `holon-agentic-coder` since the `2026-12-03T02:53:45Z` entry /
  `c8582cc`: `#490` `542ff14a8`, `#491` `02b275202`, `#492` `fc4d1654d`, `#493` `33cfbed74`, `#494` `2278e5d1e`, `#497`
  `f009800b7`; last merged `HAC #497`, `COH #105` / `COH #104` unchanged on `origin/main`). The next count of five
  starts here.
- **Evidence weighed:** `todo/ecosystem-audit-latest-hac.json` (`holon-agentic-coder@f009800b7` vs
  `todo/ecosystem-baseline-hac.json` at `c176d4a3a`),
  `holon-knowledge/ledger/pending/{intents,plans,executions}/*.jsonl`
  - `executions/E-*.md` on `origin/main`, GitHub PR/commit/check-run/workflow API records (`#490`–`#494`, `#497`, open
    `#482`/`#495`/`#496`, `HAC/main`), `.subagent/flow_hac-*_state.json`, `pyproject.toml`,
    `scripts/check_shallow_wrappers.py`, and `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0098`).
- **Coordinator ledger check (`CF-0001`..`CF-0098`, 99 rows total, `88.9%` repeat rate):** `4` new rows since `CF-0094`
  (`brief` category rose `14 -> 18`):
  - **`CF-0095`** (`PR #481`, `0647`, `223.7 min` / 25 Stage 4 iters): omitted import-time consumer `agent_defaults.py`
    (`RUNNER_CAPABILITIES`) + `cli/commands/models.py` (extended `0546`).
  - **`CF-0096`** (`PR #476`, `0656`, 25 Stage 4 iters): omitted `calibration_format.py` + `tests/flow/conftest.py` when
    reusing private `_prettier_failure` (extended `0546`).
  - **`CF-0097`** (`PR #490`): `--pids-limit=512` crashed `0656` Stage 3 & wedged `0531` (`40+m`), resolved by `#497`
    (`DEFAULT_PIDS_LIMIT = 4096`).
  - **`CF-0098`** (`PR #490` -> `PR #495`): `DEFAULT_MEMORY_LIMIT = "4g"` OOM-killed `0647` Stage 4 (`exit code -9`),
    tracked in `0674` (`in-progress`).
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) refreshed
  at `2026-12-03T07:24:40Z`: `holon-agentic-coder` **`8.0 / 10`** (`+0.1` overall; Aspect 3 Complexity `6.0 -> 7.0` as
  `max_cc` dropped **`222 -> 51`** via `#494`, Aspect 5 Self-Doc `8.8 -> 9.0` as `other_prose` dropped **`114 -> 64`**,
  Aspect 6 `7.3 -> 7.5`, Aspect 9 `8.7 -> 8.8`, Aspect 12 `6.4 -> 6.8` as `#488` cut Stage 5 `chore(calibration)` CI to
  `2.13 min` med and `duration_seconds_median` moved off `NOT_MEASURED` to `588.4s`; `broad_except` `148 -> 147` and
  `silent_except_pass` `9 -> 8` via `#492`; **3 baseline latch regressions**: `shallow_wrappers` `266 -> 276`,
  `unittest_imports` `184 -> 191`, `pending` `423 -> 477` files / `6,128` rows).
- **Issues created:** **`holon-agentic-coder#1282`** (normal: wire `scripts/check_shallow_wrappers.py` across all source
  trees into `task lint` and reduce `shallow_wrappers` below `266`), **`0676`** (high: eliminate recurring `LedgerLock`
  `10s` contention flake in `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` seen on `#494`
  after `#489`).
- **Issues extended:** **`holon-agentic-coder#1007`** (`unittest_imports` `190 -> 191` via `#492` `test_git_error.py`),
  **`holon-agentic-coder#1161`** (`3/6` sync PRs `#491`–`#493` hit `35.25 min` Stage 5 carry-over CI after `#488` cut
  `chore(calibration)` to `1.90–3.05 min`), **`0443`** (`33` cancelled `fix(review)` checks across `3/3` resolver runs
  `#491`, `#492`, `#494`), **`0412`** (`0/6` `todo/flow-*.log`, `0/18` across 3 batches; `duration_seconds` now
  populated, `tokens` `NOT_MEASURED`), **`0533`** (confirmed 0 static typecheckers in `pyproject.toml`/CI; `mypy` hit
  was `.mypy_cache`), **`0546`** (`CF-0095` & `CF-0096` import-time / private-helper scope blind spots), **`0636`**
  (pending fragments `459 -> 477` files / `6,128` rows).

#### 1. Per-step timing table (`6` HAC flows `#490`–`#494`, `#497`, all `antigravity-agent / gemini-4-neon`)

| Step                                                            | Count |   Median (min) |  Longest (min) | Class                                                                   |
| :-------------------------------------------------------------- | ----: | -------------: | -------------: | :---------------------------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                                |     0 | `not measured` | `not measured` | `not measured` (`0/6` `todo/flow-*.log`, `0412`)                        |
| Stage 2 plan stage (intent ledger -> plan ledger)               |     6 |           3.34 |           6.39 | working (`#494` longest)                                                |
| Stage 3 admission & sync (plan commit -> exec ledger start)     |     6 |           0.77 |           1.42 | working (`#494` longest)                                                |
| Stage 3 executor LLM turn (exec start -> last step commit)      |     6 |           8.59 |          29.52 | working (`#494` longest)                                                |
| Stage 3 executor pre-push (last step -> `execute` commit)       |     6 |           2.35 |           7.83 | working (`#494` hit `test_ledger_lock` flake, `0676`)                   |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)    |     6 |           1.24 |           4.23 | unsplit/`not measured` (`0/6` logs; `#494` had `chore(sync)`)           |
| Stage 4 CI registration wait (PR open -> Exec CI first start)   |     6 |           0.10 |           0.23 | waiting on CI                                                           |
| Stage 4 review pass (iter 1, PR open -> eval end + CI wait)     |     6 |           9.48 |          13.94 | working + container `ci_wait` (Exec CI `5.58–9.55 min`)                 |
| Stage 4 resolver fix (eval end -> `fix(review)` commit)         |     3 |           7.72 |           9.87 | working (`#491` `9.87m`, `#492` `7.72m`, `#494` `7.39m`)                |
| Stage 4 resolver post-commit (`fix(review)` -> `chore(review)`) |     3 |           0.47 |           3.15 | working (`#491` `3.15m`, `#492` `0.47m`, `#494` `0.37m`)                |
| Stage 4 review pass (iter 2, `chore(review)` -> approved)       |     3 |           7.98 |          16.76 | working + container `ci_wait` (`#492` `16.76m`)                         |
| Stage 4 dual-post & loop end (`approved` -> `chore(review)`)    |     6 |           0.02 |           0.04 | working                                                                 |
| Stage 5 `target_sync` + carry-over CI wait (`#491`–`#493`)      |     3 |           7.40 |          21.55 | work + carry-over CI (`#492` `21.55m`, `0383`)                          |
| Stage 5 calibration work (report, reconcile, promote)           |     6 |           0.47 |           0.52 | working (excl. carry-over CI wait)                                      |
| Stage 5 final-head CI reg wait (`chore(calibration)` -> CI)     |     6 |           0.24 |           0.53 | waiting on CI                                                           |
| Stage 5 final-head CI wait (`chore(calibration)` span)          |     6 |           2.13 |           3.05 | waiting on CI (`6/6` macOS skipped via `#488`)                          |
| Stage 5 total (`chore(review)` exit -> final CI end)            |     6 |           6.90 |          24.23 | work + CI (`#491`–`#493` carry-over; `#490`/`#494`/`#497` `2.65–3.52m`) |
| Final CI end -> Merge (human wait)                              |     6 |         180.40 |         217.23 | waiting on a human (`#490` `1.63m`; batch `#491–#497` `152–217m`)       |
| Total wall (Intent -> Stage 5 CI end)                           |     6 |          47.54 |          77.85 | `23.74–77.85 min` (ACT-CAL `dur_med = 588.4s` / `9.81m`)                |

**Not measured (`0412`, `0629`):** `0/6` flows wrote `todo/flow-*.log` (`0/18` across three batches), leaving
pre-flight, Stage 1 turn, `execute -> PR open` inner split, per-reviewer latencies, resolver inner splits, and container
`ci_wait` vs LLM time `NOT_MEASURED`; `tokens`, `tool_call_failure_rate`, and `context_compaction_loss` remain
`NOT_MEASURED` (`0629` Slice 2).

#### 2. Impact of `#488` (`walk_cancelled`) and per-flow churn (`2026-12-03`)

| PR (issue, model)            | CI heads / bk heads | Total checks / cancelled (`macos`) | Review iters (full+scoped) | Non-defect churn & Stage 5 CI wait                                                                              |
| :--------------------------- | :-----------------: | :--------------------------------: | :------------------------: | :-------------------------------------------------------------------------------------------------------------- |
| `HAC #490` (`0532 s3`, Neon) |       `3 / 2`       |           `54 / 10 (3)`            |           `1+0`            | `+27s` S4->5 push cancelled `10` checks on `chore(review)`; **`#488` skipped Stage 5 in `2.53m`**               |
| `HAC #491` (`0666`, Neon)    |       `7 / 5`       |           `108 / 17 (5)`           |           `1+1`            | `fix->chore` canc `11`; S5 `sync` `7.40m` carry-over (canc `6`); Stage 5 `chore(calibration)` **`2.28m`**       |
| `HAC #492` (`0534 s2`, Neon) |       `7 / 5`       |           `105 / 20 (4)`           |           `1+1`            | CodeQL catch `044631337`; `fix->chore` canc `11`; S5 `sync` `21.55m` carry-over (canc `9`); Stage 5 **`1.98m`** |
| `HAC #493` (`0629 s1`, Neon) |       `5 / 4`       |            `75 / 6 (3)`            |           `1+0`            | S5 `sync` `6.30m` carry-over (canc `6`); Stage 5 `chore(calibration)` **`3.05m`**                               |
| `HAC #494` (`0192 s1`, Neon) |       `5 / 4`       |           `87 / 12 (2)`            |           `1+1`            | `1` S3 `test_ledger_lock` flake (`0676`); `fix->chore` canc `11`; `+31s` S4->5 (`1` canc); Stage 5 **`1.90m`**  |
| `HAC #497` (`0673`, Neon)    |       `3 / 2`       |            `54 / 1 (0)`            |           `1+0`            | `0` S3 test failures; `+29s` S4->5 (`1` canc); Stage 5 `chore(calibration)` **`1.92m`**                         |

- **Totals across the 6 flows:** `22/30` (`73.3%`) CI-tested heads were bookkeeping/sync commits; `66/483` (`13.7%`,
  down from `18.9%`) check-runs were cancelled (`17` on `macos-latest`), including `33` from Stage 4 `fix(review)` ->
  `chore(review)` double pushes (`0443` Slice 2) and `12` from Stage 4->5 double pushes; `35.25 min` of Stage 5
  `target_sync` carry-over CI ran across `#491`–`#493` (`0383`), while all `6/6` final `chore(calibration)` heads
  finished in `1.90–3.05 min` (`2.13 min` med) via `#488`.

#### 3. Ranked suggestions (focused on `holon-agentic-coder` toward `9.5+ / 10`)

1. **`0674`** (high, in-progress — `CF-0098`): Raise `DEFAULT_MEMORY_LIMIT` from `"4g"` to `"12g"` in `containers.py` so
   18-core `pytest -n auto` + `agy` stop OOM-killing Stage 4 resolvers.
2. **`0676`** (high, new): Eliminate remaining `LedgerLock(timeout=10.0)` contention flake in
   `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` (`PR #494` recurrence after `#489`).
3. **`0443` Slice 2 & `0383`** (high, extended): Eliminate Stage 4 `fix(review)` -> `chore(review)` double pushes (`33`
   cancelled checks) and Stage 5 `sync` + `chore(calibration)` double CI waits (`35.25 min` carry-over across
   `#491`–`#493`).
4. **`0531` & `0192` Slice 2** (high, in-progress): Finish `flow/github -> launcher` (`PR #496`), break remaining `10`
   SCCs, decompose `planner.py:main` (`CC=51`), `ExecutionRun`, and `flow/stages/review.py:_run_review_stage_body`
   (`CC=49`, nesting `10`) to move Aspects 1, 3, and 6 toward `9.5+`.
5. **`0533`** (high, extended): Wire `mypy` or `pyright` into HAC CI (confirmed 0 typecheckers in `pyproject.toml`/CI)
   and align `env_registry` runtime usage (`Aspect 4`).
6. **`0675`** (normal, new): Wire `scripts/check_shallow_wrappers.py` across all source trees (`apps/*/src`, `scripts/`,
   `integration_test/`) into `task lint`, and collapse wrappers below the `266` baseline (`276` today; Aspects 2 & 11).
7. **`0176` & `0636`** (high, extended): Close the other two baseline latch regressions — eliminate `191` `unittest`
   imports (`+1` from `#492`) and configure `HOLON_LEDGER_BOT_TOKEN` to drain `477` pending fragments / `6,128` rows.
8. **`0629` Slice 2, `0412`, `0672` & `0546`** (normal/high, `0412`/`0546` extended): Persist `TurnResult` tokens into
   `FlowContext`/`ACT-CAL` (`0629` Slice 2), own `todo/flow-<slug>.log` (`0412`), wire held-out `Pass@1` (`0672`), and
   add import-time/private-helper scope checks to `intent-check` (`0546`, `CF-0095`/`CF-0096`).

#### 4. Examined and found in order

- `HAC/main` (`f009800b7`) is 100% green across all 7 workflows (`Test - Unit`, `Test - Stress`, `Test - Integration`,
  `Test - Hygiene`, `Run Make`, `Docker Build`, `Push on main`), with `0/50` reverts and `0` bare `except:` catches.
- `#494` cut `max_cc` `222 -> 51` (`-171.0`), cut `other_prose_comments` `114 -> 64` (`-50`), and cut complexity
  `# noqa` baseline `142 -> 139`; `#492` cut `broad_except` `148 -> 147` and `silent_except_pass` `9 -> 8`.
- `#488` (`walk_cancelled`) verified 100% live across `6/6` PRs (`chore(calibration)` CI `1.90–3.05 min`), `#485`
  populated `ACT-CAL` `duration_seconds` (`588.4s` med), and `touch_set_precision_mean` rose to `0.938` (`+0.003` vs
  baseline).

### 2026-12-03T02:53:45Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`7` target PRs merged in `holon-agentic-coder` since the `2026-12-03T01:14:04Z` entry /
  `9f9d722`: `#483` `0296f4fba`, `#484` `9a66c1921`, `#485` `c41c015bf`, `#486` `971d467a9`, `#487` `6a5c4531f`, `#488`
  `c106236ee`, `#489` `0c4f9a68d`; plus `holon-coherence` `#104` `28507d433` merged at `02:42:12Z` on `origin/main`
  while local `COH/main` stays at `#105` `3a23cfade`; last merged `HAC #489`, `COH #105` / `COH #104` on `origin/main`).
  The next count of five starts here.
- **Evidence weighed:** `holon-knowledge/ledger/pending/{intents,plans,executions}/*.jsonl`, `plans/*/P-*.md` +
  `executions/E-*.md` on `origin/main`, GitHub PR/commit/check-run/workflow API records (`#483`–`#489`, open HAC
  `#476`/`#481`/`#482`, `HAC/main` + `COH/main` runs), `.subagent/flow_hac-*_state.json`, `ecosystem_audit.py` on
  throwaway detached `origin/main` worktrees (`holon-agentic-coder@0c4f9a68d` vs `todo/ecosystem-baseline-hac.json` at
  `c176d4a3a`; `holon-coherence@28507d433`), and `.agents/ledger/coordinator-failures.jsonl` (`CF-0001`..`CF-0094`).
- **Coordinator ledger check (`CF-0001`..`CF-0094`, 95 rows total, `88.4%` repeat rate):** `1` new row since
  `2026-12-03T01:14:04Z` — **`CF-0094`** (`2026-12-03T01:46:59Z`, category **`brief`**, now `14` rows): Wave 1 and Wave
  2 HAC flows (`#475`–`#487`, `12` flows) were launched on `claude-agent / claude-opus-5-5` instead of
  `antigravity-agent / gemini-4-neon` because `holon doctor` (`validate=True`, Issue `holon-agentic-coder#1263`, open
  `PR #481`) rejected `gemini-4-neon` even though `run_preflight_probe('antigravity-agent', 'gemini-4-neon')` passes
  (`#488`, `#489`). Logged **`0671`** (`high`) to enforce `antigravity-agent` default / `run_preflight_probe` in
  `run_holon_flow.py` and `flow_gates.py`. Prior repeat categories (`intent-scope` `30`, `overlap-scheduling` `21`,
  `readiness-check` `9`, `resume-checkpoint` `6`) remain open under `0648`, `0628`, `0655`, `0656`, `0654`.
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) refreshed
  at `2026-12-03T02:52:52Z`: `holon-agentic-coder` **`7.9 / 10`** (`+0.2` across all `12` aspects; `7.8` 10-aspect prior
  basis; `440` non-test files / `63,660L`, `unpinned_actions` `36 -> 0` via `#487`, `test_review_loop.py` `2,577L` split
  `<900L` via `#486`, Stage 3 load flakes fixed via `#489`, `docstrings` `403 -> 402`, `# why:` `716 -> 723`,
  `touch_precision` `0.936 -> 0.937`; **3 baseline latch regressions**: `shallow_wrappers` `266 -> 274` (`+8`),
  `unittest_imports` `187 -> 190` (`+6` vs base), `pending` `438 -> 459` files / `5,973` rows); `holon-coherence`
  **`8.3 / 10`** (`+0.1` across all `12` aspects; `8.4` 10-aspect prior basis; `#104` locked `BASELINE_CYCLE_EDGES={}`
  at `0` package cycles and `main` `28507d433` is 100% green across all `5` workflows; `83` non-test files / `13,140L`,
  `0 / 0 / 0` docstrings/comments, `132` pending fragments, `16` chrono violations).
- **Issues created:** **`holon-agentic-coder#1278`** (high: `CF-0094` repeat — enforce `antigravity-agent` default &
  `run_preflight_probe` in `run_holon_flow.py`/`flow_gates.py`), **`0672`** (normal: wire a held-out Pass@1 task suite &
  `PassAtOneReport` reader into `ecosystem_audit.py` using `#484`'s `benchmark/pass_at_1.py`).
- **Issues extended:** **`holon-agentic-coder#837`** (`0/7` flows logged `todo/flow-*.log`, `0/12` across two batches;
  `6.63 m` med Opus vs `0.73 m` med Neon `execute -> PR create` gap), **`0383`** (`3/7` PRs `#485`–`#487` hit `11.55 m`
  med / `26.28 m` max Stage 5 carry-over CI + `#483` `9.53 m` full macOS Stage 5 CI before `#488` landed), **`0176`**
  (`unittest_imports` `187 -> 190` via `#486`), **`0636`** (HAC pending `438 -> 459` files / `5,973` rows), **`0620`**
  (Coherence pending `129 -> 132` files / `1,389` rows + `16` chrono violations).

#### 1. Per-step timing table (`7` HAC flows `#483`–`#489`, `5` `claude-opus-5-5` vs `2` `gemini-4-neon`)

| Step                                                            | Count | Med All (Opus / Neon) (min) |  Longest (min) | Class                                                         |
| :-------------------------------------------------------------- | ----: | :-------------------------: | -------------: | :------------------------------------------------------------ |
| Pre-flight & Stage 1 intent turn                                |     0 |       `not measured`        | `not measured` | `not measured` (`0/7` `todo/flow-*.log`, `0412`)              |
| Stage 2 plan stage (intent ledger -> plan ledger)               |     7 |     4.48 (3.31 / 4.97)      |           6.58 | working (`#487` longest)                                      |
| Stage 3 admission & sync (plan commit -> exec start)            |     7 |     0.90 (0.82 / 1.09)      |           1.26 | working (`#488` longest)                                      |
| Stage 3 executor LLM turn (exec start -> last step)             |     7 |     6.34 (6.34 / 5.82)      |           8.77 | working (`#486` longest)                                      |
| Stage 3 executor pre-push (last step -> `execute`)              |     7 |     3.73 (4.53 / 1.28)      |           8.57 | working (`#483`/`#484`/`#486` `test_ledger_lock`)             |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)    |     7 |     5.42 (6.63 / 0.73)      |           9.35 | unsplit/`not measured` (`0/7` logs; Opus vs Neon)             |
| Stage 4 CI registration wait (PR open -> Exec CI start)         |     7 |     0.13 (0.13 / 0.15)      |           0.22 | waiting on CI                                                 |
| Stage 4 review pass (iter 1, PR open -> eval end + CI wait)     |     7 |     7.85 (11.40 / 7.47)     |          13.71 | working + container `ci_wait` (Exec CI `6.63–13.60m`)         |
| Stage 4 resolver fix (eval end -> `fix(review)` commit)         |     5 |     5.42 (6.00 / 5.42)      |          15.91 | working (`#484`,`#485`,`#486`x2 incl. pre-push fail,`#489`)   |
| Stage 4 resolver post-commit (`fix(review)` -> `chore(review)`) |     5 |     0.57 (1.58 / 0.35)      |           3.37 | working (`#484` `3.37 m`; `#486` i1 `0.52 m`)                 |
| Stage 4 review pass (iter 2+, `chore(review)` -> eval end)      |     5 |     7.17 (9.33 / 7.11)      |          12.74 | working + container `ci_wait` (`#484`,`#485`,`#486`x2,`#489`) |
| Stage 4 dual-post & loop end (last eval -> `chore(review)`)     |     7 |     0.14 (0.15 / 0.13)      |           0.34 | working                                                       |
| Stage 5 `target_sync` + carry-over CI wait (`#485`–`#487`)      |     3 |      11.55 (11.55 / —)      |          26.28 | `0.22–0.30 m` sync + `7.05–26.28 m` carry-over CI             |
| Stage 5 calibration work (report, reconcile, promote)           |     7 |     0.43 (0.49 / 0.42)      |           0.58 | working (excl. carry-over CI wait)                            |
| Stage 5 final-head CI reg wait (`chore(calibration)` -> CI)     |     7 |     0.25 (0.27 / 0.24)      |           0.32 | waiting on CI                                                 |
| Stage 5 final-head CI wait (`chore(calibration)` span)          |     7 |     2.18 (1.93 / 2.30)      |           9.53 | waiting on CI (`#483` full macOS; `#484`–`#489` skip)         |
| Stage 5 total (Review Loop end -> final CI end)                 |     7 |    10.37 (10.50 / 2.95)     |          29.43 | work + CI (`#485`–`#487` carry-over; `#483` full CI)          |
| Final CI end -> Merge (human wait)                              |     7 |    27.02 (27.02 / 19.89)    |          45.93 | waiting on a human                                            |
| Total wall (Intent -> Stage 5 CI end)                           |     7 |    47.49 (59.59 / 30.95)    |          84.38 | Opus `46.07–84.38 m` vs Neon `23.14–38.75 m`                  |

**Not measured (`0412` extended, `0665`/`0629`):** `0/7` flows kept `todo/flow-*.log` (`0/12` consecutive), leaving
pre-flight, Stage 1 turn, `execute -> PR create` inner split (`6.63 m` med Opus vs `0.73 m` med Neon), per-reviewer
latencies, resolver inner split, container `ci_wait` vs LLM time, and wrapper post-verify unmeasured. `#485` (`0665`)
wired Stage 5 `ACT-CAL` readers for `elapsed_seconds`/`tokens`/`tool_call_failures`, but merged after `#488`/`#489`
calibrated, so `duration_seconds` and `tokens` remain `null` across all `403` `ACT-CAL` rows on `origin/main`.

#### 2. Impact of `#483` and `#488`, plus per-flow churn (`2026-12-03`)

- **`#483` (`0661`, `180 s` fixed-head CI settle cap, merged `01:36:47Z`):** Landed cleanly; the `3` subsequent resolver
  passes (`#486` x2, `#489`) ran after prior CI had already completed (`2.42–9.47 m`), so none hit a `>180 s` fixed-head
  stall during this batch.
- **`#488` (`0443`/`0383`, `walk_cancelled`, merged `02:40:54Z`):** Landed at batch end after `#483`–`#489` finished, so
  all `4` non-sync flows in this batch (`#483`, `#484`, `#488`, `#489`) still hit the `+24–31 s` Stage 4->5 double push
  and cancelled `chore(review)` checks (`#483` `11/15` cancelled -> `9.53 m` full macOS Stage 5 CI; `#484`/`#488`/`#489`
  `unit` skip completed before `chore(calibration)` cancelled `hygiene`, skipping Stage 5 in `1.88–2.42 m`).

| PR (issue, model)             | CI heads / bk heads | Total checks / cancelled (`macos`) | Review iters (full+scoped) | Non-defect churn & Stage 5 CI wait                                                                              |
| :---------------------------- | :-----------------: | :--------------------------------: | :------------------------: | :-------------------------------------------------------------------------------------------------------------- |
| `HAC #483` (`0661`, Opus 5.5) |       `3 / 3`       |           `51 / 11 (2)`            |           `1+0`            | `4` Stage 3 `test_ledger_lock` flakes (`8.57 m` pre-push); `+31s` `4->5` push canc `chore(review)`; S5 `9.53 m` |
| `HAC #484` (`0664`, Opus 5.5) |       `5 / 4`       |           `87 / 12 (2)`            |           `1+1`            | `3` Stage 3 `test_ledger_lock` flakes (`8.13 m` pre-push); `+31s` `4->5` push (`1` canc); Stage 5 `1.88 m` skip |
| `HAC #485` (`0665`, Opus 5.5) |       `7 / 6`       |           `116 / 32 (6)`           |           `1+1`            | `9.35 m` `execute->PR`; `target_sync` canc `21` checks + `11.55 m` carry-over CI; Stage 5 skip `2.55 m`         |
| `HAC #486` (`0663`, Opus 5.5) |      `10 / 8`       |           `156 / 33 (6)`           |           `1+2`            | `1` S3 + `3` S4 `test_ledger_lock` flakes (halted iter 1 resolver `+5.5 m`); `7.05 m` carry-over; S5 `1.92 m`   |
| `HAC #487` (`0662`, Opus 5.5) |       `5 / 4`       |           `83 / 19 (4)`            |           `1+0`            | `target_sync` canc `19` checks + `26.28 m` carry-over (`~19 m` `macos-latest` queue); Stage 5 skip `1.93 m`     |
| `HAC #488` (`0443`, Neon)     |       `3 / 2`       |            `54 / 1 (0)`            |           `1+0`            | `0` Stage 3 flakes; `+24s` `4->5` push cancelled `hygiene` (`1` canc); Stage 5 skip `2.42 m`                    |
| `HAC #489` (`0667`, Neon)     |       `5 / 3`       |           `87 / 12 (2)`            |           `1+1`            | `0` Stage 3 flakes; `+25s` `4->5` push cancelled `hygiene` (`1` canc); Stage 5 skip `2.18 m`                    |

- **Totals across the 7 flows:** `30/38` (`78.9%`) CI-tested heads were bookkeeping/sync commits, `120/634` (`18.9%`)
  check-runs were cancelled (`22` on `macos-latest`), `11` Stage 3/4 `test_ledger_lock` flakes occurred across `3/5`
  concurrent Opus runs (`0/2` on Neon), and `44.88 min` of Stage 5 `target_sync` carry-over CI ran across `#485`–`#487`.

#### 3. Ranked suggestions

1. **`0671`** (high, new — `CF-0094` repeat): Refuse unapproved `--agent claude-agent` launches in `run_holon_flow.py` /
   `flow_gates.py` unless `HOLON_MAINTAINER_AUTH` is set or `run_preflight_probe('antigravity-agent', 'gemini-4-neon')`
   fails / is in cooldown (prevents `12`-flow Opus quota burn; Neon ran `30.95 m` med wall vs Opus `59.59 m`).
2. **`0383`** & **`0443`** (high, `0383` extended): Eliminate the Stage 4->5 `+24–31 s` double push and Stage 5 double
   carry-over CI wait (`44.88 m` across `#485`–`#487` + `9.53 m` full macOS CI on `#483`), and verify `#488`'s
   `walk_cancelled` fix on live flows.
3. **`0668`** (high, existing): Port `HAC #478`'s `ubuntu-latest` `macOS gate` to `holon-coherence` (`make.yml`,
   `test-unit.yml`) so Coherence bookkeeping pushes never claim `macos-latest` runners.
4. **`0412`** (normal, extended): Have `run_holon_flow.py` own and append `todo/flow-<slug>.log` with UTC timestamps
   (`0/7` here, `0/12` consecutive) so the `6.63 m` Opus vs `0.73 m` Neon `execute -> PR` gap and inner steps become
   measurable.
5. **`0636`** & **`0620`** (high, extended): Configure `HOLON_LEDGER_BOT_TOKEN` and drain `459` HAC (`0636`) + `132`
   Coherence (`0620`, plus `16` chrono violations) pending ledger fragments.
6. **`0176`** (high, extended): Remove all `unittest` imports (`187 -> 190` via `#486` split, `+6` over baseline `184`).
7. **`0672`** (normal, new): Wire a held-out Pass@1 task suite and `PassAtOneReport` reader into `ecosystem_audit.py`
   using `#484`'s `benchmark/pass_at_1.py` so `held_out_pass_at_1` moves off `NOT_MEASURED`.
8. **`0669`**, **`0670`**, **`0637`**, **`0585`** (normal, existing): Coherence SHA-pinning (`27` actions), Coherence
   `test_mitm_addon_sse.py` split (`1,316L`), and stale/orphaned `module_budgets.json` override pruning.

#### 4. Examined and found in order

- `HAC/main` (`0c4f9a68d`) and `COH/main` (`28507d433`, `#104`) have `0/50` reverts and `0` bare `except:` catches;
  `COH/main` is 100% green across all `5` workflows and locked `test_import_cycle_ratchet.py` at `0` package cycles.
- `HAC #487` eliminated all `36` unpinned GitHub Actions across `13` workflows (`0` unpinned), `#486` removed the last
  `>1,000L` HAC test file (`test_review_loop.py` `2,577L` -> max `964L`), `#489` fixed Stage 3 `test_ledger_lock` /
  `test_process_reaper` load flakes, `docstrings` dropped `403 -> 402`, `# why:` grew `716 -> 723`, and
  `touch_set_precision_mean` rose `0.936 -> 0.937`.
- `unimported` modules reported by `ecosystem_audit.py` (`decomposition_summary` in HAC; `proxy.normalise`,
  `proxy.translation` in Coherence) remain lazy-exported / package `__init__.py` re-exports, not dead code.

### 2026-12-03T01:14:04Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`5` target PRs merged since the `2026-12-02T23:02:17Z` entry: `holon-agentic-coder` `#475`
  `21b6839f2`, `#477` `5e54c6a99`, `#478` `bb33b869c`, `#479` `c4cf01b9f`, `#480` `d979c47e0`; last merged `HAC #478`,
  `COH #105` `3a23cfade`). The next count of five starts here.
- **Evidence weighed:** `holon-knowledge/ledger/pending/{intents,plans,executions}/*.jsonl` and `plans/` +
  `executions/E-*.md` on `origin/main`, GitHub PR/commit/check-run/workflow API records (`#475`, `#477`–`#480`, open HAC
  `#476`/`#481`/`#482`, `main` runs `47007956239` & Coherence `46988249432`), `.subagent/flow_hac-*_state.json`, `lsof`
  on the 7 active `run_holon_flow.py` drivers, `ecosystem_audit.py` on throwaway detached `origin/main` worktrees
  (`holon-agentic-coder@bb33b869c` vs `todo/ecosystem-baseline-hac.json` at `c176d4a3a`; `holon-coherence@3a23cfade`),
  and `.agents/ledger/coordinator-failures.jsonl`.
- **Coordinator ledger check (`CF-0001`..`CF-0093`, 94 rows total):** `0` new `CF-*` rows since `2026-12-01T04:21:51Z`.
  Previously flagged repeat categories remain guarded only until their repeat-proofing issues merge (`intent-scope`
  `0648`, `overlap-scheduling` `0628`, `brief` `0656`, `readiness-check`/`resume-checkpoint` `0655`, `bookkeeping`
  `0654`), while `0659` (`#475`), `0660` (`#480`), and `0403` HAC (`#478`) merged in this batch.
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) refreshed
  at `2026-12-03T01:13:27Z`: `holon-agentic-coder` `7.7 / 10` across all `12` aspects (`7.9` 10-aspect prior basis;
  Aspect 8 `+0.1 -> 8.9`; `438` non-test files / `63,408L`, `docstrings` `406->403`, `# why:` `710->716`,
  `touch_precision` `0.935->0.936`, `unittest_imports` `184->187` regressed, `pending` `423->438` regressed);
  `holon-coherence` `8.2 / 10` across all `12` aspects (`8.4` 10-aspect prior basis; `82` non-test files / `13,113L`,
  `0 / 0 / 0` docstrings/comments, `27` unpinned actions, `test_mitm_addon_sse.py` `1,316L`, `Run Make` red on
  `3a23cfade`).
- **Issues created:** **`holon-agentic-coder#1277`** (high: `5/5` Stage 3 load flakes in `test_ledger_lock.py` +
  `test_process_reaper.py`), **`0668`** (high: Coherence `make.yml`/`test-unit.yml` `ubuntu-latest` `macOS gate`, port
  `HAC #478`, `Run Make` red on `main`), **`0669`** (normal: Coherence SHA-pin `27` GitHub Actions), **`0670`** (normal:
  Coherence split `test_mitm_addon_sse.py` `1,316L`).
- **Issues extended:** **`holon-agentic-coder#837`** (`0/5` logged + `0/7` active flows writing `todo/flow-*.log`,
  `11.43 m` unmeasured `exec -> PR` gap), **`0443`** & **`0383`** (`5/5` Stage 4->5 `27–37 s` double push cancels
  `chore(review)` and still forces `43.67 min` of `macos-latest` unit runs on `chore(calibration)` across `4/5` PRs even
  after `#478`), **`0176`** (`unittest_imports` regressed `184 -> 187` via `#477`), **`0636`** (`pending_fragment_files`
  `423 -> 438`), **`0620`** (`129` Coherence pending fragments + `19` historical chrono violations in
  `executions.jsonl`).

#### 1. Per-step timing table (`5` HAC flows of `2026-12-02T23:26Z–2026-12-03T01:00Z`, `claude-agent` / `claude-opus-5-5`)

| Step                                                            | Count |   Median (min) |  Longest (min) | Class                                                  |
| :-------------------------------------------------------------- | ----: | -------------: | -------------: | :----------------------------------------------------- |
| Pre-flight & Stage 1 intent turn                                |     0 | `not measured` | `not measured` | `not measured` (`0/5` `todo/flow-*.log`, `0412`)       |
| Stage 2 plan stage (intent ledger -> plan ledger)               |     5 |           2.98 |           5.75 | working                                                |
| Stage 3 admission & sync (plan commit -> exec ledger start)     |     5 |           0.57 |           1.27 | working                                                |
| Stage 3 executor LLM turn (exec start -> `command_execution`)   |     5 |           5.84 |          15.94 | working                                                |
| Stage 3 executor pre-push (`command_execution` -> `execute`)    |     5 |           8.61 |          11.15 | working (inflated by `test_ledger_lock` 5/5 flakes)    |
| Stage 3 host push + Stage 4 PR create (`execute` -> PR open)    |     5 |          11.43 |          11.67 | unsplit/`not measured` (`0/5` logs; 7 PRs at `23:58Z`) |
| Stage 4 CI registration wait (PR open -> Exec CI first start)   |     5 |           0.10 |           0.17 | waiting on CI                                          |
| Stage 4 review pass (iter 1, PR open -> eval end + CI wait)     |     5 |          23.17 |          27.07 | working + container `ci_wait` (Exec CI `5.92–30.38 m`) |
| Stage 4 resolver fix (`Iter 1 eval -> fix(review)` commit)      |     2 |           4.63 |           6.00 | working (`#475`, `#478`)                               |
| Stage 4 resolver post-commit (`fix(review)` -> `chore(review)`) |     2 |           9.15 |          17.67 | working + CI settle (`#478` `17.67 m`)                 |
| Stage 4 review pass (iter 2, `chore(review)` -> eval end)       |     2 |          20.69 |          28.43 | working + CI wait (`#475`, `#478`)                     |
| Stage 4 dual-post & loop end (`Last eval` -> loop end)          |     5 |           0.12 |           0.14 | working                                                |
| Stage 5 `target_sync` & carry-over CI wait (`#478` only)        |     1 |          13.92 |          13.92 | `0.42 m` work + `13.92 m` carry-over CI (`1dacd3dba`)  |
| Stage 5 calibration work (report, reconcile, promote)           |     5 |           0.53 |           1.21 | working (excl. `#478` `13.92 m` carry-over wait)       |
| Stage 5 final-head CI reg wait (`chore(calibration)` -> CI)     |     5 |           0.25 |           0.32 | waiting on CI                                          |
| Stage 5 final-head CI wait (`chore(calibration)` span)          |     5 |          10.45 |          12.47 | waiting on CI (`#478` `2.37 m`; others `9.45–12.47 m`) |
| Stage 5 total (`Review Loop end -> final CI end`)               |     5 |          12.12 |          17.75 | work + CI (`#478` `17.75 m` incl. carry-over CI)       |
| Final CI end -> Merge (human wait)                              |     5 |           1.47 |           5.10 | waiting on a human                                     |
| Total wall (Intent -> Stage 5 CI end)                           |     5 |          72.15 |          92.79 | `67.11–92.79 m`                                        |

**Not measured (`0412` extended, `0665`/`0629`):** wrapper `todo/flow-*.log` missing on `5/5` merged and `7/7` active
flows, leaving pre-flight, Stage 1 turn, `execute -> PR create` (`11.43 m` med) inner split, per-reviewer latencies,
resolver inner split, container `ci_wait` vs LLM time, and wrapper post-verify unmeasured; `duration_seconds` and
`tokens` remain `null` across all `ACT-CAL` rows.

#### 2. Per-flow churn & `Stage 4->5` double-push summary (`2026-12-02`–`2026-12-03`)

| PR (issue)          | CI heads / bk heads | Total checks / cancelled (`macos`) | Review iters (full+scoped) | Non-defect churn & Stage 5 CI wait                                                                                 |
| :------------------ | :-----------------: | :--------------------------------: | :------------------------: | :----------------------------------------------------------------------------------------------------------------- |
| `HAC #475` (`0659`) |       `5 / 3`       |           `80 / 21 (6)`            |           `1+1`            | `3` `test_ledger_lock` + `1` `test_process_reaper` Stage 3 flakes; `+27s` `4->5` push (`9` canc); Stage 5 `10.45m` |
| `HAC #477` (`0663`) |       `3 / 2`       |            `48 / 4 (3)`            |           `1+0`            | `4` `test_ledger_lock` Stage 3 flakes; `+29s` `4->5` push (`4` canc); Stage 5 `9.45m` (`chore(calibration)`)       |
| `HAC #478` (`0403`) |       `7 / 5`       |           `107 / 22 (5)`           |           `1+1`            | `1` `test_ledger_lock` flake; `+14s/+4s` `4->5` push (`11` canc); `13.92m` sync carry-over; Stage 5 **`2.37m`**    |
| `HAC #479` (`0608`) |       `3 / 2`       |            `48 / 3 (3)`            |           `1+0`            | `4` `test_ledger_lock` Stage 3 flakes; `+37s` `4->5` push (`3` canc); Stage 5 `12.47m` (`chore(calibration)`)      |
| `HAC #480` (`0660`) |       `3 / 2`       |            `48 / 4 (3)`            |           `1+0`            | `3` `test_ledger_lock` Stage 3 flakes; `+29s` `4->5` push (`4` canc); Stage 5 `11.30m` (`chore(calibration)`)      |

- **Totals across the 5 flows:** `14/21` (`66.7%`) CI-tested heads were bookkeeping/sync commits, `54/331` (`16.3%`)
  check-runs were cancelled (`20` on `macos-latest`), `15+` Stage 3 `test_ledger_lock` flakes occurred across `5/5`
  flows, and `43.67 min` of `macos-latest` Stage 5 CI ran on `chore(calibration)` across `4/5` PRs due to the `27–37 s`
  Stage 4->5 double push.

#### 3. Ranked suggestions

1. **`0443` & `0383`** (high, extended): Eliminate the `27–37 s` Stage 4->5 `chore(review)` -> `chore(calibration)`
   double push (or walk past cancelled bookkeeping parents in `ci_bookkeeping_chain.py`). Even after `#478` landed,
   `5/5` PRs still cancelled `chore(review)` and `4/5` still ran `9.45–12.47 min` (`43.67 min` total) of `macos-latest`
   unit tests on `chore(calibration)`.
2. **`0667`** (high, new): Fix Stage 3 multi-flow load flakiness in
   `test_ledger_lock.py::test_concurrent_process_appends_do_not_interleave` (`5/5` flows, `15+` failures) and
   `test_process_reaper.py::test_a_halted_run_leaves_no_child_and_stops_its_container`, saving ~`3–8 min`/flow of Stage
   3 pre-push retry churn.
3. **`0668`** (high, new): Port `HAC #478` (`ubuntu-latest` `macOS gate` job + `runs-on` redirect) to `holon-coherence`
   (`make.yml`, `test-unit.yml`), where `Run Make` failed on `main` (`3a23cfade`) after `make (macos-latest)` cancelled
   at `17m28s` queueing.
4. **`0412`** (normal, extended): Have `run_holon_flow.py` own and append `todo/flow-<slug>.log` with UTC timestamps so
   flows (`0/5` logged here, `0/7` active) do not lose `execute -> PR create` (`11.43 m` med) and inner step
   diagnostics.
5. **`0636` & `0620`** (high, extended): Configure `HOLON_LEDGER_BOT_TOKEN` and drain `438` HAC (`0636`) + `129`
   Coherence (`0620`, plus `19` historical chrono violations) pending ledger fragments.
6. **`0176`** (high, extended): Remove all `unittest` imports (`184 -> 187` regression from `#477` split).
7. **`0669` & `0670`** (normal, new): SHA-pin Coherence's `27` unpinned GitHub Actions (`0669`) and split
   `tests/test_mitm_addon_sse.py` (`1,316L`, `0670`).

#### 4. Examined and found in order

- `HAC/main` (`bb33b869c`) is 100% green (`Test - Unit` completed `success` at `01:06:51Z`), `0/50` reverts, `0` bare
  `except:`, and `#478`'s `ubuntu-latest` `macOS gate` skipped `macos-latest` unit legs in `10 s` (`2.37 m` Stage 5 CI)
  once its parent CI succeeded (`1dacd3dba`).
- `#477` cut `test_local_llm.py` (`1,289L`) below `700L`, `#479` & `#480` reduced HAC docstrings (`406->403`) and grew
  `# why:` (`710->716`), and `touch_set_precision_mean` improved (`0.935->0.936`).
- `unimported` modules reported by `ecosystem_audit.py` (`decomposition_summary` in HAC; `proxy.normalise`,
  `proxy.translation` in Coherence) were checked and confirmed active (lazy-exported / package `__init__.py`
  re-exports), not dead code.

### 2026-12-02T23:02:17Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`6` target PRs merged since the `2026-12-01T12:48:01Z` entry: `holon-coherence` `#105`
  `3a23cfa` (`main` head `3a23cfade34a`); `holon-agentic-coder` `#470` `c333bf418`, `#471` `2cf1735b0`, `#472`
  `8305645c9`, `#473` `ff77b3bf1`, `#474` `c176d4a3a`). Also inspected `holon-coherence` `#104` (still open,
  `MERGEABLE`/`CLEAN`) because it ran concurrently in the `2026-12-01T12:50Z–15:18Z` batch. The next count of five
  starts here.
- **Evidence weighed:** all `7` `todo/flow-*.log` files (`todo/flow-coherence-hybrid-cache-cycle.log`,
  `todo/flow-coherence-budget-label-actor.log`, `todo/flow-hac-restore-why-src-batch2.log`,
  `todo/flow-exec-notes-format-before-commit.log`, `todo/flow-stage5-no-approval-refusal.log`,
  `todo/flow-fixed-run-logs-and-noise-rerun.log`, `todo/flow-quota-intra-ladder-step-down.log`), their `7`
  `.subagent/flow_*_state.json` files, GitHub PR/commit/check-run/workflow-run API records (incl. `main` run
  `46750522745` and `46988466054`), throwaway detached `origin/main` worktrees (`holon-agentic-coder@c176d4a3a`,
  `holon-coherence@3a23cfa`), `.agents/ledger/coordinator-failures.jsonl`, and `preflight_cooldown.py` / `verdict.py` /
  `ci_bookkeeping_chain.py`.
- **Coordinator ledger check (`CF-0001`..`CF-0093`, 94 rows total):** `0` new `CF-*` rows since `2026-12-01T04:21:51Z`.
  Previously flagged repeat categories remain guarded only until their repeat-proofing issues merge: `intent-scope`
  (`30` rows, `0648` `todo`), `overlap-scheduling` (`21` rows, `0628` `todo`), `brief` (`13` rows, `0656` `todo`),
  `readiness-check` (`9` rows) & `resume-checkpoint` (`6` rows, `0655` `todo`), and `bookkeeping`/`post-merge` (`5`
  rows, `0654` `todo`). Note: `HAC #471` reproduced the `0659` pre-flight cooldown bug live at `12:48Z` (`CF-0092`
  family), and `0650` (`#471`) and `0625` (`#474`) merged.
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) refreshed
  at `2026-12-02T23:01:41Z`: `holon-agentic-coder` `7.8 / 10` (Aspects 5 `+0.1` -> `8.8`, 7 `+0.1` -> `8.2`, 8 `+0.2` ->
  `8.8`; `src/` `397 / 56,187L`, `test_*` `5,556`, `loop.py` `950L`/CC `222`, `# why:` `676->700`, docstrings `94->92`,
  `29` live cyclic edges, `423` pending fragments / `5,624` rows); `holon-coherence` `8.4 / 10` (Aspect 9 `+0.1` ->
  `8.8`; `src/` unchanged at `70 / 11,274L`, `test_*` `1,229`, `2` live cyclic edges `hybrid_cache<->proxy` with `#104`
  open for `0`, `3` stale budget overrides, `129` pending fragments / `1,372` rows).
- **Issues created:** **`holon-agentic-coder#1270`** (high: `--skip-post` reviewer container runs `settle_pending_ci`
  and emits `CHANGES_REQUESTED` blockers on pending CI, `92.4 min` lost on `#470`), **`0661`** (high: Stage 4 fixed-head
  CI settle wait blocks resolver pushes `21.4–29.55 min` on queued `macos-latest` legs, `78.1 min` across
  `#471`/`#473`).
- **Issues extended:** **`holon-agentic-coder#831`** (high: `2026-12-01` `macos-latest` starvation + `ubuntu-latest`
  `gate` job proposal), **`0443`** & **`0383`** (high: `24–38 s` Stage 4->5 double push cancelling `chore(review)` and
  forcing full macOS runs on `chore(calibration)` across `7/7` flows), **`0412`** (normal: `6` unmeasured inner steps
  across `7/7` logged flows), **`0659`** (high: live `#471` reproduction + `sync_cooldown_for_result` still calls
  provider-wide `record_cooldown`), **`0585`** & **`0637`** (normal: refreshed `module_budgets.json` stale/missing
  override counts).

#### 1. Per-step timing table (`7` flows of `2026-12-01`, `claude-agent` / `claude-opus-5-5`)

| Step                                                          | Count | Median (min) | Longest (min) | Class                                          |
| :------------------------------------------------------------ | ----: | -----------: | ------------: | :--------------------------------------------- |
| Pre-flight & cooldown abort (`#471` `0659`)                   |     1 |      `~2.13` |       `~2.13` | `not measured` start (unlogged banner/abort)   |
| Stage 1 intent stage (total)                                  |     7 |         0.28 |          0.50 | working                                        |
| Stage 1 intent container turn                                 |     7 |         0.03 |          0.18 | working (dispatch to intent commit)            |
| Stage 2 plan stage (total)                                    |     7 |         3.08 |          4.82 | working                                        |
| Stage 2 planner container turn                                |     7 |         2.85 |          4.45 | working (dispatch to plan commit)              |
| Stage 3 admission & overlap check                             |     7 |         0.17 |          0.43 | working                                        |
| Stage 3 executor container turn                               |     7 |        12.55 |         19.43 | working (dispatch to execute commit)           |
| Stage 3 host push & verify                                    |     7 |         0.45 |          0.82 | working                                        |
| Stage 4 empty-diff guard & PR create                          |     7 |         0.22 |          0.25 | working                                        |
| Stage 4 review pass (iter 1, container + CI wait)             |     7 |         5.17 |         32.00 | working + container CI wait (`#472`, `#474`)   |
| Stage 4 review pass (iter 2+, scoped/full + CI wait)          |     6 |        18.09 |         36.27 | working + container CI wait (`#470` i2 36.27m) |
| Stage 4 resolver pass (container + pre-push lint/test)        |     5 |         4.93 |         23.02 | working                                        |
| Stage 4 fixed-head CI settle wait (`#471`, `#473` x2)         |     3 |        27.17 |         29.55 | waiting on CI (`macos-latest` cancelled/slow)  |
| Stage 4 ledger commit & push                                  |    13 |         0.12 |          0.17 | working                                        |
| Stage 4 halt-to-resume idle (`#470` iter 2 false halt)        |     1 |        54.33 |         54.33 | idle                                           |
| Stage 5 calibration work (report, reconcile, promote)         |     7 |         0.38 |          0.40 | working                                        |
| Stage 5 CI registration wait (`#104`, `#105`, `#470`, `#474`) |     4 |         0.30 |          0.30 | waiting on CI                                  |
| Stage 5 final-head CI wait (`chore(calibration)`)             |     7 |        30.00 |         30.03 | waiting on CI (`4/7` hit `1800 s` budget)      |
| Stage 5 total                                                 |     7 |        30.95 |         31.12 | `0.38 m` work + `7.3–30.0 m` CI wait           |
| Approved head to merge (`#105`, `#470`–`#474`)                |     6 |      1970.67 |       1987.98 | waiting on a human (`~32.8 h` overnight)       |

**Not measured (`0412` extended, `0629`):** wrapper pre-flight lines before `Pipeline run initiated` (`7/7`), individual
reviewer latencies inside the `13` ensemble runs, resolver inner split (LLM vs `lint`/`test` vs push, `5` runs),
container-side `ci_wait` vs reviewer LLM time inside Stage 4 passes, wrapper post-verify polling lines (`7/7`), and
per-turn token usage (`0629`).

#### 2. Per-flow churn, CI cancellations, and `macos-latest` starvation (`2026-12-01`–`2026-12-02`)

| PR (issue)          | CI heads / bk heads | Total checks / cancelled (`macos-latest`) | Review iters (full+scoped) | Non-defect churn & Stage 5 CI wait                                                                                                |
| :------------------ | :-----------------: | :---------------------------------------: | :------------------------: | :-------------------------------------------------------------------------------------------------------------------------------- |
| `COH #104` (`0527`) |       `3 / 2`       |               `30 / 0 (0)`                |           `1+0`            | `0` defect churn; Stage 5 `7.30 m` (full CI ran)                                                                                  |
| `COH #105` (`0588`) |       `5 / 3`       |               `50 / 3 (3)`                |           `1+1`            | `macos` canc on `9aad13fd`/`9b8e2498`; Stage 5 `30.02 m`; `3ebc9de8` `Run Make` queued `33.1 h`                                   |
| `HAC #470` (`0608`) |       `6 / 4`       |               `96 / 17 (7)`               |           `2+1`            | `1` false halt (`0660`: `36.27 m` + `54.33 m` idle + `1.70 m` iter 3); Stage 5 `14.85 m`; `ff4ea3b7` `Run Make` queued `31.7 h`   |
| `HAC #471` (`0650`) |       `5 / 3`       |        `80 / 18 (8)` + `1` queued         |           `1+1`            | `0659` pre-flight abort; `21.40 m` fixed-head wait; Stage 5 `30.02 m` timeout (`da0243d9` shard 1 queued `>30 h`)                 |
| `HAC #472` (`0617`) |       `3 / 2`       |               `48 / 8 (3)`                |           `1+0`            | Stage 5 `30.00 m` timeout (`build (macos-latest)` pending)                                                                        |
| `HAC #473` (`0255`) |       `7 / 4`       |              `112 / 32 (13)`              |           `1+2`            | `29.55 m` + `27.17 m` fixed-head waits; Stage 5 `14.90 m`; `3ca90661` `Run Make` queued `10.1 m` to skip, shard 1 queued `31.7 h` |
| `HAC #474` (`0625`) |       `3 / 2`       |               `48 / 4 (3)`                |           `1+0`            | Stage 5 `30.03 m` timeout (`unit shard 2` pending)                                                                                |

- **Totals across the 7 flows:** `20/32` (`62.5%`) CI-tested heads were bookkeeping commits (`chore(review)` /
  `chore(calibration)`), `82/464` (`17.7%`) check-runs were cancelled (`37` on `macos-latest`), and **`157.0 min`** of
  Stage 5 CI wait plus **`78.1 min`** of Stage 4 fixed-head wait plus **`92.4 min`** of `#470` false-halt churn were
  spent without changing a line of tested code. Plus `main` run `46750522745` (`1ecfcee68`, `Test - Unit`) queued
  `25.1 h` for `unit (macos-latest, shard 2 of 2)`.

#### 3. Ranked suggestions

1. **`0403`** (high, extended): Move `bookkeeping-gate` (and `macos-relevance-gate`) out of `macos-latest` matrix legs
   into a fast `ubuntu-latest` `gate` job (`needs: gate`, `if: needs.gate.outputs.skip != 'true'`) in both HAC and
   Coherence (and update `ci_bookkeeping_chain.py`/`ci_policy.py` for job-level `SKIPPED`), so bookkeeping-only commits
   (`62.5%` of CI heads) never queue for a `macos-latest` runner just to skip (`10 min–33.1 h` queue waits avoided).
2. **`0660`** (high, new): Stop `--skip-post` reviewer containers from running `settle_pending_ci` and stop
   `verdict.py:69` from converting container-side pending-CI `CHANGES_REQUESTED` into a host `reviewer_objected` halt
   when all reviewers returned `APPROVED (0/0/0)` (saves `92.4 min` on `#470`-like runs).
3. **`0443`** & **`0383`** (high, extended): Eliminate the `24–38 s` Stage 4->5 `chore(review)` -> `chore(calibration)`
   double push (or walk past cancelled bookkeeping parents in `ci_bookkeeping_chain.py`), which cancelled
   `chore(review)` and forced full macOS unit tests (`155–348 s`) on `chore(calibration)` across `7/7` flows
   (`157.0 min` Stage 5 wait).
4. **`0661`** (high, new): Bound Stage 4 fixed-head CI settle wait (`fixed_run_failures.py`) before a resolver push
   (e.g., `<= 180 s` or fast `ubuntu-latest` legs only) instead of blocking `21.40–29.55 min` (`78.1 min` across `#471`,
   `#473`) on queued `macos-latest` legs of a superseded commit.
5. **`0659`** (high, extended): Key model-specific spend limits by `(provider, model)` in `sync_cooldown_for_result`
   (`preflight_cooldown.py:329`, which still calls provider-wide `record_cooldown` even after `#474`).
6. **`0412`** & **`0629`** (normal, `0412` extended): Add UTC timestamps to wrapper pre-flight/post-verify lines and
   record per-reviewer, resolver inner-step, container `ci_wait`, and token metrics.
7. **`0585`** & **`0637`** (normal, extended): Prune stale/missing `module_budgets.json` overrides (`HAC` `1` missing +
   `2` stale; `Coherence` `3` stale).

#### 4. Examined and found in order

- **7/7 flow logs preserved:** every flow in this batch wrote and kept `todo/flow-*.log`, a major improvement over
  `4/31` (`2026-11-28`).
- **PR #473 (`CANCELLED`/`STALE` fix) and PR #474 (`0625` Stages 2–4 model step-down):** landed cleanly on `HAC/main`;
  `c176d4a3a` (`HAC/main`) and `3a23cfa` (`Coherence/main`) are green on all completed CI checks (`Test - Stress` flaked
  once on `ff77b3bf` in `test_process_reaper.py`, passed on `c176d4a3a`).
- **Self-explaining code & ratchets:** `0` bare `except:` in either repo, `0` docstrings/prose comments in Coherence,
  HAC `# why:` comments rose `676 -> 700` while docstrings dropped `94 -> 92`, and Coherence live cyclic edges dropped
  from `7` to `2` (`#104` open and `CLEAN` to reach `0`).

### 2026-12-01T12:48:01Z — Session-Start Audit

- **Trigger:** session start. Merged since the `2026-12-01T07:36:03Z` entry: `0` target PRs (`holon-agentic-coder`
  `1ecfcee68`, last merged `#468`; `holon-coherence` `3ef4677`, last merged `#103`). `0` open PRs in either repository
  at audit start.
- **Evidence weighed:** detached `origin/main` worktrees (`holon-agentic-coder@1ecfcee68`, `holon-coherence@3ef4677`),
  harness commits `0fc7814` and `6933612`, `.agents/ledger/coordinator-failures.jsonl` (`CF-0091`..`CF-0093`), live
  `~/.holon/preflight-cooldown/claude.json`, `holon models --json`, `holon doctor`, `agy models`, `gh 2.106.0`,
  `slot_keeper.py`, `run_holon_flow.py`, `watch_limits.py`, and issues `holon-agentic-coder-ref-metadata#191`,
  `holon-agentic-coder#1253`, `holon-agentic-coder#1263`, `holon-agentic-coder-ref-metadata#240`,
  `holon-agentic-coder-ref-metadata#243`, `holon-agentic-coder#1266`, `0657`, `0658`.
- **Coordinator ledger repeats flagged (high):** no new `CF-*` rows since `CF-0093`, but the repeat-preventing issues
  flagged at `07:36:03Z` — plan formatting (`CF-0087` -> `CF-0092`, **`0656`**), intent-scope (`CF-0089`, `CF-0090` ->
  `CF-0093`, **`0648`**), and resume preflight (`CF-0061` -> `CF-0086`, `CF-0084` -> `CF-0085` -> `CF-0088`, **`0655`**)
  — are still `todo` (`0650` started in-progress during this session).
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) updated
  at `2026-12-01T12:48:01Z`: `0` commits moved on either `main`, so scores remain `holon-agentic-coder` `7.8 / 10` and
  `holon-coherence` `8.4 / 10`; remediation notes add **`0659`** and confirmed diagnostics for `0647`, `0658`, `0416`.
- **Step timing:** `0` target-repo flows completed or logged between `07:36:03Z` and `12:48:01Z`, so there is no new
  per-step timing table; unmeasured steps remain tracked in `0412` and `0629`.
- **Issues created:** **`holon-agentic-coder#1269`** (high: `preflight_cooldown.py` provider-only key causes
  `claude-fable-5-2` monthly spend limit to lock out `claude-opus-5-5` for 300 s).
- **Issues extended:** **`holon-agentic-coder#1263`** (root cause confirmed in `runners/antigravity.py` + live
  `agy models`), **`holon-agentic-coder#1268`** (verified `gh 2.106.0` emits `event listen` hint on `stderr` with no
  `GH_*` toggle), **`0416`** (`watch_limits.py` `LIMIT_RE` omits `monthly spend limit` / `spend limit`).

#### 1. Ranked suggestions

1. **`0659`** (high, new): scope `preflight_cooldown.py` markers to `(provider, model)` on model-specific spend limits
   so probing or stepping down from `claude-fable-5-2` (`"Switch to another model to continue"`) no longer locks out
   healthy `claude-opus-5-5` / `sonnet` / `haiku` for 300 s.
2. **`0656`** & **`0650`** (high, existing; `0650` now in-progress): eliminate Stage 2/3 Prettier churn (`CF-0087`,
   `CF-0092`, 5 of 9 PRs at `07:36Z` plus 11 hygiene failures on Coherence `#96`).
3. **`0648`** & **`0655`** (high, existing): automate pre-launch exact-key/reader scope checks (`CF-0093`) and
   checkpoint-resume preflight (`CF-0085`/`CF-0086`/`CF-0088`).
4. **`0625`** (high, existing): classify Stage 2 planner and Stage 4 resolver quota exits as `parked_quota` and step
   down the model ladder in-engine (`CF-0092`/spend-limit halts).
5. **`0647`** (normal, extended): align `runners/antigravity.py` (`gemini-3.8-flash*` hardcoded) with `agy models`
   (`gemini-4-neon`, `gemini-4-carbon`, `gemini-4-hydrogen`; no `gemini-4-argon` or `gemini-3.8-flash`) and harness
   defaults (`slot_keeper.py`, `run_holon_flow.py`, `AGENTS.md`).
6. **`0416`** (high, extended): fix `watch_limits.py` keychain lookup and add `spend limit` to `LIMIT_RE`.
7. **`0658`** & **`0657`** (normal, `0658` extended): prevent `2>&1` `stderr` capture of `gh 2.106.0` `event listen`
   hints in PR scripts/skills, and reconcile `.agents/self-improvement-audit.md` vs `.agents/subagents.md` on detached
   worktree measurement.

#### 2. Examined and found in order

- Both `holon-agentic-coder` (`1ecfcee68`) and `holon-coherence` (`3ef4677`) `main` branches are clean with green CI.
- Harness suite passes (`460 passed in 15.94s`), the retired task-file checker, `check_failure_ledger.py`, and
  `check_main_worktrees.py` all exit `0`.

### 2026-12-01T07:36:03Z — Session-Start Audit

- **Trigger:** session start. Merged since the 04:03:06Z entry: `holon-agentic-coder` #465, #466, #467, #469, #468
  (`1ecfcee68`); `holon-coherence` #96, #101, #102, #103 (`3ef4677`). No open PRs in either repository.
- **Evidence weighed:** 14 flow logs (`todo/` and a session scratchpad), commit times of the nine PRs, GitHub run lists
  (63 CI heads), `CF-0091`..`CF-0093`, issues `holon-agentic-coder#1253`, `holon-agentic-coder#1262`,
  `holon-agentic-coder#1264`.
- **Coordinator ledger repeats flagged (high):** plan formatting (`CF-0087` → `CF-0092`): new issue
  `holon-agentic-coder#1266`; intent-scope (`CF-0089`, `CF-0090` → `CF-0093`): `0648` extended. `CF-0091` (Docker) is
  answered by the preamble rule added in `6929e7c`.
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md) section
  0, re-measured at `1ecfcee68` / `3ef4677`: `holon-agentic-coder` 7.8 / 10 (+0.1), `holon-coherence` 8.4 / 10 (+0.1).
- **Issues created:** **`holon-agentic-coder#1266`** (Stage 2 plan Prettier). **Issues extended:**
  `holon-agentic-coder#1253`, `holon-agentic-coder#843`, `holon-agentic-coder#831`,
  `holon-agentic-coder-ref-metadata#240`, `holon-agentic-coder#837`.

#### 1. Step timing (flows of 2026-12-01, 02:30Z–05:35Z)

| Step                                     | Count | Median (min) | Longest (min) | Class                                 |
| :--------------------------------------- | ----: | -----------: | ------------: | :------------------------------------ |
| Stage 1 intent turn                      |     7 |          0.3 |           0.8 | working                               |
| Stage 2 planner turn, fable              |     4 |         14.4 |          28.7 | working                               |
| Stage 2 planner turn, opus (commit time) |     5 |          3.6 |           5.3 | working                               |
| Stage 3 executor turn (success)          |     8 |         12.0 |          20.0 | working                               |
| Stage 4 full reviewer pass, fable        |     3 |         19.2 |          24.5 | working                               |
| Stage 4 full reviewer pass, opus         |     5 |          6.0 |           7.0 | working (2 derived from commit times) |
| Stage 4 scoped reviewer pass             |     5 |          8.1 |          11.7 | working                               |
| Stage 5 calibrate stage                  |     5 |          4.9 |           5.4 | about 2.9 working, 0.8–2.5 CI wait    |
| Halt to resume, Docker drop (EOF, 125)   |     6 |         0.65 |           0.8 | idle                                  |
| Halt to resume, spend limit              |     3 |         13.6 |          15.7 | idle (cause misreported, `0625`)      |
| Approved head to merge                   |     9 |        105.0 |         124.0 | waiting on a human                    |

**Not measured:** pre-flight, each push, conflict probe, each reviewer alone, the ledger commit; no log for HAC #468,
#469 or Coherence #102 (`0412`).

- **Churn:** 46 of 63 CI heads (73%) were bookkeeping or syncs; Coherence #96 had 11 hygiene failures, all on
  bookkeeping heads (`0650`). Review iterations to consensus: 1–2 on every PR except #96 (12; iterations 8 and 10 lost
  to Docker drops). Five of nine PRs needed a hand-pushed Prettier commit on their own plan (`0656`).

#### 2. Ranked suggestions

1. **`0656`** (high, new): Stage 2 formats its plan with Prettier; removes the manual brief step and a repeat failure.
2. **`0650`** (high, existing): same for Stage 3 execution reports; cost 11 hygiene failures on #96.
3. **`0625`** (high, extended): classify planner and resolver quota exits; three flows idled about 42 min at 04:13Z.
4. **`0648`** (high, extended): exact-key assertion grep in the pre-launch scope check (`CF-0093`).
5. **`0425`** (medium, extended, maintainer decision): Opus 5.5 plans and reviews 3–4 times faster than Fable 5.2 with
   no extra iterations.
6. **`0403`** (medium, extended): 73% of CI heads are bookkeeping.
7. **`0412`** (normal, extended): three flows kept no log.

#### 3. Examined and found in order

- After the switch to claude-opus-5-5, five flows went intent to calibrated in 20–30 min with 1–2 review iterations;
  scoped re-review worked on every second iteration.
- Stage 5 relied on Stage 4 CI and waited at most 2.5 min; cancel-in-progress cut superseded HAC runs.
- No new bare catches, broad catches or docstrings on either `main`.

### 2026-12-01T04:03:06Z — Fifth-Merge Audit

- **Trigger:** fifth merge. Merged since the last entry: `holon-agentic-coder` #463, #462, #457, #460 (`4f46380e5`);
  `holon-coherence` #98 (`5e24c3b`). The next count of five starts here.
- **Evidence weighed:** 14 flow logs of 2026-12-01 in the session scratchpad (5 flows), 15 `.subagent` state files,
  commit and merge times of the six PRs from `gh`, Docker Desktop host logs, `docker images`, the post-merge install and
  bake logs, `CF-0085`..`CF-0090`, issues `holon-agentic-coder#1259`–`holon-agentic-coder#1265`.
- **Coordinator ledger repeats flagged (high):** resume-checkpoint (`CF-0061` → `CF-0086`, a recorded rule broken again)
  and readiness-check (`CF-0084` → `CF-0085` → `CF-0088`): issue `holon-agentic-coder-ref-metadata#243`. Intent-scope
  (`CF-0089`, `CF-0090`) stays with `0648`.
- **Architecture report:** [docs/ecosystem-audit-report-2026-12.md](../docs/ecosystem-audit-report-2026-12.md),
  re-measured at `4f46380e5` / `5e24c3b`: `holon-agentic-coder` 7.7 / 10 (+0.1), `holon-coherence` 8.3 / 10 (+0.1). HAC
  `main` is green again (#459), `RunnerSpec` is single-source (#460), `# why:` 608→645; `run_review_loop` stays at CC
  215 and 950L; pending ledger fragments grew to 393 (HAC) and 114 (Coherence); import cycles were not re-measured by
  tool.
- **Issues created:** **`holon-agentic-coder#888`** (image source commit and merged-not-deployed reporting),
  **`holon-agentic-coder-ref-metadata#241`** (single-flight, input-filtered post-merge rebuild), **`0654`** (flow state
  files and next recommendations from live state), **`0655`** (mechanical resume preflight).
- **Issues extended:** **`holon-agentic-coder#1177`** (Docker engine restarts end every live stage),
  **`holon-agentic-coder#837`** (unlogged flows and unlogged steps), **`0648`** (intent size after the stricter scope
  rules).

#### 1. Step timing (claude-agent, claude-fable-5-2, flows logged on 2026-12-01)

| Step                                          | Count | Median (min) | Longest (min) | Class                         |
| :-------------------------------------------- | ----: | -----------: | ------------: | :---------------------------- |
| Stage 1 intent turn                           |     4 |          0.3 |           0.4 | working                       |
| Stage 2 planner turn (success)                |     4 |         18.3 |          28.6 | working                       |
| Stage 2 planner turn ended by engine restart  |     2 |         23.0 |          30.4 | discarded                     |
| Stage 3 admission and overlap check           |     1 |          0.2 |           0.2 | working                       |
| Stage 3 executor turn (success)               |     4 |          9.3 |          38.1 | working                       |
| Stage 3 executor turn ended by engine restart |     2 |         12.9 |          20.9 | discarded                     |
| Stage 4 reviewer pass per iteration           |    14 |         20.8 |          37.5 | working (270.1 min in total)  |
| Stage 4 resolver turn                         |     1 |          5.3 |           5.3 | working (derived, not logged) |
| Stage 4 CI registration wait                  |     1 |         0.03 |          0.03 | waiting on CI                 |
| Stage 5 calibrate stage                       |     2 |          5.4 |           5.6 | 2.7 working, 1.9 CI wait      |
| Halt to resume                                |     9 |          0.8 |          14.9 | idle                          |
| Approved head to merge                        |     6 |         41.0 |         153.0 | waiting on a human            |

**Not measured** (no log line): pre-flight, each push, the conflict probe and `sync: merge target` step, the CI wait
inside Stage 4, each reviewer on its own, the ledger commit, promotion and publishing; six of the eleven flows (PRs #97,
#98, #457, #459, #460, #461) kept no log at all. Logged under `0412` (extended) and `0629`.

| PR (issue)        | Review iterations | Churn iterations                      | Heads today (bookkeeping or sync) | Approved head to merge (min) |
| :---------------- | ----------------: | :------------------------------------ | :-------------------------------- | ---------------------------: |
| HAC #463 (`0617`) |                 2 | 0                                     | 10 (5)                            |                            3 |
| HAC #462 (`0619`) |                 3 | 1 (resolver lost to engine restart)   | 17 (10)                           |                            5 |
| HAC #461 (`0645`) |                 2 | 0                                     | 14 (6)                            |                           13 |
| HAC #460 (`0535`) |                 2 | 0                                     | 14 (7)                            |                          152 |
| HAC #457 (`0608`) |       5 (3 today) | not measured (no log)                 | 10 (9)                            |                          153 |
| COH #98 (`0634`)  |                 4 | 3 (zero resolver progress, `CF-0087`) | 12 (8)                            |                           69 |
| COH #96 (`0588`)  |          11, open | 10 (no consensus, 157 min logged)     | not counted                       |                            — |

- **Churn:** 45 of the 77 heads pushed today on the six merged PRs (58%) were bookkeeping or `main` syncs (`0403`,
  `0588`). Two Docker engine restarts (03:04:26Z, cause not in the logs read; 03:38:23Z, a Docker Desktop update applied
  from the GUI, 4.100.1 to 4.101.0) ended seven stage runs at once and discarded 71.6 min of planner and executor work
  plus two reviewer passes and a resolver pass.
- **Deployment gap:** `holon/agent-claude` was built 2026-11-27T23:47Z; the container half of #459–#463 is not running
  in any flow while the host half is (editable install). Risk: a fix is believed active, its issue closed, and the
  defect recurs at about 20 min per Stage 4 iteration; mixed host and container versions of one engine. `post-pr-merge`
  should fail loudly and track "merged, not deployed" (`0652`).

#### 2. Ranked suggestions

1. **`0652`** (high, harness and engine): stamp images with their source commit; report and block on a host/image
   mismatch; `post-pr-merge` tracks "merged, not deployed". Unblock `0646` first.
2. **`0655`** (high, harness): resume preflight script (plan-tip ancestry, ruff and Prettier on flow artifacts against
   the touch set). Would have saved about 180 min of Stage 4 in `CF-0085`, `CF-0087`, `CF-0088` and two re-cuts.
3. **`0424`** (high, engine, extended): wait for the Docker engine and retry planner, executor, reviewer and resolver
   containers; 71.6 min discarded today. Pairs with `0630` and `0651`.
4. **`0654`** (high, harness): state files and next recommendations from live PR and checkpoint state; four of fifteen
   state files are wrong now.
5. **`0650`** (high, engine, existing): executions Prettier; PR #96 is at 11 iterations.
6. **`0648`** (high, harness, extended): scope check also reports intent size; split intents over about 12 paths.
7. **`0653`** (normal, harness): one image rebuild per merge batch, only when an image input changed.
8. **`0412`** (normal, engine and wrapper, extended): one fixed log per flow and a line per step.

#### 3. Examined and found in order

- Halt-to-resume time is short (median 0.8 min): the coordinator resumed all seven restarted stages within a minute.
- #463 and #461 went from approved head to merge in 3 and 13 min with two review iterations each; scoped re-review
  worked (`iteration 2: scoped (delta 14 lines)`, 8.9 min against 19.2 min for the full pass).
- Stage 5 relied on Stage 4 CI and waited 1.9 min on the final head; no triple push was seen (`0638` holds).
- No new docstrings, bare catches or silent passes on either `main`; the broad-catch count is unchanged at 140.

### 2026-12-01T02:25:38Z — Fifth-Merge Audit

- **Trigger:** fifth merge. Merged since the last entry: `holon-agentic-coder` #458 (`ec6fa9773`), #459, #461;
  `holon-coherence` #95, #97 (`b1baf07`).
- **Evidence weighed:** runner switch to claude-agent/claude-fable-5-2 after the antigravity quota ran out; Stage 4
  zero-progress loops on flow-generated artifacts outside the touch set (PR #96, #98; CF-0085, CF-0087, CF-0088); intent
  scope misses (CF-0089, PR #99); stale-plan resume refusal (CF-0086, 0631 completed); 0642 squash false positive
  (completed); FortiGate TLS (0646); gemini-4-neon (0647); GitHub self-approval 422 (PR #457).
- **Coordinator ledger repeats flagged:** intent-scope (0610, 0627, CF-0089, #99) is a third repeat, so high priority;
  readiness-check (CF-0084, 0085, 0088) repeats the pattern of not running the target's own gates on flow artifacts.
- **Timing:** no new per-step timing was measurable; the earlier not-measured steps stay with issues
  holon-agentic-coder#837 and 0629.
- **Architecture report:** [docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md) carries a
  2026-12-01 delta note; no re-score, the merged PRs are small (measurement script, one Coherence provider change).
- **Issues created:** **`holon-agentic-coder-ref-metadata#240`** (pre-launch intent scope check),
  **`holon-agentic-coder-ref-metadata#99`** (consensus status independent of GitHub self-approval).
- **Issues extended:** **`holon-agentic-coder#1262`** (generalised to executions and calibration artifacts, early
  zero-progress halt).
- **Ranked:** 1. `0645` (blocks every coherence flow), 2. `0648`, 3. `0649`.
- **Examined and in order:** 0642 and 0631 fixed; 0640, 0646, 0647 already logged; no new docstrings or comments seen in
  the merged diffs.

### 2026-11-30T23:15:01Z — Session-Start Audit (supersedes the 2026-11-28T00:03:59Z entry's incomplete timing)

- **Trigger:** session start. No new PRs merged since the previous entry: `holon-agentic-coder` `origin/main` is still
  `27b4197e77` (last merged #456), `holon-coherence` is still `bcad21c86e` (last merged #94). Open PRs: HAC #457 and
  #458 (halted in Stage 4), Coherence #95 and #96.
- **Supersede note:** the 2026-11-28T00:03:59Z entry stayed partial (CF-0083, quota stop). Its per-step timing table and
  churn summary are the only timing evidence for the 31 merged PRs; no new flow ran since, so nothing further can be
  measured. The steps listed there as not measured stay not measured (issues holon-agentic-coder#837,
  holon-agentic-coder#885). The architecture report
  [docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md) needs no re-score (no source
  change).
- **New evidence:** the 7 in-flight flows (0535, 0619, 0608 x2, 0588, 0632, 0519) all stopped at `stage_reached: plan`
  with `status: failed` and no reset time after the antigravity-agent quota ran out (resets about 2026-12-03T10:53Z);
  claude-agent claude-fable-5-2 pre-flight is OK. HAC main stays red (0639). Coordinator ledger: CF-0083 (brief) and
  CF-0084 (readiness-check) are single occurrences, no repeat of an earlier category beyond the intent-scope and
  overlap-scheduling repeats already flagged.
- **Issues created:** **`holon-agentic-coder#1259`** (quota gate and parked_quota state, repeat-proofs CF-0083),
  **`holon-agentic-coder-ref-metadata#238`** (audit log entry written once, last).
- **Issues extended:** **`holon-agentic-coder#1258`** (blocked on runner quota; run first when a runner is available).
- **Ranked:** 1. `0639` (red main), 2. `0640`, 3. `0641`.
- **Examined and in order:** Coherence main CI green; no new docstrings or comments landed since the last audit.

### 2026-11-28T00:03:59Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`31` newly merged PRs since `2026-11-27T15:55:01Z`, bringing `holon-agentic-coder`
  `origin/main` to `27b4197e77` and `holon-coherence` `origin/main` to `bcad21c86e`):
  - `holon-agentic-coder` (`23`, burst-merged `23:38:00Z–23:45:15Z`): `#428` (`0601`), `#430` (`0610`), `#431` (`0535`),
    `#432` (`0635`), `#433` (`0607`), `#434` (`0599`), `#437` (`0627`), `#438` (`0590`), `#439` (`0531` s1), `#440`
    (`0638`), `#442` (`0531` s2), `#443` (`0405`), `#444` (`0534`), `#446` (`0631`), `#447` (`0519`), `#448` (`0405`),
    `#449` (`0405`), `#451` (`0368`), `#452` (`0462`), `#453` (`0534` s1), `#454` (`0608` s2), `#455` (`0608` s3),
    `#456` (`0612`). Halted/closed in window: `#429`, `#435`, `#436`, `#441`, `#445`, `#450`, and open `#457` (`0608`
    s5).
  - `holon-coherence` (`8`, burst-merged `23:46:19Z–23:47:31Z`): `#86` (`0530`), `#87` (`0527`), `#88` (`0528`), `#90`
    (`0637` s1), `#91` (`0634` s1), `#92` (`0527`), `#93` (`0633` s1), `#94` (`0634` s2). Halted/closed: `#89` (`0634`).
- **Last merged pull requests at audit baseline:** `Holon-Agentic-Coder/holon-agentic-coder#456` (`27b4197e77`);
  `Holon-Agentic-Coder/holon-coherence#94` (`bcad21c86e`).
- **Coordinator failure ledger repeats (`CF-0066`–`CF-0082`, `17` new rows since `CF-0065`):**
  - `intent-scope` (`12` new rows `CF-0067, CF-0069–CF-0071, CF-0074–CF-0077, CF-0079–CF-0082`, `28` total — **repeat
    flagged high priority**): Halted `8` Stage 4 PRs on `touch_set_violation` (`#429`, `#435`, `#436`, `#441`, `#445`,
    `#450`, `#457`, Coherence `#89`; `#457` stranded unpushed commits `82b32b211`/`a0fde65c2`), `3` Stage 3 runs
    (`0619`, `0599`, `0590`), and `1` `empty_diff` (`0608` s4). Key blind spots: `>=900L` test-file cap proximity
    (`CF-0080`: `test_preflight.py` `975L->1,015L` forced new `test_preflight_cooldown.py` outside scope),
    `flow/lazy_exports_review.py` (`CF-0067`), `apps/sandbox-executor/README.md` (`CF-0069`), `integration_test` raw
    intent fixtures (`CF-0075`), `launcher/*_mounts.py` (`CF-0077`), `flow/stages/review.py` +
    `test_review_keeps_branch.py` (`CF-0079`), ignored `intent-check` companions (`CF-0070, CF-0074, CF-0076`), and
    launching `0608` s4/s5 before `#455` merged `allow_why=True` (`CF-0081, CF-0082`) -> extended **`0546`** and
    **`0624`**.
  - `overlap-scheduling` (`5` new rows `CF-0066, CF-0068, CF-0072, CF-0073, CF-0078`, `21` total — **repeat flagged high
    priority**): `CF-0066` (`0588` vs `#86` pruning `test_scripts_self_doc.py`), `CF-0078` (`0535` s2 vs `#428` pruning
    `test_self_doc_runners_launcher.py`), `CF-0068` (`0617` vs `0590`), `CF-0072` (`0519` vs `0535`), and mutual
    deadlock `CF-0073` (`0590` refused by parked pre-Stage-3 `0617` which waited on `0590`) -> extended **`0628`**.
- **Concrete Audit Findings & Clean Checks (`#428..#456`, `#86..#94`):**
  - **`holon-agentic-coder/main` RED at `27b4197e77` after burst merge (**new Issue `holon-agentic-coder#1258` high** +
    extended **`0458`**):** Burst-merging `23` `MERGEABLE`/`CLEAN` PRs (`23:38Z–23:45Z`) broke **`Test - Unit`** (run
    `46084228956`: `4 failed, 10772 passed`) and **`Test - Stress`** (`46084229004`) via two cross-PR interactions: (1)
    `#432` (`65c7741f7`, root import-cycle ratchet) + `#456` (`preflight <-> preflight_cooldown`, `1<->4` sites), and
    (2) `#430` (`test_plan_scope_guard.py` missing `assumptions`) + `#438` (Stage 1 requires `assumptions`).
  - **Bookkeeping CI & Stage 5 runner waits (`#428..#456`, `#86..#94`):** Across all `31` merged PRs, **`78/121`
    (`64.5%`) CI-tested heads and `1,152/1,792` (`64.3%`) check-runs** (`992/1,552` HAC + `160/240` Coherence) ran on
    `chore(review)` / `chore(calibration)` commits, with `210` cancelled HAC check-runs (`0` in Coherence). Stage 5
    calibration work took `19–36 s` (`med 27.0 s`), yet final-head CI wait took **`med 5.05 min` (`max 15.55 min` on
    `COH #88`)**; even `ci_bookkeeping_gate`-skipped `chore(calibration)` on `HAC #456` still took `162 s` (`2.7 min`)
    across 16 runners -> extended **`0383`** and **`0588`** (`#86` unblocked `coherence-bookkeeping-gate`).
  - **Unlogged flows & `~14 h` idle gap:** **`27/31` merged PRs** (`19/23` HAC + `8/8` Coherence) preserved zero
    `todo/flow-*.log` files (`0412`), and `5` HAC PRs (`#442–#444, #448, #449`) lost **`~838.5 min`** (`145.6–178.3 m`
    each) to an unexplained `18:06Z–20:51Z` stop/resume gap -> extended **`0412`**.
  - **Coherence stale `module_budgets.json` override (`#92`):** `#92` shrank `commands/docker_ops.py` (`221->174L`),
    leaving **`3` stale overrides** (`docker_ops.py` `174/221`, `aggregation.py` `150/222`, `dashboard.py` `9/383`) so
    `check_module_budgets.py --fail-on-stale-overrides` exits `1` on `bcad21c86e` -> extended **`0637`**.
  - **Pending ledger backlog & squash trailers:** HAC pending fragments grew `303 -> 372` (`4,985` rows -> extended
    **`0636`**), Coherence grew `81 -> 105` (`881` rows -> extended **`0620`**); `31/31` new squash merges (`23/23` HAC
    - `8/8` Coherence) still carry `5` `Co-authored-by: Holon <Role> Agent` trailers on `main` (extended **`0633`**).
  - **Clean findings (examined and in order):** `31/31` merged PRs passed `3/3 APPROVED` + Stage 5 calibration with
    `100.0%` Touch Set recall (`28/31` at `100.0%` precision; `0` out-of-scope files), `0` added docstrings/comments
    across all `31` diffs, `0` cancelled CI runs across `240` Coherence check-runs, `0` silent `pass` in Coherence (`26`
    `broad_except`), and `bcad21c86e` CI is 100% green (`#88` cut provider `deepcopy` `17->2`, `#87+#92` broke
    `commands<->container`, `#91+#94` cut env reads `40->19` -> extended **`0634`**; HAC `#444+#453` cut `broad_except`
    `137->131` -> extended **`0534`**).
- **Per-flow churn summary (`31` PRs:
  `CI heads / bookkeeping heads / total check-runs / bookkeeping checks (cancelled, failed) / review iters [full+scoped] / non-defect churn`):**
  - `HAC #428`: `3 / 2 / 48 / 32 (1 canc) / 1+0 (0 churn)`; `#430`: `5 / 3 / 80 / 48 (13 canc) / 1+1 (0 churn)`
  - `HAC #431`: `3 / 2 / 48 / 32 (3 canc) / 1+0 (0 churn)`; `#432`: `3 / 2 / 48 / 32 (3 canc) / 1+0 (0 churn)`
  - `HAC #433`: `3 / 2 / 48 / 32 (2 canc) / 1+0 (0 churn)`; `#434`: `6 / 4 / 96 / 64 (15 canc) / 2+1 (0 churn)`
  - `HAC #437`: `5 / 3 / 80 / 48 (13 canc) / 1+1 (0 churn)`; `#438`: `3 / 2 / 48 / 32 (3 canc) / 1+0 (0 churn)`
  - `HAC #439`: `3 / 2 / 48 / 32 (3 canc) / 1+0 (0 churn)`; `#440`: `5 / 3 / 80 / 48 (15 canc) / 1+1 (0 churn)`
  - `HAC #442`: `6 / 4 / 96 / 64 (16 canc) / 2+0 (0 churn)`; `#443`: `5 / 3 / 80 / 48 (23 canc, 1 fail) / 2+0 (0 churn)`
  - `HAC #444`: `3 / 2 / 48 / 32 (1 canc) / 1+0 (0 churn)`; `#446`: `5 / 3 / 80 / 48 (18 canc) / 1+1 (0 churn)`
  - `HAC #447`: `5 / 3 / 80 / 48 (16 canc) / 1+1 (0 churn)`; `#448`: `5 / 3 / 80 / 48 (19 canc) / 1+1 (0 churn)`
  - `HAC #449`: `5 / 3 / 80 / 48 (15 canc) / 1+1 (0 churn)`; `#451`: `5 / 3 / 80 / 48 (13 canc) / 1+1 (0 churn)`
  - `HAC #452`: `5 / 4 / 80 / 64 (2 canc, 1 fail) / 3+0 (0 churn)`; `#453`: `3 / 2 / 48 / 32 (1 canc) / 1+0 (0 churn)`
  - `HAC #454`: `3 / 2 / 48 / 32 (1 canc) / 1+0 (0 churn)`; `#455`: `3 / 2 / 48 / 32 (2 canc) / 1+0 (0 churn)`
  - `HAC #456`: `5 / 3 / 80 / 48 (12 canc) / 1+1 (0 churn)`
  - `COH #86, #87, #88, #90, #91, #92, #93, #94`: each `3 / 2 / 30 / 20 (0 canc, 0 fail) / 1+0 (0 churn)`
- **Per-step timing table (`31` merged PRs since `2026-11-27T15:55:01Z`):** **not completed**. The audit subagent
  stopped on a `RESOURCE_EXHAUSTED` quota error before writing it; the churn summary above and the stage timings in the
  findings are the only timing evidence recorded for this audit.

| Step                                       | Count |     Median (s / min) |    Longest (s / min) | Category / Notes                                                                           |
| :----------------------------------------- | ----: | -------------------: | -------------------: | :----------------------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)      |     0 |         not measured |         not measured | `31/31` unlogged in wrapper (`0412`)                                                       |
| Stage 1 (`INTENT`)                         |     4 |      18.0 s (0.30 m) |      30.0 s (0.50 m) | Working (`#448, #449, #451, #450`; `27/31` unlogged; `#450` 1st try 15m)                   |
| Stage 2 (`PLAN`, intent -> plan commit)    |    31 |     217.0 s (3.62 m) |     366.0 s (6.10 m) | Working (`#447` max `6.10 m`)                                                              |
| Stage 3 admission wait                     |     4 |      36.5 s (0.61 m) |      75.0 s (1.25 m) | Waiting (`#448` `25s+75s`, `#449` `26s+39s`, `#451` `38s`, `#450` `34s`)                   |
| Stage 3 (`EXECUTE` active, excl. idle)     |    31 |     571.0 s (9.52 m) |   2476.0 s (41.27 m) | Working (`#448` max `41.27 m`; `#449` `36.15 m`)                                           |
| Execute commit -> PR create                |    31 |      38.0 s (0.63 m) |     584.0 s (9.73 m) | Working (`#447` `9.73 m`, `#446` `9.60 m` at `21:27->21:37Z`)                              |
| Stage 4 (`REVIEW` active, excl. idle)      |    31 |    660.0 s (11.00 m) |   2617.0 s (43.62 m) | Working + CI (`#443` max `43.62 m`; `#452` 3 full iters `23.6 m`)                          |
| Stage 5 carry-over CI wait (`sync` merges) |     0 |                  0 s |                  0 s | `0/31` target merges during `15:55Z–23:38Z` window                                         |
| Stage 5 calibration work (excl. CI)        |    31 |      27.0 s (0.45 m) |      36.0 s (0.60 m) | Working (`#430`, `#451` max `0.60 m`)                                                      |
| Stage 5 final-head CI reg wait             |    31 |      15.0 s (0.25 m) |      50.0 s (0.83 m) | Waiting on CI (`COH #88` max `50 s`)                                                       |
| Stage 5 final-head CI wait                 |    31 |     303.0 s (5.05 m) |    933.0 s (15.55 m) | Waiting on CI (`COH #88` `15.55 m`, `HAC #443` `9.75 m`; `0383`, `0588`)                   |
| Stage 5 (`CALIBRATE` total)                |    31 |     352.0 s (5.87 m) |   1004.0 s (16.73 m) | Work + CI (`COH #88` `16.73 m`, `HAC #443` `10.42 m`; `0383`)                              |
| Idle between stop & resume                 |     5 | 10279.8 s (171.33 m) | 10695.0 s (178.25 m) | Idle (`#442` `145.6m`, `#443` `173.5m`, `#444` `169.9m`, `#448` `171.3m`, `#449` `178.3m`) |
| Human wait (final CI -> merge)             |    31 | 21230.0 s (353.83 m) | 27959.0 s (465.98 m) | Waiting on human (`COH #86` `466.0 m`, `HAC #428` `437.5 m`; burst merge)                  |

- **Not measured:** `27/31` merged flows left no `todo/flow-*.log` (`0412`), leaving Pre-flight (`31/31`), Stage 1
  (`27/31`), Stage 3 admission (`27/31`), Stage 4 inner reviewer/resolver splits (`27/31`), and per-turn LLM tokens
  (`31/31`, `0629`) unmeasured.
- **Issues created:** **`holon-agentic-coder#1258`** (high: HAC `main` broken at `27b4197e7` after burst merge —
  `preflight<->preflight_cooldown` cycle `#432+#456` and `test_plan_scope_guard.py` missing `assumptions` `#430+#438`).
- **Issues extended:** **`holon-agentic-coder#1161`**, **`holon-agentic-coder#837`**,
  **`holon-agentic-coder-ref-metadata#199`**, **`holon-agentic-coder#1216`**, **`holon-agentic-coder#1223`**,
  **`holon-coherence#262`**, **`holon-coherence#190`**, **`holon-agentic-coder#884`**, **`0628`**, **`0633`**,
  **`0634`**, **`0636`**, **`0637`**.
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `hac@27b4197e77` vs `1f3331637`;
  `coherence@bcad21c86e` vs `4d2cfcf8`):**
  - **Overall scores:** **`holon-coherence` `8.2 / 10 (+0.1)`** and **`holon-agentic-coder` `7.6 / 10 (+0.1)`**.
  - **Coherence deltas (`4d2cfcf8 -> bcad21c86e`):** Clean Architecture `7.9->8.1 (+0.2)` (`#87+#92` broke
    `commands<->container`), Modularity `7.9->8.0 (+0.1)` (`>200L` `17->16`, `#90` `--fail-on-stale-overrides`, `3`
    stale overrides `0637`), Clean Code `7.6->7.9 (+0.3)` (`#88` `deepcopy` `17->2`, `#91+#94` env `40->19`), Self-Doc
    Code `8.3->8.5 (+0.2)` (`#86` `10->1` `*_self_doc.py`), Testability `8.3->8.4 (+0.1)` (`1,082->1,097` `test_*`, `0`
    cancelled runs), Security `8.6->8.7 (+0.1)` (`#93` `make install-hooks`), Config/Obs `7.6->7.7 (+0.1)` (`40->19` env
    sites `0634`, `81->105` pending fragments `0620`, `160/240` bookkeeping CI `0588`).
  - **HAC deltas (`1f3331637 -> 27b4197e77`):** Clean Architecture `6.7->6.8 (+0.1)` (`#439` broke `ledger<->knowledge`,
    `#432` root ratchet, regressed by `#456` `preflight<->preflight_cooldown` `0639`), Complexity `5.8->6.0 (+0.2)`
    (`#442` `turns.py:run_turn` `CC=49->4`), Clean Code `7.4->7.5 (+0.1)` (`broad_except` `137->131`), Self-Doc Code
    `8.2->8.5 (+0.3)` (`#428` `31->2` `test_self_doc*.py`, `#454+#455` `# why:` `584->608`, test docstrings
    `1,022->638`), Extensibility `6.8->7.1 (+0.3)` (`#431` `GitForge` + stage registry), Testability `8.0->7.9 (-0.1)`
    (`#443/#448/#449` git speedups, **but** `Test - Unit` & `Test - Stress` RED on `main` `27b4197e7` `0639`), Error
    Handling `8.2->8.4 (+0.2)` (`broad_except` `137->131`, silent `pass` `3->2`, `#433/#446/#447/#451/#456`).

### 2026-11-27T15:55:01Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`8` newly merged PRs since `2026-11-27T12:14:08Z`, bringing `holon-agentic-coder`
  `origin/main` to `1f3331637` and `holon-coherence` `origin/main` to `4d2cfcf8`):
  - `holon-agentic-coder` (`4`): `#415` (`12:26:25Z`, `bebb0840d`, Issue `holon-agentic-coder#1248`), `#424`
    (`12:26:42Z`, `c03385aff`, Issue `holon-agentic-coder#1246`), `#425` (`12:48:20Z`, `da13a83ca`, Issue
    `holon-agentic-coder#1241` slice 1), `#426` (`12:48:20Z`, `1f3331637`, Issue `holon-agentic-coder#813`).
    Halted/parked: `#427` (`0607`, `CF-0065`), `0424` (`CF-0064`), `0599`/`0590`/`0619` (`exit code 3` at `12:45Z`).
  - `holon-coherence` (`4`): `#83` (`12:24:01Z`, `9eddccdc3`, Issue `holon-coherence#254` slice), `#67` (`12:27:09Z`,
    `63a6bf3f7`, Issue `holon-coherence#256` slice), `#84` (`12:40:45Z`, `71d46b44b`, Issue `holon-coherence#253` slice
    1), `#85` (`12:40:45Z`, `4d2cfcf81`, Issue `holon-coherence#254` slice).
- **Last merged pull requests at audit baseline:** `Holon-Agentic-Coder/holon-agentic-coder#426` (`1f3331637`);
  `Holon-Agentic-Coder/holon-coherence#85` (`4d2cfcf8`).
- **Coordinator failure ledger repeats (`CF-0062`–`CF-0065`, `4` new rows since `CF-0061`):**
  - `intent-scope` (`2` new rows `CF-0064` & `CF-0065`, `16` total — **repeat flagged high priority**): `CF-0064`
    (`0424` `review-posting-transient-retry`, `12:29:32Z`) halted in Stage 3 after 2 re-plans because intent omitted
    `flow/lazy_exports_review.py` (`REVIEW_LAZY_EXPORTS`) and `tests/test_review_loop.py` (`HTTP 502` fixtures);
    `CF-0065` (`HAC #427`, `0607`, `15:39:27Z`) halted in Stage 4 iter 1 with `touch_set_violation` on
    `tests/flow/test_local_test_finding.py` after expanding `intent-0607` for `lazy_exports_review.py` without running a
    fail-closed `intent-check` guard -> extended **`0546`** and **`0543`**.
  - `overlap-scheduling` (`1` new row `CF-0062`, `16` total — **repeat flagged high priority**): Relaunched `0607`
    (`I-1795780932`) with `lazy_exports_review.py` parked at Stage 3 admission (`EV 52.20`) because live `0424`
    (`flow/review/*`) dynamically re-planned into `lazy_exports_review.py` (`P-1795780572`) -> extended **`0628`** and
    **`0543`**.
  - `resume-checkpoint` (`1` new row `CF-0063`, `5` total — **repeat flagged high priority**): Resumed `HAC #408`
    (`12:12:18Z`) got `3/3 APPROVED`, then halted on `FIND-CI-002` (`lint-md` on 36 historical `plans/*_calibration.md`
    files, `0392`) when the in-loop resolver left zero non-ledger edits and crashed `git commit` on an empty index
    (`0409`).
  - **Quota `exit code 3` idle restarts:** `0599`, `0590`, and `0619` exited `3` in Stage 3 at `12:45:16Z–12:45:46Z` and
    idled **`~181 min` (`>9` flow-hours)** until `15:46:55Z–15:47:02Z` restarts -> extended **`0625`**.
- **Concrete Audit Findings & Clean Checks (`#415`, `#424`–`#426`, `#83`, `#67`, `#84`, `#85`):**
  - **Stage 4->5 triple push & `ci_merge_push_gate` miss (`HAC #425`, `#426`):** Stage 4->5 pushed 3 commits in 12 s
    (`chore(review) iteration` -> `sync: merge target` -> `chore(review) stage 5 carry-over`), cancelling `24` (`#425`)
    / `17` (`#426`) intermediate check-runs and breaking `ci_merge_push_gate` (`0454`), forcing `stage 5 carry-over` to
    run full CI (`740 s` / `12.3 min` on `#425`, `509 s` / `8.5 min` on `#426`) before a second Stage 5 CI wait on
    `chore(calibration)` (`114–135 s`), overrunning Stage 5's 10-min budget (`14.9 min`, `11.7 min`) -> **new Issue
    `0638`** (and extended **`0383`**). Across all 8 PRs, **`31/42` (`73.8%`) CI-tested heads and `365/509` (`71.7%`)
    check-runs** (`210/287` HAC + `155/222` Coherence) ran on bookkeeping/sync commits (extended **`0588`**).
  - **HAC import-cycle ratchet root-module blind spot (`#415`):** `test_import_cycle_ratchet.py:19-28` scans
    subdirectories only, missing `4` active root-module cycles (`calibration<->calibration_self_check` `2<->1`,
    `entrypoint<->review_target` `1<->1`, `flow<->review_target` `8<->4`, `flow<->flow_guard` `4<->1`) -> **new Issue
    `0635`**.
  - **Unpromoted pending ledger backlog (`#424` + Coherence):** `HOLON_LEDGER_BOT_TOKEN` remains unconfigured in both
    repos; HAC pending fragments grew `291 -> 303` (`4,357` rows) after `0611` closed on `promote-ledger.yml` debounce
    -> **new Issue `holon-agentic-coder#887`**, while Coherence grew `69 -> 81` (`737` rows -> extended
    **`holon-coherence#190`**).
  - **Coherence stale `module_budgets.json` overrides (`#67`, `#85`):** `#67` shrank `proxy/dashboard.py` (`383->9L`)
    and `#85` shrank `metrics/aggregation.py` (`222->150L`) below the `200L` default cap, leaving 2 stale overrides ->
    **new Issue `holon-coherence#192`**.
  - **Ongoing structural items:** `#426` added `test_self_doc_tests_49.py` (31st `test_self_doc*.py` file -> extended
    **`0601`**), and all `8/8` squash merges still added 5 `Co-authored-by: Holon <Role> Agent` trailers on `main`
    (extended **`0633`**).
  - **Clean findings (examined and in order):** All `8/8` merged PRs passed `3/3 APPROVED` + Stage 5 calibration with
    `100.0%` Touch Set precision/recall, `0` newly introduced docstrings or prose comments across touched code, and `0`
    cancelled CI runs in Coherence (`222` check-runs). Coherence `#84` broke `parsers<->providers` (`3<->4 -> 0`) and
    `#85` dropped Coherence `broad_except` (`30 -> 26`, `0` silent `pass`).
- **Per-flow churn summary (`8` PRs, CI heads / bookkeeping heads / total check-runs / bookkeeping checks / cancelled /
  review iterations / non-defect churn):**
  - `HAC #415`: `4 / 3 / 60 / 45 (11 canc) / 2 full (0 churn; iter 1 quota exit 3)`
  - `HAC #424`: `3 / 2 / 45 / 30 (1 canc) / 1 full (0 churn)`
  - `HAC #425`: `7 / 5 / 112 / 80 (36 canc, 1 fail on execute) / 1 full + 1 scoped (2 target-merge carry-over)`
  - `HAC #426`: `5 / 4 / 70 / 55 (17 canc) / 1 full (2 target-merge carry-over)`
  - `COH #83`: `3 / 2 / 30 / 20 (0 canc) / 1 full (0 churn)`
  - `COH #67`: `9 / 7 / 82 / 65 (0 canc, 6 fail pre-0623) / 4 full (2 target-merge carry-over; parked 241.9m on #77)`
  - `COH #84`: `6 / 4 / 60 / 40 (0 canc, 1 fail iter1 fix) / 1 full + 1 scoped (2 target-merge carry-over)`
  - `COH #85`: `5 / 4 / 50 / 40 (0 canc) / 1 full (2 target-merge carry-over)`
- **Per-step timing table (`8` merged PRs since `2026-11-27T12:14:08Z`):**

| Step                                       | Count |     Median (s / min) |    Longest (s / min) | Category / Notes                                                         |
| :----------------------------------------- | ----: | -------------------: | -------------------: | :----------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)      |     0 |         not measured |         not measured | `0/8` wrapper pre-flight timestamps (`0412`)                             |
| Stage 1 (`INTENT`)                         |     3 |      17.0 s (0.28 m) |      17.0 s (0.28 m) | Working (`#425`, `#426`, `#83`; `5/8` unlogged)                          |
| Stage 2 (`PLAN`, intent -> plan commit)    |     8 |     189.0 s (3.15 m) |     290.0 s (4.83 m) | Working (`#84` max `4.83 m`)                                             |
| Stage 3 admission wait                     |     3 |      17.0 s (0.28 m) |      21.0 s (0.35 m) | Waiting (`#425` `21s`, `#426` `17s`, `#83` `5s`; `5/8` unlogged)         |
| Stage 3 (`EXECUTE` total, plan -> exec)    |     8 |     379.0 s (6.32 m) |     501.0 s (8.35 m) | Working (`#426` max `8.35 m`)                                            |
| Execute commit -> PR create                |     8 |      26.0 s (0.43 m) |      50.0 s (0.83 m) | Working (`#415` max `0.83 m`)                                            |
| Stage 4 (`REVIEW` active, excl. idle)      |     7 |     561.0 s (9.35 m) |   1743.0 s (29.05 m) | Working + CI (`#67` 4 iters max; `#415` iter2 unsplit from 114.2m reset) |
| Stage 5 carry-over CI wait (`sync` merges) |     5 |     438.0 s (7.30 m) |    740.0 s (12.33 m) | Waiting on CI (`#425` `12.33 m`, `#426` `8.48 m`; `0638`)                |
| Stage 5 calibration work (excl. CI)        |     8 |      20.0 s (0.33 m) |      29.0 s (0.48 m) | Working (`#85` max `0.48 m`)                                             |
| Stage 5 final-head CI reg wait             |     8 |      14.0 s (0.23 m) |      15.0 s (0.25 m) | Waiting on CI (`#415`, `#426` max `15 s`)                                |
| Stage 5 final-head CI wait                 |     8 |     178.5 s (2.98 m) |    723.0 s (12.05 m) | Waiting on CI (`#415` max `12.05 m`; `#85` `5.50 m`)                     |
| Stage 5 (`CALIBRATE` total)                |     8 |    610.0 s (10.17 m) |    886.0 s (14.77 m) | Work + CI (`#425` `14.77 m`, `#85` `13.70 m`, `#426` `11.53 m`; `0383`)  |
| Idle between stop & resume                 |     2 | 10680.5 s (178.01 m) | 14512.0 s (241.87 m) | Idle (`#67` `241.9 m` on `#77`; `#415` `114.2 m` quota reset+iter2)      |
| Human wait (final CI -> merge)             |     8 |     245.0 s (4.08 m) |   5618.0 s (93.63 m) | Waiting on human (`#415` `93.63 m`; `#67` `13.83 m`; others `1.1–10.3m`) |

- **Not measured:** `5/8` flows (`HAC #415`, `#424`; `COH #67`, `#84`, `#85`) preserved no `todo/flow-*.log` (`0412`),
  leaving Pre-flight (`8/8`), Stage 1 (`5/8`), Stage 3 admission/sync (`5/8`), Stage 4 inner reviewer/resolver splits
  (`5/8` + `#415` iter-2 active vs idle), and per-stage/turn LLM token counts (`8/8`, `0629`) unmeasured.
- **Issues created:** **`holon-agentic-coder#1256`** (normal: HAC extend `test_import_cycle_ratchet.py` to cover root
  modules), **`holon-agentic-coder#887`** (high: HAC drain `303` pending fragments and configure
  `HOLON_LEDGER_BOT_TOKEN`), **`0637`** (normal: Coherence reject missing/stale `module_budgets.json` overrides and
  prune `dashboard.py` + `aggregation.py`), **`0638`** (high: Stage 4->5 triple push cancels CI and breaks
  `ci_merge_push_gate` on `stage 5 carry-over`).
- **Issues extended:** **`holon-agentic-coder#1161`**, **`holon-agentic-coder#837`**, **`holon-agentic-coder#1220`**,
  **`holon-agentic-coder#1223`**, **`holon-coherence#262`**, **`holon-agentic-coder#1241`**, **`holon-coherence#190`**,
  **`holon-agentic-coder#1253`**, **`0628`**, **`0633`**.
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `hac@1f3331637` vs `2a83e4cc7`;
  `coherence@4d2cfcf8` vs `4a02926b`):**
  - **Overall scores:** **`holon-coherence` `8.1 / 10 (+0.1)`** widens its lead over **`holon-agentic-coder`
    `7.5 / 10`**.
  - **Coherence deltas (`4a02926b -> 4d2cfcf8`):** Clean Architecture `7.7->7.9 (+0.2)` (`#84` broke
    `parsers<->providers` `3<->4 -> 0`), Modularity `7.7->7.9 (+0.2)` (`#67` `dashboard.py` `383->9L`, `#85`
    `aggregation.py` `222->150L`, `>200L` `19->17`, `2` stale overrides **`0637`**), Clean Code `7.4->7.6 (+0.2)` (`#85`
    `metrics_math.py`, `#84` `_common.py`, `-461` `src/` LOC), Extensibility `7.7->8.0 (+0.3)` (`#84`
    `ProviderFormat.matches()` + dynamic registry), Testability `8.2->8.3 (+0.1)` (`+706` test LOC, `1,067->1,082`
    `test_*`, `0` cancelled runs), Error Handling `8.2->8.3 (+0.1)` (`broad_except` `30->26`, `0` silent `pass`, `#83`
    SSE finish), Config/Observability `7.7->7.6 (-0.1)` (`69->81` pending fragments `0620`, `155/222` bookkeeping CI
    `0588`, `39` non-settings env sites `0634`).
  - **HAC deltas (`2a83e4cc7 -> 1f3331637`):** Clean Architecture `6.6->6.7 (+0.1)` (`#415` ratchet, `4` root cycles
    remain **`0635`**), Self-Doc Code `8.1->8.2 (+0.1)` (`#425` AST gate, `#426` `1,057->1,022` test docstrings, `31`
    `test_self_doc*.py` copies `0601`), Testability `7.9->8.0 (+0.1)` (`+3` test files, `5,177->5,207` `test_*`, `65`
    cancelled check-runs).

### 2026-11-27T12:14:08Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`7` newly merged `holon-coherence` PRs `#76`–`#82` since the Coherence audit baseline
  `52019174f` / `#73`, bringing `holon-coherence` `origin/main` to `4a02926b`; `0` new merges in `holon-agentic-coder`
  since `2a83e4cc7` / `#422`):
  - `holon-coherence` (`7`): `#76` (`11:45:04Z`, `1bf07f6b`, Issue `holon-coherence#265`), `#77` (`11:45:04Z`,
    `bfdb1fd7`, Issue `holon-coherence#267`), `#78` (`11:45:22Z`, `010ffa26`, Issue `holon-coherence#259`), `#79`
    (`11:45:42Z`, `0491b550`, Issue `holon-coherence#266`), `#80` (`11:46:00Z`, `827e15ac`, Issue `holon-coherence#254`
    slice), `#81` (`11:46:18Z`, `ffb48044`, Issue `holon-coherence#255` slice), `#82` (`12:03:51Z`, `4a02926b`, Issue
    `holon-coherence#255` slice). Open/in-flight Coherence flows: `#66` (`holon-coherence#254` `CF-0044`), `#67`
    (`holon-coherence#256`), `#70` (`holon-coherence#254` `CF-0054`), `0527` (`coherence-provider-format-seam`, re-cut
    onto `4a02926b` after `CF-0061`), `0528` (`coherence-translation-sse-finish`).
  - `holon-agentic-coder` (`0` new merges since `#422` `2a83e4cc7`): open PRs include `#413` (`0611`, `CF-0055`), `#415`
    (`0615`, `3/3 APPROVED` + `CLEAN`), `#420` (`0601`, `CF-0058`), `#421` (`0617`, `CF-0059`), `#423` (`0607`,
    `CF-0060`).
- **Last merged pull requests at audit baseline:** `Holon-Agentic-Coder/holon-agentic-coder#422` (`2a83e4cc7`);
  `Holon-Agentic-Coder/holon-coherence#82` (`4a02926b`).
- **Coordinator failure ledger repeats (`CF-0059`–`CF-0061`, `2` new rows since `CF-0059`):**
  - `intent-scope` (`1` new row `CF-0060`, `17` total — **repeat flagged high priority**): `CF-0060` (`HAC #423`,
    `0607`, `12:00:07Z`) halted in Stage 4 with `touch_set_violation` (`15.0 min` Stage 4 + `13.9 min` Stages 1–3) when
    resolver commit `755a54cdec86` added an export in `flow/lazy_exports_review.py` -> extended **`0546`**
    (`flow/review/*` -> `flow/lazy_exports_review.py` companion rule) and **`0627`** (`5` Stage 4 resolver escapes).
  - `resume-checkpoint` (`1` new row `CF-0061`, `4` total — **repeat flagged high priority**): Resuming Coherence Issue
    `0527` (`coherence-provider-format-seam`) `--from-stage execute` after `PR #77` (`bfdb1fd`) merged failed with
    `module_budget_change_refused` (`E-1795780320`) because pre-`#77` `plan_branch` (`334357d`) was never synced with
    `origin/main` before `dispatch_executor` (`pipeline.py:299` / `execute.py:175` follow `target_sync_hooks.py:52`'s
    `context.execution_branch` ahead of `plan_branch`, and `plan_refresh_stage_failure` only runs when
    `admission.waited_since` is set in `admission_state.py:74-77`) -> **new Issue `holon-agentic-coder#1255`**.
- **Concrete Coherence `#76`–`#82` audit findings & clean checks:**
  - **Root-module import-cycle blind spot (`#76`):** `tests/test_import_cycle_ratchet.py:69-74` skips root-level
    `src/holon_coherence/*.py` files, missing `payload_cleaner <-> providers` (`2<->4`),
    `payload_cleaner <-> reduction_passes` (`1<->1`), and newly surfaced `hybrid_cache <-> proxy` (`1<->1`,
    `hybrid_cache.py:35` <-> `proxy/addon.py:11`) -> **new Issue `holon-coherence#268`** (and extended
    **`holon-coherence#253`**).
  - **Squash-merge `Co-authored-by:` trailers & local hook wiring (`#78`):** Even after `#78` added
    `scripts/check_commit_trailers.py`, `.githooks/commit-msg`, and `test-commit-trailers.yml`, all `5` subsequent
    squash merges on `holon-coherence/main` (`010ffa2`–`4a02926b`) carry `5` `Co-authored-by: Holon <Role> Agent`
    trailers synthesized from per-stage commit authors, and `holon-coherence` lacks `core.hooksPath .githooks` setup ->
    **new Issue `holon-coherence#191`**.
  - **Residual env reads & wire-log disk bounds (`0529` closed after `#81`/`#82`):** `#81` introduced
    `CoherenceSettings.from_env()` for `3` consumers, leaving **`36` `os.getenv`/`os.environ` sites across `11`
    modules** (including import-time freezes in `mitm_addon.py:87` and `proxy/wire_log.py:43`) plus unbounded wire-log
    disk rotation -> **new Issue `holon-coherence#269`**.
  - **Pending fragments & bookkeeping CI churn:** Pending fragments grew `48 -> 69` (`+21` across `#76`–`#82` ->
    extended **`0620`**), and **`14/24` CI-tested heads (`132/222` check-runs, `59.5%`)** re-ran full CI on
    `chore(review)` / `chore(calibration)` commits (extended **`0588`**).
  - **Clean findings (examined and in order):** All `7` merged Coherence PRs (`#76`–`#82`) passed `3/3 APPROVED` with
    `100.0%` Touch Set precision/recall, `0` docstrings / `0` prose comments across all changed files, `0` cancelled CI
    runs across `222` check-runs, and `#79` eliminated all `3` remaining silent `except Exception: pass` blocks
    (`3 -> 0`). Note `#81` (`ffb48044`) merged at `11:46:18Z`, `1s` / `13s` ahead of `unit (ubuntu-latest)` and
    `make (macos-latest)` completing on Stage 5 commit `e8f931e2` (`0602` already tracks final-head CI gating).
- **Per-flow churn summary (`#76`–`#82`, CI heads / total checks / review iterations / churn vs defect):**
  - `#76`: `4 / 36 (1 fail on c889dded integration, 0 canc) / 2 full (0 defect; iter 1 rejected FIND-CI-001)`
  - `#77`: `3 / 27 (0 fail, 0 canc) / 1 full (0 churn)`
  - `#78`: `3 / 30 (0 fail, 0 canc) / 1 full (0 churn)`
  - `#79`: `5 / 45 (0 fail, 0 canc) / 1 full + 1 scoped (0 churn; iter 1 resolved R2-F1, R3-F1)`
  - `#80`: `3 / 27 (0 fail, 0 canc) / 1 full (0 churn)`
  - `#81`: `3 / 27 (0 fail, 0 canc) / 1 full (0 churn)`
  - `#82`: `3 / 30 (0 fail, 0 canc) / 1 full (0 churn)`
- **Per-step timing table (`holon-coherence` `#76`–`#82` plus active `0527`, `0528`, `0601` runs):**

| Step                                        | Count |    Median (s / min) |    Longest (s / min) | Category / Notes                                                       |
| :------------------------------------------ | ----: | ------------------: | -------------------: | :--------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)       |     - |        not measured |         not measured | Only `2` recent `todo/flow-*.log` (`0528`, `0601`); `#76–#82` unlogged |
| Stage 1 (`INTENT`)                          |     3 |     17.0 s (0.28 m) |      17.0 s (0.28 m) | Working (`0527`, `0528`, `0601`; `#76–#82` Stage 1 start unlogged)     |
| Stage 2 (`PLAN`, intent -> plan commit)     |     9 |    169.0 s (2.82 m) |     597.0 s (9.95 m) | Working (`#81` max `9.95 m`)                                           |
| Stage 3 (`EXECUTE` — succeeded)             |     8 |    218.1 s (3.63 m) |     370.0 s (6.17 m) | Working (`0601` max `6.17 m`; `#79` `283.2 s` max in `#76–#82`)        |
| Stage 3 (`EXECUTE` — quota `exit 3`)        |     2 |    151.6 s (2.53 m) |     166.8 s (2.78 m) | Quota `exit 3` (`#76` `166.8 s`, `#77` `136.3 s`)                      |
| Execute commit -> PR create                 |     8 |     20.5 s (0.34 m) |      23.0 s (0.38 m) | Working (`#82` max `23.0 s`)                                           |
| Stage 4 (`REVIEW` PR -> last review commit) |     7 |    310.0 s (5.17 m) |    786.0 s (13.10 m) | Working + CI (`#79` max `13.10 m`; `#76` `661.0 s`)                    |
| Stage 5 calibration work (excl. CI)         |     7 |     19.0 s (0.32 m) |      20.0 s (0.33 m) | Working (`#79`, `#80` max `20.0 s`)                                    |
| Stage 5 final-head CI reg wait              |     7 |     14.0 s (0.23 m) |      21.0 s (0.35 m) | Waiting on CI (`#80` max `21.0 s`)                                     |
| Stage 5 final-head CI wait                  |     7 |    207.0 s (3.45 m) |     374.0 s (6.23 m) | Waiting on CI (`#80` max `6.23 m`)                                     |
| Stage 5 (`CALIBRATE` total)                 |     7 |    242.0 s (4.03 m) |     415.0 s (6.92 m) | Work + CI (`#80` max `6.92 m`)                                         |
| Idle between stop & resume                  |     3 | 7842.0 s (130.70 m) | 17059.0 s (284.32 m) | Idle (`#76`/`#77` `130.7 m` quota reset; `#78` `284.3 m`)              |
| Human wait (clean CI -> merge, Coherence)   |     6 |  1820.0 s (30.33 m) |   2517.0 s (41.95 m) | Waiting on human (`#77` max; `#81` merged `13 s` before final CI end)  |

- **Not measured:** `0/7` Coherence flows (`#76`–`#82`) preserved `todo/flow-*.log` (`0412`), leaving pre-flight, Stage
  1 start, Stage 3 admission, and Stage 4 reviewer/resolver inner splits unmeasured; per-stage/turn LLM token usage
  remains unrecorded (`0629`).
- **Issues created:** **`holon-agentic-coder#1255`** (high: Stage 3 resume refreshes stale `plan_branch` onto
  `origin/main` before executor dispatch), **`0632`** (normal: extend Coherence `test_import_cycle_ratchet.py` to cover
  root-level modules), **`0633`** (normal: prevent squash-merge `Co-authored-by:` agent trailers on `main` & wire
  Coherence `.githooks`), **`0634`** (normal: migrate remaining `36` `os.getenv` sites in Coherence to
  `CoherenceSettings.from_env()` & bound wire-log disk).
- **Issues extended:** **`holon-coherence#253`**, **`holon-coherence#254`**, **`holon-agentic-coder#1223`**,
  **`holon-coherence#262`**, **`holon-coherence#190`**, **`holon-agentic-coder#1254`**.
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `coherence@4a02926b` vs
  `52019174f`; `hac@2a83e4cc7` unchanged):**
  - **Overall scores:** **`holon-coherence` `8.0 / 10 (+0.1)`** widens its lead over **`holon-agentic-coder`
    `7.5 / 10`** (`coherence@4a02926b` closed `0621`, `0622`, `0623`, `0567`, `0529` and landed `0528` single-copy).
  - **Coherence deltas (`52019174f -> 4a02926b`):** Clean Architecture `7.6->7.7 (+0.1)` (`#76` subpackage cycle
    ratchet; `hybrid_cache<->proxy` & root-module blind spot **`0632`**), Modularity `7.6->7.7 (+0.1)` (`#77` unblocked
    shrinking), Clean Code `7.3->7.4 (+0.1)` (`#80` single-copy `payload_cleaner`, `#81` `settings.py`), Testability
    `8.0->8.2 (+0.2)` (`+6` test files / `+1,378` test LOC, `1,067` `test_*`, `0` cancelled CI runs), Error Handling
    `7.9->8.2 (+0.3)` (`#79` `3->0` silent `pass`, `33->30` `broad_except`, AST ratchet across `19` modules), Security &
    Docker `8.4->8.6 (+0.2)` (`#82` multi-arch digests, frozen `uv.lock`, `HEALTHCHECK`, `.dockerignore`; `#78` trailer
    check), Config/Observability `7.7 (0.0)` (`#81` `CoherenceSettings.from_env()` offset by `48->69` pending fragments
    `0620` and `132/222` bookkeeping CI runs `0588`).

### 2026-11-27T11:54:15Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`7` merges in `holon-agentic-coder` since `2026-11-27T10:56:02Z` at
  `holon-agentic-coder#411` and `holon-coherence#73`):
  - `holon-agentic-coder` (`7`): `#412` (`11:40:08Z`), `#414` (`11:40:26Z`), `#416` (`11:41:06Z`), `#417` (`11:41:23Z`),
    `#418` (`11:41:40Z`), `#419` (`11:41:58Z`), `#422` (`11:42:42Z`). Open: `#413` (`0611`, halted `CF-0055`), `#415`
    (`0615`, `3/3 APPROVED` + `calibrate: ok`, `CLEAN`), `#420` (`0601`, halted `CF-0058`), `#421` (`0617`, halted
    `CF-0059`), `#423` (`0607`, in Stage 4 review).
  - `holon-coherence` (`0` at trigger baseline `52019174`; note `#76`–`#81` merged concurrently at `11:45:04Z–11:46:18Z`
    while this audit ran and remain queued for the next fifth-merge audit).
- **Last merged pull requests at audit baseline:** `Holon-Agentic-Coder/holon-agentic-coder#422` (`2a83e4cc7`);
  `Holon-Agentic-Coder/holon-coherence#73` (`52019174f`).
- **Coordinator failure ledger repeats (`CF-0056`–`CF-0059`, `4` new rows since `CF-0055`):**
  - `overlap-scheduling` (`2` new rows, `15` total — **repeat flagged high priority**): `CF-0056` (`0535` Stage 2
    widened into `flow/review/loop.py`, overlapping `#412`) and `CF-0057` (`0610` launched without reading `0216`'s
    `plans/*/P-*.md ## Touch Set`, hitting `flow/stages/plan.py`). `slot_keeper.py` only checks `queue.json`
    `kind=resume` entries rather than scanning all on-disk parked flow worktrees -> **new Issue
    `holon-agentic-coder-ref-metadata#237`** (extended `0610`).
  - `intent-scope` (`2` new rows, `16` total — **repeat flagged high priority**): `CF-0058` (`#420` `0601` omitted
    `tests/test_ci_bookkeeping_wiring.py` when adding `.github/workflows/test-self-doc-behavior.yml` -> extended `0546`,
    `0624`) and `CF-0059` (`#421` `0617` edited `flow/lazy_exports.py` and `flow/stages/calibrate.py` -> extended
    `0546`, `0624`). Inspecting `flow/review/resolver.py:112-135` and `entrypoint/review_loop.py:323-375` confirmed
    Stage 4's resolver prompt never receives the plan's Touch Set -> **new Issue `holon-agentic-coder#1254`**.
- **Premature merge & clean findings:**
  - **Premature mid-Stage-5 merge (`HAC #419`, `b366a559e`):** Merged at `11:41:58Z` (`33 s` after Stage 5 pushed
    `2bf82d86`) with `2` macOS unit checks still pending, **0 `_calibration.md` / Stage 5 reconciliation commits**, and
    checkpoint stranded at `stage: calibrate` -> extended **`0602`** so the readiness script gates on both completed CI
    and `P-*_calibration.md` on the PR head.
  - **Clean findings (examined and in order):** `6` of the `7` merged HAC PRs (`#412`, `#414`, `#416`–`#418`, `#422`)
    completed `3/3 APPROVED` + Stage 5 calibration with `0` docstrings added, `0` comments added, and `100%` Touch Set
    recall (`87.5%`–`100%` precision); `#418` (`0600`) cleanly recovered from its earlier `04:47Z` Stage 3 failure and
    shipped host-push retry + `execution_branch` preservation.
- **Per-flow churn summary (CI heads / total checks / review iterations / churn vs defect):**
  - Merged HAC PRs: `#412` `6 / 90 (12 canc) / 1 full + 1 scoped (0 churn, iter 1 quota resume)`; `#414`
    `4 / 60 (12 canc) / 2 full (0 churn, iter 1 quota resume)`; `#416` `3 / 45 (3 canc) / 1 full (0 churn)`; `#417`
    `5 / 75 (12 canc) / 1 full + 1 scoped (0 churn)`; `#418`
    `5 / 75 (12 canc, 1 fail) / 1 full + 1 scoped (0 churn, pre-reset fail)`; `#419`
    `6 / 78 (22 canc, 1 pend) / 1 full + 1 scoped (0 churn, merged mid-Stage-5)`; `#422`
    `3 / 45 (1 canc) / 1 full (0 churn)`.
  - Halted/open HAC PRs: `#413` `1 / 15 / 1 full (halted CF-0055)`; `#415`
    `4 / 60 (11 canc) / 2 full (CLEAN, awaiting merge)`; `#420` `1 / 16 (1 fail) / 1 full (halted CF-0058)`; `#421`
    `1 / 15 / 1 full (halted CF-0059, after 2 Stage 3 re-plans)`; `#423` in Stage 4 review (`9.8 min` Stage 3).
- **Per-step timing table (`>= 2026-11-27T10:35:00Z` across `15` checkpointed flows + `7` merged HAC PR timelines):**

| Step                                   | Count |    Median (s / min) |    Longest (s / min) | Category / Notes                                                           |
| :------------------------------------- | ----: | ------------------: | -------------------: | :------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)  |     - |        not measured |         not measured | `0/14` active/completed flows wrote `todo/flow-*.log` (`0412`)             |
| Stage 1 (`INTENT`)                     |    10 |     17.0 s (0.28 m) |      28.0 s (0.47 m) | Working (`review-posting-transient-retry` max)                             |
| Stage 2 (`PLAN`)                       |    11 |    219.0 s (3.65 m) |     277.0 s (4.62 m) | Working (`stage5-fail-closed-calibrate` max)                               |
| Stage 3 admission — admitted           |    12 |     12.5 s (0.21 m) |      24.0 s (0.40 m) | Working (`stage5-fail-closed-calibrate` max)                               |
| Stage 3 (`EXECUTE` — succeeded)        |    10 |    294.5 s (4.91 m) |    938.0 s (15.63 m) | Working (`stage5-fail-closed-calibrate` max)                               |
| Stage 3 (`EXECUTE` — failed/re-plan)   |     4 |    143.5 s (2.39 m) |   1216.0 s (20.27 m) | Failure/re-plan (`stage5-fail-closed-calibrate` touch-set widen max)       |
| Execute end -> PR create               |     9 |     11.0 s (0.18 m) |      13.0 s (0.22 m) | Working (`self-doc-ast-behavior-gate` max)                                 |
| Stage 4 reviewer ensemble turn         |    13 |    295.0 s (4.92 m) |    628.0 s (10.47 m) | Working + CI (`stage5-fail-closed-calibrate` max; per-reviewer unmeasured) |
| Stage 4 resolver turn                  |     4 |    277.5 s (4.62 m) |     303.0 s (5.05 m) | Working (`stage5-fail-closed-calibrate` max; inner splits unmeasured)      |
| Stage 4 CI registration wait           |     9 |     17.0 s (0.28 m) |      18.0 s (0.30 m) | Waiting on CI (`hac-import-cycle-ratchet` max)                             |
| Stage 4 (`REVIEW` total)               |    10 |    499.0 s (8.32 m) |   1055.0 s (17.58 m) | Working + CI (`measure-ci-head-durations` max)                             |
| Stage 5 calibration work (excl. CI)    |     7 |     43.7 s (0.73 m) |      47.4 s (0.79 m) | Working (`hac-import-cycle-ratchet` max; `publish` split unmeasured)       |
| Stage 5 final-head CI wait             |     7 |    261.2 s (4.35 m) |     377.0 s (6.28 m) | Waiting on CI (`coherence-single-request` max)                             |
| Stage 5 (`CALIBRATE` total)            |     7 |    308.0 s (5.13 m) |     427.0 s (7.12 m) | Work + CI (`coherence-single-request` max)                                 |
| Idle between stop & resume             |     5 | 7831.0 s (130.52 m) | 17043.0 s (284.05 m) | Idle (`coherence-commit-trailer-check` max)                                |
| Human wait (calibration -> merge, HAC) |     7 |   1074.0 s (17.9 m) |    3564.0 s (59.4 m) | Waiting on human (`#414` max `59.4 m`; `#419` `0.9 m` mid-Stage-5)         |

- **Not measured:** `0/14` flows wrote `todo/flow-*.log` (`0412`), `6` merged HAC PRs lost local checkpoint logs upon
  post-merge pruning, per-reviewer / resolver-inner / Stage 5 `ci_reg_wait` & `publish_calibration` splits remain
  unlogged (`holon-agentic-coder#837`), and per-stage/turn LLM token usage is unrecorded (**new Issue
  `holon-agentic-coder#885`**).
- **Issues created:** **`holon-agentic-coder#1254`** (high: pass plan Touch Set to Stage 4 resolver prompt & reject
  out-of-set edits pre-commit), **`0628`** (high: pre-launch parked-worktree Touch Set guard across all on-disk flows),
  **`0629`** (normal: record per-stage & per-turn token usage and wall timings in checkpoints).
- **Issues extended:** **`holon-agentic-coder#837`**, **`holon-agentic-coder#873`**, **`holon-agentic-coder#1223`**,
  **`holon-agentic-coder-ref-metadata#232`**, **`holon-agentic-coder#1245`**, **`holon-agentic-coder#1246`**,
  **`holon-agentic-coder#1249`**, **`holon-agentic-coder#884`**.
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `hac@2a83e4cc7` vs `0d8d1249f`;
  `coherence@52019174f` baseline):**
  - **Overall scores:** **`holon-coherence` `7.9 / 10 (0.0)`** retains its lead over **`holon-agentic-coder`
    `7.5 / 10 (0.0)`** (`hac@2a83e4cc7` closed `0538`, `0594`, `0600`, `0618` and landed `0533`/`0608`/`0616` slices).
  - **HAC deltas (`0d8d1249f → 2a83e4cc7`):** Complexity `5.9→5.8 (-0.1)` (`run_review_loop` `CC=207→219`, `947/950L`),
    Clean Code `7.3→7.4 (+0.1)` (`#422` DRY unification), Testability `7.8→7.9 (+0.1)` (`#414` broad-except ratchet,
    `+7` test files / `+1,985` test LOC / `5,177` `test_*`), Error Handling `8.1→8.2 (+0.1)` (`#412`, `#414`
    `broad_except` `138→137`, `#418`), Observability `8.2→8.1 (-0.1)` (`#416` `553` KB entries vs `#419` missing
    `_calibration.md`, pending fragments `270→291`, `0` wrapper logs).

### 2026-11-27T10:56:02Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`7` merges in `holon-coherence` since `2026-11-27T07:49:25Z` at `holon-agentic-coder#411`
  and `holon-coherence#65`; `0` new merges in `holon-agentic-coder`):
  - `holon-coherence` (`7`): `#69` (`08:02:58Z`), `#71` (`08:06:25Z`), `#68` (`08:08:11Z`), `#75` (`08:27:33Z`), `#74`
    (`08:36:52Z`), `#72` (`09:29:55Z`), `#73` (`09:29:55Z`). Open: `#66` (`CF-0044`), `#67` (`0623`), `#70` (`CF-0054`).
  - `holon-agentic-coder` (`0`): latest merged remains `#411` (`07:40:19Z`). Open: `#408` (`CF-0043`), `#412` (`0618`,
    `3/3 APPROVED` + `calibrate: ok` `10:48:47Z`), `#413` (`0611`, halted `CF-0055`), `#414` (`0616`, `3/3 APPROVED` +
    `calibrate: ok` `10:47:40Z`), `#415` (`0615`, `3/3 APPROVED` + `calibrate: ok` `10:46:16Z`).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#411`;
  `Holon-Agentic-Coder/holon-coherence#73` (`5201917`).
- **Coordinator failure ledger repeats (`CF-0047`–`CF-0055`, `9` new rows since `CF-0046`):**
  - `intent-scope` (`2` new rows, `14` total): `CF-0053` (`0527` slice 1 & `#67` halted on `test_module_budgets` /
    `test_complexity_baseline` ratchet deadlock -> `0623`) and `CF-0055` (`HAC #413` Stage 4 resolver halted with
    `touch_set_violation` on `.github/workflows/README.md` -> extended `0546`, new **`0624`**).
  - `overlap-scheduling` (`2` new rows, `13` total): `CF-0050` (`0599` parked on older `0216` checkpoint) and `CF-0052`
    (`0619` Stage 2 widened into `flow/review/loop.py` overlapping live `0618` -> extended `0610`).
  - `resume-checkpoint` (`2` new rows, `3` total): `CF-0051` (`0216` resume adopted stale `E-1795726868` ->
    `lint_failed`) and `CF-0054` (`Coherence #70` Stage 4 resolver halted with `touch_set_violation` on `sse_tap.py:79`
    after `#64` merged -> new **`0624`**).
  - `conflict-handling` (`1`), `post-merge` (`1`), `brief` (`1`): `CF-0048` (`#70` post-`#64` mismatch), `CF-0047`
    (`flash_lite` post-merge omissions), `CF-0049` (`holon-agentic-coder#1250` missing `## Acceptance Criteria` from the
    retired issue-creation script -> new **`0626`**).
- **Clean findings (examined and in order):**
  - **`exit code 3` quota isolation:** `6` concurrent flows (`#414`, `#415`, `0538`, `0617`, `0621`, `0623`) hit
    `gemini-4-neon` `quota (resets 2026-11-27T10:30Z)` at `08:42–08:46Z` and exited cleanly with zero branch corruption;
    `#412`, `#414`, and `#415` resumed cleanly post-reset to `3/3 APPROVED` + `calibrate: ok` (idle-stall improvement
    logged as **`0625`**).
  - **Coherence CI stability:** `0` cancelled CI runs across all `10` Coherence PRs (`#66`–`#75`), `100.0%` touch-set
    precision/recall and `0` docstrings/comments across all `7` Coherence calibration reports (`#68,#69,#71–#75`).
  - **Stage 4 scope gate (`0596`):** `#410` gate immediately caught out-of-scope resolver edits on `#70` and `#413`.
- **Per-flow churn summary (CI heads / total runs / review iterations / churn vs defect):**
  - Coherence (`#67`–`#75`): `#68` `3 / 15 / 1 full (0 churn)`; `#69` `3 / 15 / 1 full (0 churn)`; `#71`
    `3 / 15 / 1 full (0 churn)`; `#75` `3 / 18 / 1 full (0 churn)`; `#74`
    `8 / 56 / 2 full + 1 scoped (2 target-merge churn, 2 carry-overs)`; `#72`
    `5 / 29 (1 fail) / 1 full (2 target-merge churn, 2 carry-overs; Stage 5 27.0 m)`; `#73`
    `4 / 23 / 1 full (2 target-merge churn, 2 carry-overs; Stage 5 17.6 m)`; open `#67`
    `3 / 16 (3 fail) / 2 full (halted 0623)`; open `#70`
    `5 / 29 (3 fail) / 1 full + 1 carried resolver (2 target-merge churn, halted CF-0054)`.
  - HAC (`#412`–`#415` open): `#412`
    `6 / 54 (9 canc) / 1 full + 1 scoped (0 churn, iter 1 resolver idle exit 3 -> approved on resume)`; `#413`
    `1 / 9 / 1 full (halted CF-0055 touch_set_violation)`; `#414`
    `4 / 36 (8 canc) / 2 full (0 churn, iter 1 quota exit 3 -> approved on resume)`; `#415`
    `4 / 36 (8 canc) / 2 full (0 churn, iter 1 quota exit 3 -> approved on resume)`.
- **Per-step timing table (`>= 2026-11-27T07:15:00Z` checkpoint events across `24` active/completed/parked flows):**

| Step                                        | Count |    Median (s / min) |   Longest (s / min) | Category / Notes                                                                 |
| :------------------------------------------ | ----: | ------------------: | ------------------: | :------------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)       |     - |        not measured |        not measured | `0` `todo/flow-*.log` files written in `07:29Z–10:49Z` (`0412`)                  |
| Stage 1 (`INTENT`)                          |    13 |     17.0 s (0.28 m) |     21.0 s (0.35 m) | Working (`stage4-carried-finding-clean-tree` max)                                |
| Stage 2 (`PLAN`)                            |    15 |    202.0 s (3.37 m) |    341.0 s (5.68 m) | Working (`stage5-fail-closed-calibrate` max)                                     |
| Stage 3 admission — admitted                |    14 |     12.0 s (0.20 m) |     21.0 s (0.35 m) | Working (`hac-architecture-audit-kb-entries` max)                                |
| Stage 3 admission — refused (per poll)      |     3 |      8.0 s (0.13 m) |      9.0 s (0.15 m) | Overlap wait (`stage4-main-baseline-guard` max)                                  |
| Stage 3 (`EXECUTE` — succeeded)             |     6 |    339.0 s (5.65 m) |   832.0 s (13.87 m) | Working (`stage4-carried-finding-clean-tree` max)                                |
| Stage 3 (`EXECUTE` — failed/refused)        |    11 |     49.0 s (0.82 m) |  1273.0 s (21.22 m) | Failure/refusal (`stage5-fail-closed-calibrate` re-plan breach max)              |
| Execute end -> PR create                    |     6 |     13.0 s (0.22 m) |     14.0 s (0.23 m) | Working (`hac-import-cycle-ratchet` max)                                         |
| Stage 4 reviewer ensemble turn              |     8 |    336.0 s (5.60 m) |   678.0 s (11.30 m) | Working + CI (`coherence-translation-sse-finish` max; per-reviewer unmeasured)   |
| Stage 4 resolver turn                       |     5 |    128.0 s (2.13 m) |    313.0 s (5.22 m) | Working (`promote-ledger-debounce-alert` max; inner splits unmeasured)           |
| Stage 4 carried-finding resolver            |     2 |    187.0 s (3.12 m) |    213.0 s (3.55 m) | Working (`coherence-translation-sse-finish` max)                                 |
| Stage 4 CI registration wait                |     3 |      2.0 s (0.03 m) |      2.0 s (0.03 m) | Waiting on CI                                                                    |
| Stage 4 (`REVIEW` total)                    |    11 |    263.0 s (4.38 m) |   931.0 s (15.52 m) | Working + CI (`coherence-dashboard-html-asset` max)                              |
| Stage 5 calibration work (before CI wait)   |     4 |     17.0 s (0.28 m) |     18.0 s (0.30 m) | Working (`stage4-carried-finding-clean-tree` max)                                |
| Stage 5 merged-head CI wait                 |     1 |    357.0 s (5.95 m) |    357.0 s (5.95 m) | Waiting on CI (`coherence-translation-sse-finish` failed head `1d7726f9`)        |
| Stage 5 final-head CI reg wait              |     3 |     18.0 s (0.30 m) |     18.0 s (0.30 m) | Waiting on CI (`hac-broad-except-ratchet` max)                                   |
| Stage 5 final-head CI wait                  |     4 |    221.3 s (3.69 m) |    360.7 s (6.01 m) | Waiting on CI (`hac-broad-except-ratchet` max)                                   |
| Stage 5 (`CALIBRATE` total, incl. `#72–74`) |     6 |    451.2 s (7.52 m) |  1619.1 s (26.99 m) | Work + CI (`coherence-abtest-leaks-deps` `#72` max; `#73` `1056.1 s` / `17.6 m`) |
| Idle between stop & resume                  |     8 | 6648.5 s (110.81 m) | 7571.0 s (126.18 m) | Idle (`gemini-4-neon` `10:30Z` quota reset wait across `6` flows)                |
| Human wait (approval -> merge, Coherence)   |     7 |   1398.0 s (23.3 m) |  6204.0 s (103.4 m) | Waiting on human (`#75` `6.0 m`, `#74` `9.4 m`, `#72` `103.4 m`)                 |

- **Not measured:** `100%` of flows (`07:29Z–10:49Z`) wrote `0` `todo/flow-*.log` files, leaving wrapper pre-flight,
  per-reviewer latencies inside Stage 4 ensembles (`8` runs), resolver inner splits (`5` runs), and Stage 5
  `publish_calibration` split unmeasured (extended **`0412`**).
- **Issues created:** **`holon-agentic-coder#884`** (high: Stage 4 `touch_set_violation` rollback & bounded re-plan
  recovery), **`holon-agentic-coder#1253`** (high: Stage 3/4 quota `exit code 3` automatic ladder step-down),
  **`holon-agentic-coder-ref-metadata#236`** (normal: the retired issue-creation script scaffold
  `## Acceptance Criteria`).
- **Issues extended:** **`holon-agentic-coder#1161`** (`#72`/`#73`/`#74` Stage 5 CI-wait overruns),
  **`holon-agentic-coder#837`** (`0` wrapper logs in `07:29Z–10:49Z`), **`0528`** (`#75` closed `3x normalize_payload` &
  unused SQLite index), **`0546`** (`CF-0055` `.github/workflows/README.md` companion gap), **`0610`** (`CF-0052` `0619`
  Stage 2 `loop.py` expansion), **`0620`** (Coherence pending fragments `27→48`), **`0622`** (`#69` fixed
  `wire_log.py:69`, `4→3` silent `pass`, `34→33` broad catches).
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `hac@0d8d1249f` unchanged,
  `coherence@52019174f` vs `ce39bf34d`):**
  - **Overall scores:** **`holon-coherence` `7.9 / 10 (+0.2)`** widened its lead over **`holon-agentic-coder`
    `7.5 / 10 (0.0)`** after closing `0524` (`#75`) and `0563` (`#74`) plus 5 resilience/hygiene PRs
    (`#68,#69,#71–#73`).
  - **Coherence deltas (`ce39bf34d → 52019174f`):** Clean Code `7.1→7.3 (+0.2)`, Self-Doc `8.2→8.3 (+0.1)`, Testability
    `7.8→8.0 (+0.2)` (`+3` test files / `+792` LOC / `1,019` `test_*`), Error Handling `7.6→7.9 (+0.3)` (`broad_except`
    `34→33`, silent `pass` `4→3`), Security `7.4→8.4 (+1.0)` (`0524` closed), Observability `7.6→7.7 (+0.1)` (`0563`
    closed, `0` `index.json`, `48` pending fragments remain under `0620`).

### 2026-11-27T07:49:25Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`14` merges across both target repos since `2026-11-27T05:19:35Z` at
  `holon-agentic-coder#405` and `holon-coherence#57`):
  - `holon-agentic-coder` (`6`): `#403` (`07:24:46Z`), `#406` (`07:36:44Z`), `#407` (`07:37:02Z`), `#409` (`07:38:45Z`),
    `#410` (`07:39:41Z`), `#411` (`07:40:19Z`). Open: `#408` (`self-doc-tests-49`).
  - `holon-coherence` (`8`): `#58` (`07:45:52Z`), `#59` (`07:46:29Z`), `#60` (`07:46:29Z`), `#61` (`07:46:47Z`), `#62`
    (`07:47:33Z`), `#63` (`07:47:51Z`), `#64` (`07:48:09Z`), `#65` (`07:48:26Z`). Open: `#66` (`CF-0044`, unreviewed).
    (`#57` merged `05:17:48Z`, prior audit; included in flow metrics: `14.8 min` span, `1` iter, `15` runs all green.)
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#411`;
  `Holon-Agentic-Coder/holon-coherence#65`.
- **Coordinator failure ledger repeats (`CF-0039`–`CF-0046`, 8 new rows since `CF-0038`):**
  - `overlap-scheduling` (`5` new rows, `11` total): `4` were Stage 2 plan expansion outside `intent.scope` (`CF-0039`
    `holon-agentic-coder-ref-metadata#96`, `CF-0041` `holon-coherence#259`, `CF-0042` `holon-agentic-coder#1231`,
    `CF-0045` `holon-coherence#250` slice 2 — extended issue `holon-agentic-coder#1245`); `1` was a parked flow blocking
    resume (`CF-0046`, `flow-references-github-issues` idle since `2026-11-26` blocking
    `holon-agentic-coder-ref-metadata#96` — extended issue `0544`).
  - `verification` (`2` new rows, `6` total): `CF-0043` (`#408` carried-finding loop + false readiness claim) and
    `CF-0044` (Coherence `#66` bypassed failed Stage 3/4 via `--from-stage calibrate` — issue
    `holon-agentic-coder#1250`).
  - `readiness-check` (`1` new row, `6` total): `CF-0040` (`#410` halted on broken `origin/main` `wisdom.py` budget).
- **Root-cause findings & new issues:**
  - **Issue `holon-agentic-coder#1250` (new, high):** `--from-stage calibrate` skips Stage 4 approval gate
    (`"Merged-head CI gate skipped: no Stage 4 approval recorded"`) and exited `calibrate: ok` on unreviewed
    `holon-coherence#66` (`reviews: []`, `comments: []`, `execute` failed on `module_budgets.json`, `CF-0044`).
    `hac#410` also merged with `reviews: []` and no calibration commit.
  - **Issue `holon-agentic-coder#1251` (new, high):** `#408` (`self-doc-tests-49`, `CF-0043`) pre-iteration
    carried-finding resolver crashed `6` consecutive resumes (`06:05Z`–`06:32Z`, `~24 min`) on
    `nothing to commit, working tree clean` and committed/pushed `6` empty `chore(review): record review ledger rows`
    heads (`c778c1633`..`be2a5e799`, `54` wasted CI runs) without starting a review.
  - **Issue `holon-agentic-coder#1252` (new, high):** `#404`/`#405` merged at `05:13Z` with `Test - Hygiene` failing on
    `wisdom.py` (`386 > 350`), poisoning `origin/main` for `2 h 11 min` until `#403` merged (`07:24:46Z`). Stage 4/5
    synced broken `main`, withdrew `#408`'s `3/3` `abcd50c7` approval (`9773e1d15`), inflicted `8` extra `FIND-CI` churn
    iterations (`~90+ min`) across `#403`/`#406`/`#407`/`#409` despite `3/3 APPROVED`, halted `#410` (`CF-0040`), and
    forced `#411` to split `wisdom.py` out-of-scope.
- **Per-flow churn summary (CI heads / total runs / review iterations / churn vs defect):**
  - HAC (`#403,#406,#407,#408,#409,#410,#411`): `#403` `10 / 90 (29 canc, 5 fail) / 5 iters (1 defect, 4 churn)`; `#406`
    `12 / 100 (36 canc, 4 fail) / 5 iters (1 defect, 4 churn)`; `#407`
    `12 / 100 (43 canc, 3 fail) / 5 iters (1 defect, 4 churn)`; `#408` (open)
    `12 / 100 (15 canc, 12 fail, 2 queued) / 2 iters + 8 carried-resolver runs (1 defect, 7+ churn; `6179f55ef`dirtied 36`plans/*_calibration.md`, failing `lint-md`on`b734520fa`)`;
    `#409` `12 / 100 (36 canc, 5 fail) / 5 iters (1 defect, 4 churn)`; `#410`
    `6 / 54 (18 canc, 7 fail) / 1 iter (0 reviews at merge)`; `#411` `5 / 45 (3 canc, 0 fail) / 1 iter (0 churn)`.
  - Coherence (`#57`–`#66`, `0` cancelled runs across all 10 PRs): `#57` `3 / 15 / 1`; `#58` `5 / 30 / 2 (1 defect)`;
    `#59` `5 / 25 (1 fail) / 2 (1 defect)`; `#60` `3 / 15 / 1`; `#61` `3 / 15 / 1`; `#62` `5 / 25 / 2 (1 defect)`; `#63`
    `7 / 35 (4 fail) / 3 (2 defect/CI)`; `#64` `4 / 20 / 2 (1 defect)`; `#65` `5 / 25 / 2 (1 defect)`; `#66` (open,
    `CF-0044`) `2 / 10 / 1 (0 reviews posted, `127.0.0.1:8080` reset)`.
- **Per-step timing table (`30` active/completed/parked flows across HAC and Coherence):**

| Step                                     | Count |  Median (s / min) |  Longest (s / min) | Category / Notes                                                             |
| :--------------------------------------- | ----: | ----------------: | -----------------: | :--------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)    |    35 |       not logged* |        not logged* | Engine `0.0 s / max 3.0 s`; wrapper pre-flight lines unmeasured (`0412`)     |
| Stage 1 (`INTENT`)                       |    35 |   16.0 s (0.27 m) |   303.0 s (5.05 m) | Working (`coherence-promote-ledger` max)                                     |
| Stage 2 (`PLAN`)                         |    37 |  174.0 s (2.90 m) |   420.0 s (7.00 m) | Working (`flow-references-github-issues` max)                                |
| Stage 3 admission — admitted             |    35 |   13.0 s (0.22 m) |   100.0 s (1.67 m) | Working (`self-doc-tests-51` max)                                            |
| Stage 3 admission — refused (per poll)   |    78 |    5.0 s (0.08 m) |    35.0 s (0.58 m) | Overlap wait (`flow-references-github-issues` max)                           |
| Stage 3 overlap wait (wall per parked)   |     5 |           290.7 m |           1125.1 m | Wait on other flow (`flow-references-github-issues` `68` refusals)           |
| Stage 3 (`EXECUTE` — succeeded)          |    23 |  296.0 s (4.93 m) | 1006.0 s (16.77 m) | Working (`self-doc-tests-49` max)                                            |
| Stage 3 (`EXECUTE` — failed/refused)     |    88 |    5.0 s (0.08 m) | 1149.0 s (19.15 m) | Refusal/failure (`flow-references-github-issues` max)                        |
| Execute end -> PR create                 |    19 |   11.0 s (0.18 m) |    13.0 s (0.22 m) | Working (`self-doc-tests-45` max)                                            |
| Stage 4 reviewer ensemble turn           |    44 |  437.5 s (7.29 m) | 2102.0 s (35.03 m) | Working + CI wait (`self-doc-tests-46` max; per-reviewer split unmeasured)   |
| Stage 4 resolver turn                    |    15 |  397.0 s (6.62 m) |   580.0 s (9.67 m) | Working (`self-doc-tests-51` max; inner pytest/push split unmeasured)        |
| Stage 4 carried-finding resolver         |     9 |  223.0 s (3.72 m) |   532.0 s (8.87 m) | Working (`self-doc-tests-49` max; 6x clean-tree crash on `#408`)             |
| Stage 4 (`REVIEW` total)                 |    33 | 786.0 s (13.10 m) | 3358.0 s (55.97 m) | Working + CI (`self-doc-tests-46` max)                                       |
| Stage 5 calibration work (excl. CI wait) |    15 |   50.0 s (0.83 m) |  864.0 s (14.40 m) | Working (`self-doc-tests-45` max)                                            |
| Stage 5 CI registration wait             |     - |      not measured |       not measured | Not logged separately (`0412`)                                               |
| Stage 5 final-head CI wait               |    15 |  147.7 s (2.46 m) |  928.2 s (15.47 m) | Waiting on CI (`self-explaining-markdown-coverage` max)                      |
| Stage 5 (`CALIBRATE` total)              |    17 |  293.0 s (4.88 m) | 2001.0 s (33.35 m) | Work + CI (`self-doc-tests-49` max failed on CI timeout)                     |
| Idle between stop & resume               |    99 |   64.0 s (1.07 m) |           645.62 m | Idle (`admission-remote-in-flight` max)                                      |
| Human wait (approval -> merge)           |    13 |      96.3 m (HAC) | 221.6 m (`coh#57`) | Waiting on human (Coherence `#58–#65` open `37–109 m` before `07:45Z` sweep) |

- **Not measured:** wrapper pre-flight, `stage5_ci_reg_wait`, per-reviewer latencies inside ensembles, resolver inner
  splits, hand pre-merge syncs, and `todo/flow-*.log` for `10/10` newer Coherence flows (extended `0412`).
- **Examined and extended (not duplicated):** `0408` (`#408` `6179f55ef` repo-wide Prettier breaking `lint-md` on 36
  historical plans), `0412` (missing Coherence logs & unmeasured steps), `0424` (Coherence `#66` `127.0.0.1:8080`
  consensus-posting reset without retry), `0544` (`CF-0046` parked `flow-references-github-issues` blocking `0590`),
  `0602` (`#404`/`#405` merged with failing `hygiene` + pending-CI merges + `#410` `reviews=0`), `0610` (`CF-0039`,
  `CF-0041`, `CF-0042`, `CF-0045` Stage 2 scope creep), `0613` (`3/3 APPROVED` printed with `CHANGES_REQUESTED` on
  `FIND-CI` + `target merge 0` in `tests-51`).
- **Examined and confirmed covered by existing issues:** `holon-agentic-coder#1247` (Claude org spend limit hit
  `self-doc-tests-45/46/48/51` at `04:48–04:50Z`), `0609` (all `6` merged HAC PRs had hand `Merge branch 'main'` commits
  seconds before merge), `0601`/`0603` (`#403,#406,#407,#409` per-slice scanner tests and identical titles), `0596`
  (`#410` merged).
- **Issues created:** `holon-agentic-coder#1250`, `holon-agentic-coder#1251`, `holon-agentic-coder#1252`, plus
  architecture/code-quality refresh issues `holon-coherence#190` (Coherence: drain 27 pending ledger fragments /
  configure `HOLON_LEDGER_BOT_TOKEN`), `0621` (Coherence: CI package import-cycle ratchet), and `0622` (Coherence:
  replace 4 silent `except Exception: pass` catches and ratchet broad catches).
- **Issues extended:** `holon-agentic-coder#834`, `holon-agentic-coder#837`, `holon-agentic-coder#1177`,
  `holon-agentic-coder#1221`, `holon-agentic-coder-ref-metadata#232`, `holon-agentic-coder#1245`,
  `holon-agentic-coder#883`, plus `holon-coherence#253` (`commands <-> container` `4 <-> 3` from `#63`, `TYPE_CHECKING`
  `reduction_passes -> payload_cleaner` from `#61`), `0530` (`*_self_doc.py` `10` files / `1,202` LOC; `0` `TestCase`),
  `0588` (`#58` landed), and `0611` (`270` pending HAC fragments).
- **Architecture & source-code quality refresh
  ([docs/ecosystem-audit-report-2026-11.md](../docs/ecosystem-audit-report-2026-11.md), `hac@0d8d1249f` vs `5c0a557cc`,
  `coherence@ce39bf34d` vs `c26a0c1`):**
  - **Overall scores:** `holon-coherence` **7.7 / 10 (+0.4)** reclaimed the lead over `holon-agentic-coder` **7.5 / 10
    (+0.1)**.
  - **10-aspect scorecard (HAC / Coherence, deltas vs `5c0a557cc` / `c26a0c1`):**
    1. Clean Architecture & Layer Boundaries: `6.6` / `7.6 (-0.1)` (`#63` added `commands <-> container` `4 <-> 3`)
    2. Modularity, Cohesion & File Sizing: `7.4 (+0.1)` / `7.6 (+0.1)` (HAC `wisdom.py` split `>350L` `21→20`; Coherence
       `providers/registry.py` & `reduction_passes.py`)
    3. Complexity & Control Flow: `5.9` / `8.0` (`run_review_loop` `CC=207`; Coherence max `CC=24`)
    4. Clean Code & Idiomatic Python: `7.3` / `7.1 (+0.1)` (Coherence `98.6%` return-typed, `0` `TestCase`)
    5. Intention-Revealing & Self-Doc Code: `8.1 (+0.1)` / `8.2` (HAC test docstrings `1,089→1,057`, `src/` `# why:`
       `581/663`; Coherence `0`/`0`)
    6. Extensibility & Plug-in Seams: `6.8` / `7.7 (+0.4)` (Coherence `#61` `ReductionPass` `Protocol`)
    7. Testability & Verification Quality: `7.8 (+0.1)` / `7.8 (+0.8)` (Coherence `#64` `tflow`/`HTTPServer` wire tests;
       `todo/test-suite-audit-2026-11-26.md` `8,311` cases / `45,157` git spawns / quadratic `mktemp` mapped to `0405`,
       `0491`)
    8. Error Handling, Resilience & Failure Modes: `8.1` / `7.6 (+0.6)` (Coherence `#64` SSE carry-buffer & incremental
       UTF-8, `broad_except` `35→34`; HAC `broad_except` `137→138`)
    9. Security, Isolation & Secret Hygiene: `8.4` / `7.4 (+1.9)` (Coherence `#59` `0525`, `#58` `0564`, `#63` `0524`
       slice 1)
    10. Observability, Provenance & Config: `8.2` / `7.6 (+0.2)` (Coherence `0539`/`0614` closed, `27` pending fragments
        remain (`0620`); HAC `270` pending fragments (`0611`); `todo/flow-time-audit-2026-11-26.md` timing gaps folded
        in)

### 2026-11-27T05:19:35Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`15` merges across both target repos since `2026-11-27T04:43:40Z` at
  `holon-agentic-coder#383` and `holon-coherence#56`):
  - `holon-agentic-coder` (`14`): `#365` (`05:05:08Z`), `#374` (`05:06:17Z`), `#375` (`05:06:55Z`), `#376`
    (`05:07:30Z`), `#377` (`05:08:05Z`), `#378` (`05:08:41Z`), `#379` (`05:09:58Z`), `#381` (`05:10:32Z`), `#386`
    (`05:11:09Z`), `#387` (`05:11:27Z`), `#388` (`05:11:45Z`), `#391` (`05:12:24Z`), `#404` (`05:13:02Z`), `#405`
    (`05:13:20Z`).
  - `holon-coherence` (`1`): `#57` (`05:17:48Z`, `coherence-planner-touch-set`, issue `holon-coherence#263`, `14.8 min`
    flow time, `1` review iteration, `7/7` CI green, `217.7 min` human wait, no pre-merge main merge).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#405`;
  `Holon-Agentic-Coder/holon-coherence#57`.
- **Coordinator failure ledger & operational repeats:** No new rows added to `.agents/ledger/coordinator-failures.jsonl`
  since `CF-0038` (`04:23:55Z`). Repeats observed in logs and flagged high priority:
  - `todo/slot-keeper.log` hit `live=10` again at `04:43:15Z` and `04:47:09Z` (repeat of `CF-0027`, exceeding cap `8`),
    went silent after `04:47:09Z` (`25+ min` gap vs `60 s` rule, repeat of `CF-0024`), and launched
    `self-doc-tests-45..51` on `claude-agent` instead of `AGENTS.md` default `antigravity-agent / gemini-4-neon`
    (extended issue `holon-agentic-coder-ref-metadata#230`).
  - Post-merge runner leak (`CF-0021` pattern): `self-doc-tests-47` (`#404`) kept running in Stage 5 past its
    `05:13:02Z` merge, re-triggering cancelled CI runs `7` times (`05:12:53Z`–`05:13:19Z`, `4` after merge) until killed
    manually (extended issue `holon-agentic-coder#1176`).
- **Scope creep past `intent.scope`:** `4` of `6` non-`0153` PRs (`#374`, `#375`, `#376`, `#378`) changed `24` code
  files outside `intent.scope` (`#374`: `8 -> 35` plan paths / `14` extra; `#376`: `3 -> 16` plan paths / `6` extra
  incl. hub docs; `#378`: `5 -> 8` plan paths / `3` extra; `#375`: `1` extra). Issue `holon-agentic-coder#1237` only
  checks against the plan touch set; Stage 2 widening needs its own guard: issue `holon-agentic-coder#1245`.
- **`Promote Ledger` silent no-op & backlog:** `origin/main` now holds `252` files in `holon-knowledge/ledger/pending/`;
  `.github/workflows/promote-ledger.yml` exits green in `2 s` (`HOLON_LEDGER_BOT_TOKEN` unset), while `15/20` recent
  burst runs were `cancelled`: issue `holon-agentic-coder#1246`.
- **Model spend-limit cascade:** `self-doc-tests-51` (`04:48:57Z`), `48` (`04:49:18Z`), `45` (`04:50:20Z`) all hit
  Claude's org monthly spend limit; `51` re-probed `claude-agent` at `05:11:15Z` before switching to `gemini-4-neon`:
  issue `holon-agentic-coder#1247`.
- **Review loop observability & churn accounting:** `[Review Loop]` terminal summaries printed
  `Non-defect churn: target merge 0` on all `14` merged PRs even where calibration reports recorded `2` (`#374`,
  `#375`), and `self-doc-tests-46` logs printed only `Reviewer 1: APPROVED` while container verdict returned
  `CHANGES_REQUESTED`: issue `holon-agentic-coder#883`.
- **Timing highlights across 22 HAC flows in window (`14` merged + `8` active/halted):**
  - `pre_flight` (n=21): median `5.0 s`, max `8.0 s` (work).
  - `stage1_intent` (n=20): median `18.0 s`, max `50.0 s` (work).
  - `stage2_plan` (n=22): median `200.5 s`, max `474.0 s` (`#365`) (work).
  - `stage3_admission_refusal` (n=43): median `6.0 s`, max `1149.0 s` (`flow-references-github-issues`, `41` runs /
    `1460.4 min` wall) (overlap wait / sync).
  - `stage3_execute` (n=19): median `646.0 s`, max `1006.0 s` (`self-doc-tests-49`) (work).
  - `stage4_review_total` (n=20): median `1096.0 s` (`18.3 min`), max `6177.0 s` (`#365`) (work + CI wait);
    `review_reviewer_turn` (n=41): median `410.0 s`, max `2102.0 s` (`self-doc-tests-46`); `review_resolver_turn`
    (n=17): median `331.0 s`, max `900.0 s`.
  - `ci_reg_wait` (n=20): median `1.5 s`, max `18.0 s`; `ci_wait` (n=13): median `114.1 s`, max `670.8 s` (`#405`).
  - `stage5_calibrate_total` (n=12): median `185.0 s`, max `2311.0 s` (`#405`, `38.4 min` vs `10 min` budget, incl.
    `stage5_merged_head_ci_wait` `1595.0 s` + `final head CI` `670.8 s`; `#365` failed/skipped; `#404` merged mid-Stage
    5).
  - `human_wait_to_merge` (n=12): min `39.0 s` (`#405`), median `10427.5 s` (`173.8 min`), max `12323.0 s` (`205.4 min`,
    `#376`); `idle_between_runs` (n=54): median `64.0 s`, max `29962.0 s`.
  - **Not measured:** per-reviewer individual times inside ensembles, resolver inner split (edit vs local pytest/lint vs
    push), Stage 2/3/5 sub-step splits, `slot-keeper`/`harness-scribe` activity after `04:47Z`/`04:50Z`, and post-`#376`
    sharded `unit (macos-latest)` durations (all sharded runs queued or cancelled before finishing; pre-`#376` unsharded
    ran `422 s–485 s`). Covered by existing issues `holon-agentic-coder#837` and `holon-agentic-coder#1236`.
- **Examined and confirmed against existing issues (not duplicated):** `holon-agentic-coder#1161` (`#405` Stage 5
  `38.4 min` overrun), `holon-agentic-coder#1237` (`diff-stays-in-intent-scope` in Stage 2), `0600`
  (`host-push-retry-record-branch` failed Stage 3 execute at `04:47:27Z`), `0601`/`0603`/`0608` (all `8` `0153` PRs
  `#379..#405` keep per-slice scanner test copies, shared truncated titles/empty counts, and deleted `78` reason-keyword
  `#` lines), `0602`/`0609` (all `14` HAC PRs merged with fresh `Merge branch 'main'` commits and queued/cancelled head
  CI, incl. `#404` `10` cancelled + `4` queued).
- **Issues created:** `holon-agentic-coder#1245`, `holon-agentic-coder#1246`, `holon-agentic-coder#1247`,
  `holon-agentic-coder#883`.
- **Issues extended:** `holon-agentic-coder#1176`, `holon-agentic-coder-ref-metadata#230`.

### 2026-11-27T04:43:40Z — Fifth-Merge Audit (light)

- **Trigger:** fifth merge (`holon-agentic-coder` #396 `04:33:40Z`, #393 `04:34:20Z`, #392 `04:34:56Z`, #390
  `04:35:35Z`, #389 `04:36:24Z`, #385 `04:37:02Z`, #384 `04:37:40Z`, #380 `04:38:35Z`, #382 `04:39:11Z`, #383
  `04:39:44Z`: ten merges in six minutes, confirmed from gh).
- **Last merged pull request at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#383`; `holon-coherence#56`
  unchanged.
- **Deleted reason comments (focus 1):** about 148 removed comment lines read as reasons across nine slices (heuristic,
  bodies report none); no restore slice exists. Issue 0608.
- **#380 scope escape (focus 2):** calibration shows recall 0.625; `failure_classification.py`,
  `flow/github/stage5_test_failure.py` and `flow/lazy_exports.py` were outside the intent scope (the lazy_exports change
  is one added line). No park or conflict from it found in the window; covered by 0596 (gate) and 0543 (derive
  lazy_exports); no new issue.
- **Heads moving (focus 3):** not only #392: all ten had a merge-from-main commit 26 to 60 s before merge, after reviews
  0.7 to 2 h old. Issue holon-agentic-coder-ref-metadata#98 (holon-agentic-coder#1143 and
  holon-agentic-coder-ref-metadata#232 cover parts only).
- **Install races (focus 4):** no new occurrence in the evidence; 0595 unchanged.
- **New tools (focus 5):** stamp.py, harness_commit.py, the retired issue-creation script, staged validation and
  slot_keeper.py landed in `b98d6da` (15:41 local) and are referenced from the rules; this audit used the retired
  issue-creation script (ids holon-agentic-coder#1244, holon-agentic-coder-ref-metadata#98 after another agent took
  holon-agentic-coder#1243). Issues holon-agentic-coder#1240 to holon-agentic-coder-ref-metadata#235 were written before
  it landed, by hand. Use of harness_commit and slot_keeper in a run is **not measured** (no log yet).
- **Issues created:** `holon-agentic-coder#1244`, `holon-agentic-coder-ref-metadata#98`.

### 2026-11-27T04:33:33Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #371 `00:57:33Z`, #372 `01:13:53Z`, #373 `01:16:57Z`, #402
  `04:26:41Z`, #401 `04:27:31Z`, #397 `04:28:20Z`, #395 `04:29:30Z`, #399 `04:30:21Z`, #400 `04:31:09Z`, #398
  `04:32:02Z`: ten merges).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#398`; `holon-coherence#56`
  unchanged.
- **Coordinator ledger (CF-0031 to CF-0038):** repeats flagged high priority: `intent-scope` x3 more (CF-0031, 0033,
  0034; seven since CF-0028), `readiness-check` x2 (CF-0032, 0035), `overlap-scheduling` (CF-0037, fifth row), and the
  CF-0036 rule (short timeout, background) broken again as CF-0038 two hours later: issue 0605. Two rows share id
  CF-0028: issue 0606.
- **CI at merge (focus 1):** #395, #397, #399, #400, #401 show checks still pending at 04:32Z (merged 04:26Z to 04:31Z,
  about 10 min after head push); #373 shows all complete now, its merge-time state is **not measured**. No failed check
  on any of the ten; one review each. Issue holon-agentic-coder-ref-metadata#232 (per-head CI block in the readiness
  report, merge-time snapshot).
- **0153 slices (focus 2):** #401 rewrote both `# Lazy:` import comments as `# why:` and added 16 `# why:` lines, so
  reasons are kept there; no deletion of reasons found. But each slice adds its own 93-line scanner test (token and
  string checks, copy of the gate): issues holon-agentic-coder#1241 (duplicate mechanism, no behaviour check beyond the
  suite). PR titles are identical and truncated, bodies boilerplate with no counts; 85 percent of added lines are
  bookkeeping files: issue 0603.
- **Slot keeper (focus 3):** launches 13 (01:17Z) to 36 (03:32Z), mostly holon-agentic-coder#813; queue never held a
  harness issue. Slice PRs are disjoint packages, all open slice PRs MERGEABLE, so conflict risk is low. 0590
  (critical), 0596, 0592, 0579, holon-agentic-coder-ref-metadata#227, holon-agentic-coder#1240 all still todo:
  issue 0604. Log cadence 4 to 12 min against the 60 s rule (01:49 to 02:01, 03:00 to 03:11, 03:22 to 03:32): evidence
  for existing issue holon-agentic-coder-ref-metadata#230; live fell to 3 at 04:08Z with five queued.
- **Scribe and keeper as agents (focus 4):** one duplicate driver (CF-0037, `live=9` at 03:32Z) and a keeper restart at
  03:41Z; cadence gaps above; evidence added to 0592 in this entry, not duplicated. Commits are not measured for stalls
  (no per-commit scribe log).
- **Install races (focus 5):** issue holon-agentic-coder-ref-metadata#231 updated 04:31Z with evidence; no new issue.
- **Timing:** slice PR lead time (create to merge) 21 to 54 min (#402 21 min, #395 54 min); per-step times other than
  these are **not measured** (issue holon-agentic-coder#837 and holon-agentic-coder#1236 cover).
- **Examined, in order:** issues holon-agentic-coder-ref-metadata#229 to holon-agentic-coder#1240 not duplicated;
  holon-agentic-coder#1238 covers N/A agent/model, not titles.
- **Issues created:** `holon-agentic-coder#1241`, `holon-agentic-coder-ref-metadata#232`, `holon-agentic-coder#1242`,
  `holon-agentic-coder-ref-metadata#233`, `holon-agentic-coder-ref-metadata#234`,
  `holon-agentic-coder-ref-metadata#235`.

### 2026-11-27T00:57:23Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #361 `00:05:38Z`, #362 `00:28:06Z`, #366 `00:29:24Z`, #364
  `00:31:39Z`, #360 `00:55:13Z`; #363 just after).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#360`; `holon-coherence#56`
  unchanged.
- **Coordinator ledger (CF-0023 to CF-0030):** repeats flagged high priority: `intent-scope` x4 (CF-0025, 0028, 0029,
  0030), `overlap-scheduling` x4 (CF-0023, 0024, 0026, 0027). The CF-0024 rule (poll every 60 s) and CF-0026 rule
  (open-PR overlap check) were broken again within the hour.
- **Partial deliveries:** #361, #366, #364 (and #362, half of holon-agentic-coder#1231) delivered part of their issues.
  The holon-agentic-coder-ref-metadata#228 check is not enough: `--issue` optional, skipped on resume, a
  one-shared-token match passes, and exclusions are free text. The keeper excluded all three remaining items of 0532
  ("queued as separate intents") although only one sibling intent exists: misuse, and split issues
  (holon-agentic-coder#1228 in four intents) can only pass per-intent checks through exclusions. Issue 0591.
- **Slot utilisation:** `todo/slot-keeper.log` shows 00:42:22Z live=8, then 00:53:37Z live=4: an 11-min gap against the
  60 s rule, six queued intents unlaunched with no recorded reason, and a stale `launched=` field. Issue 0592.
- **macOS unit cost:** 0400 and 0404 remain in-progress; final heads of #360 to #366 show the macOS jobs at 0.2 to 0.3
  min. Intermediate-head durations **not measured**. Issue 0594.
- **Assumptions design (0590):** nine gaps (completeness, outcome unknown, stale pins, exclusions, rollout, pr_question
  answers, scoring, size, leak scan). Issue 0593.
- **Coordinator errors in briefs today:** CF-0025 to CF-0030, all intent-scope or overlap; root cause is hand-written
  intents, covered by 0590.
- **Examined, in order:** merged PRs had one review each; the final-head CI is green on all five; issues
  holon-agentic-coder-ref-metadata#224 to holon-agentic-coder-ref-metadata#96 not duplicated.
- **Issues created:** `holon-agentic-coder-ref-metadata#229`, `holon-agentic-coder-ref-metadata#230`,
  `holon-agentic-coder-ref-metadata#97`, `holon-agentic-coder#1236`.

### 2026-11-26T23:51:36Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #353 `23:01:29Z`, #358 `23:23:01Z`, #357 `23:44:54Z`, #359
  `23:50:00Z`; #344 merged earlier in the window).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#359`
  (`review-env-child-suite-contract`); `holon-coherence#56` unchanged.
- **Coordinator ledger (CF-0014 to CF-0022):** repeats flagged high priority: `brief` x6 over the ledger (CF-0012 to
  0015, 0018, 0019), `verification` x4, `readiness-check` x3, `bookkeeping` x3.
- **Hook gaps:** working tree vs staged and whole-tree blocking are covered by 0577. The PreToolUse matcher covering
  only `Bash` (not the REPL shell) was only a side note in holon-agentic-coder-ref-metadata#92 and 0577: new issue 0578.
- **Self-explaining after #357:** #358 (merged before the gate) added three docstrings and a comment; #359 (after) added
  none, 3 `# why:` comments. #357's 22 triple-quoted lines are test fixtures. Blind window for in-flight PRs:
  issue 0582.
- **Invented timestamps:** cause is hand-typed time fields; check detects only at commit. Helper: issue 0579.
- **Slots:** created-to-merged times: #353 102 min, #357 50 min, #358 14 min, #359 36 min; #358, #357, #359 merged
  within 27 min, so three slots freed at once and post-merge/reinstall serialise behind them. Idle per slot is **not
  measured** (existing issues holon-agentic-coder#1222, holon-agentic-coder#837, holon-agentic-coder-ref-metadata#94).
- **Coordinator errors in briefs:** wrong slug (CF-0019), editing a staged shared file (CF-0022), shared-index sweeps:
  issues holon-agentic-coder-ref-metadata#226, 0581.
- **Examined, in order:** #359 passed the gate cleanly; CF-0020 check now enforced and the current working-tree
  timestamps are valid.
- **Issues created:** `holon-agentic-coder-ref-metadata#224`, `holon-agentic-coder-ref-metadata#225`,
  `holon-agentic-coder-ref-metadata#226`, `holon-agentic-coder-ref-metadata#227`, `holon-agentic-coder-ref-metadata#95`.

### 2026-11-26T22:59:59Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #352 `22:31:45Z`, #354 `22:32:39Z`, #355 `22:33:28Z`, #356
  `22:56:12Z`, #351 `22:56:30Z`); #350 `21:04:13Z` examined as the regression source.
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#351`
  (`single-runner-per-checkpoint`); `holon-coherence#56` unchanged. #357 (self-explaining gate) open.
- **Coordinator ledger:** repeats flagged: `brief` x4 (CF-0012 to CF-0015), `readiness-check` x2 (CF-0003, CF-0006),
  `bookkeeping` x2, `verification` x2.
- **#350 regression:** CI and review ran the suite in a plain environment; the env overlay only bites under the review
  loop's child pytest run. Three flows halted (issues holon-agentic-coder#1224, holon-agentic-coder#1225, fixed by
  #354).
- **Self-explaining invariant:** all 6 PRs added docstrings (107 opener lines) and about 325 non-`# why:` `#` lines
  (upper bound; includes markdown headings). #357 covers code languages, diff-scoped, but fails open without a merge
  base and reports no counts.
- **Subagent breaches today:** `git stash`, `--no-verify`, `git add -A`, main-worktree measuring; `--no-verify` is in no
  harness rule file.
- **Not measured:** time lost per resolver halt; per-step timing of flows #351 to #356 (issues holon-agentic-coder#837,
  holon-agentic-coder-ref-metadata#210).
- **Examined, in order:** #352, #355, #356 each merged in 1 flow with no resolver halt recorded.
- **Issues created:** `holon-agentic-coder-ref-metadata#216`, `holon-agentic-coder#1227`, `holon-agentic-coder#1228`,
  `holon-agentic-coder-ref-metadata#217`.

### 2026-11-26T21:10:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #347 `20:57:28Z`, #342 `20:58:25Z` commit, #346 `21:02:00Z`, #348
  `21:02:43Z`, #349 `21:03:27Z`).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#349`
  (`kb-wisdom-deterministic-files`, merged `2026-11-26T21:03:27Z`); `holon-coherence#56` unchanged. #350 open and
  mergeable.
- **Hub file `flow/lazy_exports.py`:** named in 3 Stage 3 refusals on #342 and 1 on a parked flow; 4 flows parked about
  29 flow-hours in total; 4 execute discards today for editing it outside the touch set (issue
  holon-agentic-coder#1220).
- **Parked flows blocking each other:** `admission-remote-in-flight` behind parked `module-budget-default-350`;
  `module-budget-default-350` behind the just-resumed `single-runner-per-checkpoint` (issue holon-agentic-coder#1221).
- **Backfill picks:** 4 of 5 flows parked at first Stage 3; pick decisions are not logged, so idle slot cost is **not
  measured** (issue holon-agentic-coder#1222).
- **Main-push CI:** #346 gate present on all 5 workflows from `aa085c38`. On the three pushes of the 21:02 to 21:03
  burst (`aa085c38`, `46a1185b`, `2c865160`) hygiene skipped its JSON and markdown checks, but unit, integration and
  stress ran in full (Bookkeeping gate succeeded, did not skip); the runs overlapped as designed by 0461 (per-SHA
  groups). No pure merge-origin/main push has occurred since #346, so its skip is not yet confirmed; #337 behaviour
  unchanged since the 13:40Z entry. Recheck on the next such push.
- **WB add/add after #349:** no PR has merged after #349 yet; #349 and #350 file lists contain no `WB-heuristic` file.
  Not yet confirmed; recheck after the next merge.
- **Not measured:** per-step timing of parks, admission waits and idle slots (issues holon-agentic-coder#837,
  holon-agentic-coder-ref-metadata#210, holon-agentic-coder#1222).
- **Issues created:** `holon-agentic-coder#1220`, `holon-agentic-coder#1221`, `holon-agentic-coder#1222`.

### 2026-11-26T13:40:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #341 `12:58:39Z`, #334 `13:01:37Z`, #340 `13:04:23Z`, #343
  `13:04:41Z`, #345 `13:32:07Z`).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#345`
  (`resume-adopts-unrecorded-branch`, merged `2026-11-26T13:32:07Z`); `holon-coherence#56` unchanged.
- **Inputs:** flow logs of the five flows and of the parked `module-budget-default-350` and
  `single-runner-per-checkpoint`, `gh pr view` file lists, gate decisions in the main-push unit jobs (#334, #340, #343,
  #345), commit authors in the shared repository, `.git/config`, `git worktree list`.
- **Admission and parking:** 4 refusals on 11-26 are about hub paths and one wide open PR (#342, 34 files, 79 min open);
  `module-budget-default-350` parked on it, `single-runner-per-checkpoint` parked 3 times. Structural fix: trial merge
  instead of path overlap, plus auto-resume (issues holon-agentic-coder#870, holon-agentic-coder#1214).
  holon-agentic-coder#1213 got today's state.
- **Conflicts after merge-queue merges:** #340 and #343 were rerun with `--from-stage review` 21 and 33 s before they
  merged, restarting a full review with "last reviewed head unknown" and orphaning processes (issue
  holon-agentic-coder#872).
- **KB add/add:** 3 of 5 merges touch `WB-heuristic-84a6ddeb.json` (a counter-bearing wisdom entry); issue
  holon-agentic-coder#1211 extended with the cause and the fix on main.
- **Git identity:** leaked since at least 2026-11-20; 210 host-side commits carry the agent identity (issue
  holon-agentic-coder#1212 extended).
- **Main-push gates:** #333 in order; #337 skips (#345, 19 s) but #334, #340 and #343 ran in full because the head job
  was still running (issue holon-agentic-coder#871).
- **Issues created:** `holon-agentic-coder#870`, `holon-agentic-coder#871`, `holon-agentic-coder#872`,
  `holon-agentic-coder#1214`. **Extended:** `holon-agentic-coder#1211`, `holon-agentic-coder#1212`,
  `holon-agentic-coder#1213`.
- **Timing (PR open to merge; commits / posted reviews):** #341 58 min (19 / 1); #334 138 min (31 / 2); #340 71 min (17
  / 1); #343 40 min (18 / 1); #345 34 min (15 / 1); median 58 min, longest 138 min. Stage splits (working, CI,
  other-flow wait, human, idle) per step are **not measured**.
- **Not measured:** per-step times of reruns and parked waits (issues holon-agentic-coder#837,
  holon-agentic-coder-ref-metadata#210 still open).

### 2026-11-26T12:20:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #332 `10:55:07Z`, #333 `10:51:16Z`, #336 `11:34:34Z`, #335
  `12:04:42Z`, #339 `12:05:00Z`, #337 and #338 `12:06:00Z`).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#338` (`settings-token-off-argv`,
  merged `2026-11-26T12:06:00Z`); `holon-coherence#56` unchanged.
- **Inputs:** `gh run list` and job logs for the 9 main pushes since 10:51Z, intent files against PR file lists (#332,
  #333, #335 to #339), `todo/flow-no-unneeded-full-review.log`, admission lines of the flow logs of 11-26, issue
  holon-agentic-coder#1182 and its flow log.
- **#333 per-SHA concurrency:** in order; no cancelled main run after 10:51Z, all 9 pushes completed green.
- **#337 tree gate:** one main push since (`5440e92`), `decision=RUN rule=main-push-tree-mismatch`, full runs. Three
  merges in 80 s each ran a full CI set (about 25 runner-minutes). Issue 0514.
- **Scope escapes:** #332, #335, #337, #338 changed unlisted files; #333, #336, #339 exact; with the earlier audit 7 of
  13 flows (issue holon-agentic-coder#1206 extended, keep high). holon-agentic-coder#1173 children lost about 67 min of
  discarded Stage 3 turns (issue holon-agentic-coder#839 extended).
- **0407 decomposed flow (04:06Z to 11:43Z+):** per child 46, 84, 80, 91 and 87 min; 21 child review iterations (2, 4,
  4, 6, 5) plus 4 parent, about 284 min of review; approval withdrawn at 11:29:45Z by a ledger-only head and Stage 4
  restarted (issue holon-agentic-coder#868 extended with the table). Step-level times still not measured
  (holon-agentic-coder#837, holon-agentic-coder-ref-metadata#210).
- **Backfill pickers:** none of the 11-26 flows parked on an overlap since 04:06Z (every Stage 3 admission read
  "overlaps no flow in flight"); 5 flows plus `ledgers-sorted-chronologically` ran together. Risk of 0436 now running:
  issue 0515.
- **Issues created:** `holon-agentic-coder#1209` (coalesce a burst of main pushes), `holon-agentic-coder#869` (ledger
  reorder lands against every merge, resolvers undo it). **Extended:** `0508`, `0513`, `0414`.
- **Examined and in order:** #333 concurrency; #337 gate fails safe (full run on mismatch, no error); #335 and #339
  matched or nearly matched scope and were approved in few iterations.

### 2026-11-26T10:50:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #325 `09:25:03Z`, #327 `09:38:33Z`, #326 `09:51:19Z`, #329
  `09:54:27Z`, #331 `10:37:55Z`, #330 `10:39:00Z`).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#330` (`pr-url-without-gh-hints`,
  merged `2026-11-26T10:39:00Z`); `holon-coherence#56` unchanged.
- **Inputs:** flow logs `todo/flow-<slug>.log` of the six flows, GitHub job times for `main` pushes (unit, survival),
  intent files against PR file lists, `todo/flow-time-audit-2026-11-26.md`, `todo/test-suite-audit-2026-11-26.md`.
- **Per-flow measurements** (review iterations / pipeline heads / commits; 0 failed unit runs in all): #325 3 / 8 / 19;
  #326 9 / 14 / 22 (7 iterations at 3/3 APPROVED blocked by hygiene); #327 2 / 7 / 17 (plus a Stage 3 to Stage 2 round
  trip, about 33 min); #329 1 / 3 / 9; #330 2 / 5 / 13; #331 3 / 7 / 15. Step-level times for pre-flight, pushes, merges
  and CI waits remain **not measured** (issues holon-agentic-coder#837, holon-agentic-coder-ref-metadata#210).
- **CI saving on main** (medians before/after #323): macOS unit 560 to 445 s, ubuntu unit 238 to 171 s, Workspace
  survival 268 to 269 s (no change).
- **Issues created:** `holon-agentic-coder#1206` (intent scope guessed by hand, 3 of 6 flows), `holon-agentic-coder#867`
  (verify CI saving on main after a performance flow; survival unchanged), `0510` (main-push CI re-runs everything for
  already-tested trees). **Extended:** `0497`, `0502`, `0403`, `0447`.
- **Examined and in order:** #329 approved in one iteration with an exact scope match; no unit CI failure on any PR
  head; no reviewer finding left unresolved at merge.

### 2026-11-26T08:55:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`holon-agentic-coder` #314 `04:02:07Z`, #319 `06:11:39Z`, #317 `07:50:13Z`, #320
  `08:46:12Z`, #321 `08:47:03Z`, #323 `08:47:39Z`; child PRs #310-#313 already counted in the `03:50Z` entry).
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#323`
  (`tests-fewer-git-worktree-exec`, merged `2026-11-26T08:47:39Z`); `holon-coherence#56` unchanged since the previous
  entry.
- **Inputs:** `todo/flow-time-audit-2026-11-26.md` and `todo/test-suite-audit-2026-11-26.md` (their issues 0478-0496 not
  duplicated); GitHub reviews and workflow runs for the six PRs; `todo/flow-module-line-budget-all-packages.log`.
- **Per-PR measurements (GitHub):** reviews approving 3/3 / workflow runs (success, failure, cancelled): #314 1 / 30
  (24, 0, 6); #319 1 / 42 (31, 0, 11); #317 1 (after 12 loop iterations) / 100 (70, 14, 16); #320 2 / 66 (43, 3, 20);
  #321 2 / 66 (45, 3, 18); #323 1 / 30 (21, 2, 7). Review-loop timing of #317: iterations 1-9 cover 05:16:53Z-06:22:10Z
  (65 min) and all 9 were blocked by one unfixable-by-code hygiene failure; ensemble about 3.7 min per iteration (log).
  Step-level timing for the other five flows is **not measured** at step level in this audit (logs for #314/#319 stage
  steps are covered by the flow time audit and issue holon-agentic-coder#837; `flow-tests-fewer-git-worktree-exec.log`
  stayed empty, issue 0496).
- **Issues created:** `holon-coherence#189` (review loop re-runs the ensemble on a CI failure the resolver reports as
  not fixable in code; #317 about 85 min), `0498` (a unit test measures the live tree against the live budget file;
  failed #320/#321/#323 in 9 jobs after #317 merged), `0499` (calibration report records CI runs, review iterations and
  churn class per flow).
- **Examined and in order:** #323 reached 3/3 in one iteration with the template-repo test change (git processes -35.7
  percent, 40 percent target honestly recorded as missed); #314 (+10,112 lines, 210 files) and #319 approved in one
  iteration; #320/#321 second approvals trace to 0493/0494, not new issues; the `gh event listen` hint still appears in
  every review body (0427); stray `=2026-11-24T08:00:00Z` still untracked (0465).

### 2026-11-26T03:50:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (`7` target-repo merges since `2026-11-25T22:49:00Z`: `holon-agentic-coder` `#309`
  `22:51:23Z`, `#308` `00:03:10Z`, `#310` `00:38:28Z`, `#311` `02:02:27Z`, `#312` `02:48:42Z`, `#313` `03:30:27Z`;
  `holon-coherence` `#56` `22:57:30Z`; plus `thomashan/dev-env` `#43` `00:03:54Z` and `#42` `03:46:21Z`, and closed
  `#44` `23:28:48Z`).
- **Last merged pull requests at audit time:**
  - `Holon-Agentic-Coder/holon-agentic-coder#313` (`feat(add): Add .github/workflows/promote-ledger.yml`, merged
    `2026-11-26T03:30:27Z`; `#314` open in Stage 4)
  - `Holon-Agentic-Coder/holon-coherence#56` (`coherence-final-self-doc`, merged `2026-11-25T22:57:30Z`)
  - `thomashan/dev-env#42` (`tmux-focus-events-on`, merged `2026-11-26T03:46:21Z`, after `#43` `00:03:54Z`;
    `flow-warp-shift-enter-tmux-cj` live in Stage 4)
- **End state definition:** pipeline passes on the merged head + Stage 4 review consensus passes; everything else is
  churn.
- **Issues created or extended:**
  - Created: `0475` (`docker-build.yml` lacks `concurrency`, running to `success` on `26/26` cancelled PR SHAs =
    `39.93 runner-min` wasted), `0476` (local-flow overlap polling relaunches `holon flow` every `60 s` `200+` times,
    falsely logs `"Overlap cleared"`, and bloats `checkpoint.context.logs` to `275 KB`).
  - Extended: `0443` (`26/48` `hac` SHAs cancelled), `0450` (`9` blind `local_tests` findings across `#310`–`#312` and
    `#308`), `0414` & `0418` (`4/4` sub-intents of `0371` failed initial Stage 3; `3/4` on `touch_set_guard`), `0384`
    (`0371` sub-intent 2 `#311` Stage 3 `claude-opus-5-5` cut by `90 s` stall budget after `20.93 min`), `0451` & `0458`
    (`dev-env#43` `20.18 min` Stage 5 CI; `dev-env#42` merged `29 s` after `842a47cf` while `Unit Tests` takes
    `15–20 min`), `0472` (`dev-env#43` committed `4` plans across `2` intent IDs onto one PR), `0412` (unmeasured steps
    and missing `coherence`/`dev-env` flow logs), `0427` (`gh event listen` hint still in `#310`–`#313` and
    `dev-env#42`–`#43`), `0197` (`calibration.py` +1/+2 lines triggered Stage 4 `CHANGES_REQUESTED` on `#310` & `#311`),
    `0465` & `0467` (uncommitted harness work + stray `=2026-11-24T08:00:00Z` + `5/5` post-merge harness commits).

#### Step-Level Timing Table (`2026-11-25T22:49:00Z..2026-11-26T03:50:09Z`)

> Flows measured: `0371` (`ledger-fragments-and-promotion`: parent overlap wait + 4 sub-intents `#310`–`#313` + parent
> integration + live `#314`), `0405-s2` (`#308` resume Iter 4–5 + Stage 5 + merge), `0438` (`#309` merge), `0400`
> (`macos-unit-only-when-relevant` Stage 1–2 + live local-flow overlap wait), `holon-coherence#56` (merge + `main` CI),
> and `thomashan/dev-env#42`–`#44` (GitHub PR/CI history).

| Step                                                    | Count | Median (min) | Longest (min) | Notes / Where                                                                                  |
| :------------------------------------------------------ | ----: | -----------: | ------------: | :--------------------------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)                   |     - | not measured |  not measured | Wrapper lines before `Pipeline run initiated` still lack UTC timestamps (`0412`)               |
| Stage 1 intent (checkpoints)                            |     5 |         0.28 |          0.33 | `0371` sub-intents `1..4` (`0.27–0.31m`), `0400` (`0.33m`); `dev-env` not measured (`0412`)    |
| Stage 2 plan — initial (checkpoints / logs)             |     5 |         4.00 |          5.49 | `0371` sub1–4 (`3.30–4.03m`), `0400` (`5.49m`)                                                 |
| Stage 2 plan — re-plan after `touch_set_guard`          |     4 |         2.56 |          3.15 | `0371` sub1–4 (`2.29m`, `2.52m`, `2.61m`, `3.15m`; total `10.57m` churn)                       |
| Stage 3 admission check — admitted                      |    10 |         0.07 |          0.12 | `0371` parent + sub1–4 initial & re-plan + `0371` post-merge (`sum 0.70m`)                     |
| Stage 3 admission check — refused (per poll round)      |   202 |         0.08 |          0.13 | `0371` (`2x 0.10m`) + `0400` (`200+` logged rounds `0.05–0.13m`, `sum 16.20m+` pure churn)     |
| Stage 3 overlap wait per flow (wall)                    |     2 |       138.71 |        274.70 | `0371` parent (`2.72m` on `0175`), `0400` (`274.70m+` live `23:02:33Z..03:37:15Z+`, `0476`)    |
| Stage 3 execute — failed / discarded                    |     5 |        12.53 |         20.93 | `0371` sub1–4 (`15.57m` TS, `20.93m` 90s stall, `2.63m` TS, `9.12m` TS, `12.53m` TS = `60.8m`) |
| Stage 3 execute — succeeded (sub-intents)               |     4 |         4.56 |          4.91 | `0371` sub1–4 (`4.25m`, `4.88m`, `4.04m`, `4.91m`; `sum 18.08m`)                               |
| Execute end -> PR create                                |     4 |         0.21 |          0.22 | `0371` sub1–4 (`0.18–0.22m`)                                                                   |
| Stage 4 review ensemble + inner CI wait                 |    18 |         4.12 |         10.28 | `17` iters on `#310`–`#313` + `#308` i5 (`10.27m`); inner `review_local` CI split unmeasured   |
| Per-reviewer latency inside ensemble                    |     - | not measured |  not measured | Engine logs only ensemble completion (`0412`)                                                  |
| Stage 4 resolver turn + verify + commit                 |    14 |         3.73 |         30.22 | `13` iters on `#310`–`#313` (`2.07–6.32m`, `med 3.60m`) + `#308` i4 (`30.22m`)                 |
| Stage 4 review iteration total                          |    19 |         9.38 |         30.22 | `17` iters `#310`–`#313` (`5.70–11.90m`) + `#308` i4 (`30.22m`) & i5 (`10.27m`)                |
| Stage 4 git pushes & conflict/sync merges               |     - | not measured |  not measured | Individual push and conflict-merge durations not logged separately (`0412`)                    |
| CI check registration wait (Stage 4 / Stage 5)          |     9 |         0.03 |          0.28 | `5` Stage 4 waits (`0.02–0.03m`) + `4` Stage 5 waits (`0.28m` each)                            |
| PR CI wall — `hac` full code / merge                    |    14 |         8.83 |         10.17 | `14` completed SHAs (`#308`–`#314`, driven by `Test - Unit` `med 8.8m` / `Test - Stress`)      |
| PR CI wall — `hac` bookkeeping-gated                    |     5 |         1.33 |          1.38 | `#308` (`1eac4196`), `#310`–`#313` calibration heads (`64–83 s` in `Test - Hygiene`)           |
| PR CI wall — `hac` cancelled SHAs (`Docker Build` leak) |    26 |         1.82 |          9.77 | `26/26` cancelled SHAs ran `Docker Build` to `success` (`med 1.78m`, `sum 39.93m`, `0475`)     |
| `main` push CI — `hac` / `coherence` / `dev-env`        |     4 |         9.76 |         20.03 | `hac` `#309` (`10.67m`) & `#308` (`8.85m`); `coherence#56` (`1.97m`); `dev-env#43` (`20.03m`)  |
| PR CI wall — `dev-env` (`#42`, `#43`, `#44`)            |     7 |        14.90 |         20.18 | `3` full passes (`14.90–20.18m`), `1` partial (`11.72m`), `2` cancelled (`0.40–0.67m`), `1` IP |
| Stage 5 calibration + reconcile + promote work          |     5 |         0.77 |          0.91 | `#310`–`#313` (`0.75–0.78m`) + `#308` (`0.91m`); Prettier passed locally without timeout       |
| Stage 5 final-head CI wait (bookkeeping)                |     5 |         1.09 |          1.35 | `#310`–`#313` (`0.82–1.35m`) + `#308` (`1.09m`)                                                |
| Stage 5 total (`#310`–`#313`, `#308`)                   |     5 |         2.00 |          2.20 | `#310`–`#313` (`1.57–2.10m`) + `#308` (`2.00m`)                                                |
| Ready-to-merge queue wait (target PRs -> `main`)        |     5 |        32.48 |       1617.70 | `hac#309` (`2.88m`), `#308` (`8.75m`), `dev-env#43` (`32.48m`), `#42` (`1394.4m`), `coh#56`    |
| Sub-intent merge into parent plan (`#310`–`#313`)       |     4 |         0.18 |          0.18 | Auto-merged `11 s` after Stage 5 completed                                                     |
| Hand pre-merge sync to merge (`dev-env#42`)             |     1 |         0.48 |          0.48 | `842a47cf` pushed `03:45:52Z`, merged `29 s` later (`03:46:21Z`) before `Unit Tests` (`0458`)  |
| Idle between stop & resume                              |     - | not measured |  not measured | `0400` log buffered after `03:01:05Z` (`0385`); `coherence#56` / `dev-env#42–44` have no logs  |

**Stage / Wall Time Split (`2026-11-25T22:49:00Z..2026-11-26T03:50:09Z`):**

- **Working (`~4.5 h` across concurrent flows):** `0371` parent & `#310`–`#313` Stages 1–5 + `#314` Stage 4 (`~4.0 h`
  active work minus CI/overlap waits, including `60.78 min` discarded Stage 3 + `10.57 min` Stage 2 re-plans), `#308`
  resume (`~42.9 min`), `0400` Stage 1–2 (`5.82 min`) + `200+` failed admission launches (`16.2 min+`), `dev-env#43` &
  `#44` active stages (no wrapper logs).
- **Waiting on CI (`346` runs across 3 repos):** `hac` `298` runs (`206` `success`, `89` `cancelled`, `1` `failure` in
  `#311` `Test - Integration` `d65b84d7`, `2` `in_progress`); `coherence` `5` runs (`5` `success`, `1.97 min` wall);
  `dev-env` `43` runs (`30` `success`, `10` `cancelled`, `3` `in_progress`; `Unit Tests` `macos-latest`
  `14.9–20.2 min`).
- **Waiting on another flow (`~4.6 h`):** `0371` parent waited `2.72 min` on `0175`; `0400` (`macos-unit`) blocked
  `274.7+` min (`23:02:33Z..03:37:15Z+`) polling local flow `0371` every `60 s`.
- **Waiting on human merge:** `hac#309` (`2.88 min`), `hac#308` (`8.75 min`), `dev-env#43` (`32.48 min`), `dev-env#42`
  (`23.2 h`), `holon-coherence#56` (`27.0 h`).

**Churn Counts (`hac` in Window):**

- `26/48` (`54.2%`) `hac` SHAs were cancelled mid-CI (`24` by `0443` `chore(review)` double-pushes or fast follow-ups),
  yet `Docker Build` ran to `success` on all `26/26` (`39.93 runner-min` pure churn).
- `0371` sub-intents `1..4` ran `17` review iterations (`#310`: `8`, `#311`: `4`, `#312`: `3`, `#313`: `2`); `9` of
  those (`#310` iters `2–7`, `#311` iters `2–3`, `#312` iter `2`, plus `#308` iter `4`) carried `FIND-CI` `local_tests`
  failures (`0450`) triggered while `0443` cancelled/delayed GitHub CI, and `4/4` sub-intents lost `60.78 min` Stage 3 +
  `10.57 min` Stage 2 re-plan work to initial `touch_set_guard` / `90 s` stall failures.

#### Ranked Suggestions

1. **`0475` (new, high — Pipeline / GitHub Actions):** Add `concurrency` (`cancel-in-progress` on `pull_request`,
   `github.sha`-scoped on `push`) to `.github/workflows/docker-build.yml`. Eliminates `~40 runner-min` per 5 h wasted on
   `26/26` cancelled SHAs.
2. **`0476` (new, high — Flow / Wrapper & Engine):** Fix local-flow Stage 3 overlap polling in `run_holon_flow.py` (no
   false `"Overlap cleared"`, back off / inspect local blocker before re-spawning `holon flow`) and bound `context.logs`
   in flow checkpoints. Eliminates `200+` redundant launches (`~16–20 min` CPU/IO churn) and stops `275 KB+` checkpoint
   bloat.
3. **High-impact extensions (`0443`, `0450`, `0414`, `0418`, `0384`, `0451`):**
   - `0443` + `0450`: combined, they cancelled `26/48` `hac` SHAs and caused `9` blind `local_tests` Stage 4 churn
     iterations across `#310`–`#312` and `#308`.
   - `0414` + `0418`: `4/4` sub-intents of `0371` failed initial Stage 3 (`3/4` on `touch_set_guard`), discarding
     `37.22 min` of execution + `10.57 min` of Stage 2 re-plans.
   - `0384`: `90 s` stall budget killed Stage 3 `claude-opus-5-5` on `#311` (`20.93 min` lost).
   - `0451`: `dev-env#43` Stage 5 calibration commit `13844ea7` ran another `20.18 min` full CI pass (`Unit Tests`).
4. **Other extensions (`0458`, `0472`, `0427`, `0197`, `0412`, `0465`, `0467`):** `dev-env#42` merged `29 s` after
   `842a47cf` before `Unit Tests` (`0458`), `dev-env#43` accumulated `4` plan commits from `2` intent IDs (`0472`),
   `gh event listen` hints still corrupt review URLs (`0427`), `calibration.py` growth still blocks Iter 1 (`0197`),
   unmeasured steps and buffered logs persist (`0412`), and uncommitted harness files + `5/5` post-merge commits persist
   (`0465`, `0467`).

#### Examined and Found in Order

- `ci_bookkeeping_gate` on uncancelled `holon-agentic-coder` Stage 5 calibration heads (`1eac4196`, `e34e0be7`,
  `d80fcea3`, `fb12d695`, `0acbcd18`): all `5` settled in `64–83 s` (`~1.1–1.4 min` total CI).
- `holon-coherence#56`: merged cleanly (`22:57:30Z`) and `main` push CI passed all `5` workflows in `1.97 min`.
- `post-pr-merge` sub-intent handling: correctly skipped per-sub-intent runs on `#310`–`#313` (which target the parent
  plan branch) and synced `hac#309`, `coh#56`, `hac#308`, `dev-env#43`, and `dev-env#42` cleanly.
- `hac#309` (`22:51:23Z`) and `hac#308` (`00:03:10Z`) `main` push CI: both passed all `6` workflows cleanly (`10.67 min`
  and `8.85 min`).

#### Unmeasured Steps

- Pre-flight wrapper setup duration (no UTC timestamps in `run_holon_flow.py` header lines).
- Per-reviewer latency inside the Stage 4 ensemble and `review_local` reviewer-turn vs CI-wait split inside Stage 4.
- Individual Stage 4 git push and conflict-merge durations.
- Flow logs for `holon-coherence#56` and `thomashan/dev-env#42`–`#44` (missing), and final `36+ min` of
  `todo/flow-macos-unit-only-when-relevant.log` (`03:01:05Z..03:37:15Z+`, buffered under `0385`).

### 2026-11-25T22:49:00Z — Session-Start Audit

- **Trigger:** session start (2026-11-26 local). Evidence window: since the `2026-11-25T06:05:00Z` entry.
- **Last merged pull requests at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#307` (merged
  `2026-11-25T06:54:51Z`, after `#305` `06:12:01Z` and `#306` `06:51:27Z`); `holon-coherence#55`
  (`2026-11-24T12:44:47Z`, `#56` open); `thomashan/dev-env` unchanged. Open: `hac#308` (CONFLICTING, 39 commits) and
  `hac#309` (MERGEABLE).
- **Issues created:** `holon-agentic-coder-ref-metadata#202` (uncommitted harness issues and audit instruction),
  `holon-agentic-coder-ref-metadata#203` (flow aborts when Docker is briefly down), `0467` (per-merge record commits are
  60 of 92 harness commits).
- **Extended or already covered:** `0458` (#305 to #307 sat 4.3 to 4.8 h between approval `01:49Z`, `02:15Z`, `02:02Z`
  and merge, each with a final `origin/main` sync commit at `05:48Z`, `06:13Z`, `06:53Z` right before merge); `0412`
  (the 37 `0153` self-doc flows wrote only one `todo/flow-*-self-doc.log`, so per-step timing is not measured); the
  DNS/resolver issue and `holon-agentic-coder#845` (`hac#308` review halted at iteration 4 on ENOTFOUND, then target
  sync blocked by uncommitted tracked changes).
- **Examined and in order:** #305 to #307 had 0 failed checks and 1 consensus review each; all 15 pipeline runs on their
  branches succeeded.
- **Not measured:** per-step timing for #305 to #309 (no flow logs); no timing table was built.

### 2026-11-25T06:05:00Z — Fifth-Merge Audit

- **Trigger:** fifth target-repo merge since `2026-11-25T05:41:00Z` (`holon-agentic-coder` PRs `#300`, `#301`, `#302`,
  `#303`, `#304`; `holon-coherence` unchanged at `#55` merged `2026-11-24T12:44:47Z` with `#56` open;
  `thomashan/dev-env` unchanged at `#41` merged `2026-11-25T04:03:06Z` with `#42` open). Note a parallel peer audit
  (`2026-11-25T05:45:00Z` below, uncommitted on disk) covered up to `#300` and created Issues
  `holon-agentic-coder-ref-metadata#199`–`holon-agentic-coder-ref-metadata#200`; this audit covers the `#300–#304` merge
  sweep, `05:20:56Z–06:04:00Z` CI/flow delta, `0371`, `#308`, and `#309` (`0438`) completion without duplicating
  `0458`–`0459`.
- **Last merged PR at audit time:** `Holon-Agentic-Coder/holon-agentic-coder#304` (`github-ci-self-doc`, merged
  `2026-11-25T05:46:57Z`), `Holon-Agentic-Coder/holon-coherence#55` (`2026-11-24T12:44:47Z`), `thomashan/dev-env#41`
  (`2026-11-25T04:03:06Z`).
- **End state definition:** pipeline passes on the merged head + Stage 4 review consensus passes; everything else is
  churn.
- **Issues created or extended:**
  - Created: `0460` (Stage 4 resolver runs 7,800+ pytest twice and unconditionally on Markdown/bookkeeping-only fixes),
    `0461` (`main`-push CI `concurrency.group` silently cancels intermediate `main` commits during burst merges), `0462`
    (epoch-second `I-`, `P-`, `REV-ITR-`, and `CAL-` IDs collide across concurrent flows), `0463` (Stage 2 planner
    collapses file-scoped intents into directory touch-set entries that broaden Stage 3 overlap blocking).
  - Extended: `0407` (`#309` `21.63 min` Stage 4 after `3/3` APPROVED, `#300` `FIND-DIRTY-001` churn iter, `#308` Iter
    4), `0412` (unmeasured steps in `0371`, `#309`, `#308`, `#300–#304`), `0442` (`#309` Stage 2 timeouts ->
    `Test - Hygiene` failure + `2.60 min` Stage 5 overhead), `0443` (`#309` `29 s` 4-push Stage 4 burst), `0454` (`6`
    more `Merge origin/main` full-CI heads `7.35–9.17 min` on `#300–#305`), `holon-agentic-coder-ref-metadata#198`
    (`the retired triage matrix` `3.5+ h` stale across `#293–#304`).

#### Step-Level Timing Table (Cadence `#300–#304`, Active `0371` & `#309`, Live Window `05:20:56Z–06:04:00Z`)

> Flows measured: cadence `#300–#304` (`antigravity-agent/gemini-4-neon`, execution summaries `283.2–384.3 s` and full
> PR/CI histories), plus post-`05:21Z` runs `0371` (`ledger-fragments-and-promotion`) and `#309` (`0438`,
> `calibration-merge-adapted-file`), alongside live `#308` (`workspace-survival-job-parallel`) and halted `0407`.

| Step                                                     | Count | Median (min) | Longest (min) | Notes / Where                                                                                   |
| :------------------------------------------------------- | ----: | -----------: | ------------: | :---------------------------------------------------------------------------------------------- |
| Pre-flight (wrapper start -> Stage 1)                    |     2 | not measured |  not measured | `flow-*.log:1-13` lack UTC timestamps (`0371`, `0438`); Antigravity `#300–#304` no wrapper log  |
| Stage 1 intent (checkpoints)                             |     2 |         0.34 |          0.34 | `0371` `0.34m`, `0438` `0.34m` (`#300–#304` pruned worktrees; live `#308` `0.53m`)              |
| Stage 2 plan (checkpoints)                               |     2 |         4.08 |          4.94 | `0438` `3.22m` (incl. `60s` Prettier timeouts), `0371` `4.94m` (incl. `60s` Prettier timeouts)  |
| Plan end -> Stage 3 start gap                            |     2 |         0.00 |          0.00 | `0371` / `0438` checkpoint `end == start`; `#300–#304` ledger plan->override `1.9–2.7m`         |
| Stage 3 admission block / overlap wait                   |     2 |       114.8+ |        200.3+ | `0371` refused at `05:32:48Z` on `#305` (`29.2m+` live); `0407` halted since `02:41:40Z`        |
| Stage 3 execute (checkpoint / ledger summary)            |     6 |         5.31 |          6.41 | `#300` `4.72m`, `#301` `5.29m`, `#302` `6.41m`, `#303` `5.10m`, `#304` `5.97m`, `0438` `5.33m`  |
| Execute end -> Stage 4 start / PR open                   |     6 |         0.20 |          0.45 | `0438` `0.20m` to `PR create`; `#300–#304` ledger-commit to `PR created` `0.37–0.48m`           |
| Stage 4 review iteration (wall / ensemble)               |     9 |         7.42 |         10.15 | `#309` i1 `3.9m`/i2 `10.15m`; `#300–#304` `6` iters (`4.78–8.42m`); `#308` i4 `8.4m` (`05:25Z`) |
| Per-reviewer latency inside ensemble                     |     - | not measured |  not measured | Ledger/checkpoint log ensemble wall only (`0412`)                                               |
| Stage 4 resolver (`#309` `.md` Prettier / `#308` i4)     |     2 |        22.0+ |         37.5+ | `#309` i1 `6.58m` (`.md` Prettier only, `0460`); `#308` i4 live since `05:25:12Z` (`37.5m+`)    |
| Stage 4 total (`0438` `#309`)                            |     1 |        21.63 |         21.63 | `05:36:09Z..05:57:47Z` (blocked `17.7m` on unformatted `.md` plan; `1` iter needed, `2` run)    |
| Conflict check / in-flow target sync                     |     1 |         0.23 |          0.23 | `0438` `#309` `05:47:06Z..05:47:20Z` (`14 s`, `05:47:20Z`)                                      |
| Stage 4 git pushes & `review_local` wall                 |     - | not measured |  not measured | Individual push and `review_local` durations not split (`0412`)                                 |
| CI check registration wait (`#309` Iter 2 / Stage 5)     |     2 |         0.16 |          0.30 | `#309` Iter 2 `1 s` (`05:57:32Z..33Z`); Stage 5 `18 s` (`06:00:37Z..55Z`)                       |
| PR CI wait — full code / `main_merge` (`05:23Z–06:02Z`)  |     8 |         8.63 |          9.95 | `6` `main_merge` (`7.35–9.17m`) + `#309` `4cdc1913` (`7.93m` fail) + `4ded0b14` (`9.95m`)       |
| PR CI wait — gated bookkeeping heads (`05:23Z–06:02Z`)   |     2 |         0.93 |          0.95 | `#309` `32b8b868` (`0.90m`) and `0c534bf2` (`0.95m`; inner wait `48.93s`)                       |
| PR CI wait — cancelled burst head (`#309` `26eca98f`)    |     1 |         2.47 |          2.47 | `5` checks cancelled in `7 s`; `Docker Build` ran `2.47m` (`05:47:25Z..05:49:53Z`)              |
| `main` push CI (`6` pushes `05:20:57Z–05:57:42Z`)        |     6 |         9.43 |         11.43 | `4` passed (`8.13–11.43m`, med `11.01m`); `67bfb621` (`#302`) & `d281e437` (`#303`) cancelled   |
| Stage 5 calibration work (`#309` `05:57:50Z..06:00:26Z`) |     1 |         2.60 |          2.60 | Inflated by `npx --yes prettier` (`0442`); `#300–#304` `2.60–2.83m` ledger delta                |
| Stage 5 promotion + reconciliation + ledger commit       |     5 |         ~0.0 |          0.02 | Within final `1–2 s` of Stage 5 work (`#300–#304`, `#309`)                                      |
| Stage 5 total (`#309`)                                   |     1 |         3.98 |          3.98 | `05:57:47Z..06:01:51Z` (incl. `48.93s` `final_head_ci` on `0c534bf2`)                           |
| Ready-to-merge queue wait (`#300–#304`)                  |     5 |       256.07 |        276.65 | `#300` `269.03m`, `#301` `275.35m`, `#302` `276.65m`, `#303` `254.60m`, `#304` `256.07m`        |
| Hand pre-merge sync to merge (`#300–#304`)               |     5 |         1.17 |          8.32 | All `5` merged early (`55 s` to `8.18m` before PR CI completed); `#300` `8.32m`, `#301` `5.75m` |
| Idle between stop & resume                               |     - | not measured |  not measured | `0407` halted since `02:41:40Z`; `#300–#304` no wrapper logs (`0412`)                           |

**Stage / Wall Time Split (Post-`05:21Z` Active Flows `#309`, `0371`, `#308` live + `#300–#304` sync sweep):**

- **Working (`~1.0 h` wall):** `#309` active stages (`34.5m` total minus CI waits), `0371` Stages 1–2 (`5.28m`), `#308`
  live Iter 4 resolver container (`37m+` since `05:25:12Z`).
- **Waiting on CI (`~1.3 h` PR-head wall in window, `121` `hac` runs):** `66` `pull_request` runs across `11` heads
  (`10/11 = 90.9%` churn; `7/7 = 100%` churn after `05:42Z`), `19` `dynamic` runs, `36` `push` runs on `main` (`2/6`
  burst pushes `#302`/`#303` `cancelled`).
- **Waiting on another flow (`~4.1 h` accumulated):** `0371` polling `#305` (`29.2m+`), `0407` blocked in Stage 3 since
  `02:41:40Z` (`202m+`).
- **Waiting on maintainer merge:** `#300–#304` cleared after `254.6–276.7m` ready waits; `#305` (`CLEAN`, synced
  `05:48:38Z`), `#306` (`DIRTY`), `#307` (`DIRTY`), `#308`, `#309` (`CLEAN` at `06:01:51Z`) await merge.

**Churn Counts (`#300–#304` Lifetime + In-Window):**

- **`#300–#304` full lifetimes:** `20` PR-tested CI heads (`4` each): `16/20` (`80.0%`) post-open churn (`10`
  bookkeeping + `6` `Merge origin/main`), with `4` PR-open heads (`934ae1c9`, `03510f82`, plus reconcile-on-open
  `b9bb5c99`, `2de5dd7e`). Review iterations: `6` total across `5` PRs (`5` needed + `1` churn on `#300`
  `FIND-DIRTY-001` `01:06Z`); in-window (`05:20:56Z..06:02Z`), `#309` required `1` iter + `1` churn iter (`6.58m`
  resolver + `10.15m` Iter 2) solely to Prettier-format `P-1795584464-CLA-CO5.5.md`.
- **Window CI (`05:20:56Z–06:02:00Z`):** `121` total `hac` runs; `10/11` (`90.9%`) `pull_request` heads were churn (`7`
  `main_merge` + `3` bookkeeping), only `1/11` (`4cdc1913` on `#309`) carried new code; `2/6` `main` push CI runs
  (`67bfb621`, `d281e437`) cancelled mid-queue.

#### Ranked Suggestions

1. **`0460` (new, high — Flow / Stage 4):** Skip `uv run task test` in `_verify_before_push`
   (`entrypoint/review_loop.py`) when resolver edits are Markdown/bookkeeping-only, and stop running the `7,800+`-test
   suite twice back-to-back on code fixes (agent + `_verify_before_push`). Saves `~3–6 min` per doc-only resolver pass
   (`#309` `6.58m`) and `~2–3 min` per code resolver pass.
2. **`0461` (new, high — Pipeline / GitHub Actions):** Fix `push` to `main` `concurrency.group` in
   `.github/workflows/{test-unit,test-stress,test-hygiene,test-integration,make}.yml` (scope `push` by `github.sha`, not
   bare `github.ref`) so burst merges (`#301–#304`) stop silently cancelling intermediate `main` `Test - Unit` and
   `Test - Stress` runs (`67bfb621`, `d281e437`).
3. **`0463` (new, high — Flow / Stage 2):** Prohibit Stage 2 planner from collapsing concrete file-scoped `intent.json`
   lists into directory touch-set entries (`planner.template.md`, `entrypoint/planner.py`). `0371` supplied `19`
   explicit files and `0` folders, yet Stage 2 emitted `.../ledger/` with only an advisory stderr warning.
4. **`0462` (new, normal — Architecture / Flow):** Add `build_stage_disambiguator` hex suffixes to
   `intent_creator.py:86`, `build_plan_id` (`ledger/rows.py:122`), `REV-ITR-...` (`flow/review/loop.py:463`), and
   `CAL-...` (`calibration.py:1316`). Live flows `0371` and `0438` (`#309`) minted identical `I-1795584436-*` and
   `P-1795584464-CLA-CO5.5`, adding to `5` duplicate `plan_id`s already on `main` (`#300` & `#302` shared
   `P-1795567904-ANA-G4N`).
5. **Extensions (`0407`, `0442`, `0443`, `0454`, `0455`, `0412`):** Prioritized evidence strengthens the active fixes
   for unneeded Iter 2 review (`0407` on `#309`), `npx prettier` Stage 2 failure + Stage 5 overhead (`0442` directly
   cost `#309` `~17 min`), Stage 4 4-push burst cancellation (`0443` cancelled `26eca98f`), mechanical
   `Merge origin/main` CI (`0454` ran `6` more `7.35–9.17 min` suites), `post-pr-merge` triage staleness (`0455`), and
   unmeasured steps (`0412`).

#### Examined and Found in Order

- `hac#300–#304` `main` merges: all `5` merged cleanly, and `post-pr-merge` recorded `0153` updates cleanly (`da742b5`,
  `51e3135`) without duplicate flow launches across sessions.
- `hac#309` (`0438`) Stage 5 calibration: `calibration_self_check` + `final_head_ci` settled cleanly (`3.98 min`,
  `MERGEABLE/CLEAN`, `ΔEV +10.42`, `4` promoted candidates, all `11` CI checks passed on `0c534bf2`).
- `ci_bookkeeping_gate` on un-cancelled pure bookkeeping heads (`#309` `32b8b868` `0.90 min`, `0c534bf2` `0.95 min`):
  gating worked accurately once parent heads were not cancelled.
- `holon-coherence` (`#55`, `#56` open) and `thomashan/dev-env` (`#41`, `#42` open): unchanged since `05:41Z`, no new
  merge regressions.

### 2026-11-25T05:45:00Z: Fifth-Merge Audit (Claude Code session, incremental from 00:28Z)

- **Trigger:** fifth merge. Since the 00:28Z entry of this session, `holon-agentic-coder` merged #278, #280, #281, #283
  to #300 (21 PRs). Entries at 02:54Z, 04:02Z and 05:07Z overlap this period; their issues (holon-agentic-coder#1185 to
  holon-agentic-coder-ref-metadata#83) were not duplicated. The 05:41Z entry below was written by the other session
  while this audit ran; its issues are `holon-agentic-coder#1189` to `holon-agentic-coder-ref-metadata#198`, so this
  audit's issues are `holon-agentic-coder-ref-metadata#199` and `holon-agentic-coder-ref-metadata#200`.
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#300` (`decomposition-rule-self-doc`, merged `2026-11-25T05:30:59Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`; `#56` open)
- **Issues created or extended:**
  - Created: `0458` (ready PRs hand-synced before each merge, 8 of 12 merged before that pipeline ended; complements
    `0454`, written by the other session at 05:41Z), `0459` (maintainer rules kept only in Claude Code's private memory
    never reach the Antigravity session).
  - Extended: `0400` (macOS unit leg is now the critical path), `0411` (`AGENTS.md` says `gemini-4-argon`,
    `holon-flow.md` and every flow use `gemini-4-neon`), `0412` (unrecorded gaps between stages), `0423` (measured
    concurrency and cross-session blocking), `0398` (approved PR #305 blocks 0371), `0446` (0407 still refused, no
    wrapper alive). `0371` and `0383` have uncommitted edits from another session and were left alone.
- **Outputs:** `todo/self-improvement-audit-2026-11-25a/` (`timing-period.md`, `churn-period.md`, `pipeline-fixes.md`,
  `sweep.md`, `per-pr.md`, `churn-ledger.md`, scripts).

#### 1. Timing (00:28Z to 05:41Z; ANA = Antigravity `gemini-4-neon`, CLA = Claude Code `claude-opus-5-5`)

| Step                                                |       Count |    Median (min) | Longest (min) | Longest in             |
| :-------------------------------------------------- | ----------: | --------------: | ------------: | :--------------------- |
| Pre-flight                                          |           - |    not measured |  not measured | (0412)                 |
| Stage 1 intent                                      |          10 |             0.3 |           0.3 |                        |
| Stage 2 plan                                        |          10 |             3.5 |           5.6 | 0407                   |
| Plan end to Stage 3, ANA (unrecorded)               |           8 |             1.4 |           1.8 | review-report-self-doc |
| Stage 3 refusal (waiting on another flow)           |           3 |             178 |         181.5 | #308 on #283 HTTP 406  |
| Stage 3 executor ANA / CLA                          |       8 / 2 |      6.5 / 23.1 |    7.6 / 41.3 | #308                   |
| Stage 4 review iteration ANA / CLA                  |      13 / 8 |       7.5 / 7.4 |     8.4 / 9.6 | #308                   |
| Stage 4 resolver ANA / CLA                          |       2 / 5 |       3.2 / 5.2 |    4.2 / 27.2 | #308                   |
| Stage 4 total (checkpoints)                         |           8 |             8.0 |          22.8 | #308                   |
| Target sync (#283 path)                             |           7 |             0.1 |           0.2 | #308                   |
| CI wait, gated heads                                |           3 |             0.8 |           1.1 | #308                   |
| Stage 5 total (checkpoints)                         |           8 |             4.0 |          12.0 | #308                   |
| Pipeline wall: code / main-merge / bookkeeping head | 9 / 21 / 33 | 6.5 / 7.9 / 0.9 |             - |                        |
| Hand pre-merge sync to merge                        |          11 |             5.5 |          34.6 | #292                   |
| Intent to ready, ANA one-iteration slice            |           8 |            23.4 |          31.2 | #297                   |
| Ready to maintainer merge (sweep #288 to #299)      |          12 |           335.7 |         523.4 | #288                   |

Stage split: working about 5.4 h across all flows. Waiting on another flow 5.1 h (#308, 0407, 0371). Waiting on CI 0.15
h. Waiting on the maintainer's merge 94.6 PR-hours (27 ready PRs).

#### 2. Answers

1. **Pipeline fixes worked.** Full pipeline median 10.8 min (p90 24.2) before #272, 7.6 min (p90 8.7) after #278.
   Bookkeeping heads are gated to 0.9 min (32% of completed heads after #278). `unit (ubuntu)` went from 4.7 to 3.2 min
   and `unit (macos)` from 8.2 to 7.0 min (#275). Timing-gate failures: 10 macOS and 4 Workspace survival between 16:00Z
   and 21:10Z, none in the 94 PR and main heads since #278. The last one was at 20:56:19Z. No failure since #278 was
   noise; the one failure (hygiene, #306) was real.
2. **#283 worked inside a flow, not outside.** #308 took 7 target syncs and no hand resolution. Its re-reviews after a
   ledger-only sync are 0407/0449. PRs whose flow had already ended still needed 13 hand `resolve-conflict` merges
   (02:28Z to 05:23Z, Issue holon-agentic-coder-ref-metadata#199). After #278, review iterations on conflicting heads:
   none seen.
3. **Antigravity sweep:** the 12 PRs took 18.9 to 31.2 min from intent to ready when one review iteration was enough (8
   of 12; #289 63.5, #290 114.4, #292 241.3, #296 731.8). They then waited 265.9 to 523.4 min for the merge. Pipeline
   heads per PR: median 4.5 (2 bookkeeping and 1 hand sync each). Review iterations: 1 to 5 (median 1). Claude Code
   flows in the period: #308 intent to first approval 245 min, of which 181.5 waited on #283; working time about 75 min.
   Per-iteration speed is the same (7.4 against 7.5 min). The difference is the size of the work and Stage 3.
4. **Churn left:** 65 of 78 PR heads in the period were churn. Main-merge heads use 409 runner-min against 167 for code
   heads. Review churn: 26% of iterations over #272 to #308, but 1 of 11 in flows started after #278.
5. **Coordination:** at most 4 flows at once across both sessions. 0407 (Antigravity) has been refused since 02:41:40Z
   on a directory in its scope. The rule against that exists only in Claude Code's memory. 0371 (Claude Code) was
   refused at 05:32:48Z on Antigravity's approved #305. No duplicate flow for one issue. Merges cannot be attributed
   (shared account).

#### 3. Ranked suggestions

1. **`0458` (new, high):** sync ready PRs once in a batch after a merge, not before each merge; skip `MERGEABLE` PRs;
   wait for green on any synced head. About 12 pipelines (95 min serial) saved per sweep of 12, and no unverified
   merges.
2. **`0459` (new, high):** move workspace rules from private memory into `.agents/`, and have the wrapper refuse
   directory scopes. Saves about 180 min on 0407 alone.
3. **`0400` (extended):** run the macOS unit leg only where it matters; about 3 min off every code and merge head.
4. **`0423`, `0398`, `0446` (extended):** a shared registry across sessions, starting stacked on an approved PR, and
   SPLIT parent admission.
5. **`0411`, `0412` (extended):** one canonical model ladder; record the unrecorded stage gaps.

#### 4. Examined and found in order

- `ci_bookkeeping_gate` (#272), unit speed-up (#275) and timing gate (#278): working as intended (above).
- HTTP 406 admission failure on oversized PRs: fixed by #299. No refusal of that kind after 05:20:56Z.
- Antigravity one-iteration flows: Stage 5 is a steady 3.9 to 4.1 min, already in 0442.

### 2026-11-25T05:41:00Z — Fifth-Merge Audit

- **Trigger:** fifth target-repo merge since `2026-11-25T05:07:00Z` (`holon-agentic-coder` PRs `#295`, `#296`, `#297`,
  `#298`, `#299`; `holon-coherence` unchanged at `#55` merged `2026-11-24T12:44:47Z` with `#56` open;
  `thomashan/dev-env` unchanged at `#41` with `#42` open). Note: `hac#300` (`05:31:18Z`) and `hac#301` (`05:38:33Z`)
  also merged while this audit was running (`05:22:44Z–05:41:00Z`).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#299` at trigger (`in-flight-pr-files-fallback`, merged `2026-11-25T05:20:56Z`; `#300`
    `05:31:18Z` and `#301` `05:38:33Z` merged during audit)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
  - `thomashan/dev-env`: `#41` (`tmux-shift-enter-extkeys`, merged `2026-11-25T04:03:06Z`)
- **Issues created or extended:**
  - Created: `0452` (Stage 5 KB promotion persists single-flow Stage 4 review chatter as `KB-failure-*.json` — `2,896`
    of `3,205` files `< 1 h` apart; `#296` added `21`, `#297` `4`, `#300` `3`, `#308` `6`), `0453` (consolidate `19`
    duplicated `test_*_self_doc.py` files / `2,199` lines on `main` + `7` open PR copies / `932` lines into one
    parameterized check), `0454` (`ci_bookkeeping_gate.py` `2-dot` `before..head_sha` compare forces full `7–9 min` CI
    on mechanical `Merge origin/main` pushes across `#295–#301`), `0455` (`post-pr-merge` calls `install_holon.py`
    without `--holon-only`, collides across burst merges, and left `the retired triage matrix` stale since `02:29:34Z`
    across `7+` merges).
  - Extended: `0442` (`formatting.py` Stage 2 `prettier@3.8.4` timed out `2x 30 s` in both `0371` and `0438`/`#309`,
    leaving `P-1795584464-CLA-CO5.5.md` unformatted and causing immediate `Test - Hygiene` failure on `4cdc1913`),
    `0450` (`#308` Iter 3 & Iter 4 `review_local` failed `4/4` on `1` host test — Iter 3 named
    `test_repository_ledgers_survive_precheck_and_reconcile_byte_for_byte` — and Iter 4 failed `47 s` after GitHub CI
    passed `11/11` on `c960579d`), `0449` (`#308` Iter 3 resolver marked `R1-F1` `"applied"` on `executions/*.md` only,
    driving Iter 4 where R3 reversed approval), `0443` (`#308` hit 3rd 4-push `29 s` burst cancelling `8857f506`),
    `0407` (`#308` Round 2 `86+ min` on unchanged code; `#309` Iter 1 `3/3` approved blocked by Prettier failure),
    `0408` (`#309` `4cdc1913` failed `Test - Hygiene` on plan Prettier; `#296` `2` Hygiene failures), `0412` (wrapper
    pre-flight `lines 1–13` on `0371`/`0438` un-timestamped; Antigravity PRs `#295–#301` & `0407` unlogged; pushes,
    per-reviewer, and inner tool-vs-model timings unmeasured).

#### 1. Per-Step Timing Table (`2026-11-25T05:07:00Z` to `2026-11-25T05:40:24Z`)

Measured across `4` active/queued `hac` flows (`workspace-survival-job-parallel` `#308`,
`ledger-fragments-and-promotion` `0371`, `calibration-merge-adapted-file` `0438`/`#309`, `no-unneeded-full-review`
`0407`) plus GitHub PR/CI/commit records (`hac#295–#309`, `coh#56`, `dev-env#42`):

| Step                                                                                      | Count | Median (min) | Longest (min) | Longest in                                   |
| :---------------------------------------------------------------------------------------- | ----: | -----------: | ------------: | :------------------------------------------- |
| Pre-flight (credential probe, image check, worktree creation)                             |     - | not measured |  not measured | `0371`/`0438` lines 1–13 un-timed (`0412`)   |
| Stage 1: intent agent turn (`0371`, `0438`; full stage `0.33 m`)                          |     2 |         0.24 |          0.25 | `0371` (`ledger-fragments-and-promotion`)    |
| Stage 2: planner agent turn (incl. `60 s` Prettier timeouts)                              |     2 |         3.98 |          4.83 | `0371` (`0438`: `3.12 m`; stage `4.93/3.22`) |
| Stage 3: admission check (`0371` refused vs `#305`, `0438` admitted)                      |     2 |         0.27 |          0.27 | `0371` / `0438` (`0.27 m` each)              |
| Stage 3: overlap wait / halted block (`0407` `33.40 m` in-win / `178.73 m` tot.; `0371`)  |     2 |        20.50 |         33.40 | `0407` (`178.73 m` total since `02:41:40Z`)  |
| Stage 3: executor agent turn (`#309`/`0438`; stage `5.33 m`; tool vs model unlogged)      |     1 |         4.98 |          4.98 | `0438` (`calibration-merge-adapted-file`)    |
| Each git push & conflict probe/merge of target                                            |     - | not measured |  not measured | folded into stage turns (`0412`)             |
| Stage 4: empty-diff guard + PR create (`#309`/`0438`)                                     |     1 |         0.20 |          0.20 | `0438` (`calibration-merge-adapted-file`)    |
| Stage 4: reviewer ensemble turn (`3` reviewers; per-reviewer unlogged; `#308` i4, `#309`) |     2 |         4.15 |          4.47 | `hac#308` Round 2 iter 4 (`#309` i1 `3.83`)  |
| Stage 4: `review_local` host test run (`#308` i3 `05:06:12Z–05:09:01Z`, `#308` i4)        |     2 |         3.36 |          3.90 | `hac#308` Round 2 iter 4 (`#308` i3 `2.82`)  |
| Stage 4: resolver turn (`#308` i3; live `#308` i4 `15.20+ m`, `#309` i1 `0.12+ m`)        |     1 |         7.45 |          7.45 | `hac#308` Round 2 iter 3 (live i4 `15.20+`)  |
| Stage 4: target sync + ledger commit after resolver (`#308` i3)                           |     1 |         0.22 |          0.22 | `hac#308` Round 2 iter 3 (`29 s` burst)      |
| Stage 4: individual review iteration (review+local, excl. resolver; `#308` i3/i4, `#309`) |     3 |         7.63 |          8.43 | `hac#308` Round 2 iter 4 (`#309` i1 `3.93`)  |
| Stage 5: calibration work, CI registration wait, `final_head_ci`                          |     0 |            - |             - | no flow reached Stage 5 in window            |
| Pre-merge `Merge origin/main` CI wait (`#297`–`#300`; `#297`/`#298`/`#300` merged early)  |     4 |         8.36 |          9.12 | `hac#300` (`a4e23b9e`; `#297` `8.62 m`)      |
| Wait: PR ready (last cal) $\rightarrow$ maintainer merge (`#295–#299` cadence)            |     5 |       273.07 |        323.95 | `hac#295` (`#297` `295.98`, `#299` `273.07`) |
| GitHub: PR open $\rightarrow$ merged (`#295–#299` cadence)                                |     5 |       313.23 |        336.37 | `hac#295` (`#297` `317.95`, `#296` `313.23`) |

Stage totals clipped strictly inside `2026-11-25T05:07:00Z–05:40:24Z` (human wait sums `1.29 h` across merged
`hac#297–#301` plus `4.45 h` across open ready queue `hac#302–#307`, `coh#56`, `dev-env#42` = `5.75 h`):

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | -------: |
| intent    |      0.01 |        0.01 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| plan      |      0.14 |        0.14 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| execute   |      0.78 |        0.09 |              0.00 |                        0.68 |                 0.00 |     0.00 |
| review    |      0.63 |        0.63 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| calibrate |      0.00 |        0.00 |              0.00 |                        0.00 |                 5.75 |     0.00 |

- **Missing timing (`0412`):** `0371` and `0438` logs miss UTC timestamps on wrapper pre-flight (`lines 1–13`),
  Antigravity PRs (`#295–#301`) and `0407` left no `todo/flow-*.log`, and individual git pushes, conflict merges,
  per-reviewer latencies inside `4.47 / 3.83 min` ensembles, and tool-vs-model splits inside `4.98 min` Stage 3 and
  `7.45 / 15.20+ min` Stage 4 resolvers remain unmeasured.

#### 2. Churn Counts (`2026-11-25T05:07:00Z` to `2026-11-25T05:40:24Z`, plus `#295–#299` lifetimes)

- **CI pipeline runs:**
  - Across the **5 cadence merges (`hac#295–#299`, full PR lifetime):** `30` tested CI heads (`198` workflow runs:
    `#295` `4/28`, `#296` `10/64`, `#297` `6/42`, `#298` `6/36`, `#299` `4/28`), of which **`27` (`90.0%`) were churn**
    (`21` bookkeeping/conflict + `6` `main_merge` vs `3` resolver code-fix heads). Review iterations across `#295–#299`:
    **`8` total** (`1+3+2+1+1`): `5` minimum initial + **`3` repeat churn iterations** (`#296` x2 for `Hygiene`
    `FIND-CI-002` + `Merge main`, `#297` x1).
  - Across **in-window `hac` CI (`05:07:00Z–05:40:24Z`):** `86` workflow runs across `17` push/PR head events (`70`
    success, `1` failure on `#309` `4cdc1913` `Test - Hygiene` Prettier, `6` cancelled: `5` on `#308` `8857f506` +
    `05:09:38Z` `push` `0bd580ea` `Test - Unit`, `9` still in progress). Of `9` PR heads in window (`79e0ab33`,
    `821656a1`, `ebb688d6`, `69c4188f`, `8857f506`, `c960579d`, `a4e23b9e`, `cf7c77f6`, `4cdc1913`), **`8/9` (`88.9%`)
    were churn** (`5` `main_merge` + `3` bookkeeping/doc-only incl. `ebb688d6` `executions/*.md`-only fix; only `#309`
    `4cdc1913` carried new feature/test code).
- **Stage 2/3/4/5 & Harness churn:**
  - **Stage 2 `formatting.py` Prettier timeouts $\rightarrow$ `#309` immediate CI fail (`0442`, `0408`, `0407`):**
    `formatting.py:11` (`prettier@3.8.4`) timed out `2x 30 s` in both `0371` and `0438`, leaving
    `P-1795584464-CLA-CO5.5.md` unformatted; `#309` (`4cdc1913`) immediately failed `Test - Hygiene` (`make lint-md`),
    blocking `3/3` `APPROVED (0/0/0)` reviewers at `05:40:16Z` into a full resolver/re-review cycle.
  - **Stage 5 KB chatter bloat (`0452`):** `3,205` `KB-failure-*.json` files on `main` (`2,896` = `90.4%` with `ACT-*`
    refs `< 1 h` apart); `#296` added `21`, `#297` `4`, `#300` `3`, `#308` `6`.
  - **Duplicate `self_doc` test scanners (`0453`):** `#295`, `#297`, `#298`, `#300` added separate copy-pasted scanners;
    `19` files (`2,199` lines) on `main` + `7` open (`932` lines) duplicate identical AST/allowlist guards.
  - **Pre-merge `Merge origin/main` CI & queue cascade (`0454`, `0371`):** `#295–#301` (`7/7` PRs) triggered full
    `7–9 min` CI on `Merge origin/main` despite `pr_own_identical=True`; `#302–#308` remain queued (`#305`–`#308`
    `DIRTY`/`UNKNOWN`), while `0371` itself blocked at `05:32:48Z` on `#305` (`warning: folder touch set ledger/`).
  - **`#308` Round 2 `86+ min` loop (`0407`, `0449`, `0450`, `0443`):** Iter 3 doc-only fix (`ebb688d6`) + `29 s` 4-push
    burst cancelled `8857f506` and triggered Iter 4 (`R3` reversed approval); host `review_local` failed `4/4` on `1`
    test (`1/7755`, `1/7788`), failing Iter 4 `47 s` after GitHub CI passed `11/11` on `c960579d`.
  - **Harness burst-merge rebuilds & stale triage (`0455`):** `7` `hac` merges in `39 min` omitted `--holon-only` and
    left the retired triage matrix stale since `02:29:34Z`.

#### 3. Ranked Suggestions

1. **Issue `holon-agentic-coder#1189` (high, Stage 5 / Knowledge — new):** Exclude intra-flow Stage 4
   `ACT-REV`/`ACT-FIND` rows (or require `>= 2` distinct intents) from `KB-failure-*.json` promotion (`2,896/3,205`
   single-flow artifacts bloating git/`lint-json` and conflicts; `#296` added `21`).
2. **Issue `holon-agentic-coder#1191` (high, Pipeline / CI Gate — new):** Avoid redundant `7–9 min` full CI in
   `ci_bookkeeping_gate.py` on mechanical `Merge origin/main` pushes with `pr_own_identical=True` and disjoint `main`
   changes (after/alongside `0371`; `#295–#301` `7/7` hit full CI).
3. **Issue `holon-agentic-coder-ref-metadata#198` (high, Harness / `post-pr-merge` — new):** Pass `--holon-only` on
   `hac` merges, coalesce concurrent burst rebuilds, and run/commit `the retired triage generator` cleanly
   (`the retired triage matrix` stale `3.1+ h` across `7` merges).
4. **Issue `holon-agentic-coder#1190` (normal, Code Quality / Tests — new):** Consolidate `19` (`2,199` lines) + `7`
   open (`932` lines) duplicated `test_*_self_doc.py` AST/tokenize scanners into one shared parameterized guard after
   `#301–#307` drain.
5. **Extended `0442`, `0450`, `0449`, `0443`, `0407`, `0408`, `0412`:** Fix `formatting.py:11` (`prettier@3.8.4`
   timeouts causing `#309` `4cdc1913` CI failure despite `3/3` approval), probe finished GitHub CI in `review_local`
   (`#308` Iter 4 failed `47 s` after green CI) and isolate
   `test_repository_ledgers_survive_precheck_and_reconcile_byte_for_byte`, count `"applied"` on `executions/*.md`-only
   diffs as no code change for `unchanged_streak`, batch Stage 4 pushes (`29 s` 4-push burst on `#308`), skip unchanged
   `end_of_flow_sync` / Markdown-only re-reviews, gate local Markdown before push, and timestamp wrapper pre-flight
   lines (`lines 1–13`). _(Existing critical/high `0371`, `0446`, `0448`, `0403`/`0405` remain top priorities.)_

#### 4. Examined and Found in Order

- **Cadence `#295–#299` CI & review churn:** `27/30` (`90.0%`) tested PR heads were bookkeeping/conflict (`21`) or
  `main_merge` (`6`); `#295, #298, #299` passed reviewers in `1` iteration (`#297` `2`, `#296` `3` due to `Hygiene`
  Prettier + `Merge main`), while every PR waited `255–324 min` (`median 273.07 min`) for maintainer merge and hit queue
  conflicts.
- **Live Stage 2 $\rightarrow$ Stage 4 `#309` (`0438`) causality:** Double `30 s` `npx --yes prettier@3.8.4` timeouts in
  `formatting.py` directly caused unformatted `P-1795584464-CLA-CO5.5.md` $\rightarrow$ `Test - Hygiene` failure
  $\rightarrow$ blocked `3/3` approved reviewers at `05:40:16Z`.
- **Stage 5 KB audit on `main`:** Confirmed `2,896/3,205` (`90.4%`) `KB-failure-*.json` files record single-flow `< 1 h`
  `ACT-*` references generated by `wisdom.py:278-296` + flow-scoped branch targets.
- **`#308` Iter 3–4 + `0371` admission block:** Confirmed
  `test_repository_ledgers_survive_precheck_and_reconcile_byte_for_byte` (`test_ledger_append_only.py:469-488`) failed
  host `review_local` `4/4` while passing CI/container/isolated runs; `0371` (`ledger-fragments-and-promotion`) blocked
  immediately at `05:32:48Z` overlapping `PR #305`.

### 2026-11-25T05:07:00Z — Fifth-Merge Audit

- **Trigger:** fifth target-repo merge since `2026-11-25T04:02:00Z` (`holon-agentic-coder` PRs `#290`, `#291`, `#292`,
  `#293`, `#294`; `holon-coherence` unchanged at `#55` merged `2026-11-24T12:44:47Z` with `#56` open;
  `thomashan/dev-env` merged `#41` at `04:03:06Z` and completed flow `#42`). Note: `hac#295` (`04:59:58Z`) and `hac#296`
  (`05:01:49Z`) also merged while this audit was running (`04:56:57Z–05:07:00Z`).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#294` at trigger (`core-helpers-test-helpers`, merged `2026-11-25T04:55:29Z`; `#296`
    `split-cli-init-modules` merged during audit at `2026-11-25T05:01:49Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
  - `thomashan/dev-env`: `#41` (`tmux-shift-enter-extkeys`, merged `2026-11-25T04:03:06Z`)
- **Issues created or extended:**
  - Created: `0448` (`end_of_flow_sync._reenter_review_and_calibrate` leaves stale `calibrate=SUCCESS` + stale `review`,
    causing nested `Stage 5 rerun` inside Stage 4, bogus `ACT-WITHDRAW`, 4-push CI cancellations, and double Stage 5 on
    `hac#308`), `0449` (Stage 4 `unchanged_streak` keys on raw `head_sha` and ignores unresolvable `open` findings,
    letting `hac#308` Round 2 loop `49.6+ min` over `3` iterations on doc-only/sync commits), `0450` (Stage 4
    `review_local` drops `TestMeasurement.output_excerpt` and preempts pending GitHub CI with `2.8–2.9 min` macOS host
    runs failing `1/7690`), `0451` (`dev-env` CI lacks `ci_bookkeeping_gate` and runs `test-unit (macos-latest)`
    serially in `14.4 min`, causing `18.63 min` Stage 5 overruns on `dev-env#41`/`#42`).
  - Extended: `0407` (`hac#308` Round 2 ledger-only `end_of_flow_sync` `1a6c1ab1` re-entered `49.6+ min` Stage 4 and
    allowed reviewer reversal; `0407` idled `69.25 min` more = `142.33 min` total), `0443` (`hac#308` hit two `30–39 s`
    quadruple-push bursts cancelling CI; `15/17` PR heads churn; `dev-env#42` `ef1fbd76` cancelled `b1dc27bb` runs),
    `0445` (`hac#308` checkpoint stayed frozen at `current_stage: "completed"` across all `49.6+ min` of Round 2),
    `0442` (`hac#308` Round 1 re-calibration `2.50 min`; `dev-env#42` Stage 5 calibration `2.60 min`), `0412`
    (`dev-env#42` and `0407` unlogged in `todo/flow-*.log`; pre-flight, pushes, conflict merges, per-reviewer/tool
    latencies unmeasured). _(Concurrent Claude Code session dirty issues such as `holon-agentic-coder#1142`,
    `holon-agentic-coder#1161`, `holon-agentic-coder#833` left untouched.)_

#### 1. Per-Step Timing Table (`2026-11-25T03:54:45Z` to `2026-11-25T05:04:00Z`)

Measured across `2` active `hac` flows (`workspace-survival-job-parallel` `#308` in
`todo/flow-workspace-survival-job-parallel.log` + git/GitHub; `no-unneeded-full-review` `0407` checkpoint, halted in
Stage 3), `1` completed `dev-env` flow (`tmux-focus-events-on` `#42` checkpoint), and GitHub PR/CI/commit records
(`hac#290`–`#308`, `coh#56`, `dev-env#41`–`#42`):

| Step                                                                                        | Count | Median (min) | Longest (min) | Longest in                                   |
| :------------------------------------------------------------------------------------------ | ----: | -----------: | ------------: | :------------------------------------------- |
| Pre-flight (credential probe, image check, worktree creation)                               |     - | not measured |  not measured | `dev-env#42` & `0407` unlogged (`0412`)      |
| Stage 1: intent agent turn (`dev-env#42` total stage `0.28 m`)                              |     1 |         0.18 |          0.18 | `dev-env#42` (`tmux-focus-events-on`)        |
| Stage 2: planner agent turn (`dev-env#42` total stage `2.53 m`)                             |     1 |         2.45 |          2.45 | `dev-env#42` (`tmux-focus-events-on`)        |
| Stage 3: admission check (`dev-env#42`)                                                     |     1 |         0.05 |          0.05 | `dev-env#42` (`tmux-focus-events-on`)        |
| Stage 3: overlap wait / admission refusal (`0407` blocked `03:54:45Z–05:04:00Z+`)           |     1 |        69.25 |         69.25 | `no-unneeded-full-review` (`142.33 m` tot.)  |
| Stage 3: executor agent turn (tool vs model split unlogged)                                 |     1 |         4.80 |          4.80 | `dev-env#42` (`tmux-focus-events-on`)        |
| Each push & conflict probe/merge of target                                                  |     - | not measured |  not measured | folded into surrounding stage (`0412`)       |
| Stage 4: empty-diff guard + PR create/edit (`dev-env#42`, `hac#308` r2)                     |     2 |         0.19 |          0.20 | `dev-env#42` (`tmux-focus-events-on`)        |
| Stage 4: reviewer ensemble turn (`3` reviewers; per-reviewer unlogged; r2i3 `2.55+ m`)      |     4 |         6.84 |         14.85 | `dev-env#42` iter 1 (`hac#308`: `4.13–9.28`) |
| Stage 4: local test run after reviewers (`review_local` on `1a6c1ab1`, `31fdc482`)          |     2 |         2.85 |          2.87 | `hac#308` Round 2 iter 2                     |
| Stage 4: resolver turn (incl. push; tool vs model split unlogged)                           |     2 |        15.75 |         27.02 | `hac#308` Round 2 iter 1 (`FIND-CI` blind)   |
| Stage 4: conflict gate + nested `Stage 5 rerun` + ledger (`hac#308` `0.80 m` / `#42`)       |     2 |         0.46 |          0.80 | `hac#308` r1i2 (incl. `0.25 m` Stg5 rerun)   |
| Stage 4: individual review iteration (review pass only; full r2i1+res `34.48 m`)            |     4 |         8.34 |         14.98 | `dev-env#42` iter 1 (`hac#308`: `7.05–9.40`) |
| CI wait (Stage 5 `merged_head_ci` on `3357edd2`)                                            |     1 |         7.97 |          7.97 | `hac#308` Round 1 post-sync                  |
| Stage 5: calibration work + reconciliation + promotion (excl. CI waits)                     |     2 |         2.55 |          2.60 | `dev-env#42` (`hac#308`: `2.50 m`)           |
| CI registration wait (Stage 5 `final_head_ci`: `1 s` `#308`, `18 s` `#42`)                  |     2 |         0.16 |          0.30 | `dev-env#42` (`tmux-focus-events-on`)        |
| CI wait (Stage 5 `final_head_ci`: `65 s` `#308`, `926.88 s` `ef1fbd76` `#42`)               |     2 |         8.27 |         15.45 | `dev-env#42` (serial macOS `862.45 s`)       |
| Stage 5: final-head check & exit                                                            |     2 |         0.10 |          0.12 | `hac#308` (`f727226d`)                       |
| End-of-flow sync check + `origin/main` merge (`04:14:18Z–04:14:26Z`)                        |     1 |         0.13 |          0.13 | `hac#308` Round 2 entry (`1a6c1ab1`)         |
| Pre-merge `Merge origin/main` CI wait (`#290`–`#293` completed; `#294`–`#295` merged early) |     4 |         8.08 |          8.67 | `holon-agentic-coder#292`                    |
| Wait: PR ready (last calibration) $\rightarrow$ maintainer merge (`#290`–`#294`)            |     5 |       338.43 |        482.95 | `holon-agentic-coder#291` (`#41`: `235.0`)   |
| GitHub: PR open $\rightarrow$ merged (`#290`–`#294`)                                        |     5 |       494.13 |        516.15 | `holon-agentic-coder#290` (`#292`: `504.6`)  |

Stage totals across in-window events (`03:54:45Z`–`05:04:00Z`; human/merge wait sums in-window `03:54:45Z`/ready
$\rightarrow$ `mergedAt`/`05:04Z` across `hac#290`–`#296` + `dev-env#41`–`#42` = `5.86 h`, `#290`–`#294` alone =
`3.25 h`):

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | -------: |
| intent    |      0.00 |        0.00 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| plan      |      0.04 |        0.04 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| execute   |      1.24 |        0.08 |              0.00 |                        1.15 |                 0.00 |     0.00 |
| review    |      1.21 |        1.21 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| calibrate |      0.51 |        0.10 |              0.41 |                        0.00 |                 5.86 |     0.00 |

- **Missing timing (`0412`):** `dev-env#42` and `0407` left no `todo/flow-*.log`; pre-flight (credential probe, image
  check, worktree creation), individual git pushes, conflict merges, per-reviewer latencies inside `4.13 / 4.40 / 14.85`
  min ensembles, and Stage 3 / resolver tool-vs-model splits remain unmeasured.

#### 2. Churn Counts (`2026-11-25T03:54:45Z` to `2026-11-25T05:05:00Z`)

- **CI pipeline runs:**
  - Across the **5 cadence merges** (`hac#290`–`#294`, full PR lifetime): `47` tested CI heads (`459` check-runs), of
    which **`43` (`91.5%`) were churn** (`29` bookkeeping, `14` `main`-merge, vs `4` code heads; `#290` `11`, `#291`
    `4`, `#292` `19`, `#293` `8`, `#294` `5` heads).
  - Across **in-window `hac` CI activity** (`03:54:45Z`–`05:05:00Z`): `144` workflow runs across `24` head SHAs (`112`
    success, `23` cancelled, `9` in progress): `7` `main` push heads (`ae2c5b41`..`4c6232cb`, with `daf3fa74` &
    `099025f8` cancelled mid-run on `Test - Unit`/`Test - Stress` by subsequent merges) and `17` PR heads (`#291`–`#295`
    - `12` heads on `#308`). Of the `17` PR heads, **`15` (`88.2%`) were churn** (`7` `main`-merge, `8` bookkeeping, vs
      `2` code-push heads `3595c1f1` & `54321e50` which themselves only edited `executions/E-*.md` after
      `review_local`).
  - Across **`dev-env#42`** (`04:14:12Z`–`04:48:00Z`): `15` workflow runs across `3` heads (`2/3 = 66.7%` bookkeeping
    churn; `2` cancelled on `b1dc27bb` when `ef1fbd76` pushed). **Zero** CI check failures occurred in `hac` or
    `dev-env` during the window; all cancellations were self-inflicted head replacements/merges.
- **Review, Stage 3/5, and Queue churn:**
  - **Queue conflict cascade (`0371`):** after `#290`–`#296` merged (`4c6232cb`), **`12/12` open `hac` PRs**
    (`#297`–`#308`) sit `CONFLICTING`/`DIRTY`; `git merge-tree` confirms all `17` non-merged `flow-*` worktrees conflict
    **solely** on `holon-knowledge/ledger/*.jsonl`.
  - **Nested `Stage 5 rerun` + false consensus withdrawal (`0448`):** `end_of_flow_sync._reenter_review_and_calibrate`
    left stale `calibrate=SUCCESS` + stale `review` in `context`, triggering a `0.25 min` `Stage 5 rerun` inside Stage 4
    (`04:01:58Z`), false `ACT-WITHDRAW` (`04:02:08Z`), a `4`-push CI-cancelling burst (`39 s`), and `12.08 min` of
    double Stage 5 work/CI wait on `hac#308`.
  - **Ledger-only `End-of-flow sync` re-review + frozen checkpoint (`0407`, `0445`):** `hac#308` merged ledger-only
    `origin/main` (`1a6c1ab1`, `04:14:22Z`) and re-entered full Stage 4 (`49.6+ min` still live in Iter 3) while
    `checkpoint.current_stage` stayed stuck at `"completed"`, allowing reviewers to reverse Round 1 approval on
    unchanged code.
  - **Infinite `unchanged_streak` loop + blind `review_local` (`0449`, `0450`):** `hac#308` Round 2 ran `2` macOS host
    `review_local` passes (`2.82 + 2.87 min`, failing `1/7690` unseen in Linux CI) with `output_excerpt` dropped from
    `FIND-CI`, driving `27.02 min` + `4.47 min` doc-only resolver churn (`3595c1f1`, `54321e50`) and target merge
    `bd581a65` that reset raw-`head_sha` `unchanged_streak`, dispatching Iter 3 (`05:01:27Z+`).
  - **Stage 4 quadruple-push bursts (`0443`):** `hac#308` hit `2` quadruple-push bursts (`39 s` at `04:01:29Z`, `30 s`
    at `05:00:49Z`), cancelling `03b6dbe7`, `b95c09b7`, `3595c1f1`, and `bd581a65`.
  - **`dev-env` bookkeeping & serial macOS CI (`0451`):** `dev-env#42` waited `15.45 min` (`926.88 s`) on bookkeeping
    head `ef1fbd76` (`18.68 min` Stage 5 vs `10 min` budget) because `dev-env` lacks `ci_bookkeeping_gate` and runs
    `203` macOS unit tests serially (`862.45 s` vs `2.3 min` Ubuntu).
  - **Stage 3 `SPLIT` admission block (`0446`, `0407`):** `0407` stayed idle an additional `69.25 min` (`142.33 min`
    total). **Container rebuild churn (`0402`):** `5` post-merge 8-image Docker Bake rebuilds ran during live Stage 4.

#### 3. Ranked Suggestions

1. **Extended `0407` & `0445` (critical/high, Flow / End-of-Flow Sync):** Skip full Stage 4 re-entry when
   `end_of_flow_sync` merges zero code diff (`hac#308` Round 2 `49.6+ min` still live; reviewer reversal on unchanged
   code) and clear `checkpoint.current_stage == "completed"` before re-entry.
2. **Issue `holon-agentic-coder#851` (high, Flow / Stage 4 / Stage 5 — new):** Clear stale
   `context.stage_results["calibrate"]` (and supersede prior `review`) in
   `end_of_flow_sync._reenter_review_and_calibrate` so `review_calibration_freshness` cannot run nested Stage 5 inside
   Stage 4 (`hac#308` false `ACT-WITHDRAW`, 4-push cancellation burst, `12.08 min` double Stage 5).
3. **Issue `holon-agentic-coder#1188` (high, Flow / Stage 4 / Convergence — new):** Key `unchanged_streak` in
   `flow/review/loop.py:568-578` on `(reviewer_finding_sigs, PR-own code diff fingerprint)` instead of raw `head_sha`,
   and halt when actionable findings stay `open` with zero code diff (`hac#308` Round 2 `49.6+ min` loop across `3`
   iterations).
4. **Issue `holon-agentic-coder#853` (high, Flow / Stage 4 / `review_local` — new):** Preserve
   `TestMeasurement.output_excerpt` and failing test names in `local_tests.py` / `review_report.py`, and wait briefly
   for `pending > 0` GitHub CI instead of eager host `7,690`-test runs on objected iterations (`hac#308` `2` host runs
   failing `1/7690`, driving `27.02 min` + `4.47 min` blind resolver churn).
5. **Issue `holon-agentic-coder-ref-metadata#83` (high, Pipeline / `dev-env` — new):** Port `ci_bookkeeping_gate` and
   `pytest -n auto --dist worksteal` to `thomashan/dev-env` workflows (`dev-env#42` `15.45 min` `final_head_ci` wait on
   `ef1fbd76`, `18.68 min` Stage 5; `dev-env#41` `d6fb465c` `15.1 min`).
6. **Extended `0443`, `0442`, `0412` (high/normal):** Batch Stage 4 pushes (`hac#308` `2` quadruple-push bursts,
   `dev-env#42` `b1dc27bb` cancelled), avoid double `npx prettier` (`2.50–2.60 min` calibration in `#308`/`#42`), and
   close remaining logging/timing gaps (`dev-env#42`/`0407` unlogged, per-reviewer/tool splits unmeasured). _(Existing
   `0371` critical and `0446` high remain urgent for the `12/12` `CONFLICTING` PR cascade and `142.33 min` `0407`
   block.)_

#### 4. Examined and Found in Order

- **Zero CI failures in window (`hac` & `dev-env`):** All `112` completed `hac` workflow runs and `13` completed
  `dev-env` runs passed; all `25` cancellations (`23` `hac`, `2` `dev-env`) were self-inflicted head
  replacements/merges.
- **Mechanical ledger-only queue cascade confirmed:** `git merge-tree` across all `17` non-merged `hac` `flow-*`
  worktrees against `origin/main` (`4c6232cb`) showed zero non-ledger code conflicts; all conflicts lie in
  `holon-knowledge/ledger/*.jsonl`.
- **`dev-env` end-to-end flow healthy except Stage 5 CI wait:** `dev-env#42` completed Stage 1–3 cleanly in `7.75 min`
  (`04:06:16Z..04:14:01Z`) and passed reviewers in 1 iteration (`14.98 min`), with `15.45 min` of its `41.73 min`
  runtime spent waiting on serial macOS unit CI over a bookkeeping-only commit (`ef1fbd76`).

### 2026-11-25T04:02:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge since `2026-11-25T02:54:00Z` (`holon-agentic-coder` PRs `#285`, `#286`, `#287`, `#288`,
  `#289`; `holon-coherence` last merged `#55` at `2026-11-24T12:44:47Z`, with `#56` open).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#289` (`core-helpers-self-doc`, merged `2026-11-25T03:42:30Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
- **Issues created or extended:**
  - Created: `0445` (end-of-flow sync leaves `checkpoint.current_stage` stuck at `"completed"` with frozen
    `context.logs` during `15.3+ min` Stage 4/5 re-entry on `PR #308`), `0446` (Stage 3 admission checks `SPLIT` parent
    plans against their union touch set before decomposition, blocking `0407` `60.75 min` on
    `apps/sandbox-executor/tests/` and `budgets.py`), `0447` (`Workspace survival` concurrent child runs saturate 4-vCPU
    runners at `364 s` vs `365.5 s` baseline on `PR #308`, needing one shared child run or separate CI jobs).
  - Extended: `0439` (`PR #287` `ba6b525a` edited `7` and `PR #290` `a06586a6`/`0b7f019c` edited `12` out-of-scope files
    on macOS `CI Timing Gate` `FIND-CI` failures, colliding on `9` code/test files in `#290` `a344ce2f` after `#287`
    merged and putting `#287`/`#290` into `0407`'s `blocked_by`), `0443` (`PR #308` hit `3` Stage 4 `9–16 s`
    double/triple-push CI cancellations across `16` cancelled runs and `317 s` wasted `Docker Build`), `0407` (`PR #308`
    ran full re-reviews on `0b986f9b`, `11721091`, and ledger-only `End-of-flow sync` `adaf72a8`; `0407` itself blocked
    `60.75 min` in Stage 3), `0442` (`PR #308` spent `2.60 min` in Stage 5 calibration and hit `2×30 s` `npx prettier`
    timeouts in Stage 2), `0412` (`no-unneeded-full-review` unlogged in `todo/flow-*.log`; wrapper pre-flight
    untimestamped; `End-of-flow sync` unlogged in checkpoint; per-reviewer/tool-vs-model split unmeasured). _(Note:
    `0371`, `0400`, `0405` had concurrent session edits and were left untouched.)_

#### 1. Per-Step Timing Table (`2026-11-25T02:54:00Z` to `2026-11-25T03:54:45Z`)

Measured across `2` active flows (`workspace-survival-job-parallel` `#308` in
`todo/flow-workspace-survival-job-parallel.log` and checkpoint; `no-unneeded-full-review` `0407` checkpoint, halted in
Stage 3) and GitHub PR/CI/commit records (`hac#285`–`#308`, `coh#56`):

| Step                                                                                                   | Count | Median (min) | Longest (min) | Longest in                                  |
| :----------------------------------------------------------------------------------------------------- | ----: | -----------: | ------------: | :------------------------------------------ |
| Pre-flight (credential probe, image check, worktree creation)                                          |     - | not measured |  not measured | wrapper lines untimestamped (`0412`)        |
| Stage 1: intent agent turn                                                                             |     0 |            - |             - | none in window (`0407` at `02:35Z`)         |
| Stage 2: planner agent turn                                                                            |     0 |            - |             - | none in window (`0407` at `02:35Z–02:41Z`)  |
| Stage 3: admission wait / refusal (`0407` blocked `02:54:00Z–03:54:45Z`)                               |     1 |        60.75 |         60.75 | `no-unneeded-full-review` (`73.08 m` total) |
| Stage 3: executor work in window (`#308` `02:54:00Z–03:10:31Z`; `42.09 m` total)                       |     1 |        16.52 |         16.52 | `workspace-survival-job-parallel` (`#308`)  |
| Each push & conflict probe/merge of target                                                             |     - | not measured |  not measured | folded into surrounding stage (`0412`)      |
| Stage 4: empty-diff guard + PR create/edit (`#308` initial + re-entry)                                 |     2 |         0.19 |          0.20 | `workspace-survival-job-parallel` (`#308`)  |
| Stage 4: reviewer ensemble turn (`3` reviewers; per-reviewer unlogged)                                 |     3 |         4.20 |          9.42 | `workspace-survival-job-parallel` iter 2    |
| Stage 4: local test run after reviewers (`review_local` on `adaf72a8`)                                 |     1 |         2.87 |          2.87 | `workspace-survival-job-parallel` re-entry  |
| Stage 4: resolver turn (incl. push)                                                                    |     2 |         3.60 |          5.17 | `workspace-survival-job-parallel` re-entry  |
| Stage 4: conflict gate + ledger commits (`5cb52b05` $\rightarrow$ `b14bd3dd` $\rightarrow$ `24d23329`) |     1 |         0.47 |          0.47 | `workspace-survival-job-parallel` (`#308`)  |
| Stage 4: individual review iteration (completed in window; iter 4 `2.73 m` live)                       |     3 |         7.13 |          9.55 | `workspace-survival-job-parallel` iter 2    |
| Stage 4: full review stage (`16.00 m` initial + `15.28 m` re-entry in progress)                        |     2 |        15.64 |         16.00 | `workspace-survival-job-parallel` (`#308`)  |
| CI wait (Stage 5 `merged_head_ci` on `24d23329`)                                                       |     1 |         8.75 |          8.75 | `workspace-survival-job-parallel` (`#308`)  |
| Stage 5: calibration work + reconciliation + promotion (excl. CI waits)                                |     1 |         2.60 |          2.60 | `workspace-survival-job-parallel` (`#308`)  |
| CI registration + CI wait (Stage 5 `final_head_ci` on `de6441ff`: `18 s` + `49 s`)                     |     1 |         1.13 |          1.13 | `workspace-survival-job-parallel` (`#308`)  |
| Stage 5: final-head check & exit (`03:39:13Z–03:39:19Z`)                                               |     1 |         0.10 |          0.10 | `workspace-survival-job-parallel` (`#308`)  |
| End-of-flow sync check + `origin/main` merge (`03:39:20Z–03:39:28Z`)                                   |     1 |         0.13 |          0.13 | `workspace-survival-job-parallel` (`#308`)  |
| Pre-merge `Merge origin/main` CI wait (`#285`–`#289` merge commit $\rightarrow$ CI)                    |     5 |         6.95 |         10.12 | `holon-agentic-coder#287` (`3b9ad780`)      |
| Wait: PR ready (last calibration) $\rightarrow$ maintainer merge (`#285`–`#289`)                       |     5 |       523.05 |        564.13 | `holon-agentic-coder#285`                   |
| GitHub: PR open $\rightarrow$ merged (`#285`–`#289`)                                                   |     5 |       552.62 |        587.47 | `holon-agentic-coder#285`                   |

Stage totals across in-window events (`02:54:00Z`–`03:54:45Z`; `PR #285`–`#289` pre-merge waits accrued largely before
`02:54Z`; in-window `02:54Z`–`mergedAt` human/merge-queue wait across `#285`–`#289` was `2.70 h`):

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | -------: |
| intent    |      0.00 |        0.00 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| plan      |      0.00 |        0.00 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| execute   |      1.29 |        0.28 |              0.00 |                        1.01 |                 0.00 |     0.00 |
| review    |      0.52 |        0.52 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| calibrate |      0.21 |        0.05 |              0.16 |                        0.00 |                 2.70 |     0.00 |

- **Missing timing (`0412`):** `no-unneeded-full-review` (`0407`) left no `todo/flow-*.log`;
  `flow-workspace-survival-job-parallel.log` wrapper pre-flight lines have no timestamps; `End-of-flow sync` re-entry
  (`03:39:20Z–03:54:45Z+`) is absent from `checkpoint.context.logs` and `checkpoint.stage_results` while running
  (`0445`); per-reviewer latencies and executor tool-vs-model split remain unmeasured.

#### 2. Churn Counts (`2026-11-25T02:54:00Z` to `2026-11-25T03:54:45Z`)

- **CI pipeline runs:**
  - Across the **5 cadence merges** (`hac#285`–`#289`, full PR lifetime): `25` tested CI heads (`275` check-runs), of
    which **`18` (`72.0%`) were churn** (`13` bookkeeping, `5` `main`-merge, `7` code).
  - Across **all CI activity in the window** (`02:54:00Z`–`03:54:45Z`): `20` distinct head SHAs (`128` GitHub Actions
    workflow runs: `108` success, `16` cancelled, `4` in progress at cutoff), comprising `5` `main` push heads (`35`
    runs) and `15` PR heads (`93` runs). Of the `15` PR heads, **`12` (`80.0%`) were churn** (`7` `main`-merge: `#286`
    `59abd6bc`, `#287` `3b9ad780`, `#288` `d3d6f5a8`, `#289` `f2c8b08f`, `#290` `a344ce2f`, `#308` `b14bd3dd` &
    `adaf72a8`; `5` bookkeeping: `#308` `8f533e24`, `5cb52b05`, `24d23329`, `de6441ff`, `a27a4ce4`; vs `3` code heads:
    `#308` `2b840055`, `0b986f9b`, `11721091`).
  - **Zero** CI failures occurred in the window; all `16` cancelled workflow runs were self-inflicted head replacements
    on `PR #308` (`3` double/triple-push ledger cancellations + `2b840055` `Test - Unit` cancelled at `371 s` when
    `0b986f9b` arrived).
- **Review, Stage 3/5, and Queue churn:**
  - **Queue conflict cascade (`0371`):** after `#285`–`#289` merged, **`16` of `19` open `hac` PRs** (`#291`–`#295`,
    `#297`–`#307`) sit `CONFLICTING`/`DIRTY` solely on `holon-knowledge/` files (`non_kb_overlaps_285_289={}` for all
    `17` PRs `#291`–`#307`), while `5` `Merge origin/main` CI runs executed in-window (`6.95 min` median CI).
  - **Out-of-scope `FIND-CI` resolver edits (`0439`):** discovered in `#287` (`ba6b525a`, `7` out-of-scope files) and
    `#290` (`a06586a6`/`0b7f019c`, `12` out-of-scope files) after macOS `CI Timing Gate` failures; when `#287` merged
    (`03:21:48Z`), `#290`'s `a344ce2f` merge (`03:50:30Z`) hit **9 code/test conflicts** (plus 3 ledgers) and both PRs
    blocked `0407`.
  - **Stage 4 double/triple-push cancellations (`0443`):** on `PR #308`, `0b986f9b` $\rightarrow$ `8f533e24` (`+13 s`),
    `5cb52b05` $\rightarrow$ `b14bd3dd` $\rightarrow$ `24d23329` (3 pushes in `20 s`), and `11721091` $\rightarrow$
    `a27a4ce4` (`+16 s`) cancelled `15` workflow runs (`317 s` wasted `Docker Build`) and forced full CI on all `3`
    `chore(review)` heads.
  - **End-of-flow sync & checkpoint bug (`0445`, `0407`):** `PR #308` merged ledger-only `origin/main` (`adaf72a8`,
    `03:39:23Z`), unconditionally re-entered full Stage 4 (`15.3+ min` in window) instead of carrying approval by
    fingerprint, and left `checkpoint.current_stage == "completed"` for `15.3+ min` while live.
  - **Stage 3 admission block on `SPLIT` parent (`0446`):** `0407` (`no-unneeded-full-review`) sat blocked
    **`60.75 min`** (`73.08 min` total) on `apps/sandbox-executor/tests/` and `budgets.py` across `7` in-flight items
    before child 1 could even plan.
  - **`Test - Stress` 4-vCPU saturation (`0447`):** `PR #308`'s concurrent child runs (`~334 s` each vs `~180 s` serial)
    yielded `364 s` (`399 s` workflow) vs `365.5 s` baseline (`R3-F1` left `open`).

#### 3. Ranked Suggestions

1. **Extended `0439` (high, Flow / Stage 4 / Resolver):** Enforce Stage 4 resolver touch-set guards and ignore
   timing-gate `FIND-CI` failures (evidence: `#287` `7` and `#290` `12` out-of-scope files $\rightarrow$ `9` code/test
   conflicts in `#290` `a344ce2f`).
2. **Extended `0443` (high, Flow / Stage 4 / CI Churn):** Batch Stage 4 resolver/conflict-gate and `chore(review)`
   pushes into one push (evidence: `#308` `3` double/triple-push cancellations wasting `317 s` `Docker Build` and
   defeating `ci_bookkeeping_gate` `3` times).
3. **Issue `holon-agentic-coder#848` (high, Flow / End-of-Flow Sync / Checkpoint — new):** Transition
   `checkpoint.current_stage` out of `"completed"` and flush logs before `finish_flow` re-enters Stage 4/5 (`PR #308`
   stuck at `"completed"` for `15.3+ min` while re-entry ran).
4. **Issue `holon-agentic-coder#849` (high, Flow / Stage 3 / Admission — new):** Skip Stage 3 union touch-set admission
   on `DECISION_DECOMPOSED` (`SPLIT`) parent plans so children admit on their own narrow touch sets, and ban bare
   directory prefixes (`apps/sandbox-executor/tests/`) in intent scopes (`0407` blocked `60.75 min` in window).
5. **Extended `0407` & `0442` (critical/high, Stage 4/5):** Documented `#308`'s `0b986f9b`/`11721091` full re-reviews +
   `15.3+ min` ledger-only `End-of-flow sync` re-review (`0407`), plus Stage 5 `2.60 min` calibration and `2×30 s` Stage
   2 `npx prettier` timeouts (`0442`).
6. **Issue `holon-agentic-coder#850` (normal, Pipeline / CI / Stress — new) & Extended `holon-agentic-coder#837`
   (normal, Timing/Logging):** Share one child unit run or split `Workspace survival` into two CI jobs (`#308` `364 s`
   vs `365.5 s` on 4-vCPU runner), and close remaining unlogged/unmeasured gaps (`0412`). _(Plus existing `0371`
   critical for the `16/19` `CONFLICTING/DIRTY` ledger-only queue cascade.)_

#### 4. Examined and Found in Order

- **Timing Gate (`PR #278`):** Zero timing-gate CI failures occurred across all `128` workflow runs (`20` heads) in
  `02:54Z–03:54:45Z`.
- **Bookkeeping Gate (`PR #272`):** On `PR #308`, `5cb52b05` (`03:26:07Z`) and `de6441ff` (`03:38:05Z`, `48.6 s`
  `final_head_ci`) ran only `CodeQL`/`Analyze`, skipping all `Unit`/`Stress`/`Integration`/`Hygiene`/`Docker` runs when
  their parent heads had passing CI.
- **Self-doc merge queue (`PR #285`–`#289`):** All `5` pre-merge `Merge origin/main` CI runs passed `11/11` checks
  cleanly on first run (`6.95 min` median CI).

### 2026-11-25T02:54:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge since `2026-11-25T00:28:00Z` (`holon-agentic-coder` PRs `#278`, `#280`, `#281`, `#283`,
  `#284`; `holon-coherence` last merged `#55` at `2026-11-24T12:44:47Z`, with `#56` open; `dev-env` `#41` open).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#284` (`e2e-self-doc`, merged `2026-11-25T02:47:53Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
- **Issues created or extended:**
  - Created: `0442` (Stage 5 calibration invokes `npx --yes prettier` twice per run, consuming `~140 s` of `155 s` Stage
    5 work vs `64 ms` with direct local `prettier`), `0443` (Stage 4 pushes `chore(review): record review ledger rows`
    `9–12 s` after resolver/conflict-gate pushes, causing `5/5` cancelled CI heads and defeating `ci_bookkeeping_gate`),
    `0444` (Stage 5 `calibrate_sync._fetch_execution_branch` lacks transient retry on `Permission denied (publickey)`
    errors, halting `touch-set-self-doc`).
  - Extended: `0408` (`PR #306` `2c31f500` failed `Test - Hygiene` solely on engine-generated
    `executions/E-1795571328-ANA-G4N.md`, the window's only CI failure), `0433` (`9/9` new flows launched
    `00:28Z–02:25Z` halted on `gh pr diff 283` HTTP 406; `workspace-survival` idled `181.5 min`), `0422` (`11/13` active
    checkpoints ran with `allow_overlap=True`), `0407` (`PR #300` full `6.0 min` re-review after `main` merge +
    `PR #306` full `7.6 min` re-review after `E-*.md` Prettier fix), `0403` (verified `22` bookkeeping heads dropped
    `Unit`/`Stress` to `9–23 s` and `final_head_ci` to `0.82 min` median, while `9–12 s` double pushes negated skipping
    on `5` heads), `0412` (`12/14` flows unlogged in `todo/flow-*.log`, wrapper pre-flight untimestamped,
    `calibrate.end_time` vs `elapsed_seconds` divergence).

#### 1. Per-Step Timing Table (`2026-11-25T00:28:00Z` to `2026-11-25T02:54:07Z`)

Measured across `13` active checkpoints (`split-cli-init-modules`, `touch-set-self-doc`, `in-flight-pr-files-fallback`,
`decomposition-rule-self-doc`, `preflight-self-doc`, `review-report-self-doc`, `agent-defaults-self-doc`,
`github-ci-self-doc`, `git-refs-self-doc`, `github-pr-merge-self-doc`, `github-misc-self-doc`,
`workspace-survival-job-parallel`, `no-unneeded-full-review`), `2` `todo/flow-*.log` files with post-`00:28Z` entries
(`flow-timing-gate-judges-test-time.log`, `flow-workspace-survival-job-parallel.log`), and GitHub PR/CI/commit records
(`hac#278`, `#280`, `#281`, `#283`, `#284`, `#285`–`#307`, `coh#56`, `dev-env#41`):

| Step                                                                     | Count | Median (min) | Longest (min) | Longest in                                  |
| :----------------------------------------------------------------------- | ----: | -----------: | ------------: | :------------------------------------------ |
| Pre-flight (credential probe, image check, worktree creation)            |     - | not measured |  not measured | wrapper lines untimestamped (`0412`)        |
| Stage 1: intent agent turn (`context.logs`)                              |     9 |         0.25 |          0.32 | `no-unneeded-full-review`                   |
| Stage 2: planner agent turn (`context.logs`)                             |    10 |         3.53 |          5.62 | `no-unneeded-full-review`                   |
| Stage 3: admission check (`context.logs`)                                |    19 |         0.60 |          1.13 | `review-report-self-doc`                    |
| Stage 3: refusal $\rightarrow$ resume wait (`9` 406 + `1` `#283` wait)   |    10 |         0.86 |        181.48 | `workspace-survival-job-parallel`           |
| Stage 3: executor agent turn (tool vs model split unlogged)              |     9 |         5.85 |          6.68 | `review-report-self-doc`                    |
| Stage 3: re-plan after touch-set breach                                  |     0 |            - |             - | none in window (`split-cli-init` pre-00:28) |
| Each push & conflict probe/merge of target                               |     - | not measured |  not measured | folded into surrounding stage (`0412`)      |
| Stage 4: empty-diff guard + PR create (`context.logs`)                   |     9 |         0.17 |          0.20 | `agent-defaults-self-doc`                   |
| Stage 4: reviewer ensemble turn (`3` reviewers; per-reviewer unlogged)   |    14 |         7.03 |          7.92 | `review-report-self-doc`                    |
| Stage 4: resolver turn (incl. push)                                      |     2 |         3.19 |          4.23 | `github-pr-merge-self-doc` (`#306`)         |
| Stage 4: ledger commit (`Consensus approval` $\rightarrow$ `Committed`)  |    11 |         0.12 |          0.13 | `agent-defaults-self-doc`                   |
| Stage 4: individual review iteration                                     |    14 |         7.14 |          8.03 | `review-report-self-doc`                    |
| Stage 4: full review stage (`10` in-win + `#296` spanning `00:28Z`)      |    11 |         7.65 |         47.58 | `split-cli-init-modules` (`#296`)           |
| CI registration wait (Stage 5 `final_head_ci`)                           |    16 |         0.28 |          0.30 | `decomposition-rule-self-doc` (`#300`)      |
| CI wait (Stage 5 `merged_head_ci`)                                       |     3 |         7.92 |          7.97 | `touch-set-self-doc` (`#298`)               |
| CI wait (Stage 5 `final_head_ci` after calibration push)                 |    13 |         0.82 |          1.81 | `split-cli-init-modules` (`#296`)           |
| Stage 5: calibration work + reconciliation + promotion (excl. CI waits)  |    13 |         2.58 |          2.65 | `timing-gate-judges-test-time` (`#278`)     |
| Stage 5: final-head check after CI settled                               |    13 |         0.10 |          0.17 | `timing-gate-judges-test-time` (`#278`)     |
| Idle: interrupted / failed Stage 4/5 $\rightarrow$ resume                |     2 |         1.37 |          1.37 | `decomposition-rule-self-doc` (`#300`)      |
| Wait: PR ready (last calibration) $\rightarrow$ maintainer merge (5 PRs) |     5 |       588.38 |        632.45 | `holon-agentic-coder#281`                   |
| GitHub: PR open $\rightarrow$ merged (`#278,#280,#281,#283,#284`)        |     5 |       638.73 |        648.33 | `holon-agentic-coder#281`                   |

Stage totals across in-window events (`00:28:00Z`–`02:54:07Z`; `no-unneeded-full-review` also stayed halted `12.45 min`
on real overlap at cutoff; `split-cli-init-modules` carried `0.66 h` pre-`00:28Z` Stage 4 work):

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | -------: |
| intent    |      0.04 |        0.04 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| plan      |      0.63 |        0.63 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| execute   |      4.24 |        1.09 |              0.00 |                        3.02 |                 0.00 |     0.13 |
| review    |      1.73 |        1.71 |              0.00 |                        0.00 |                 0.00 |     0.02 |
| calibrate |      1.25 |        0.58 |              0.64 |                        0.00 |                38.88 |     0.02 |

- **Missing timing (`12/14` active flows unlogged in `todo/flow-*.log`):** only `flow-timing-gate-judges-test-time.log`
  and `flow-workspace-survival-job-parallel.log` contain post-`00:28Z` entries; wrapper pre-flight lines in the latter
  have no timestamps; `calibrate.end_time` precedes `publish_calibration` and `final_head_ci` wait (`0412`).
- **Stage 5 Prettier overhead (`~140 s` per flow):** profiling `flow-agent-defaults-self-doc` showed Python/git
  calibration + self-check + promotion takes `9.36 s`, while `_converge_report`'s two `npx --yes prettier` calls take
  `~140 s` (direct cached `prettier --check`: `0.064 s`; `0442`).

#### 2. Churn Counts (`2026-11-25T00:28:00Z` to `2026-11-25T02:54:07Z`)

- **CI pipeline runs:**
  - Across the **5 cadence merges** (`hac#278, #280, #281, #283, #284`, full PR lifetime): `35` CI heads (`210` workflow
    runs), of which **`23` (`65.7%`) were churn** (`15` bookkeeping, `8` `main`-merge, `12` code), with `5` failed heads
    and `8` cancelled heads (`#278`: 1, `#280`: 1, `#281`: 1, `#283`: 5).
  - Across **all CI heads in the window** (`17` `hac` PRs, `00:28Z–02:54Z`): `46` CI heads (`276` workflow runs), of
    which **`36` (`78.3%`) were churn** (`28` bookkeeping, `8` `main`-merge, `10` code), with `1` failed head (`PR #306`
    `2c31f500` `Test - Hygiene`) and **`5` cancelled heads** (`#296` twice, `#305` once, `#306` twice).
- **Review & Stage 3/5 churn:**
  - **HTTP 406 storm on `PR #283` (`0433`, `0422`):** `9/9` new flows launched `00:28Z–02:25Z` failed Stage 3 admission
    on `gh pr diff 283` (`>300 files`), forcing `9` manual `--allow-overlap` resumes (`11/13` active checkpoints carried
    `allow_overlap=True`), while `workspace-survival-job-parallel` idled `181.5 min` waiting for `#283` to merge.
  - **Stage 4 `9–12 s` double-push cancellations (`0443`):** every Stage 4 resolver or conflict-gate push (`b646d346`,
    `59d41deb`, `4ea64923`, `1a49bac5`, `4ba9ecf7`) was cancelled `8–51 s` later by
    `chore(review): record review ledger rows`, wasting `Docker Build` runs (`96–126 s`) and forcing full `6–9 min` CI
    on the ledger commit.
  - **Unnecessary full re-reviews (`0407`, `0408`):** `PR #300` re-reviewed `6.0 min` after a `DIRTY` ledger conflict
    with `#280`; `PR #306` failed `Test - Hygiene` on engine-generated `executions/E-1795571328-ANA-G4N.md` after 3/3
    `APPROVED` (`0/0/0`), costing a `4.2 min` resolver pass + `7.6 min` re-review.
  - **Transient Stage 5 SSH fetch halt (`0444`):** `touch-set-self-doc` failed Stage 5 at `00:30:27Z` on
    `Permission denied (publickey)` without retry (`1.37 min` stop/resume), then collided with `#278`'s merge
    (`7.97 min` `merged_head_ci` wait).
  - **Cross-PR `KB-failure-*.json` promotion sprawl (`0371`):** `6` feature PRs independently promoted `40` shared
    `holon-knowledge/kb/failure_modes/KB-failure-*.json` files into their PR diffs (`#296`: 21, `#305`: 7, `#297`: 4,
    `#300`: 3, `#292`: 3, `#306`: 2).
  - **Open PR backlog & merge-wait amplification:** `25` PRs (`hac#285`–`#307`, `coh#56`, `dev-env#41`) await human
    merge (`588.4 min` median wait on the 5 merged PRs; `8` `main`-merge CI heads triggered in window).

#### 3. Ranked Suggestions

1. **Issue `holon-agentic-coder#1185` (high, Flow / Stage 5 / Calibration — new):** Resolve local/cached `prettier`
   directly in `calibration.py:_converge_report` before falling back to `npx --yes prettier` (cuts Stage 5 calibration
   work from `~2.58 min` / `155 s` to `~0.2 min` / `10–12 s`, saving `~2.3 min` per flow / `~30 min` across `13` runs in
   this window).
2. **Issue `holon-agentic-coder#1186` (high, Flow / Stage 4 / CI Churn — new):** Eliminate the `9–12 s` double push
   between Stage 4 resolver/conflict-gate pushes and `chore(review): record review ledger rows` (`loop.py:329,857`,
   `ledger_commit.py:135-155`), stopping self-inflicted CI cancellations (`5/5` cancelled heads in window) and restoring
   `ci_bookkeeping_gate` savings on post-resolver/post-merge ledger rows.
3. **Extended `0408` & `0407` (high/critical, Pipeline / Stage 4):** Recorded `PR #306`'s `Test - Hygiene` failure on
   engine-generated `executions/E-1795571328-ANA-G4N.md` (`0408`) and avoidable full re-reviews on `#300` (`6.0 min`)
   and `#306` (`7.6 min`) (`0407`).
4. **Extended `0433` & `0422` (high, Flow / Stage 3):** Recorded `9/9` new flows hitting `gh pr diff 283` HTTP 406,
   `181.5 min` wait on `workspace-survival`, and `11/13` flows running with `allow_overlap=True` (noting `PR #299`
   awaits merge).
5. **Issue `holon-agentic-coder#1187` (normal, Flow / Stage 5 — new):** Add bounded transient retry to
   `calibrate_sync._fetch_execution_branch` (`touch-set-self-doc` `00:30:27Z` `Permission denied (publickey)` halt).
6. **Extended `0403` & `0412` (high/normal, CI / Timing):** Recorded `ci_bookkeeping_gate` `9–23 s` skips across `22`
   clean bookkeeping heads (`0.82 min` median `final_head_ci`), `12/14` unlogged flows in `todo/flow-*.log`, and
   `calibrate.end_time` divergence (`0412`). Also documented `KB-failure-*.json` promotion sprawl (`40` files across `6`
   PRs) against `0371` (left untouched due to concurrent session edits).

#### 4. Examined and Found in Order

- **Timing Gate (`PR #278`, Issue `holon-agentic-coder#832`/`holon-agentic-coder#1175`):** Merged `00:33:04Z`; **zero**
  timing-gate failures occurred across all `46` CI heads (`276` workflow runs) in `00:28Z–02:54Z`.
- **Bookkeeping Gate (`PR #272`, Issue `holon-agentic-coder#831`):** `22` uncancelled post-Stage-3 bookkeeping heads
  skipped `Unit`/`Stress`/`Integration`/`Docker`/`Make` in `9–23 s`, holding Stage 5 `final_head_ci` waits to `48–65 s`
  (`0.82 min` median vs `7.92 min` on `merged_head_ci`).
- **Self-doc slice quality (`Issue holon-agentic-coder#813`):** `9` of `11` Stage 4 runs in the window (`#298`–`#304`,
  `#307`) passed 3-reviewer consensus on **iteration 1 with `0/0/0` findings** (`7.0–8.4 min` Stage 4), and `#305`
  resolved its sole nit in `2.2 min`.

### 2026-11-25T00:28:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge since `2026-11-24T12:59:00Z` (`holon-agentic-coder` PRs `#282`, `#272`, `#275`, `#276`,
  `#277`; plus decomposed child PR `#279` merged into `#283`'s plan branch; `holon-coherence` last merged `#55` at
  `12:44:47Z`, with `#56` open).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#277` (`ci-wait-fast-poll-and-early-fail`, merged `2026-11-25T00:18:17Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
- **Issues created or extended:**
  - Created: `0438` (Stage 5 `counted_target_only_file` false positive on PR `#283` after merge commit `221f9d73`
    adapted `test_replan_request.py`), `0439` (Stage 4 resolver has no scope guard and edits unrelated files on
    timing-gate `FIND-CI` failures), `0440` (harness `.git/hooks/pre-commit` runs Prettier across unstaged working-tree
    `.md` files), `0441` (Stage 5 `final_head_ci` reports `unknown` on bookkeeping-gated / transient-probe heads).
  - Extended: `0433` (HTTP 406 recurred on `infra-helpers-self-doc` and `workspace-survival-job-parallel`;
    cross-referenced companion `0437`), `0412` (`19/24` flows unlogged, `split-cli-init-modules` missing `review`
    start/end, `+11:00` mixed into `Z` log timestamps, `calibrate.elapsed_seconds` vs `start_time..end_time`), `0407`
    (timing-gate `FIND-CI` re-reviews on `#276`/`#290`/`#292`, 3 approvals on `#292`, merge withdrawal on `#283`),
    `0408` (`PR #296` failed `Test - Hygiene` on engine-generated `executions/E-1795563737-ANA-G4N.md` and
    `Lint with Ruff`; `PR #289` failed hygiene), `0422` (`14/23` `hac` flows ran with `allow_overlap=True`).

#### 1. Per-Step Timing Table (`2026-11-24T12:59:00Z` to `2026-11-25T00:19:32Z`)

Measured across `24` active checkpoints (`23` `holon-agentic-coder` + `1` `holon-coherence`), `5` `todo/flow-*.log`
files with post-`12:59Z` entries (`ci-skip-bookkeeping-only-pushes`, `launcher-proxy-self-doc`,
`timing-gate-judges-test-time`, `unit-suite-slowest-tests-speedup`, `workspace-survival-job-parallel`), and GitHub
PR/CI/commit records (`hac#272`, `#275`–`#297`, `coh#55`–`#56`):

| Step                                                                   | Count | Median (min) | Longest (min) | Longest in                                   |
| :--------------------------------------------------------------------- | ----: | -----------: | ------------: | :------------------------------------------- |
| Pre-flight (credential probe, image check, worktree creation)          |     - | not measured |  not measured | missing wrapper timestamps (`0412`)          |
| Stage 1: intent agent turn (checkpoint)                                |    20 |          0.3 |           1.7 | `entrypoint-exec-self-doc`                   |
| Stage 2: planner agent turn (checkpoint)                               |    22 |          3.8 |          22.9 | `timing-gate-judges-test-time`               |
| Stage 3: admission check (`todo/flow-*.log` only; 22 unlogged)         |     1 |          0.1 |           0.1 | `timing-gate-judges-test-time`               |
| Stage 3: overlap wait / admission refusal (14/23 used `allow_overlap`) |     - | not measured |  not measured | 2 immediate HTTP 406 halts (`0433`, `0437`)  |
| Stage 3: executor agent turn (checkpoint, incl. local tests)           |    23 |          7.9 |          34.6 | `timing-gate-judges-test-time`               |
| Stage 3: re-plan after touch-set / entropy breach (2 flows)            |     - | not measured |  not measured | `split-cli-init-modules`, `end-of-flow-sync` |
| Each push & conflict probe/merge of target                             |     - | not measured |  not measured | folded into surrounding stage (`0412`)       |
| Stage 4: empty-diff guard + PR create/edit                             |     - | not measured |  not measured | not split in checkpoints (`0412`)            |
| Stage 4: reviewer ensemble turn (3 reviewers; per-reviewer unlogged)   |    10 |         24.5 |          56.9 | `unit-suite-slowest-tests-speedup` (`#275`)  |
| Stage 4: resolver turn (incl. push; 1 aborted `-6` pass ran 227.1m)    |     3 |          9.4 |          33.4 | `timing-gate-judges-test-time` (`#278`)      |
| Stage 4: ledger commit                                                 |     - | not measured |  not measured | not logged individually (`0412`)             |
| Stage 4: individual review iteration (log)                             |    12 |         26.6 |          56.9 | `unit-suite-slowest-tests-speedup` (`#275`)  |
| Stage 4: full review stage (checkpoint, all iters + CI/local tests)    |    19 |         17.0 |         122.9 | `timing-gate-judges-test-time` (`#278`)      |
| CI registration wait (`todo/flow-*.log`)                               |     8 |          0.3 |           3.0 | `unit-suite-slowest-tests-speedup` (budget)  |
| CI wait (Stage 5 `final_head_ci.ci_wait` in checkpoints)               |    16 |         11.9 |          30.0 | `timing-gate-judges-test-time` (budget)      |
| CI wait (`todo/flow-*.log`)                                            |     5 |          7.9 |          18.0 | `ci-skip-bookkeeping-only-pushes` (`#272`)   |
| Stage 5: calibration work + promotion + reconciliation (excl. CI)      |    19 |          0.3 |           2.6 | `config-env-self-doc` (+4 self-doc flows)    |
| Stage 5: final-head check after CI settled                             |     - | not measured |  not measured | folded into Stage 5 (`0412`)                 |
| Wait: PR ready (`last_calib`) $\rightarrow$ maintainer merge           |     6 |        132.5 |         615.0 | `holon-agentic-coder#277`                    |
| Idle: interrupted / stopped run $\rightarrow$ resume (`flow-*.log`)    |     7 |         21.7 |         393.4 | `ci-skip-bookkeeping-only-pushes` (`#272`)   |
| GitHub: PR open $\rightarrow$ merged (`#272,#275,#276,#277,#282,#279`) |     6 |        621.3 |         658.4 | `holon-agentic-coder#277`                    |

Stage totals across the `24` active checkpoints in the window (Stage 5 split into working vs `final_head_ci` wait;
inter-stage gaps/idle across unlogged flows `not measured`):

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle in logs (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | ---------------: |
| intent    |      0.13 |        0.13 |              0.00 |                        0.00 |                 0.00 |                - |
| plan      |      1.71 |        1.71 |              0.00 |                        0.00 |                 0.00 |                - |
| execute   |      3.34 |        3.34 |              0.00 |                not measured |                 0.00 |                - |
| review    |     10.44 |       10.44 |  incl. in working |                        0.00 |                 0.00 |             3.07 |
| calibrate |      3.37 |        0.28 |              3.09 |                        0.00 |                22.61 |             6.92 |

- **Missing timing (`19/24` active flows unlogged in `todo/flow-*.log`):** only `5` flows wrote post-`12:59Z` entries to
  `todo/flow-*.log`; `split-cli-init-modules` recorded `review: status=failed start=None end=None elapsed=1.161`;
  `todo/flow-unit-suite-slowest-tests-speedup.log` mixed `+11:00` container timestamps inside `[...Z]` lines (`0412`).
- **Bookkeeping-gate before/after (`PR #272` merged `21:10:12Z`):** Stage 5 `ci_wait` dropped from `11.9–30.0 min`
  before `21:10Z` to `0.3–1.9 min` (`16–112 s`) after `21:10Z`, and bookkeeping-only `Test - Unit` workflow runs dropped
  to `18–25 s`.

#### 2. Churn Counts (`2026-11-24T12:59:00Z` to `2026-11-25T00:19:32Z`)

- **CI pipeline runs:**
  - Across the **5 cadence merges** (`hac#282`, `#272`, `#275`, `#276`, `#277`): `47` CI heads in the window, of which
    **37 (79%) were churn** (`30` bookkeeping-only, `7` `main`-merge), with `6` failed heads (`3` `Workspace survival`,
    `2` `unit (macos-latest)` timing gate on `#276` bookkeeping commits, `1` `build` on `#282`).
  - Across **all 24 `hac` PRs + `coh#56` in the window**: `136` `hac` CI heads (`26` code, `20` `main`-merge, `90`
    bookkeeping) + `16` reruns = `152` `hac` runs, of which **126 (83%) were churn**, with `26` failed heads (`20` on
    bookkeeping/merge heads, `6` on code heads) and `1` failure on `coh#56` (`4` heads: `1` code, `3` bookkeeping).
- **Review & Stage 3/5 churn:**
  - `PR #276` (`launcher-proxy-self-doc`): 6 review iterations; `unit (macos-latest)` timing-gate failures on
    bookkeeping heads (`c1f20b9e`, `f5baea47`) triggered `FIND-CI-002` / `FIND-CI-004` and pushed resolver edits into 8
    out-of-scope files (`cli/__init__.py`, `config_env_report.py`, `scripts/pre_commit_check.py`, and 5 test files),
    causing `PR #296` (`split-cli-init-modules`) to collide in `cli/__init__.py` (`23:47:23Z`).
  - `PR #292` (`config-env-self-doc`): 7 review iterations (3 separate 3/3 approvals) across 30 commits (20 bookkeeping,
    4 `main`-merges) and out-of-scope resolver edits in `redaction.py`/`test_redaction.py`.
  - `PR #290` (`knowledge-self-doc`): 4 review iterations driven by `unit (macos-latest)` timing-gate `FIND-CI-002` /
    `FIND-CI-003` on bookkeeping heads (`9b4d2bd4`, `b15549be`), then `final_head_ci: unknown`.
  - `PR #283` (`resolve-conflicts-in-flow`): `221f9d73` merge adaptation caused consensus withdrawal (`e1e7150`) and a
    false-positive Stage 5 `counted_target_only_file` halt (`23:36:28Z`); PR #283's >300-file / >20k-line diff also
    blocked Stage 3 admission on `infra-helpers-self-doc` (`19:32:54Z`) and `workspace-survival-job-parallel`
    (`23:26:48Z`).
  - `PR #275` (`unit-suite-slowest-tests-speedup`): 9 review iterations total; hit `227.1 min` `-6` resolver abort +
    `94.0 min` idle on `monthly spend limit` (`0434`).
  - `PR #272` (`ci-skip-bookkeeping-only-pushes`): `393.4 min` idle before `calibrate` failed at `21:10:18Z` (`6 s`
    after PR #272 merged and deleted the remote branch, `0420`).

#### 3. Ranked Suggestions

1. **Issue `holon-agentic-coder#846` (high, Flow / Architecture / Stage 4 — new):** Enforce a touch-set / scope boundary
   on Stage 4 resolver commits and filter out `CI Timing Gate` failures from `FIND-CI` resolver dispatch (prevents
   cross-PR collisions like `PR #276` $\rightarrow$ `PR #296`, silent test-budget weakening, and `9.4–33.4 min` wasted
   resolver turns + `26.6 min` re-reviews).
2. **Issue `holon-agentic-coder#1184` (high, Flow / Stage 5 — new):** Fix `target_only_paths` in
   `calibration_self_check.py` to stop using `git log --no-merges` so conflict-merge adaptations of `main`-added files
   (e.g. `PR #283` `221f9d73` on `test_replan_request.py`) do not trigger false-positive `counted_target_only_file`
   Stage 5 failures.
3. **Issue `holon-agentic-coder-ref-metadata#197` (high, Harness — new):** Scope `.git/hooks/pre-commit` Prettier checks
   to staged Markdown files only so concurrent sessions with unstaged `.md` edits do not block `git commit --only` in
   other sessions.
4. **Extended `0433` (high, Flow / Stage 3):** Added `infra-helpers-self-doc` (`19:32:54Z`) and
   `workspace-survival-job-parallel` (`23:26:48Z`) HTTP 406 Stage 3 admission halts on PR `#283` and cross-referenced
   companion `0437`.
5. **Extended `0407` & `0408` (critical/high, Flow / Pipeline):** Recorded timing-gate `FIND-CI` re-review churn on
   `#276`/`#290`/`#292` and merge withdrawal on `#283` in `0407`, plus engine-generated
   `executions/E-1795563737-ANA-G4N.md` Prettier hygiene failures on `PR #296` and `#289` in `0408`.
6. **Issue `holon-agentic-coder#847` (normal, Flow / Stage 5 — new):** Fix `ci_final_head.py` so transient
   non-`github_cli` poll hiccups retry within budget and bookkeeping-gated final heads classify cleanly instead of
   reporting `unknown` (`PR #290`, `PR #293`).
7. **Extended `0412` & `0422` (high/normal, Flow / Harness):** Recorded `19/24` unlogged flows, missing `review` failure
   timestamps (`PR #296`), mixed `+11:00`/`Z` log timestamps, `calibrate` elapsed mismatch in `0412`, and `14/23`
   `allow_overlap=True` flows in `0422`.

#### 4. Examined and Found in Order

- **PR #272 (`ci_bookkeeping_gate`, Issue `holon-agentic-coder#831`):** Once merged at `21:10:12Z`, bookkeeping-only
  `Test - Unit` runs dropped to `18–25 s` and Stage 5 `final_head_ci` waits dropped from `11.9–30.0 min` to
  `0.3–1.9 min` on clean flows (`git-flow-self-doc`, `local-llm-self-doc`, `claude-auth-self-doc`,
  `config-env-self-doc`).
- **PR #277 (`ci_wait` fast-poll & early-fail, Issue `holon-agentic-coder#1170`):** Merged cleanly at `00:18:17Z`,
  capping CI wait polling at `15 s` instead of `120 s` backoff.
- **Self-doc slice flows (`PR #280`, `#281`, `#282`, `#284`–`#288`, `#291`, `#294`, `#295`):** `11` slice PRs passed
  Stage 4 consensus in `1–2` iterations with `7.6–17.0 min` review stages when not hit by timing-gate `FIND-CI` or
  `main`-merge churn.

### 2026-11-24T12:59:00Z — Fifth-Merge Audit (Antigravity verification pass)

- **Trigger:** fifth merge since `2026-11-24T11:05:00Z` (`holon-coherence#53`, `holon-agentic-coder#269`,
  `holon-agentic-coder#270`, `holon-coherence#54`, `holon-coherence#55`; plus `holon-agentic-coder#274` merged at
  `12:45:46Z`, right at audit launch `12:47:33Z`). Complements the concurrent `12:58:00Z` pass (`0422`–`0425`).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#274` (`preflight-retry`, merged `2026-11-24T12:45:46Z`; `#270` at `11:31:45Z` was the 5th
    merge in the `11:05Z–12:45Z` cadence)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
- **Issues created or extended:**
  - Created: `holon-agentic-coder-ref-metadata#194` (slug truncation, `flow_progress` attribution & subagent intent
    rewrites), `holon-agentic-coder#1178` (`gh` stderr hints corrupting `pr_url` in posted consensus reviews), `0428`
    (2-dot vs 3-dot PR-own diff in `ci_final_head` & overlap inspection), `holon-agentic-coder-ref-metadata#195` (the
    retired task-file directory header ID & title uniqueness check in `pre_commit_check.py`).
  - Extended: `0404` (`hac#273` `unit (macos-latest)` `634 s > 600 s` ceiling failure at `12:17:52Z`), `0414` (`hac#273`
    `21.3 min` Stage 3 discarded at `11:07:42Z` over 18 out-of-set files).

#### 1. Per-Step Timing Table (`2026-11-24T11:05:00Z` to `12:47:33Z`)

Measured across `todo/flow-*.log` (`ci-skip-bookkeeping-only-pushes`, `ledger-temp-worktree-cleanup`,
`unit-suite-slowest-tests-speedup`), worktree checkpoints (`0376` child 4 `route-stage-4-and-stage-5`, `0399`, `0265`),
and GitHub PR/CI/commit timestamps (`coh#53`, `coh#54`, `coh#55`, `hac#269`, `hac#270`, `hac#274`):

| Step                                                                 | Count | Median (min) | Longest (min) | Longest in                          |
| :------------------------------------------------------------------- | ----: | -----------: | ------------: | :---------------------------------- |
| Pre-flight (credential probe, image check, worktree creation)        |     - | not measured |  not measured | missing wrapper timestamps (`0412`) |
| Stage 1: intent agent turn (logged/checkpoint)                       |     4 |          0.1 |           0.2 | `split-cli-init-modules` (`0265`)   |
| Stage 2: planner agent turn (logged/checkpoint)                      |     3 |          4.6 |           5.3 | `split-cli-init-modules` (`0265`)   |
| Stage 3: admission check (admitted / refused)                        |     4 |          0.0 |           0.1 | `route-stage-4-and-stage-5` (`273`) |
| Wait: stage 3 overlap refusal -> retry / still waiting               |     2 |         40.8 |          65.3 | `ci-wait-fast-poll-and-early-fail`  |
| Stage 3: executor agent turn (incl. tests)                           |     3 |         24.9 |         125.3 | `unit-suite-slowest-tests-speedup`  |
| Stage 3: re-plan after touch-set breach                              |     1 |          4.7 |           4.7 | `route-stage-4-and-stage-5` (`273`) |
| Each push & conflict probe/merge of target                           |     - | not measured |  not measured | folded into turns (`0412`)          |
| Stage 4: empty-diff guard + PR create/edit                           |     5 |          0.1 |           0.1 | `route-stage-4-and-stage-5` (`273`) |
| Stage 4: reviewer ensemble turn (3 reviewers; per-reviewer unlogged) |     7 |         25.5 |          27.9 | `ci-skip-bookkeeping-only-pushes`   |
| Stage 4: resolver turn (incl. push)                                  |     5 |         14.0 |          18.8 | `route-stage-4-and-stage-5` (`273`) |
| Stage 4: ledger commit                                               |    11 |          0.0 |           4.1 | `ci-skip-bookkeeping-only-pushes`   |
| Stage 4: review iteration (reviewers + CI/local tests)               |     9 |         13.2 |          27.9 | `ci-skip-bookkeeping-only-pushes`   |
| CI registration wait                                                 |     3 |          0.0 |           0.3 | `ledger-temp-worktree-cleanup`      |
| CI wait (tracked checks to settled)                                  |     1 |          9.9 |           9.9 | `ledger-temp-worktree-cleanup`      |
| Stage 5: calibration work + promotion + reconciliation               |     2 |          0.3 |           0.3 | `ledger-temp-worktree-cleanup`      |
| Stage 5: final-head check after CI settled                           |     1 |          0.0 |           0.0 | `ledger-temp-worktree-cleanup`      |
| Wait: PR ready (CI green + calibrated) -> maintainer merge           |     6 |         10.9 |          25.2 | `holon-coherence#55`                |
| Idle: interrupted / review halt -> resume                            |     4 |          0.7 |           2.5 | `ledger-temp-worktree-cleanup`      |
| GitHub: PR open -> merged (5 cadence merges + `hac#274`)             |     6 |         50.9 |         357.4 | `holon-agentic-coder#269`           |

- **Missing timing (5/9 PRs unlogged in `todo/flow-*.log`):** `coh#53`, `coh#54`, `coh#55`, `hac#269`, and `hac#274`
  left no `todo/flow-*.log`; `0376` child 4, `0399`, and `0265` recorded logs only inside checkpoints (`0412`, `0423`).

#### 2. Churn Counts (`11:05:00Z` to `12:47:33Z`)

- **CI pipeline runs:**
  - Across the **5 cadence merges** (`coh#53`, `coh#54`, `coh#55`, `hac#269`, `hac#270`): `35` pipeline heads + `2` job
    re-runs = `37` runs total, of which **25 (68%) were churn** (`18` bookkeeping-only, `5` `main`-merge, `2` re-runs),
    and `5` failed (`hac#270` timing gate at `11:36:14Z`; `hac#269` `Workspace survival` `609 s > 600 s`).
  - Across **all 9 PRs in the window** (adding `hac#274`, `#272`, `#273`, `#275`): `49` heads + `2` re-runs = `51` runs,
    of which **31 (61%) were churn** (`23` bookkeeping-only, `6` `main`-merge, `2` re-runs), with `7` failures (all
    timing-gate ceilings: `hac#273` `unit (macos-latest)` `634 s > 600 s` at `12:17:52Z`).
- **Review & Stage 3 churn:**
  - `hac#272` (`0403`): iter 3 spent `25.6 min` on a `main`-merged head, hit 2 `APPROVED` + 1 documentation nit
    (`0/0/1`), and started full iter 4 (`12:47:53Z`); halted on `DIRTY` at `12:13:51Z`.
  - `hac#273` (`0376` child 4): Stage 3 lost `21.3 min` at `11:07:42Z` on 18 out-of-set files + `4.7 min` re-plan.
  - `hac#270` (`0387`): `9.9 min` Stage 5 calibration CI wait (`10.7 min / 10 min`) pushed past `main` merge, triggered
    a second Stage 5 CI wait (`8.1 min`), hit the `360 s > 344 s` timing gate (`0419`), withdrew consensus
    (`11:37:55Z`), and failed Stage 4 after PR #270 had already merged (`0420`).

#### 3. Ranked Suggestions (new issues `holon-agentic-coder-ref-metadata#194`–`holon-agentic-coder-ref-metadata#195` + extended `holon-agentic-coder#832`, `holon-agentic-coder#839`)

1. **Issue `holon-agentic-coder-ref-metadata#194` (high, Harness):** Fix `run_holon_flow.py` uncommitted
   slug-truncation/hardcoded `holon-coherence#249` patch, fix `flow_progress` truncated-slug attribution (`coh#55`
   showed `Issue # = —`), and forbid `flash_lite` subagents from rewriting `todo/intent-*.json` (`0393` overwritten,
   stale worktree left behind).
2. **Issue `holon-agentic-coder#1178` (high, Flow / Stage 4):** Strip `gh` CLI `stderr` hints (`gh event listen ...`)
   from `pr_url` in `adapter.py`/`loop.py:723` so posted consensus review Markdown links (`hac#273`, `hac#274`,
   `coh#55`) are not corrupted.
3. **Issue `holon-agentic-coder#844` (medium, Flow / Diff Semantics):** Replace 2-dot `{approved}..{head}` in
   `ci_final_head.py:213` with PR-own 3-dot diff so merged-head timing-gate retries stay eligible across `main` merges,
   and standardize touch-set inspection on 3-dot `origin/main...head` (`407` vs `217` files on `#273`; `33` vs `19` on
   `#275`).
4. **Issue `holon-agentic-coder-ref-metadata#195` (medium, Harness / the retired task-file directory):** Validate the
   retired task-file directory header ID vs filename ID and title uniqueness in `pre_commit_check.py` (preventing silent
   overwrites like `907c0255` on `0417`).
5. **Extended `0404` & `0414`:** Recorded `hac#273` `unit (macos-latest)` `634 s > 600 s` failure (`12:17:52Z`) in
   `0404` and `hac#273` `21.3 min` Stage 3 touch-set discard (`11:07:42Z`) in `0414`.

### 2026-11-24T12:58:00Z: Fifth-Merge Audit

- **Trigger:** fifth merge (period `2026-11-24T11:05:00Z` to `12:58:00Z`; merges `hac#269`, `#270`, `#274`, `coh#53`,
  `#54`, `#55`). Scripts and outputs: `todo/self-improvement-audit-2026-11-24b/`.
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#274` (`preflight-retry`, merged `2026-11-24T12:45:46Z`)
  - `holon-coherence`: `#55` (`coherence-module-line-budget-all`, merged `2026-11-24T12:44:47Z`)
- **Issues created or extended:**
  - Created: `0422` (sticky `--allow-overlap`), `0423` (two sessions, no shared flow registry or cap), `0424` (transient
    DNS or Docker failure ends the review stage), `0425` (Fable review iterations three times as long).
  - Extended: `0376` (pre-iteration DIRTY probe ignored; PR #273 is the hub), `0371` (ledger-only conflicts on PRs #272
    and #275), `0419` (7 of 7 failures were timing gates; forecast after PR #275), `0412` (unlogged Antigravity flows,
    checkpoint elapsed mismatch, executor turn not split), `0407` (full re-review for one nit).

#### Period timing (summary; full table in `timing-period.md`)

| Step                                       | Count | Median (min) | Longest (min) | Longest in                                                           |
| :----------------------------------------- | ----: | -----------: | ------------: | :------------------------------------------------------------------- |
| Stage 2 plan                               |     4 |          4.0 |           5.3 | `split-cli-init-modules`                                             |
| Stage 3 executor turn                      |     3 |         25.2 |         125.4 | `hac#275`                                                            |
| Stage 3 overlap wait (still waiting)       |     2 |            - |            73 | Issue holon-agentic-coder#1170 on `#273`                             |
| Stage 4 reviewer ensemble (`fable-5-2`)    |     3 |         26.1 |          27.9 | `hac#272`                                                            |
| Stage 4 resolver turn                      |     3 |          4.1 |          18.5 | `hac#272`                                                            |
| Stage 4 review on a conflicting head       |     2 |            - |          26.1 | `hac#272` iteration 2                                                |
| Stage 4 iteration lost to DNS / Docker 125 |     2 |            - |          12.5 | `hac#275` iteration 1                                                |
| Stage 5 CI wait / merged-head CI wait      |     2 |          8.9 |           9.9 | `hac#270`                                                            |
| PR ready to maintainer merge               |     1 |         34.0 |          34.0 | `hac#274`                                                            |
| Pre-flight, pushes, Antigravity flow steps |     - | not measured |  not measured | Issues holon-agentic-coder#837, holon-agentic-coder-ref-metadata#193 |

#### Churn

- Pipelines: 49 heads plus 2 reruns on 9 PRs; 31 (61%) on bookkeeping-only or main-merge heads. All 7 failed runs since
  09:58Z were timing gates with every test green; main had none in 24 runs.
- Reviews: PR #272 has run 5 iterations, of which 3 were churn (one on a conflicting head, one full re-review for one
  nit, one lost to the DNS outage); PR #275 lost its first iteration to the outage and started its second on a
  conflicting head.

#### Ranked suggestions

1. Merge PR #273 first (Issue `holon-agentic-coder#1151`): it removes the review-on-a-conflicting-head churn and
   unblocks Issues holon-agentic-coder#1170, holon-agentic-coder#1024 and 0216.
2. Issue `holon-agentic-coder#1175` (extended): timing gates are now the only cause of pipeline failure, on both
   runners.
3. Issue `holon-agentic-coder#842` (new): an `--allow-overlap` override is sticky and inherited by sub-intents.
4. Issue `holon-agentic-coder-ref-metadata#193` (new): one flow registry and cap across agent sessions; every runtime
   logs.
5. Issue `holon-agentic-coder#1142` (extended): ledger-only conflicts knocked PR #272 out three times and PR #275 within
   six minutes.
6. Issue `holon-agentic-coder#1177` (new): retry transient DNS or Docker failures in place.
7. Issue `holon-agentic-coder#843` (new, maintainer decision): Fable review iterations take a median 18.4 min against
   5.9 on Opus.
8. Issues `holon-agentic-coder#1173` and `holon-agentic-coder#837` (extended).

### 2026-11-24T11:05:00Z — Fifth-Merge Audit

- **Trigger:** fifth merge (first recorded audit entry; period `2026-11-21T00:00:00Z` to `2026-11-24T11:05:00Z`,
  consolidating the `2026-11-24T10:55Z` measurement pass in `todo/self-improvement-audit-2026-11-24/` with PRs and flow
  runs through `11:05Z`).
- **Last merged pull requests at audit time:**
  - `holon-agentic-coder`: `#271` (`claude-token-os-keychain-only`, merged `2026-11-24T09:55:35Z`)
  - `holon-coherence`: `#52` (`coherence-scripts-self-doc`, merged `2026-11-24T10:56:55Z`)
- **Issues created or extended:**
  - Created: `0407`, `0408`, `0409`, `0410`, `0411`, `0412`, `0413`, `0414` (from the `10:55Z` pass), `0415`, `0416`,
    `0417`, `0418` (new findings at `11:05Z`).
  - Extended: `0394`, `0395`, `0403`, `0404` (added `Workspace survival` `--ceiling 600` failure at `609 s` on
    `hac#269`).

#### 1. Per-Step Timing Table (140 runs across 35 flow logs + GitHub/checkpoint records)

| Step                                                                  | Count | Median (min) | Longest (min) | Longest in                                                   |
| :-------------------------------------------------------------------- | ----: | -----------: | ------------: | :----------------------------------------------------------- |
| Pre-flight (credential probe, image check, worktree creation)         |     - | not measured |  not measured | missing wrapper timestamps (Issue holon-agentic-coder#837)   |
| Stage 1: intent agent turn                                            |    29 |          0.1 |           0.2 | `derive-kb-index`                                            |
| Stage 2: planner agent turn                                           |    34 |          4.0 |          34.3 | `unit-suite-slowest-tests-speedup`                           |
| Stage 3: admission check                                              |    49 |          0.1 |           0.2 | `stale-calibration-warning-fix`                              |
| Stage 3: admission refusal to exit (waiting on another flow)          |    50 |          0.0 |           0.0 | `split-calibration-package`                                  |
| Wait: stage 3 overlap refusal $\rightarrow$ relaunch                  |    48 |          1.1 |        1053.0 | `execute-stage-object`                                       |
| Stage 3: refresh plan onto `main` after admission wait                |     8 |          0.0 |           0.0 | `unlimited-stage-budgets`                                    |
| Stage 3: executor agent turn (incl. tests)                            |    39 |         10.5 |         102.5 | `name-and-seed-redaction-tests`                              |
| Stage 3: re-plan after touch-set breach                               |     6 | not measured |  not measured | `approval-survives-main-merge` (+5 others)                   |
| Each push (execution branch, resolver, ledger rows, calibration)      |     - | not measured |  not measured | folded into surrounding turn (Issue holon-agentic-coder#837) |
| Each conflict probe and merge of target                               |     - | not measured |  not measured | start time not logged (Issue holon-agentic-coder#837)        |
| Stage 4: empty-diff guard + PR create/edit                            |    61 |          0.1 |           0.2 | `executor-execution-run`                                     |
| Stage 4: reviewer ensemble turn (3 reviewers; per-reviewer unlogged)  |   121 |          6.6 |          26.5 | `ledger-temp-worktree-cleanup`                               |
| Stage 4: local test run after reviewers                               |    32 |          1.3 |           2.6 | `resolve-conflicts-in-flow`                                  |
| Stage 4: resolver turn (incl. push)                                   |    83 |          3.0 |          22.0 | `review-approved-and-fresh-tests`                            |
| Stage 4: ledger commit                                                |   148 |          0.1 |           8.5 | `no-fallback-calibration-report`                             |
| Stage 4: review iteration (reviewers + local tests/CI evidence)       |   125 |          6.7 |          26.6 | `ledger-temp-worktree-cleanup`                               |
| CI registration wait                                                  |    26 |          0.0 |           0.3 | `github-issues-replace-beads`                                |
| CI wait (tracked checks to settled)                                   |    35 |          7.9 |          18.0 | `ledger-temp-worktree-cleanup`                               |
| Stage 5: calibration work + promotion                                 |    37 |          0.2 |           0.4 | `github-issues-replace-beads`                                |
| Stage 5: reconciliation                                               |     8 |          0.2 |           0.3 | `flow-no-auto-sidecar-spawn-v2`                              |
| Stage 5: final-head check after CI settled                            |    36 |          0.0 |           3.8 | `github-issues-replace-beads`                                |
| Wait: PR ready at merge boundary $\rightarrow$ maintainer merge       |    10 |          1.9 |          26.8 | `claude-token-os-keychain-only`                              |
| Idle: interrupted / stopped run $\rightarrow$ resume (all stop kinds) |    47 |          1.1 |         135.3 | `intent-plan-stage-decomposition`                            |
| GitHub: PR open $\rightarrow$ merged (both repos)                     |    48 |          ~96 |        2428.6 | `hac#230`                                                    |

Stage totals across the measured logs:

| Stage     | Total (h) | Working (h) | Waiting on CI (h) | Waiting on another flow (h) | Waiting on human (h) | Idle (h) |
| :-------- | --------: | ----------: | ----------------: | --------------------------: | -------------------: | -------: |
| intent    |      0.11 |        0.07 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| plan      |      3.74 |        3.56 |              0.00 |                        0.00 |                 0.00 |     0.00 |
| execute   |     10.60 |        9.72 |              0.00 |                       39.81 |                 0.00 |     1.63 |
| review    |     20.90 |       20.87 |              0.44 |                        0.00 |                 0.00 |     9.20 |
| calibrate |      5.81 |        0.16 |              5.10 |                        0.00 |                 0.75 |     0.00 |

#### 2. Churn Counts

- **CI pipeline runs across 48 merged PRs (`hac` 39 + `coh` #44–#52):** 426 pipeline head runs total, of which **305
  (72%) were churn** (233 bookkeeping-only heads, 57 `main`-merge heads, 15 job re-runs); 20 pipeline runs failed on
  churn heads. Recent spotlights: `hac#263` (16/18 churn, 3 failed), `hac#267` (16/17 churn, 2 failed), `hac#268` (11/12
  churn, 5 failed), `coh#44`–`#52` (24/33 churn across 9 PRs, 1 failed).
- **Review iterations across 26 logged `holon-agentic-coder` flows:** 126 full review iterations (934 min; median 6.7
  min, longest 26.6 min on `hac#270`), of which 26 were first iterations, 52 fixed reviewer findings (406 min), and **48
  (38%, 339 min) were churn**: 17 `main`-merge/conflict iterations (127 min), 18 after a resolver pass pushed no new
  head (160 min together with 8 stop/resume churn iterations), 2 after approval withdrawal on CI failure/unknown CI (30
  min), and 3 on infrastructure failures (22 min). Additionally, 7 iterations ended with all 3 reviewers
  `APPROVED (0/0/0)` while the container verdict reported `CHANGES_REQUESTED` due to `DIRTY`/conflicting PR state
  (including `hac#269` iteration 10 at `10:28:57Z`).
- **Additional churn observed since `10:55Z`:**
  - `flow-ci-skip-bookkeeping-only-pushes` (`0403`): 30.5 min Stage 3 lost to container `exit code -9` (OOM under
    `-n auto`) at `10:48:42Z`; resumed at `10:54:28Z` and passed in `5.7 min`.
  - `hac#269` (`0226` / `flow-e2e-test-teardown`): `Workspace survival (ubuntu-latest)` failed at `10:59:27Z`
    (`609 s > 600 s` ceiling, 0% per-test regression).
  - `coh#52` (`0153`): 4 pipeline heads (3 bookkeeping-only, 1 code), 2 review iterations, merged `10:56:55Z` (no flow
    log kept).

#### 3. Ranked Suggestions

1. **Issue `holon-agentic-coder#1173` (critical, Flow / Stage 4):** Stop re-running the full review ensemble when
   nothing reviewable changed; decouple consensus on diff D from CI on head H and use scoped delta re-reviews (saves
   ~339 min / 48 churn review iterations).
2. **Issue `holon-agentic-coder#831` (high, Pipeline — extended):** Skip full CI on bookkeeping-only pushes (`plans/`,
   `executions/`, `holon-knowledge/`), avoiding 233/426 (55%) of pipeline runs (~8 min each).
3. **Issue `holon-agentic-coder#834` (high, Flow / Pipeline):** Run CI's hygiene, ruff, Prettier, `jq`, and file-growth
   checks locally before any push leaves the machine (prevents 17 `hygiene` CI failures + 10 lint + 25 file-growth
   findings).
4. **Issue `holon-agentic-coder#832` (high, Pipeline — extended):** Fix `--ceiling 600` timing-gate failures on runner
   variance across both `unit (macos-latest)` (`hac#267`, `#270`, `#271`) and `Workspace survival (ubuntu-latest)`
   (`hac#269` at `609 s` with 0% per-test regression).
5. **Issue `holon-agentic-coder#1174` (high, Flow / Stage 3 — new):** Cap pytest workers inside role containers instead
   of unbounded `-n auto` to stop `exit code -9` OOM kills under concurrent 4-flow runs
   (`flow-ci-skip-bookkeeping-only-pushes`, 30.5 min lost).
6. **Issue `holon-agentic-coder#836` (high, Architecture):** Replace hand-edited conflict magnets
   (`apps/sandbox-executor/README.md`, `docs/environment_variables.md`, shared `flow_module_budgets.json`,
   `flow/__init__.py` re-exports) to cut the 39.8 h of Stage 3 overlap waits.
7. **Issue `holon-agentic-coder#835` (high, Flow / Stage 4):** Do not re-run a full review when a resolver pushes no new
   head (18 churn iterations) and adjudicate rejected findings once.
8. **Issue `holon-agentic-coder-ref-metadata#192` (high, Harness — new):** Make `run_holon_flow.py`'s
   `verify_pr_and_calibration` fail non-zero on missing PR/calibration/conflicting PR and write
   `.subagent/flow_<slug>_state.json` deterministically instead of trusting `flash_lite` prose.
9. **Issue `holon-agentic-coder-ref-metadata#191` (high, Harness — new):** Scan only the tail and last reset match in
   `parse_limit_reset`, parse seconds (`s`) in `limit_reset.py`, and use OS-keychain lookup + `antigravity-agent`
   relaunch in `watch_limits.py`.
10. **Issue `holon-agentic-coder-ref-metadata#190` (high, Harness):** Remove harness instruction contradictions (runner
    switching, 8 duplicated model ladders, default runner, 3 conflicting file-size limits).
11. **Issue `holon-agentic-coder#838` (medium, Coding Standards):** Feed recurring reviewer findings (1,000-line growth,
    allow-lists vs deny-lists, helper reuse, generated docs, PR evidence) to planner/executor upfront (~120 of 249
    findings).
12. **Issue `holon-agentic-coder#839` (medium, Flow / Stage 3):** Enforce the plan's touch set during the executor turn
    instead of discarding finished executions after the turn (~102 min discarded across 6 flows).
13. **Issue `holon-agentic-coder#840` (medium, Flow / Stage 2–3 — new):** Preserve passing execution branches on
    companion touch-set expansion and keep decomposed parent flows resumable per sub-intent
    (`flow-claude-code-mode-default-on`, `flow-resolve-conflicts-in-flow`).
14. **Issue `holon-agentic-coder#837` (medium, Flow / Harness):** Record start/end timestamps for pre-flight, pushes,
    conflict probes/merges, individual reviewers, overlap waits, and ensure every flow (including `holon-coherence`)
    writes `todo/flow-<slug>.log`.

#### 4. Examined and Found in Order

- `holon-coherence` PRs `#44`–`#52` all reached 3/3 `APPROVED` in 1–3 review iterations with clean calibration reports
  in the PR diff and 0 CI failures on `#44`–`#46`, `#48`–`#52` (only 1 CI failure on `#47`), showing that small,
  single-package slices avoid the multi-hour churn seen on large `holon-agentic-coder` PRs.
- Issue `holon-agentic-coder-ref-metadata#189` (`flow_env.py` OS-keychain lookup) resolved the `09:56Z` credential
  outage for `run_holon_flow.py` with 22 passing unit tests in `tests/test_flow_env.py`.
- Commit `465da5f` added `parse_relative_limit_reset` to `run_holon_flow.py` and updated `tests/test_flow_fallback.py`
  for `gemini-4-neon` default and relative reset durations.

## 2026-12-16T13:22:32Z Self-improvement audit (ecosystem audit, 12 aspects)

Report: [ecosystem-audit-report-2026-12-16T13-18-05Z.md](ecosystem-audit-report-2026-12-16T13-18-05Z.md). Scope:
holon-agentic-coder, holon-coherence and the harness (`--ref HEAD`; one `--ref` applied to all three). Mean of 12
aspects: HAC 8.87 (-0.04), Coherence 9.28 (-0.10), harness 8.40 (first measurement of its column in this series).
Largest regressions: Aspect 12 (HAC 4.5, -0.9; Coherence 5.8, -1.2; idle slot-hours 81.9%), Aspect 10 HAC 8.5 (pending
fragments 1,482 files), Aspect 11 (-0.2 / -0.1). Harness Aspect 3 at 1.9 (`run_flow` CC 162).

Issues filed (Project #2, Ready):

- `holon-agentic-coder-ref-metadata#350` (P1): decompose `run_flow` (CC 162).
- `holon-agentic-coder-ref-metadata#351` (P2): close the harness column NOT_MEASURED gaps in `ecosystem_audit`.
- `holon-agentic-coder#1439` (P1): 40 of 136 broad `except Exception` handlers with no log or re-raise (Aspect 8).
- `holon-agentic-coder#1440` (P2): agent-id string switches to capability registry flags (Aspect 6).

Commented on existing issues: `holon-agentic-coder#887`, `#1430`, `#873`, `#882`; `holon-coherence#190`;
`holon-agentic-coder-ref-metadata#347`, `#111`.

NOT_MEASURED: harness budgets, knowledge, gh timeline and ratchet; context compaction loss; diff package dispersion;
intent concerns; merge-queue wait in the window.

## 2026-12-17T00:52:21Z Self-improvement audit (ecosystem audit, 12 aspects)

Trigger: due (40+ merges since the previous entry). Report:
[ecosystem-audit-report-2026-12-17T00-48-28Z.md](ecosystem-audit-report-2026-12-17T00-48-28Z.md). Last merged PRs:
holon-agentic-coder #1484 feat(hac): docker hang pid event wait (2026-12-17T00:22:22Z); holon-coherence #328
chore(ledger): promote pending fragments (2026-12-17T00:03:07Z). Mean of 12 aspects: HAC 9.17 (+0.30), Coherence 9.47
(+0.19), harness 8.55. Largest movers: Aspect 10 HAC 10.0 (+1.5, pending fragments 1,482 to 22 files), Aspect 12 HAC 7.0
(+2.5) and Coherence 7.8 (+2.0) with idle slot-hours at 30.9%, Aspect 2 HAC 7.5 (-0.3). Harness Aspect 3 stays 1.9
(`run_flow` CC 161).

Issues filed (Project #2, Ready):

- `holon-agentic-coder-ref-metadata#370` (P1): gate Aspect 11/12 signals on measurement coverage (orchestrator tokens
  0.0 from 0 conversations, tool-failure rate on 1.4% of executions).
- `holon-agentic-coder-ref-metadata#369` (P2): measure idle and over-cap slot time against the cap in force per
  interval.
- `holon-agentic-coder-ref-metadata#371` (P2): held-out pass@1 identical in 12 audits; verify it re-runs per commit.

Commented on existing issues: `holon-agentic-coder#892`, `#873`, `#1430`, `#1439`, `#887`; `holon-coherence#190`;
`holon-agentic-coder-ref-metadata#350`, `#351`, `#111`.

NOT_MEASURED: harness budgets, knowledge, gh timeline and ratchet; context compaction loss; diff package dispersion;
intent concerns; merge-queue wait in the window.

## 2026-12-17T14:00:00Z Self-improvement audit (ecosystem audit, 12 aspects)

Trigger: session audit request after hac#1499, hac#1500 and hac#1501 merged. Report:
[ecosystem-audit-report-2026-12-17T13-56-51Z.md](ecosystem-audit-report-2026-12-17T13-56-51Z.md). Mean of 12 aspects:
HAC 9.05 (-0.04), Coherence 9.32 (-0.06), harness 8.40 (previous harness column 8.46, renamed per worktree). Largest
movers: Aspect 12 HAC 5.3 (-0.6) and Coherence 6.0 (-0.7) with idle slot-hours at 80.2%; slots sat idle about 5 h after
08:30Z with 146 Ready cards. Aspect 11 HAC 9.3 (+0.1).

Issues filed (Project #2, Ready): `holon-agentic-coder-ref-metadata#383` (P2): name the harness audit target by repo,
not worktree directory.

Commented on existing issues: `holon-agentic-coder-ref-metadata#347`, `#369`, `#351`, `#350`, `#379`;
`holon-agentic-coder#1430`, `#895`, `#1439`, `#1440`, `#873`.

NOT_MEASURED: harness budgets, knowledge, gh timeline and held-out; context compaction loss; diff package dispersion;
intent concerns; merge-queue wait in the window.

## 2026-12-17T22:52:33Z Self-improvement audit (ecosystem audit, 12 aspects)

Trigger: due (8 merges since the 2026-12-17T07:09:00Z entry). Report:
[ecosystem-audit-report-2026-12-17T22-49-31Z.md](ecosystem-audit-report-2026-12-17T22-49-31Z.md). Last merged PRs:
holon-agentic-coder #1511 feat(hac): reviewer transient retry (2026-12-17T22:31:57Z); holon-coherence #328
chore(ledger): promote pending fragments (2026-12-17T00:03:07Z). Mean of 12 aspects: HAC 9.27 (+0.22), Coherence 9.53
(+0.21), harness 8.62 (harness now named by repository). Largest movers: Aspect 12 HAC 8.0 (+2.7) and Coherence 8.6
(+2.6), driven by the window changing from 80.2% idle to 10.3% idle (1.83/17.77 slot-hours), not by target changes;
Aspect 11 HAC 9.2 (-0.1). Harness Aspect 3 stays 1.9 (`run_flow` CC 162).

Issues filed (Project #2, Ready):

- `holon-agentic-coder-ref-metadata#393` (P2): report idle slots once as a coordinator line, not in each repository's
  Aspect 12.
- `holon-agentic-coder-ref-metadata#394` (P2): add a fixed trailing window beside the since-last-snapshot window so
  merge-queue, ready-to-queue and review-iteration signals stop being NOT_MEASURED.

Commented on existing issues: `holon-agentic-coder-ref-metadata#369`, `#371`, `#383`, `#351`, `#350`;
`holon-agentic-coder#895`, `#1448`.

NOT_MEASURED: harness budgets, knowledge, gh timeline, held-out and ratchet; context compaction loss; diff package
dispersion; intent concerns; merge-queue wait in the window.

## 2026-12-19T10:08:59Z Self-improvement audit (ecosystem audit, 12 aspects)

Trigger: due (12 hac merges since the 2026-12-19T02:12:58Z audit). Report:
[ecosystem-audit-report-2026-12-19T10-02-30Z.md](ecosystem-audit-report-2026-12-19T10-02-30Z.md). Mean of 12 aspects:
HAC 9.20 (-0.09), Coherence 9.38 (-0.09), harness 8.44 (-0.09). Largest movers: Aspect 12 HAC 6.5 (-1.1), Coherence 6.8
(-1.0), harness 7.3 (-1.0), from a 3 hour whole-tree ratchet deadlock, the local flow cap mismatch and idle slots
measured against cap 8 (56.2% idle); Aspect 11 HAC 9.1 (-0.3, slow improvements 1 to 4). Qualitative review of aspects
6, 8, 9, 10, 11 and 12 is in the report.

Issues filed (Project #2, Ready, Status and Priority set):

- `holon-agentic-coder-ref-metadata#497` (P1): refuse `--allow-overlap` on whole-tree ratchet files and report
  whole-tree holds that block launches.
- `holon-agentic-coder#1693` (P1): Stage 4 halts when the same CI checks fail on consecutive iterations with unanimous
  approval and no findings.
- `holon-agentic-coder-ref-metadata#498` (P2): launch readiness runs the live module-budget check when the scope names
  the budget file.
- `holon-agentic-coder-ref-metadata#499` (P1): one source for the local and hosted flow caps.

Commented on existing issues: `holon-agentic-coder#1655`, `#1669`, `#1578`, `#887`;
`holon-agentic-coder-ref-metadata#369`.

NOT_MEASURED: harness budgets, knowledge, gh timeline and held-out; context compaction loss; diff package dispersion;
intent concerns; merge-queue wait in the window.

## 2026-12-24T00:41:51Z Maintainer Audit (LLM synthesis)

- **Trigger:** maintainer request for `holon-agentic-coder#1440` (LLM synthesis requested explicitly).
- **Architecture report:**
  [docs/ecosystem-audit-report-2026-12-24T00-27-13Z.md](../docs/ecosystem-audit-report-2026-12-24T00-27-13Z.md)
  (appended Aspect 6 qualitative review: 5 runner-id dispatch sites outside the runner registry, score 8.5 unchanged).
- **Issues filed:** `holon-agentic-coder#2005`, `#2006`, `#2007`, `#2008`.
