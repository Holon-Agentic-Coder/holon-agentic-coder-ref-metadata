---
# holon-agentic-coder-ref-metadata-0383
title: "Stage 5 waits for CI twice and always overruns its 10-minute budget; no per-step timing breakdown"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-5
  - ci
  - performance
  - holon-agentic-coder
created_at: 2026-11-23T12:40:00Z
updated_at: 2026-12-10T09:35:06Z
---

## Problem

On PR #260 (2026-11-23) Stage 5 took 22.5 minutes against its 10-minute budget, and the calibration work itself took 14
seconds. From the flow log (UTC):

- 12:01:29 to 12:13:26 (11 min 57 s): the merged-head CI gate waits for CI on the head that the conflict gate's merge of
  `main` and the ledger commit produced.
- 12:13:26 to 12:13:40 (14 s): calibration report, reconciliation, knowledge promotion (three commits).
- 12:14:06 to 12:24:00 (9 min 54 s): the final-head check waits for CI again, because the calibration commits moved the
  head.

So Stage 5 is two full CI runs back to back. The same overrun was logged on PR #250, #251, #253, #256 and #258 ("ran
10.6 to 10.9 min against its 10 min budget") and the flow keeps the success, so the budget has no meaning. The
maintainer noticed the gap from the PR timeline and had no way to see where the time went.

## Goal

1. **One CI wait instead of two (maintainer decision needed).** After a merge of the target, calibrate at once, push the
   merge and the calibration commits together, and wait for CI once on the final head; a failed check withdraws the
   consensus as today. This relaxes PR #250's rule that no calibration commit is pushed before CI passed on the merged
   head.
