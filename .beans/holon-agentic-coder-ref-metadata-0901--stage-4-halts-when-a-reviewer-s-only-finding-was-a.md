---
# holon-agentic-coder-ref-metadata-0901
title: "Stage 4 halts when a reviewer's only finding was already suppressed by adjudication"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - review
  - holon-agentic-coder
created_at: 2026-12-10T04:11:52Z
updated_at: 2026-12-10T15:23:55Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T04:08:38Z (`docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md`). A
separately mergeable slice of item 2 of bean 0409 (rejected findings are adjudicated once), which its v3 flow
(`hac-unchanged-diff-recheck-v3`) does not cover.

### Evidence

- HAC `#744` (bean 0713 slice `hac-shallow-w1-cli-agents`, no behaviour change), iteration 4 (03:26:35-03:34:12Z):
  reviewer 1 returned CHANGES_REQUESTED with one nit, R1-F1, that adjudication had already suppressed ("would read
  APPROVED after adjudication (suppressed: R1-F1)"). The finding left nothing to resolve, so
  `loop_resolver_step._run_resolver_step` logged "Halting review loop at iteration 4: verdict CHANGES_REQUESTED (no
  resolver pass applicable: ...)", Stage 4 failed and the pipeline halted at 03:34:27Z.
- A resume at 03:34:39Z ran two more full iterations (2.1 min, then 17.5 min) and reached approval at 03:56:50Z. Stage 4
  took 1,946 s (failed) plus 1,274 s, 53.7 min in total, for a slice with no behaviour change. One driver resume was
  spent on the halt.
- In iterations 3, 4 and 5 a different reviewer's Documentation role blocked consensus each time (reviewer 3, then 1,
  then 2) on the same unchanged diff ("full (no reviewable change)"). The verdict turned on which reviewer happened to
  raise the nit again, not on the code.
- Source: `flow/review/verdict.py` `adjudication_mismatches` adds the mismatch to `consensus_blockers`, and
  `_collect_resolver_findings` builds the resolver list from `adjudication.actionable` only. A blocker made only of
  suppressed findings therefore always halts.

### Proposed change

