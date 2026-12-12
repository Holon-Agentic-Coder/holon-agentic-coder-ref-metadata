---
# holon-agentic-coder-ref-metadata-0908
title: "Investigate maximising impact and expected value per slot-hour while minimising entropy and risk"
status: todo
type: task
priority: high
created_at: 2026-12-10T06:37:41Z
updated_at: 2026-12-10T10:11:44Z
---

## Notes

Maintainer, 2026-12-10: "we need to maximise the expected value while minimising the entropy; what you've done is
minimising entropy only." Objective = risk-adjusted EV per slot-hour; entropy and risk are constraints kept low, not the
objective. Entropy and risk are tracked as separate quantities: they are often coupled but not necessarily, and no rule
may assume one implies the other.

Definitions (as written in `AGENTS.md`, `.agents/coordination.md` 7b, `.agents/self-improvement-audit.md`):

- `risk_adjusted_ev_per_slot_hour` = sum over merged flows of actual EV x 1[merged without re-cut] / total slot-hours
  (wrapper start to PR ready, including halted, resumed and re-cut attempts and merge-queue wait).
- Entropy (outcome spread): calibration error |predicted EV - actual EV| and its variance, variance of slot-hours,
  dispersion of the diff across modules/packages, number of distinct concerns in one intent.
- Risk (P x cost of a bad outcome): halt, resume, re-cut, revert, main breakage, wasted slot-hours, review iterations
  beyond the first, merge-queue wait.
- Sources: `plans/**/_calibration.md` and calibration rows of `holon-knowledge/ledger/executions.jsonl` (predicted and
  actual EV, `files_changed`), executions ledger durations, flow logs and checkpoints (`todo/flow-*.log`,
  `.subagent/flow_<slug>_state.json`), `.agents/ledger/coordinator-failures.jsonl`, `gh` PR timelines.

Evidence of 2026-12-10: small wave-1 slices (8-14 files) predicted EV 28-38 and mostly landed 1-3 below; large flows
(20-43 files: flow-exports, 0533, 0793, 0409) predicted 45-60 and landed 2-5 above; no large flow halted for size
reasons; one improvement (shallow wrappers) became about 13 PRs, lengthening the merge queue. Queue-length cost: each
extra PR adds a merge-queue entry, a CI run on the merged head, a post-merge pass and a rebase/conflict exposure for
every later PR, none of which counts toward EV.

Open questions:

- Optimal slice-size curve: EV per slot-hour as a function of file count (bands small <15, medium 15-30, large >30) and
  where risk starts to bend it down.
- How predicted EV and P(clean finish) are estimated before launch, and from which features (file count, packages
  touched, concerns, novelty, overlap with open PRs).
- Whether EV estimates are calibrated across sizes (small slices look optimistic, large ones pessimistic today).
- Merge-queue cost per PR in slot-hours and in CI minutes.
- How to bound risk: review-iteration caps, halt-rate ceilings per band, a stop rule for a slice whose risk crosses a
  threshold.
- Entropy vs risk: their measured correlation across PRs, and cases where they diverge (large but uniform mechanical
  change = high size, low entropy; small cross-cutting change = low size, high entropy).
- HAC home (port-learnings rule): the planner/decomposer that chooses slice size inside `holon-agentic-coder`, so the
  harness drafter rule retires once the planner applies it.
- 2026-12-10T06:39:18Z: Sizing plan (maintainer + coordinator, 2026-12-10). FORMULATION: decision = how a bean's work is
  partitioned into slices (size measured as files, lines, modules, distinct concerns) and how slices are scheduled
  across the 8 slots. Per slice outcomes: V = realised impact (actual EV), C = cost vector (tokens, slot-hours,
  merge-queue time, review iterations, maintainer merge attention), RISK = P(bad outcome) x cost of it (halt, re-cut,
  revert, main break), ENTROPY = spread of the outcome (calibration error variance, duration variance, diff dispersion).
  Objective = maximise value per unit of the binding resource with penalties: U(s) = E[V] - lambda*RISK - mu*ENTROPY,
  divided by the shadow-priced cost; evaluated at portfolio level (8 concurrent slots: uncorrelated high-entropy slices
  diversify, correlated ones stack risk). PHASES: 0 definitions and instrumentation (fill NOT_MEASURED gaps: tokens per
  stage, slot-hours, queue wait, pre-launch predicted EV and P(clean finish) recorded in every intent); 1 retrospective
  audit of past PRs (running: audit-pr-ev-entropy-risk); 2 model fitting: E[V](s), C(s), P(fail)(s), Var(s) per size
  dimension, find which dimension matters, locate s* and its sensitivity to lambda/mu and to the binding resource; 3
  prospective test on real work (wave 2 of the wrapper cut and next beans cut at deliberately varied sizes with
  pre-registered predictions; no synthetic data); 4 policy: drafters score candidate partitions by U and pick the best
  within overlap/budget/ratchet limits, plus caps (review-iteration cap, max concerns per slice); 5 feedback: the
  self-improvement audit tracks U, EV per slot-hour, entropy and risk separately and their correlation every audit;
  recalibrate lambda/mu; 6 port to HAC (planner/decomposer chooses slice size). OPEN DECISIONS: objective form (ratio vs
  mean-variance), binding resource weights (slot-hours, merge queue, maintainer attention, tokens), risk tolerance
  lambda/mu.