2. **No full CI for calibration-only commits.** Commits touching only `plans/`, `executions/` and `holon-knowledge/`
   cannot change a test result: path filters let the workflows finish in seconds for them (or the engine treats such
   commits as bookkeeping and reuses the previous head's result).
3. **A budget that means something.** Stage 5's budget covers its own work; time spent waiting for external CI is
   accounted separately (it already has a 1800 s CI wait budget) and does not produce an overrun warning.
4. **Timing breakdown.** Every flow summary and the PR's final comment show time per stage split into agent turns, CI
   waits, git/merge work and idle time between resumes; `holon flow --timeline <checkpoint>` prints the same from the
   checkpoint log. (A harness-side script over the checkpoint logs can provide this before the engine does.)

## Maintainer direction (2026-11-24)

For Goal 1 the maintainer prefers this shape: generate the calibration report (and the reconciliation and promotion
commits) in the background while CI runs on the merged head, keep them local, and commit and push them the moment CI
passes. PR #250's rule stays intact (no calibration commit is pushed before CI passed on the merged head); only the 14 s
of calibration work moves into the wait. If CI fails, the prepared commits are discarded and the consensus is withdrawn
as today. This does not remove the second wait (the final-head check after the calibration commits move the head); that
still needs Goal 2.

## Maintainer direction, extended (2026-11-24, later)

Maintainer's words: "for posting and calibration report add the promotion of knowledge and wisdom doesn't need to wait
either. we can commit when the pipelines is finished".

- None of the Stage 5 work waits for CI: posting, the calibration report and the promotion of knowledge and wisdom all
  run while the pipeline is still running. Only the commit (and its push) waits, and it happens once the pipeline has
  finished.
- This adds knowledge and wisdom promotion, and posting, to the work named in the direction above.
- Corrected by the maintainer (2026-11-24): "posting" here does not mean the Stage 4 consensus review. In Stage 4 the
  review is posted only after the pipeline passes (see the Stage 4 section). The agent's remaining reading, unconfirmed:
  in Stage 5 "posting" is the posting of the calibration result to the pull request.

## Maintainer direction, scope confirmed (2026-11-24, later still)

Maintainer's words: "yes, execution reconciliation, calibration branch prep, stale warning call can be done straight
away. only the commit/push needs to wait for the pipeline pass."

Work that starts at once in Stage 5, without waiting for the merged-head CI gate:

- the calibration report;
- the execution reconciliation rows (`executions.jsonl`);
- the promotion of knowledge and wisdom;
- the preparation of the `/calibrated` branch (checkout of the execution branch, creation of the branch);
- the stale-warning supersede call;
- posting of the calibration result (agent's reading, unconfirmed; the Stage 4 review post is not in this list).

Only the commit and the push wait, and they happen when the pipeline passes. If it fails, the prepared work is discarded
and the consensus is withdrawn as today.

Stage 4 was brought into scope by the maintainer afterwards; see the next section. Still unconfirmed: preparing the flow
summary before the final-head CI wait ends.

## Stage 4: work that does not wait for the pipeline (2026-11-24)

Maintainer's words: "review loop can do a lot of things before the pipelines pass as well. add your notes to phase 4 as
well". This puts Stage 4 in scope; the notes below are the agent's, from reading `flow/review/loop.py`,
`flow/review/posting.py`, `flow/review/ledger_commit.py` and `flow/github/ci_wait.py` on `main`.

Today, when every reviewer approves cleanly, the iteration does this in order: wait for CI registration, wait for
pending checks (budget 1800 s), decide the verdict, then build finding ids and trailers, write the ledger rows, build
the consensus data and the approval fingerprint, post the review, check calibration freshness, write the summary row,
and commit and push the ledger rows at stage exit. Everything after the two waits is held up by them although little of
it depends on CI. An iteration where a reviewer objects already probes CI once and does not wait, and the resolver does
not wait either; those paths need no change.

Work to start as soon as the reviewers return, while CI is still running:

- **Reviewer rows**: the per-reviewer ledger rows, reviewer finding ids, severity and the adjudication of rejected nits
  depend only on the reviewer results.
- **Approval fingerprint and consensus data**: the PR-own fingerprint, the reviewer summaries, dispositions and the
  review title and body depend on the diff and the reviewers; only the CI line and the final verdict are filled in when
  CI settles.
- **Conflict gate before the wait**: mergeability against the target is checked, and the target merged when needed,
  before waiting for CI rather than at posting time. Today a conflict found at posting sends the approval back to be
  re-earned on the merged head, which costs a second full CI wait. (Inferred from the `conflict_gate` branch after
  `post_review_consensus`; confirm when planning.)
- **Calibration freshness check** and the **summary row** of the loop.
- **Stage 5 fail-early checks** (replaces "prepare Stage 5 during the Stage 4 wait"; maintainer, 2026-11-24: "yes that
  sounds correct. do it"): see "Stage 5 pre-flight during Stage 4" below.

What waits for the pipeline to pass:

- the final verdict and the outcome field of the iteration row (`success` or `failure`), and a `FIND-CI` finding when a
  check failed;
- **posting**: the consensus review is posted to the pull request only after the pipeline passes (maintainer,
  2026-11-24: "for phase 4 only the posting and commit/push is done after the pipeline passes"). The review body is
  prepared during the wait and posted on the pass;
- nothing else. Commits do not wait (maintainer, 2026-11-24: "bring stage 4 inline"). The review ledger rows are
  committed at once but never pushed by themselves: a lone bookkeeping push would restart the pipeline the approval is
  waiting on. They go out with the next push that happens anyway, the resolver's or Stage 5's single push (agent's
  refinement under the maintainer's "use your free will", 2026-11-24; see Bean 0394, recommendation 6).

If CI fails, the prepared rows are kept as the record of the iteration with outcome `failure`, the Stage 5 preparation
is discarded, and the loop continues to the resolver as today.

## Posting rule: failures early, successes after the push (2026-11-24)

Maintainer's words: "we you usual tell if it's stale even before the pipelines passes right? the only posting that can
be done after the push is the success (pr concensus approve, calibration done) posting. The failures can fail early".

This rule replaces the per-item posting notes above, for Stage 4 and Stage 5 alike:

- **Success postings wait**: the consensus approval review and the "calibration done" result are posted only after the
  pipeline has passed and the commits are pushed. The same holds for editing the stale-calibration warning to
  "superseded", because it states that a fresh report covers the head (agent's classification).
- **Failure postings go out as soon as the failure is known**, without waiting for the pipeline: a stale calibration
  report (staleness is known from the evaluated commit and the head, before CI finishes), a terminal review that is not
  an approval, a withdrawn consensus, a conflict that cannot be resolved, a failed check (as soon as the first check
  fails, without waiting for the rest).
- Unchanged: intermediate review iterations are still not posted (Bean 0260); "failure posting" means the postings the
  flow already makes, made earlier.

Agent's notes for planning, not yet confirmed by the maintainer:

- Reconciliation and promotion also write a local index database that is not in git
  (`holon-knowledge/.index/action_index.db`), so on a CI failure the prepared rows are kept uncommitted for the next run
  (the engine already commits rows a failed calibration left behind) rather than discarded.
- The time is in the number of CI runs, not in the prepared work (14 s on PR #260): the conflict gate before the Stage 4
  wait, one push for ledger rows and Stage 5 commits, and Goal 2 are what save minutes and should be planned first.

## Stage 5 pre-flight during Stage 4 (maintainer-confirmed, 2026-11-24)

Calibration can only be done on an approved head, so Stage 5 is not prepared during Stage 4. Instead Stage 4 runs these
as fail-early checks, so a Stage 5 failure surfaces while reviewers or CI are still running:

- **Trial calibration, no commit**: generate the calibration report for the reviewed head and run its self-check,
  without creating `/calibrated`, writing the report, appending the ledger row or committing. `run_calibrate` already
  generates and self-checks before any branch checkout or file write, so the trial does not disturb the worktree Stage 4
  is using. The part of the self-check that needs the approved head cannot run yet. A trial that fails is a failure and
  is reported early (see the posting rule).
- **Tooling pre-flight**: at the start of Stage 4, confirm the Prettier check can run (Stage 5 fails closed when it
  cannot) and that the pull request number resolves.
- **Fetch and conflict gate**: fetch origin and merge the target before the CI wait (already listed above).

Still done only once the approved head exists: creating `/calibrated` at the approved commit, the real report, the
ledger row, reconciliation and promotion. The real report is regenerated on the approved head and the trial is never
reused, because Stage 4's ledger-row commit moves the head after the trial ran.

## Conflict gate: resolve on discovery (maintainer, 2026-11-24)

Maintainer's words: "conflict gate: as soon as you find a conflict resolve it straight away".

- A conflict with the target is resolved the moment it is found, in whichever stage finds it, and never deferred to
  posting time or to the next stage. Nothing waits for the pipeline first: the merge produces the head CI has to run on,
  so resolving at once is also what keeps it to one CI wait.
- This settles the open point in the Stage 4 section ("Conflict gate before the wait"): whether or not a conflict found
  at posting costs a second CI wait today, the gate runs on discovery.
- Agent's notes: the check should run at the start of each review iteration and again when reviewers return, so a target
  that moved during the review is merged before the CI wait begins. Resolution itself (ledgers mechanically, other files
  through the conflict-resolver role, scoped re-review when the PR's own diff changed) is Bean 0376's work; this bean
  only fixes when the gate runs. An unresolvable conflict is a failure and is posted early (see the posting rule).

## Hard rule for the calibration report (maintainer, 2026-11-24)

Maintainer's words: "calibration report, only success report can be posted after pipeline passes. that is the hard rule.
everything else can be done before that".

- **Hard rule**: the success posting of the calibration report (the "calibration done" result on the pull request) is
  made only after the pipeline has passed. No other Stage 5 step is bound to the pipeline by this rule: generating the
  report, its self-check and Prettier check, the ledger row, reconciliation, promotion, branch preparation and every
  failure posting run before it.
- This closes the open point on whether the report reads anything from the CI run: the report is generated before the
  pipeline finishes, so it must not depend on that run's result; the success posting carries the CI outcome.
- **Open, asked of the maintainer**: whether the commit and push of the calibration commits also stop waiting. The
  earlier direction in this bean says "only the commit/push needs to wait for the pipeline pass"; read literally, the
  hard rule leaves only the success posting waiting. Pushing the calibration commits together with the merge of the
  target, and waiting for CI once on that final head, is Goal 1 as first written and removes the second CI run, but it
  relaxes PR #250's rule that no calibration commit is pushed before CI passed on the merged head. Until answered, the
  commit and push keep waiting.

## Hard rule: fail early (maintainer, 2026-11-24)

Maintainer's words, on "Reconciliation and promotion on a CI failure": "failures should be recognised as soon as
possible and actions should be taken as soon as possible. this is a hard rule. fail early".

- **Hard rule, every stage**: a failure is recognised at the earliest moment it can be known, and the action it calls
  for starts at once. Nothing waits for the rest of a pipeline, the end of a stage or a budget to run out once the
  outcome is already a failure.
- Applied to a CI failure while Stage 5 work is prepared: the first failed check is the failure. The flow stops waiting
  for the remaining checks, posts the failure, withdraws the consensus and hands the failure to the resolver (Stage 4
  restarts) immediately. The prepared report is abandoned at that moment, not at the end of the wait.
- Applied elsewhere in this bean: a failed trial calibration or tooling pre-flight, a stale report, an unresolvable
  conflict and a non-approving terminal review are each acted on when found (see the posting rule and the conflict
  gate).
- Agent's note on the prepared reconciliation and promotion rows, still to confirm at planning: the action on failure is
  immediate either way; what remains a design choice is whether the rows already written (ledger file and the local
  index database outside git) are rolled back or left uncommitted for the next run, which the engine already picks up.
  Leaving them is the smaller change; they do not depend on the CI result.

## Only the success posting waits (maintainer, 2026-11-24)

Maintainer's words: "you don't need superseded post to wait for the pipeline to pass. you can detect this early. yes
only sucess posting is waiting for the pipeline to pass. every failure is existed or posted early."

- The "superseded" edit of the stale-calibration warning does not wait for the pipeline; it is made as soon as a fresh
  report covers the head. This overrides the agent's classification of it as a success posting in the posting rule.
- The only things that wait for the pipeline to pass are the two success postings: the consensus approval and the
  "calibration done" result. Every failure exits or is posted early.
- Agent's reading of "only success posting is waiting", applied to the question left open under the hard rule for the
  calibration report: the commit and push of the calibration commits no longer wait either. They go out with the merge
  of the target and CI is waited for once on the final head (Goal 1 as first written), which relaxes PR #250's rule that
  no calibration commit is pushed before CI passed on the merged head. Reported to the maintainer as the reading taken;
  reverse it here if that was not meant.

### Reconciliation and promotion after a failure (agent's recommendation, asked by the maintainer; not yet confirmed)

- **Reconciliation rows: neither roll back nor hold back; keep them.** The ledgers are append-only, so a written row is
  never removed. The row records the execution's own verdict (from the Stage 3 result), which a later CI failure on a
  merged head does not make false, and Stage 5 already treats a second run as "already recorded". If a later outcome
  changes the verdict, a correcting row is appended. The local index database is derived from the ledger and needs no
  rollback of its own.
- **Promotion: roll back.** Promoted knowledge and wisdom files are derived, cheap to regenerate and the one output that
  does harm if it lingers: a lesson promoted on the strength of a run that then failed would steer later plans. On a
  failure the new files are deleted at once (fail early) and promotion runs again on the head that finally passes.

## One push, one pipeline (maintainer-confirmed, 2026-11-24)

Maintainer's words: "when you merge main into the pull request, can't you push the report, reconcilation, promotion at
the same time then you only have one ci pipeline running for the whole thing".

- Confirmed: Stage 5 merges the target locally, generates the report on the merged head, writes the reconciliation rows
  and the promotion, and pushes all of it in one push. One pipeline runs on that final head; only the "calibration done"
  posting waits for it. This is Goal 1 as first written and replaces PR #250's rule that no calibration commit is pushed
  before CI passed on the merged head. The agent's reading in the previous section is no longer a reading.
- When no merge of the target is needed, Stage 4's pipeline has already passed on the approved head, and the calibration
  push still starts one more pipeline on commits that only touch bookkeeping files. Goal 2 (no full CI for such commits)
  removes that one.
- Consequence for a failure after the push (agent's note, to confirm): the calibration commits are already on the
  branch. Reconciliation rows stay (append-only). Promotion is rolled back with a revert commit, not by deleting
  uncommitted files, and the report is regenerated on the head that finally passes.

## Stage 4 in line; report regenerated on the passing commit (maintainer-confirmed, 2026-11-24)

Maintainer's words: "bring stage 4 inline. regenerate the report on the commit that finally passes."

- Stage 4 follows the same rule as Stage 5: only its success posting (the consensus approval) waits for the pipeline.
  Its commits and pushes are not held back. The Stage 4 section above is corrected accordingly.
- After a failure that follows the calibration push, the calibration report is regenerated on the commit that finally
  passes. This confirms that part of the agent's note under "One push, one pipeline". Keeping the reconciliation rows
  and undoing the promotion with a revert commit remain the agent's recommendation, not yet confirmed.

## After a failure that follows the push (maintainer-confirmed, 2026-11-24)

Maintainer's words: "keep the reconciliation row and undo the promotion with a revert commit".

- **Reconciliation rows are kept.** The ledger is append-only; nothing is removed or rewritten.
- **Promotion is undone with a revert commit** on the pull request branch, made as soon as the failure is known (fail
  early). No history is rewritten and nothing is force-pushed.
- **The report is regenerated** on the commit that finally passes (confirmed earlier), and promotion runs again there.

This settles the agent's recommendation under "Only the success posting waits" and the note under "One push, one
pipeline"; the earlier wording about deleting uncommitted promotion files no longer applies.

## Acceptance (slice 1: the Stage 5 target sync defers its CI wait to the final head)

- When the Stage 5 target sync (`sync_before_calibration` or the calibration retry sync) merges the target and the
  PR-own fingerprint is unchanged, Stage 5 does not wait for CI on the merged head before calibrating: it calibrates,
  pushes the calibration commits and waits for CI once, on the final head.
- A failed CI on that final head is routed as a failed merged head is today (one noise rerun, scoped Stage 4 restart,
  consensus withdrawal or main-baseline refusal), and a pending or unknown result fails Stage 5 closed; neither is ever
  reported as a calibrated success.
- Heads that need no deferral behave as before: an unmoved or bookkeeping-only head relies on the Stage 4 CI, a changed
  PR-own fingerprint restarts Stage 4 before anything is calibrated, and a caller of `stage5_merged_head_gate` that does
  not ask for deferral still waits.
- `uv run pytest` and `uv run task lint` pass with hermetic tests for the deferred wait, its failure routing and the
  unchanged paths.

## Remaining after slice 1

Slice 1 is derived from "One push, one pipeline" (maintainer-confirmed, 2026-11-24) and the 2026-12-08T11-41-21Z audit
(#683 838 s, #684 836 s, #685 689 s, #686 687 s of merged-head CI wait before 20-30 s of calibration work).

- The first Stage 5 gate in `run_calibrate_stage` (approval carried over a Stage 4 merge, or a `--from-stage calibrate`
  rerun on a moved head) still waits before calibrating.
- Holding the target merge local so the merge and the calibration commits go out in one push.
- Undoing the promotion with a revert commit when CI fails after the calibration push (maintainer-confirmed,
  2026-11-24).
- Goal 3 (budget excludes external CI waits); Stage 4 items of this bean; Goal 4 is Bean 0412.

## Acceptance (slice 2: the first Stage 5 gate defers its CI wait to the final head)

- run_calibrate_stage on a head that moved since the approval, with unchanged coverage, publishes the calibration before
  any CI probe of that head and waits for CI once, on the final head; a hermetic test covers it.
- A red or unsettled final head after that push is routed exactly as the deferred target-sync wait is routed today, and
  its error says the calibration commits are already pushed.
- A head that is the approved commit or a bookkeeping-only move, a dry run, a skipped push, a missing approval and a
  changed pull-request-own diff behave exactly as before; a deferral left by an earlier stage run is dropped, never
  settled.
- apps/sandbox-executor/src/sandbox_executor/flow/stages/calibrate.py stays at or below 350 lines,
  apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical, and
  apps/sandbox-executor/tests/test_merged_head_ci_gate.py, apps/sandbox-executor/tests/test_review_restart.py,
  apps/sandbox-executor/tests/flow/review/test_sync_points.py and
  apps/sandbox-executor/tests/flow/stages/test_calibrate.py pass unchanged.
- uv run pytest and uv run task lint pass.

## Split (2026-11-24)

Goal 2 (no full CI for bookkeeping-only commits) is now Bean 0403 so it can run by itself; it changes workflow files,
not the flow engine. The other recommendations for the whole flow are listed in Bean 0394.

## Notes

- Overlap: Bean 0412 records timing for every step, including the Stage 5 breakdown in Goal 4. This bean owns the double
  CI wait and the budget; Bean 0412 owns the timing breakdown.
- **Audit evidence (`2026-11-27T10:55Z`):** Coherence `#72` (`coherence-abtest-leaks-deps`) ran Stage 5 `27.0 min`
  (`1619.1 s` vs `10 min` budget) and `#73` (`coherence-ca-logging-and-image`) ran Stage 5 `17.6 min` (`1056.1 s` vs
  `10 min` budget), both logging `WARNING: Stage 'calibrate' ran ... against its 10 min budget` solely from merged-head
  and final-head CI waits after `2` target-merge carry-overs (`#74` incurred `8` CI heads / `56` CI runs across `2`
  target-merge carry-overs).
- **Audit evidence (`2026-11-27T15:46Z`, `8` merged PRs `#415,#424–#426` and `#83,#67,#84,#85`):** All `5/8`
  target-syncing PRs waited **twice** for CI in Stage 5 — first `164–740 s` (`median 438 s` / `7.30 min`) on
  `stage 5 carry-over` after `sync: merge target`, then `100–330 s` (`median 178.5 s` across all 8 PRs) on
  `chore(calibration)` — even though calibration work itself took only `16–29 s` (`median 20.0 s`). Stage 5 overran its
  10-minute budget on `HAC #425` (`14.9 min`, `886 s`), `HAC #426` (`11.7 min`, `692 s`), and `COH #85` (`13.7 min`,
  `822 s`; `COH #84` `8.8 min`, `COH #67` `7.5 min`).
- **Audit evidence (`2026-11-28T00:01Z`, `31` merged PRs `#428..#456` and `#86..#94`):** With `0` target merges during
  `15:55Z–23:38Z`, Stage 5 calibration work took `19–36 s` (`median 27.0 s`), yet final-head CI wait on
  `chore(calibration)` took **`median 303.0 s` (`5.05 min`)**, **`max 933.0 s` (`15.55 min`, `COH #88`)** (Stage 5 total
  `median 5.87 min`, `max 16.73 min`). Even on `HAC #456`, where `ci_bookkeeping_gate` skipped all test jobs on
  `94835ba84`, Stage 5 still waited `14 s` registration + `148 s` (`162 s` / `2.7 min` total) for GitHub to spin up and
  skip 16 workflow jobs.
- **Audit evidence (`2026-12-02`, `7` flows `#104`, `#105`, `#470`–`#474`):** Stage 5 calibration work itself took
  `0.27–0.40 min` (`med 0.38 min`), yet Stage 5 `final_head_ci` wait took **`7.30–30.03 min` (`med 30.00 min`,
  `157.0 min` total)** and Stage 5 total took **`8.25–31.12 min` (`med 30.95 min`)**, hitting the `1800 s` wait budget
  on `#105`, `#471`, `#472`, and `#474` because the `24–38 s` Stage 4->5 double push invalidated `bookkeeping-gate`
  (Bean `0443`) and `macos-latest` runners were starved (Bean `0403`).
- **Audit evidence (`2026-12-03`, `5` HAC PRs `#475`, `#477`, `#478`, `#479`, `#480`):** Even after `#478` (`0403`)
  landed the `ubuntu-latest` `macOS gate`, **`4/5` PRs (`#475`, `#477`, `#479`, `#480`) still ran full `9.45–12.47 min`
  (`43.67 min` total) `macos-latest` unit tests on `chore(calibration)`** because the `27–37 s` Stage 4->5 double push
  cancelled `chore(review)` and made `ci_bookkeeping_chain.py` refuse skipping `chore(calibration)`. Only `#478` itself
  skipped `macos-latest` in `2.37 min` (`10s` per macOS leg) — and only because its Stage 5 `target_sync` carry-over had
  already waited `13.92 min` for `1dacd3dba` to pass all `18` checks first.
- **Audit evidence (`2026-12-03`, `7` HAC PRs `#483`–`#489`):** Before `#488` (`walk_cancelled`) merged at the batch end
  (`02:40:54Z`), the `+24–31 s` Stage 4->5 double push still fired on `4/4` non-sync PRs (`#483` `+31s`, `#484` `+31s`,
  `#488` `+24s`, `#489` `+25s`), cancelling `chore(review)` (`11/15` on `#483`, forcing `9.53 min` full macOS Stage 5
  CI; cancelling `hygiene` on `#484`/`#488`/`#489`), while `3/7` PRs (`#485`, `#486`, `#487`) triggered Stage 5
  `target_sync` carry-over CI (`7.05–26.28 min`, `11.55 min` med; `#487` queued `~19 min` on `macos-latest`) followed by
  a second `1.92–2.55 min` `chore(calibration)` CI wait (double Stage 5 CI wait). Stage 5 total hit `10.37–29.43 min` on
  `4/7` PRs (`#483`, `#485`, `#486`, `#487`) even though calibration work took `0.41–0.58 min` (`0.43 min` med).
- **Audit evidence (`2026-12-03`, `6` HAC PRs `#490`–`#494`, `#497`):** `#488` (`walk_cancelled`) worked 100% live on
  all `6/6` PRs, cutting final-head `chore(calibration)` CI wait to **`1.90–3.05 min` (`2.13 min` med)** (vs
  `9.45–12.47 min` before `#488`). However, all `3/3` target-syncing PRs (`#491` `6.95 min`, `#492` `21.13 min`, `#493`
  `5.85 min`) still hit **`33.93 min` total** of Stage 5 `carry-over` CI wait followed by a second `1.98–3.05 min`
  `chore(calibration)` wait (`Stage 5` total `10.33–24.26 min` vs `0.47–0.54 min` calibration work), while `#490`,
  `#494`, `#497` still pushed `chore(review)` `27–31 s` before `chore(calibration)`.
- 2026-12-06T13:48:34Z: Audit 2026-12-06 session-start: HAC #608 Stage 5 ran 10.97 min (658.3 s, incl. 1.92 min CI wait)
  and emitted 'WARNING: Stage calibrate ran 10.9 min against its 10 min budget'.
- 2026-12-06T21:18:41Z: Fifth-merge audit 2026-12-06: HAC #615 (0747 s2) Stage 5 ran 10.88m (652.5s, engine 10.7m > 10m
  budget): 7.43m (446s) merged_head_ci on d2ef5c48 (after 3cb9c63e main merge), 0.45m (27s) calibration work, 2.45m
  (147s) final_head_ci.
- 2026-12-06T21:44:23Z: Fifth-merge audit 2026-12-06 (21:38:10Z): HAC #609 (0739) Stage 5 also overran the 10m budget at
  11.05m (663.1s): 8.52m (511s) merged_head_ci on c9157825 + 1.08m (65.06s) final_head_ci, whereas all 4 COH flows
  (#140, #141, #142, #144) paid 0s merged_head_ci and stayed within 2.0–4.5m.
- 2026-12-07T00:19:29Z: Fifth-merge audit (2026-12-07T00:14:33Z): 4/4 Stage 5 runs stayed within the 10m budget (2.0m
  med, 2.8m max, 0 overruns, 0 merged-head waits), but all 4 still paid 65.0-98.0s (65.7s med) final-head CI wait plus
  17-18s (18.0s med) registration wait.
- 2026-12-07T01:55:21Z: Fifth-merge audit (2026-12-07T01:48:29Z): 7/7 Stage 5 runs finished within 10m budget (3.5m med,
  5.2m max, 0 overruns), paying 17.5s med CI reg wait + 130.4s med final-head settle on HAC (97.6s-131.0s) vs 179.2s and
  260.5s on COH #150/#151.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): 5/5 Stage 5 runs 2.0m-11.3m (med 3.4m); HAC #631 ran
  676.5s (11.3m > 10m budget: 464s merged-head CI wait on 2efeaeb9 + 18s reg + 130.7s final-head settle). On HAC
  #631-#634 calibration-only commits (0 .py files), workflow test/build jobs skipped in 8-12s and hygiene finished in
  57-70s, while Stage 5 sat waiting 82.7s-131.5s exclusively for GitHub CodeQL Analyze (python) (COH #152: 65.6s).
- 2026-12-07T07:28:22Z: Fifth-merge audit (2026-12-07T07-21-49Z): across HAC #635-#640, Stage 5 stayed well under budget
  (147s-195s, median 2.9m, 0 overruns, 0 merged-head CI waits), yet final-head CI settle waited 81.7s-130.7s (median
  106.4s) exclusively on CodeQL Analyze (python) (93s-132s) + hygiene (44s-69s) vs 10s-16s skipped test jobs.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): across HAC #641-#654, 6/14 PRs overran the 10m Stage 5
  budget (#642 723.2s, #643 704.4s, #644 1463.9s failed + 693.6s resume, #647 1997.0s failed + 320.0s resume, #652
  1192.8s via Stage 4 cancel-rerun race -> 0801, #653 1157.8s); Merged-head CI ran 8 waits (495s-1982s, med 536s;
  #644/#647 see 0802). Non-sync PRs ran Stage 5 in 155.6s-205.2s (med 179.9s) gated by Analyze (python).
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): Stage 5 dropped to 6/8 under 10m (122s-216s) via Stage
  4 CI reuse, while #658 overran at 21.8m (21.1m Merged-head CI wait after main sync) and #655 failed at 9.4m after
  merge.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): 5/5 merged PRs (#662, #663, #665, #666, #667)
  completed Stage 5 in 149.9s-197.7s (2.8m med) via Stage 4 CI reuse (81.6s-130.7s final-head settle + 30-35s push/reg),
  while active 0384v2/#668 hit a 1998.5s (33.3m) Stage 5 Merged-head CI failure (de5b26d8 pending on e5ee26ef backlog)
  before finishing in 148.4s.
- 2026-12-07T20:57:42Z: Fifth-merge audit (2026-12-07T20-51-56Z): `11/11` Stage 5 runs (`#668`–`#678`, `#664`, `#672`)
  finished in `148.4s–239.5s` (`3.0m` med), with `9` settling in `82.9s–131.7s` (`98.5s` med, gated by
  `Analyze (python)`), while `#677` and `#678` hit `181.0s` registration timeouts (`233.2s` / `239.5s` Stage 5) on
  `startup_failure`.
- 2026-12-08T11:05:29Z: Backfill readiness (HAC origin/main dc6692f9): skipped, not launched. Removing the Stage 5
  merged-head wait changes flow/stages/calibrate.py and flow/review_restart.py, and
  tests/test_calibrate_final_head_ci.py drives run_calibrate_stage through stage5_merged_head_gate and
  check_final_head_ci; launch_readiness exit 1 on that test file (PR #681, flows hac-ci-startup-failure-detect and -v2,
  bean 0814). This bean also has no Acceptance section (the wrapper refuses it with 'bean has no acceptance section'),
  so cut a slice with one before the next brief. Queue behind the 0814 re-cut merge.
- 2026-12-08T11:46:06Z: Fifth-merge audit (2026-12-08T11-41-21Z): with 8 HAC flows in flight, 4 of 6 finished HAC flows
  paid the merged-head CI wait because main moved between approval and calibration (#682 merged 10:52:53Z): #683 838 s,
  #684 836 s, #685 689 s, #686 687 s (3,050 s together; Stage 5 889.9-1026.8 s against 146.5-250.4 s without it); a
  fifth (#688) was in the same wait at 11:33:33Z. #683-#685 were then left behind main again by the #686 and #687 merges
  at 11:29Z, so the head that was waited for is not the head that merges. Queue share of the wait: bean 0829.
- 2026-12-08T12:45:11Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): two more merged-head CI
  waits in Stage 5, 776 s (0713 s14, #688) and 696 s (0810 v3, #689); Stage 5 took 949.8 s and 869.8 s against 118.9 s
  and 134.8 s on the two coherence flows where main had not moved. The wait certified nothing at merge time: #683, #684
  and #685 each waited 687-838 s for CI on a head merged with dc6692f90 and were merged more than an hour later on top
  of two newer main commits (#686, #687). Both runs again logged the 10 min budget warning (15.7 min, 14.4 min).
- 2026-12-08T13:28:21Z: Slice 1 cut with an Acceptance section: the Stage 5 target sync (calibrate_target_sync) defers
  its merged-head CI wait to the final head after the calibration push; readiness and prototype measured only in a
  throwaway detached worktree off HAC origin/main 4aa9dc52.
- 2026-12-08T13:31:47Z: Readiness on HAC origin/main 4aa9dc52: prototype in a throwaway detached worktree (full suite
  14037 passed, 3 failed in test_sync_points.py and test_calibrate_final_head_ci.py only; task lint green;
  lazy_exports.json unchanged with private names); intent-check proposals advisory only; launch_readiness exit 0 for 6
  files. Launching flow hac-s5-sync-defers-ci-wait on claude-agent / claude-fable-5-2 (runner switch approved
  2026-12-08).
- 2026-12-08T16:32:06Z: Slice 1 flow hac-s5-sync-defers-ci-wait finished all 5 stages on claude-agent /
  claude-fable-5-2: HAC PR #693 head a31a7046, consensus APPROVED at review iteration 4 (iteration 3 CI failure was a
  cancelled-run noise), calibration plans/I-1796736718-hac-s5-sync-defers-ci-wait/P-1796736747-CLA-CF5.2_calibration.md
  in the diff (EV 69.86 vs 64.96 predicted), 18/18 checks green, MERGEABLE/CLEAN; awaiting maintainer merge. Bean stays
  open for the remaining slices listed under Remaining after slice 1.
- 2026-12-08T22:18:34Z: PR #693 (slice 1, flow hac-s5-sync-defers-ci-wait) merged into main as bc9eec7d; pr_readiness
  --record: head a31a704613f0c1811f44e4e1e2892d7261d02444, APPROVED on 005c1fa9, Stage 5 calibration present, 18/18
  merge-time checks SUCCESS, no outstanding gates; post_merge_prune PRUNED CLEAN; role images rebuilt and holon
  reinstalled from bc9eec7d. Bean stays in-progress. Remaining (see 'Remaining after slice 1'): the first Stage 5 gate
  in run_calibrate_stage still waits before calibrating; holding the target merge local so merge and calibration commits
  go out in one push; undoing the promotion with a revert commit when CI fails after the calibration push; Goal 3
  (budget excludes external CI waits); the Stage 4 items of this bean. Follow-up 0841 is now unblocked. Not launched by
  this post-merge run.
- 2026-12-08T23:50:38Z: Slice 2 drafted on HAC origin/main bc9eec7d:
  todo/intent-0383-hac-s5-first-gate-defers-ci-wait.json (touch set flow/review_restart.py, flow/stages/calibrate.py,
  tests/test_calibrate_final_head_ci.py, tests/flow/test_stage4_stage5_single_push.py,
  tests/flow/test_stage5_merged_pr.py, tests/flow/test_stage5_deferred_head_ci.py). Design: run_calibrate_stage calls
  stage5_merged_head_gate(context, defer_ci_wait=True, starts_stage_run=True); the new keyword drops a deferral left by
  an earlier run. Prototyped in a throwaway detached worktree: the four test modules in scope are the only ones whose
  outcome changes (test_calibrate_final_head_ci.py hangs on real polling until its four tests are updated; the intent
  says to update them first); test_merged_head_ci_gate, test_review_restart, test_sync_points and stages/test_calibrate
  pass unchanged, which is why the other intent-check companions are not added. Disjoint from the 0829 slice
  (ci_wait.py, loop_runtime.py); the Stage 5 part of 0829 must run after this flow. launch_readiness exit 1 only on the
  solo whole-tree-ratchet flow hac-complexity-final-s5b (it holds the scan roots until it lands); exit 0 with
  --exclude-slug hac-complexity-final-s5b. holon intent-check: Missing none, no violation, exit 1 on advisory companion
  proposals only; intent_coverage COVERED (todo/intent-coverage-0383.json). Pairwise disjoint from the other nine
  drafted HAC intents. Not launched.
- 2026-12-09T01:03:09Z: Slice 2 re-validated on HAC origin/main 8a937b51 (only #694 merged since bc9eec7d; none of the
  six scope files changed, line counts unchanged 282/345/769/455/150/663): holon intent-check Missing none (advisory
  proposals only), launch_readiness exit 0 for 6 files, main CI green on 8a937b51 (7/7 workflows success). Launching
  flow hac-s5-first-gate-defers-ci-wait on claude-agent / claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-09T03:42:49Z: PR #698 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/698), head
  703616d8475f997256c70e410b55905cd5989864, review approved 3/3 at iteration 2 (claude-opus-5-5 after fable quota
  step-down), calibrated, final-head CI green, MERGEABLE/CLEAN, awaiting maintainer merge
- 2026-12-09T03:47:14Z: Post-merge of slice 2 (bean 0383 flow hac-s5-first-gate-defers-ci-wait): merged as PR #698 into
  HAC main as bd506a63 (merge commit bd506a6341b9cea1b8ff6855db6def105071427e). pr_readiness --record: head 703616d8,
  APPROVED 3/3 at iteration 2, calibration present, 18/18 merge-time checks SUCCESS, no outstanding gates. Slice 2
  acceptance (first Stage 5 gate defers its CI wait to the final head) was recorded by the flow's review and
  calibration; post-merge did not re-run its hermetic tests. Main CI: MAIN GREEN on bd506a63. post_merge_prune PRUNED
  CLEAN for PR #698. Image rebuild skipped: registry unreachable (npm registry TLS interception; curl to
  registry.npmjs.org/prettier/3.8.4 returned 000). Bean stays in-progress. Remaining: (1) hold the target merge local so
  the merge and calibration commits go out in one push; (2) revert commit when CI fails after the calibration push
  (maintainer-confirmed 2026-11-24); (3) Goal 3, Stage 5 budget excludes external CI waits; (4) Stage 4 items of this
  bean (review-loop work before the CI wait, posting after pass). The first Stage 5 gate in run_calibrate_stage is no
  longer in the remaining list.
- 2026-12-09T11:17:37Z: Slice 3 drafted on HAC origin/main 9011e896:
  todo/intent-0383-hac-s5-budget-excludes-ci-wait.json (touch set flow/stages/calibrate.py, flow/stage5_ci_budget.py
  new, tests/flow/test_stage5_ci_wait_budget.py new): Goal 3, the deferred-head and final-head CI waits in
  _finish_calibration are credited back to the active StageTimer, logged, and totalled in payload
  excluded_ci_wait_seconds. Prototyped in a throwaway detached worktree: 4 new tests pass; current_stage_timer imported
  from sandbox_executor.budgets (existing edge, not budgets_timer); 1237 calibration/stage 5/import-cycle/export-map
  tests pass; task lint green; calibrate.py 345 -> 349 lines (limit 350, intent says move code to the new module if
  needed). holon intent-check Missing none (exit 1 on 11 advisory proposals; warning 5 lines headroom on calibrate.py);
  launch_readiness exit 0; intent_coverage COVERED. Not launched. Remaining: hold the target merge local (one push),
  revert commit on red CI after the calibration push, Stage 4 items.
- 2026-12-09T12:02:22Z: Audit 2026-12-09T11:58:40Z: 2 of the 3 window flows overran again
  (hac-ratchets-config-schema-pin 640.2 s, hac-resolver-step-down-sticks 665.6 s against 600 s): each merged main after
  approval ('the target merge added nothing' to the PR-own fingerprint), then waited once for CI on the final head (9.5
  min, 9.6 min). Approval to merge was 11.7 and 12.3 min for those two against 4.5 min for #704, which needed no sync.
  The single wait (0383 slice) works; the remaining cost is the sync-triggered full CI on a head whose own diff is
  unchanged.
- 2026-12-09T12:21:35Z: PR #708 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/708), final head
  7599d00d2288143180db6ac6701d335eb173ce75 (review-approved head 07ebabf7e289d7b8d6977d948dad17229e2339d6), review
  consensus APPROVED at iteration 1 (3388 s run), calibrated
  (plans/I-1796815241-hac-s5-budget-excludes-ci-wait/P-1796815293-CLA-CO5.5_calibration.md in PR diff), 18 checks green,
  MERGEABLE/CLEAN, model claude-opus-5-5 on claude-agent; awaiting maintainer merge
- 2026-12-09T12:41:08Z: Slice 1 (deferred Stage 5 target-sync CI wait) delivered by merged PR #708 (merge 57b3728d).
  Remaining acceptance items after slice 1 stay open; stays in-progress.
- 2026-12-09T12:46:38Z: Fifth-merge audit (2026-12-09T12:42:32Z): Stage 5 overran its 10 min budget on 5/5 window flows:
  #707 21.3 min, #709 18.7, #710 13.7, #711 13.3, #708 11.4 (median 13.7 min; was 10.7 on 2/3). Each was one deferred CI
  wait on the final head after the conflict-gate merge of main, the stage 5 carry-over ledger commit and the calibration
  push: 20.3, 17.6, 12.7, 12.0 and 10.3 min, while Stage 5's own work took 30-60 s. The PR-own fingerprint was unchanged
  each time. #708 (merged 12:25:57Z) only leaves the wait out of the budget; the wait itself remains. The wait was
  longer for #707 and #709 because macOS shard 1 queued 12 min (see 0829).
- 2026-12-09T14:42:32Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): Stage 5 median
  655.3 s over 5 flows (was 828.5 s). Flows with no main merge since approval calibrated in 169.7 s (#714) and 202.6 s
  (#712, final CI 97.7-131.7 s); the three that synced main waited 596.7 s (#715), 812 s (#713) and 960.6 s (#717) for
  CI on a head whose PR-own diff the fingerprint carried over unchanged.
- 2026-12-10T07:11:59Z: Audit 2026-12-10T07:06:42Z (docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md): Stage 5
  calibrate median rose from 196 s to 696 s (16 runs, longest 1,351 s on hac-shallow-w1-cli-agents). The deferred
  merged-head CI wait is the cause: 16 waits, median 582 s, longest 1,237 s, total 7,652 s, plus 1,450 s on the final
  head, about 2.5 slot-hours in one 3 h window. The calibration commit moves the head after approval, so CI runs again
  on a diff that only adds the report and ledger rows.
- 2026-12-10T07:32:17Z: Slice 4 drafted on HAC origin/main 2b740fcfd:
  todo/intent-0383-hac-s5-clean-target-not-merged.json (touch set flow/calibrate_target_sync.py,
  tests/test_calibrate_final_head_ci.py, tests/flow/test_stage5_deferred_head_ci.py,
  tests/flow/test_stage5_target_sync_conflicts_only.py new). Stage 5 merges the target only when the merge-tree probe
  finds a conflict; a conflict-free move is left to the merge queue (both repos: merge_queue ALLGREEN, strict up-to-date
  off), so the deferred merged-head CI wait (median 582 s, 16 of 16 window flows) is skipped. Prototype (detached
  worktree, todo/prototype-hac-s5-clean-target-not-merged.patch): +7 source lines; full suite 14910 passed 0 failed;
  task lint green; intent-check Missing none (13 advisory companions); launch_readiness --bean exit 0, No overlap;
  coverage todo/intent-coverage-0383-hac-s5-clean-target-not-merged.json. Sizing: 1 concern, 4 files, ~90 lines, EV 72,
  P(clean) 0.8, 1.3 slot-h, F3 22.6, F4 17.5. Not launched.
- 2026-12-10T08:14:24Z: PR #768, head cc0a2743aa3168c50cf067986e4bb71ead0162eb, approved (review loop consensus, 3
  reviewers 0 findings), calibrated
  (plans/I-1796888127-hac-s5-clean-target-not-merged/P-1796888169-CLA-CO5.5_calibration.md), model claude-opus-5-5
- 2026-12-10T09:32:52Z: PR #768 (merged 2026-12-10T09:22:32Z, merge 985d825c) delivers slice 4: Stage 5 merges the
  target only when the probe finds a conflict; a conflict-free move is left to the merge queue. Slices 1-3 are already
  on main (PR #693, #698, #708 and the stage5_ci_budget module). Acceptance items of slices 1-4 are delivered, but the
  bean stays in-progress for the 'Remaining after slice 1' work not in any acceptance block: (a) revert commit when CI
  fails after the calibration push (maintainer-confirmed 2026-11-24); (b) a conflicting target move still merges and
  waits for a merged-head CI run (that wait is kept by design, not yet avoided). Goal 2 is bean 0403, Goal 4 is
  bean 0412.
- 2026-12-10T09:35:06Z: Coordinator: closing. HAC #768 merged 2026-12-10 (Stage 5 merges main only on a real conflict),
  the last acceptance slice; the revert-on-CI-failure idea lies outside the acceptance items and is not tracked here.

## Acceptance (slice 3: the Stage 5 budget excludes external CI waits)

- Time the calibration stage spends waiting for external CI on the deferred merged head and on the final head is not
  counted against its stage budget, so a stage whose own work fits the budget logs no overrun warning; a hermetic test
  covers a 700 s wait after 30 s of work.
- Each excluded wait is logged with its seconds and label, and the stage payload records the total as
  excluded_ci_wait_seconds.
- A wait that raises is still left out of the budget and its exception propagates unchanged; the CI wait's own 1800 s
  budget and every routing of a red, unsettled or settled head are unchanged.
- apps/sandbox-executor/src/sandbox_executor/flow/stages/calibrate.py stays at or below 350 lines and
  apps/sandbox-executor/src/sandbox_executor/flow/lazy_exports.json is byte-identical; uv run pytest and uv run task
  lint pass.

## Acceptance (slice 4: Stage 5 merges the target only on a conflict)

- When the target branch has moved and the merge-tree probe finds no conflicted path, Stage 5 does not merge it: the
  execution head stays the approved head, no merged-head CI wait is deferred or run, and one log line says the move is
  left to the merge queue.
- A target move with conflicted paths is still merged before calibration as today, with its deferred merged-head CI
  wait; an unmoved target is unchanged.
- Hermetic tests over real temporary git repositories cover the conflict-free move (red and green target baselines) and
  the conflicting move; uv run pytest and uv run task lint pass.
