---
# holon-agentic-coder-ref-metadata-0409
title: "A finding the resolver rejected, or a resolver pass that changed nothing, does not start another full review"
status: in-progress
type: feature
priority: high
tags:
  - flow
  - stage-4
  - review
  - resolver
  - holon-agentic-coder
created_at: 2026-11-24T11:00:00Z
updated_at: 2026-12-10T07:38:55Z
---

## Why

The consensus pass is one of the two gates that matter. In the period, review iterations were spent re-reviewing a head
that had not changed, because the resolver rejected the findings (or produced no new commit) and the loop started a full
review again. The reviewers then raised the same finding, or a new one on code they had already passed.

## Evidence

Logged by the self-improvement audit of 2026-11-24 (first audit, period 2026-11-21 to 2026-11-24T11:00Z). The scripts
and their output are in the git-ignored audit folder `todo/self-improvement-audit-2026-11-24/`.

- 18 full review iterations (median 6.7 minutes each, 160 minutes of re-review in total together with 8 other churn
  iterations) followed a resolver pass that pushed no new head: the log shows "Dispatching review-loop agent", then
  "Committed ledger rows", and no "Resolver pushed new head".
  - PR #248 (flow-no-auto-sidecar-spawn-v2): 14 full iterations, 10 of them churn. Reviewers raised the same finding 18
    times ("the intent requires the confirmed cause of the in-network 'Failed to connect to holon-proxy port 8080'
    failure, but the PR description omits it"); the resolver rejected it 13 times.
  - Flow checkpoint-and-ledger-ownership (2026-11-21): 19 full iterations, 10 of them on an unchanged head after a
    resolver pass.
- 26 of 249 findings were rejected by the resolver; reviewers are not told which findings were rejected and why.

### Evidence (2026-11-27, PR #408)

- Resumed HAC PR `#408` (`self-doc-tests-49`) got `3/3 APPROVED` in iteration 2, blocked only on `FIND-CI-002`, then ran
  the in-loop `--resolve` resolver pass (`lint_passed: true`, `tests_passed: true`, `disposition: applied`), leaving
  zero non-ledger working-tree changes. Unlike the carried-finding path fixed by Bean `0618` (PR `#412`), the in-loop
  resolver still ran `git commit` after `git add -A -- . :(exclude)holon-knowledge/ledger/...` and crashed with exit
  code `1` (`no changes added to commit`).

## Proposed change

1. **No new head, no full review.** When a resolver pass ends without changing the pull request's diff, the next step is
   not a full review of the same diff.
2. **Rejected findings are adjudicated once.** Each reviewer of the next pass receives the previous findings with their
   dispositions and rejection reasons. A rejected finding that a reviewer raises again with no new evidence goes to one
   adjudication turn (a single reviewer reading the finding, the rejection reason and the code), whose answer is final
   for that finding: either the resolver must apply it, or it is closed and not raised again.
3. **Intent evidence is checked in Stage 3.** When the intent's goal asks for a stated outcome (a confirmed cause, a
   reproducing seed), Stage 3 checks the execution record and the pull request description for it before the review
   starts, and sends it back to the executor if missing.

## Acceptance

- [x] When a resolver pass ends without changing the pull request's reviewable diff, the next review pass is not a full
      review of the same diff.
- [ ] Each reviewer of the next pass receives the previous findings with their dispositions and rejection reasons; a
      rejected finding raised again with no new evidence goes to one adjudication turn whose answer is final for that
      finding.
- [ ] When the intent's goal asks for a stated outcome (a confirmed cause, a reproducing seed), Stage 3 checks the
      execution record and the pull request description for it before the review starts, and sends it back to the
      executor if missing.

## Expected gain

Up to 18 full iterations in the period (about 2 hours of reviewer time and three reviewer turns each), and the ping-pong
that kept PR #248 in review for 10 extra iterations.

## Cost

Medium engine change in the review loop (`flow/review/loop.py`, the review prompt). Nits are still actioned: applied, or
rejected with a reason (maintainer's rule); this bean only stops the same rejection from being argued again in full.

## Notes

- Overlap: Bean 0407 (no full review when nothing reviewable changed) is the same family. Bean 0407 owns the skip rule;
  this bean covers the rejected-finding and no-change resolver cases and builds on it.
- Related: Bean 0407 (scoped re-review when nothing reviewable changed; this bean covers the resolver-without-change and
  rejection cases), Bean 0255 (streaming resolvers), Bean 0323 (crashed resolver records findings as rejected).

### Evidence (2026-12-05 fifth-merge audit)

- 11 of 43 HAC review iterations in 21 flows (#568..#596) started without a resolver push since the previous iteration:
  #583 `hac-quota-gating` 3 iterations with 0 pushes (32.7 min Stage 4), #577 iteration 3 to 4 (resolver ran 24 s,
  pushed nothing, then two reviewers flipped to CHANGES on the same head), #579 iteration 1 to 2 (approved on the same
  head 6 min later). Coherence: 0 such iterations in 8.

### Evidence (self-improvement audit 2026-12-05T12:40:21Z, fifth merge)