- 2026-12-10T06:40:56Z: Coordinator decisions (maintainer delegated, 2026-12-10; maintainer wants several formulas
  tested to find which maximises token use and impact while minimising time). GOAL: impact per wall-clock hour, with the
  token quota as a budget to use fully (unused quota is waste), not a cost to save. CANDIDATE FORMULAS to compare: F1
  value per time = actual EV / (slot-hours + merge-queue hours); F2 risk-adjusted = E[V] x P(clean) / (slot-hours +
  queue hours); F3 penalised = (E[V] - lambda*RISK - mu*ENTROPY) / (slot-hours + queue hours); F4 multi-resource = E[V]
  x P(clean) / (w_h*slot-hours + w_q*queue-hours + w_m*maintainer merges) with a bonus term for token-quota utilisation
  across the portfolio. PARAMETERS from data, not guesses: lambda = measured mean slot-hours lost per halt/re-cut x
  median EV per slot-hour; mu starts at 1 (EV units per unit of calibration-error SD) and is tuned; weights w from
  observed queue and merge latency. EVALUATION: backtest on past PRs (which formula's ranking of slice sizes best
  predicts realised EV per hour and token utilisation; rank correlation and regret), then forward test: alternate the
  winning two formulas across the next drafted beans (wrapper cut flows exports-b, w2-flow, w2-leaf, ratchet and the
  next audit beans), predictions recorded before launch; pick the winner after at least 10 forward flows; re-check every
  self-improvement audit.
- 2026-12-10T06:49:36Z: EV/entropy/risk audit of past flow PRs (docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md,
  per-PR CSV next to it): 718 merged calibrated PRs (HAC 592, COH 126; bands small 608, medium 80, large 30) plus 45
  closed. Portfolio EV/slot-h small 18.5, medium 7.1, large 5.2, but EV per PR is flat in size (rho -0.04) while slot-h
  ~ files^0.41, so the bounded per-PR EV favours splitting; lines/slot-h rise 181/264/935. Calibration is pessimistic in
  every band (+6.4/+3.5/+10.9); abs error grows with size (rho 0.38). Halt rate 0.22/0.51/0.77 all-time but 0.14/0.18 in
  December. Entropy-risk composite rho 0.53 [0.48,0.59]: coupled, not identical; re-cut, lost hours and coordinator
  failures are nearly independent of entropy. Best risk predictors: lines, files, predicted dS, predicted p_success,
  touch set, dispersion, concerns; concentration beats file count (>=15 files with <=2 concerns: EV/slot-h 12.5 vs 5.3).
  Merge-queue wait ~0; maintainer wait ~1 h per PR. Backtest: predicted EV carries most ranking signal (rho 0.48); F3
  (lambda from portfolio EV/slot-h, mu=1; rho 0.51, regret 0.32) and F4 (w_m=1; rho 0.52, regret 0.34) recommended for
  the forward test; all formulas correlate negatively with tokens/slot-h; differences within CIs. Policy: cap concerns
  not files, review stop rule at >4 iterations, rolling halt-rate ceiling 0.25.
- 2026-12-10T06:51:49Z: Sizing policy written into .agents/coordination.md 7b and .agents/self-improvement-audit.md 'How
  beans are sized': cap concerns not files (<=2 source dirs, one package, ~30 files for uniform work; >2 concerns: <=14
  files, <=1,000 lines), no splitting a uniform mechanical improvement to raise EV/slot-h, review stop rule >4
  iterations, rolling halt-rate ceiling 0.25 per band, F3 vs F4 forward test (paired regret, >=30 flows; drafters record
  both scores), maintainer ready-to-merge wait (~1 h/PR) + queue CI as the merge-queue cost, tokens a budget to use
  fully. Beans: 0909 (HAC calibrate: EV in proportion to the improvement, so splitting cannot inflate EV/slot-h), 0910
  (HAC review loop: iteration cap with re-scope and convergence metric; 0409/0901 checked, neither covers it).
- 2026-12-10T10:11:44Z: Maintainer decision 2026-12-10 ('yes sweeping change'): uniform mechanical improvements run as
  sweeps (drain window on the affected package, one solo PR up to ~150 files when uniform, prototype passes full suite,
  PR body states the rule); behavioural changes stay small (one concern; mixed: <=14 files/1,000 lines); module splits
  2-3 per PR. Written into AGENTS.md (ambitious bullet), .agents/coordination.md 7b + new 7c,
  .agents/self-improvement-audit.md 'How beans are sized'. Each sweep records predicted EV, files, P(clean), slot-hours
  for comparison with slices.

## Acceptance

- [x] Extensive audit of previous PRs: every merged and closed flow PR in both `holon-agentic-coder` and
      `holon-coherence` that has calibration data, one row per flow with file count, packages touched, predicted and
      actual EV, slot-hours, halts, resumes, re-cuts, review iterations, merge-queue wait, reverts; flows without data
      listed with the reason.
- [x] Entropy and risk measured as separate quantities per flow and per size band, with their correlation across PRs.
- [x] A fitted size -> EV per slot-hour, entropy and risk curve (with spread), and a statement of whether EV estimates
      are calibrated across sizes.
- [x] A recommended sizing policy (bands, risk bounds such as review-iteration caps) written into
      `.agents/coordination.md` 7b.
- [ ] A drafter/planner change that uses it: the drafter records predicted EV, file count and estimated P(clean finish)
      per intent and picks the slice with the highest risk-adjusted EV per slot-hour; the HAC planner/decomposer home is
      beaned for the port.
- [ ] `ecosystem_audit.py` reports the slice economics per repo: first cut delivered 2026-12-10 as
      `agent_loop.slice_economics` (EV per slot-hour overall and per band, calibration error per band, entropy, halt and
      resume rates, entropy-risk correlation); still to instrument: re-cut rate, review iterations and merge-queue wait
      (`gh` timeline), slot-hours of earlier attempts (the state file keeps only the latest run), diff dispersion,
      concerns per intent.

## Resolution
