---
# holon-agentic-coder-ref-metadata-0497
title: "Review loop re-runs the full ensemble 9 times on a CI failure the resolver reported as not fixable in code"
status: todo
type: bug
priority: high
tags:
  - flow
  - stage-4
  - review
  - resolver
  - churn
created_at: 2026-11-26T08:55:00Z
updated_at: 2026-12-06T21:18:41Z
---

## Evidence

Self-improvement audit 2026-11-26 (fifth merge). Flow `module-line-budget-all-packages` (PR #317,
`todo/flow-module-line-budget-all-packages.log`): iterations 1 to 9 (05:16:53Z to 06:22:10Z, 65 min of a 112 min review
loop, 12 iterations in all) each ran 3 reviewers (about 3.7 min), a resolver turn, a ledger commit and a push. From
iteration 1 the resolver's own finding evidence said the same thing every time: the hygiene job fails only because the
frozen budget file differs from the merge base and the PR lacks the maintainer label; "no code fix exists". Its finding
`recommendation` stayed the boilerplate "Run linters and tests locally, apply fixes, and commit the changes", and
disposition stayed `open`. Every ledger-row push restarted the pipeline (PR #317: 100 workflow runs, 14 failures, 16
cancelled, 70 successes). Iteration 9 also found a second, fixable cause (branch behind main, missing the #319 scripts)
that no earlier iteration acted on. The end state (pipeline passes, consensus passes) was reached only once an
authorisation was supplied at iteration 10.

Related: 0485/0486 (the cause), 0409 (resolver pass that changed nothing), 0407 (scoped re-review). This bean is the
loop-level guard none of them states: they remove one cause; the loop would repeat for the next unfixable cause.

## Proposed change

- The resolver result carries a `blocked_on` field (`authorisation`, `external`, `behind-main`, `none`) in place of the
  generic recommendation.
- When the previous iteration's resolver pushed no code change and the failing check set and evidence are unchanged, the
  loop does not start the ensemble. It waits on the cheap condition (label present, env set, main merged) at a fixed
  poll, with a cap of 2 repeats, then reports the stuck cause in the flow log.
- `behind-main` is handled by the engine (merge origin/main, push once) before the next review, not left to a reviewer
  note.

## Expected gain and cost

About 8 iterations x 10.8 min (audit of 2026-11-26 blocked-iteration cost) = about 85 min and 8 pipeline restarts on
that flow, plus roughly 24 reviewer-agent turns. Cost: one result field, one loop guard, tests; no change to approval
semantics.

## Recurrence (2026-11-26, flow module-budget-default-400, PR #326)

Three reviewers APPROVED with 0 open findings on each of 7 iterations; the consensus stayed CHANGES_REQUESTED and the
loop hit its 7/7 cap because `hygiene (ubuntu-latest)` stayed red: the `module-budget-change` label, which only the
maintainer applies, was not set. Same class as bean 0486.

## Recurrence (audit 2026-11-26T10:50Z)

#326: 9 review iterations; iterations 2 to 8 (7 iterations, about 55 min, 08:55Z to 09:50Z) had 3/3 APPROVED with 0
findings while the container verdict stayed CHANGES_REQUESTED because `hygiene (ubuntu-latest)` was red on every head. 7
of the 20 review iterations across the six flows were this churn; #325 and #331 each also lost an iteration to
`local_tests` CI failures.

## Recurrence (self-improvement audit 2026-12-05T12:40:21Z, fifth merge)

HAC #597 (`hac-main-red-batch-fix`, `todo/flow-hac-main-red-batch-fix.log`): iterations 2-5 (11:03:56Z-11:51:29Z, about
47.5 min and 4 CI runs) each re-ran the full ensemble on a `Workspace survival (ubuntu-latest)` canary failure that was
pre-existing on the base (test pollution fixed later by #598, bean 0737). Every iteration classified it "defect", minted
a new id for the same failing check (FIND-CI-001..004), and the resolver's evidence said each time "requires
out-of-touch-set edit ... same failure as FIND-CI-001" while `disposition` stayed `open` and `rejection_reason` null, so
consensus stayed blocked on "N finding(s) without a resolver outcome" and the flow halted; Stage 5 resume was then
refused (review status not recorded). Two engine gaps to add to this bean's change: one finding per failing check
(re-use the id across iterations), and a resolver "requires out-of-touch-set edit" or "fails on base" verdict counts as
a rejection with reason (see 0754 for the base-CI side).

## Recurrence (session-start audit 2026-12-06)

- `holon-coherence#135` (`coh-exit-boundary-ret-typing-v2`, `todo/flow-coh-exit-boundary-ret-typing-v2.log`): spent
  `105.3 min` across `17` Stage 4 iterations (`13:38:00Z`–`15:22:54Z`) on the exact same `hygiene (ubuntu-latest)`
  Prettier version mismatch (`0770`), re-running `full (no reviewable change)` every iteration and minting `FIND-CI-001`
  through `FIND-CI-017` until Claude hit its org monthly spend limit (`15:22:53Z`).

## Recurrence (fifth-merge audit 2026-12-06)

- `holon-coherence#140` (`0608`, `14.1m`) and `holon-coherence#141` (`0776` v2, `9.6m`) each halted at Stage 4 iteration
  1 on the `plans/` `prettier@3.8.4` mismatch (`0770`), and `holon-coherence#135` closed its 20-iteration loop after
  maintainer Prettier commit `8f89d6d5` plus the carried-finding pass (`0781`).