- Coherence #129 (`coh-broad-except-ratchet`): the resolver rejected the only nit (no push); iteration 2 logged "Review
  mode at iteration 2: full (no reviewable change)" and re-ran all three reviewers (12:17:25Z-12:18:59Z) on the same
  diff. 1 of 9 coherence iterations this window.
- HAC #597: iterations 2-5 also logged "full (no reviewable change)" (see 0497 for that case).
- 2026-12-05T14:58:51Z: Audit 2026-12-05T14-54-27Z evidence: HAC #603 iteration 1 resolver rejected nit R3-F1 in 24 s
  and pushed nothing, then a full re-review ran ("full (no reviewable change)", 3.2 min) and approved. HAC #606
  iteration 1 resolver rejected nits R2-F1 and R3-F1, a full re-review (3.3 min) re-raised a nit from all 3 reviewers,
  and the iteration-2 resolver then applied it (fix commit, scoped re-review 6.1 min). 6.5 min of full re-reviews on
  unchanged diffs in 9 HAC flows; in #606 the first rejection was wrong.
- 2026-12-06T13:48:34Z: Audit 2026-12-06 session-start: COH #135 ran 16 full re-reviews (iterations 2..17, 70.1 min)
  logging 'full (no reviewable change)' on an unchanged code diff.
- 2026-12-06T21:18:31Z: Fifth-merge audit 2026-12-06: COH #135 added iter 19 full (no reviewable change) (6.8m, Reviewer
  1 flipped to nit 1 after 18 3/3 APPROVED iter 18) and COH #141 added iter 2 full (no reviewable change) (5.8m) after
  f42107fd.
- 2026-12-10T00:30:17Z: Intent drafted: todo/intent-0409-hac-unchanged-diff-recheck.json (coverage
  todo/intent-coverage-0409-hac-unchanged-diff-recheck.json, prototype todo/prototype-hac-unchanged-diff-recheck.patch).
  Slug hac-unchanged-diff-recheck. Files: apps/sandbox-executor/src/sandbox_executor/flow/review/delta_review.py,
  apps/sandbox-executor/tests/flow/review/test_unchanged_diff_recheck.py (new), docs/review_consensus.md. Slice: after a
  resolver pass that changed no reviewable file ('head not moved' or 'no reviewable change'),
  delta_review.decide_review_mode returns a scoped recheck of the files the addressed findings point at (merge-base with
  origin/<target> to head) instead of a full review; stays full on CI findings without a file, critical/unrecorded last
  pass, chain limit, over line limit, unresolvable base. Remaining: rejection reasons for important/critical findings +
  single adjudication turn (item 2), Stage 3 intent-evidence check (item 3). Added an Acceptance section (the three
  proposed changes) so coverage can be checked. Base a291d30a4c884d5e1faa4b7a617ddcd0436dcadf; full suite on prototype
  14840 passed, 10 skipped, 0 failed; uv run task lint passes (shallow wrappers 257/310). launch_readiness: No overlap
  for 3 file(s), no Refused line; coverage_refusal and full_suite_refusal None. Callers checked (rg): decide_review_mode
  <- begin_review_pass <- loop_iteration._sync_and_review_iteration; scoped consumers build_delta_request, forwarding,
  decision_from_dict, IterationGates, end_review_pass; tests patching _decide_from_git unaffected. intent-check
  advisory: docs/review_consensus.md is a hub doc. Not launched.
- 2026-12-10T01:22:32Z: Flow run halted in Stage 3 execute (git status timeout, then stale index.lock on resume); not
  ready, resumes used up. Head e6b27ce4.
- 2026-12-10T04:12:26Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): on HAC #744
  (0713 slice cli-agents), iterations 2-6 all logged 'full (no reviewable change)'. Four resolver passes (40-49 s each)
  changed nothing, and about 38 min of full re-review ran on one unchanged diff. Iteration 4 halted on a nit already
  suppressed by adjudication; that slice of item 2 is now bean 0901.
- 2026-12-10T05:53:02Z: PR #757 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/757), head
  a6a076dcbb46486992d8c89de68ff0f76325ea43, review approved (3/3 consensus, iteration 2 scoped recheck clean),
  calibrated (plans/I-1796875581-hac-unchanged-diff-recheck-v3/P-1796876032-CLA-CO5.5_calibration.md), model
  claude-opus-5-5
- 2026-12-10T07:04:07Z: #757 merged (hac-unchanged-diff-recheck-v3): scoped recheck of finding files after a resolver
  pass that changed no reviewable file. Acceptance items 2 and 3 (rejected-finding adjudication, Stage 3 outcome check)
  still open.
- 2026-12-10T07:38:55Z: 2026-12-10: PR #757 (merged 07:04Z) delivers acceptance item 1: after a resolver pass that
  changed no reviewable file, the next review is a scoped recheck of the finding files, not a full review (ticked).
  Still open, not delivered by #757: item 2 (reviewers receive the earlier dispositions and rejection reasons, and a
  rejected finding raised again goes to one final adjudication turn; the important and critical rejection-reason part is
  not done) and item 3 (Stage 3 checks intent evidence such as a confirmed cause before review). Stays in-progress;
  remaining: items 2 and 3.