When every remaining blocker is an adjudication mismatch (the reviewer's findings are all suppressed) and no
unsuppressed finding or CI failure is left, the loop does not halt. It runs one adjudication turn: the one reviewer
reads the finding, the recorded rejection reason and the code, and its answer is final for that finding. Either the
finding becomes actionable and goes to the resolver (the maintainer's rule: every nit is applied or rejected with a
reason), or it stays closed and the reviewer is read as APPROVED. The other reviewers are not re-run.

### Expected gain and cost

- Gain: one halt and resume, and about two full iterations (about 20 min on `#744`), for each flow whose last objection
  is a nit that was already rejected. Wave 1 of bean 0713 alone launched 10 such slices.
- Cost: a small engine change in `flow/review/verdict.py` and `flow/review/loop_resolver_step.py`, with tests beside
  `tests/flow/review/test_consensus_integrity.py`. HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/review/`
  (engine code already; no harness port).
- 2026-12-10T07:37:17Z: Intent drafted (READY, not launched): todo/intent-0901-hac-adjudicated-nit-turn.json (slug
  hac-adjudicated-nit-turn), coverage todo/intent-coverage-0901-hac-adjudicated-nit-turn.json, prototype
  todo/prototype-hac-adjudicated-nit-turn.patch. Design: new private module flow/review/adjudication_turn.py;
  loop_iteration._run_iteration_loop calls _begin_turn before the resolver step (loop_resolver_step.py untouched: open
  PR #763 edits it), so a consensus blocked only by reviewers whose findings were all suppressed re-runs only those
  reviewers (ensemble size k, other approvals kept, scoped recheck of the finding files with the resolver's rejection
  reason, also past the scoped chain limit); a re-raised finding is upheld and goes to the resolver, otherwise closed;
  each finding adjudicated at most once; turn dropped on a reviewable diff change; ensemble of one never takes a turn.
  Files 4 (adjudication_turn.py new, loop_iteration.py 349 < 350, tests/flow/review/test_adjudication_turn.py new with 7
  tests incl. container dispatch, docs/review_consensus.md). Base HAC main b493beacbb78c0578bcdac63d950da5dc8b0ce54: uv
  run task lint green (shallow wrappers 142/310, mypy clean 472 files, complexity and import-cycle ratchets pass),
  pinned prettier clean, full NPM_CONFIG_OFFLINE=true uv run task test 14903 passed, 10 skipped, 0 failed.
  launch_readiness --bean 0901 exit 0, No overlap for 4 file(s), no Refused; open PRs #763-#766 ledger paths are
  per-intent pending fragments. Separate from 0904 (different concern, disjoint files). Sizing: 4 files, ~460 lines, 1
  concern (flow/review/ plus its doc, one package); predicted EV 30, P(clean) 0.7, slot-hours 1.75, F3 0.2, F4 5.6.
- 2026-12-10T08:32:53Z: Stage 4 halted (PR #769 draft, on hold): resolver needs out-of-scope edit to
  apps/sandbox-executor/src/sandbox_executor/flow/review/delta_review.py for R2-F1; resume once reproduced the halt;
  intent re-scope needed.
- 2026-12-10T08:48:23Z: v2 re-cut drafted (READY pending overlap, not launched):
  todo/intent-0901-hac-adjudicated-nit-turn-v2.json (slug hac-adjudicated-nit-turn-v2), coverage
  todo/intent-coverage-0901-hac-adjudicated-nit-turn-v2.json. R2-F1 fix: the finding recheck stays only in
  delta_review._finding_recheck; decide_review_mode gains keyword-only adjudication_turn (recheck past the chain limit,
  reason suffix '; adjudication turn'); adjudication_turn._begin_pass calls it and set_forwarded; begin_review_pass
  signature unchanged (test_loop_diff_gate_reuse fakes it). Files 6 (+delta_review.py,
  +tests/flow/review/test_unchanged_diff_recheck.py). Prototype on HAC main c9cad497a: lint green (shallow 129/310, mypy
  474 clean), prettier clean, full suite 14939 passed, 10 skipped, 0 failed; git merge-tree with hac-shallow-exports-b
  clean. launch_readiness --bean 0901: exit 1 only for delta_review.py overlap with running flow hac-shallow-exports-b
  (exit 0, No overlap for 6 files when it is excluded). Launch after that PR merges (re-run suite on new main). CF
  ledger row appended (intent-scope).
- 2026-12-10T14:28:24Z: PR #784 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/784), head
  91e14653c540de0a93be5e65b129e0d2c8125593, approved, calibrated, model claude-opus-5-5

## Acceptance

- A consensus blocked only by adjudication mismatches (all of a reviewer's findings suppressed, no actionable finding,
  no CI failure) does not halt Stage 4. It runs one single-reviewer adjudication turn whose answer is final for that
  finding.
- If the adjudication turn upholds the finding, the finding is sent to the resolver as actionable. If it closes the
  finding, that reviewer is read as APPROVED and consensus is recomputed without re-running the other reviewers.
- "no resolver pass applicable" still halts for a role CHANGES with no finding at all, and for an unreadable role table
  (the fail-closed rules from bean 0273 stay).
- A test reproduces the `#744` shape (two reviewers APPROVED, one CHANGES_REQUESTED whose only nit is suppressed) and
  asserts no halt and one adjudication turn. Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #784](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/784) and merged into `main`
(`88476499`, merged 2026-12-10T15:18:51Z; head `91e14653`):

- **Key Architectural Deliverables**: new private `flow/review/adjudication_turn.py`; `loop_iteration.py` runs one
  single-reviewer adjudication turn when a consensus is blocked only by adjudication mismatches, instead of halting; an
  upheld finding goes to the resolver, a closed one reads the reviewer as APPROVED without re-running the other
  reviewers; `delta_review.py` finding recheck reused past the chain limit (R2-F1 fix).
- **Verification & Tests**: `tests/flow/review/test_adjudication_turn.py` (7 tests, including the #744 shape asserting
  no halt and one turn) and `test_unchanged_diff_recheck.py`; `pr_readiness.py 784 --record` READY (consensus,
  calibration, pipeline ok); main CI on `88476499` MAIN GREEN, required checks OK.
- **Holon Flow Traversal**: Intent -> Plan -> Execute -> Review Loop (APPROVED on `4f099243`) -> Calibration
  (calibrate=success, `plans/I-1796904275-hac-adjudicated-nit-turn-v2/P-1796908527-CLA-CO5.5_calibration.md`).
- **Acceptance**: all four items verified on `main` (code, wiring, halt rules unchanged for no-finding CHANGES and
  unreadable role table, #744-shape test present; only comment is a `# why:`).
