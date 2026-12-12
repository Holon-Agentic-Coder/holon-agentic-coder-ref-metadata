# EV, entropy and risk vs slice size: audit of past flow PRs

Generated 2026-12-10T06:49:26Z (read-only analysis for bean 0908). Per-PR table:
[ev-entropy-risk-audit-2026-12-10T06-49-26Z.csv](ev-entropy-risk-audit-2026-12-10T06-49-26Z.csv). Sources: GitHub
GraphQL for every PR of Holon-Agentic-Coder/holon-agentic-coder (766) and holon-coherence (170) (files, lines, commits,
reviews, ready/draft and merge-queue timeline events); `holon-knowledge/ledger/{intents,plans,executions}.jsonl` plus
all `pending/` fragments on origin/main of both repos (HAC e24677ddd, COH ec459ee); the calibration rows of the
executions ledger (the same predicted/actual metrics the `plans/**/*_calibration.md` reports render);
`.agents/ledger/coordinator-failures.jsonl` (194 rows). No synthetic data; bootstrap CIs resample the real rows only.

## 1. Summary

**Sample.** 848 flow PRs (branch `I-...`): 803 merged, 45 closed unmerged. 719 merged PRs carry a calibration row; 718
are analysed (HAC 592, COH 126; coh#42 dropped at 340 slot-h). By code files: small (<15) 608, medium (15-30) 80, large
(>30) 30. Large-band results rest on 30 PRs (2 in December) and medium-band results on 80 (22 in December). Treat
large-band numbers as indicative only.

**Key findings**

1. **EV per slot-hour falls with size, but the measure is biased toward splitting.** Portfolio EV/slot-h: small 18.5,
   medium 7.1, large 5.2 (December: 20.3 / 6.5 / n=2). Per-PR median EV/h: 50.8 / 15.5 / 14.1. The per-PR log-log slope
   is weak and not significant (-0.10, CI [-0.23, 0.07]); Spearman(files, EV/slot-h) = -0.14 [-0.22, -0.07]. The cause
   is that **realised EV per PR does not depend on size** (rho -0.04; mean 47 / 37 / 50) while slot-hours grow
   sublinearly (slot-h proportional to files^0.41, CI [0.31, 0.53]). The calibrator scores impact per PR on a bounded
   scale, so splitting one improvement into N PRs earns about N times the EV for the same work. Delivered code per
   slot-hour rises with size (181 / 264 / 935 changed lines per slot-h). The apparent size penalty is partly an artefact
   of the value metric, not proof that small slices deliver more impact.
2. **Calibration.** Absolute EV error grows with size (median 7.7 / 17.9 / 20.8; rho 0.38; +5.9 per ln(files)). Signed
   error (actual minus predicted) is positive, i.e. pessimistic, in every band (+6.4 / +3.5 / +10.9; December +4.8 /
   +8.1). The 2026-12-10 note that small slices "land 1-3 below" holds only for the latest wave. Across all PRs, small
   slices are also under-predicted, though by less than large ones.
3. **Risk rises with size, but December data flattens the gradient.** Halt rate 0.22 / 0.51 / 0.77, extra review
   iterations 1.6 / 6.0 / 9.1, P(halt) +0.14 per ln(files) [0.11, 0.18]. In December the halt rate is 0.14 (small) vs
   0.18 (medium, n=22). Intent time is among the strongest predictors (rho -0.36 with composite risk): the engine has
   matured, so all-time numbers overstate current size risk.
4. **Entropy and risk are coupled, but not the same thing.** Spearman(composite entropy, composite risk) = 0.53 [0.48,
   0.59], about 28% shared rank variance. The coupling holds within model family (gemini 0.43, claude 0.51) and within
   bands. Re-cut, lost hours and coordinator-failure refs are almost independent of entropy (rho <= 0.13): those risks
   come from coordination (scope, overlap, briefs), not from outcome spread. 15 PRs are high-entropy/low-risk and 6 are
   low-entropy/high-risk; the latter are mostly small changes stuck in review-cap loops.
5. **Strongest predictors of risk.** Lines (0.38), files (0.38) and predicted dS (0.37, ex-ante); intent time (-0.36);
   predicted p_success (-0.35, ex-ante); touch-set size (0.34, ex-ante); diff dispersion (0.33); concerns (0.28).
   Predicted EV does not predict risk (0.07). Halt causes are dominated by review-loop non-convergence (review-cap in
   161 PR-cause rows), then tests (32), infra (20), conflicts (13), scope (7) and quota (4).
6. **Concentration matters more than file count.** At 15 or more files:
   - With 2 or fewer concerns: halt rate 0.48, 2.7 extra iterations, EV/slot-h 12.5.
   - With more than 2 concerns: halt rate 0.62, 7.7 extra iterations, EV/slot-h 5.3.

   Below 15 files, more than 2 concerns halves EV/slot-h (11.1 vs 21.3). A large mechanical change stays low-entropy.

7. **Queue.** GitHub merge-queue wait is effectively zero (median about 36 s, max 5.4 h). The real per-PR latency is the
   maintainer's ready-to-enqueue wait (median 0.9-1.0 h), and it does not depend on size. Every extra PR adds this fixed
   latency plus a post-merge pass and conflict exposure, none of which EV counts.
8. **Formula backtest (section 8).** Almost all of the ranking signal comes from predicted EV: B0 alone gives rho 0.48
   with realised EV/h.
   - F1, F2 and F4 add at most 0.04.
   - F3 with lambda built from the median per-PR EV/h (lambda about 293) over-weights risk (rho 0.39). With the
     portfolio EV/slot-h (lambda about 95) and mu=1 it ties for best: rho 0.51, regret 0.32, and the best within-band
     rho for medium (0.30) and large (0.51).
   - F4 with w_m=1 scores rho 0.52 and regret 0.34, with the least negative token correlation (-0.13).
   - mu in {0, 0.5, 1, 2} hardly changes F3.
   - Every formula correlates negatively with tokens per slot-hour (-0.11 to -0.20): they favour cheap, fast slices and
     do not push quota use. Tokens are measured on 163 PRs (executor only); the quota itself is NOT_MEASURED.
   - All differences between F1-F4 fall inside overlapping bootstrap CIs.

**Recommended sizing policy (for coordination.md 7b; not edited here).**

- **Cap concerns, not files.** One slice should cover one concern: at most 2 non-test source directories, one package,
  and diff dispersion below 1.5 bits.
  - Inside one concern, up to 30 code files is fine for uniform or mechanical work.
  - With more than 2 concerns, keep to 14 or fewer code files and 1000 or fewer lines, or split by concern.
- **Do not split a uniform mechanical improvement further** just to raise EV/slot-h. Until the calibrator scores impact
  in proportion to the delivered improvement (for example, wrappers removed), the per-PR EV metric rewards splitting
  artificially, while each extra PR costs about 1 h of maintainer latency, a post-merge pass and a conflict window.
- **Ex-ante risk gate.** Predicted dS, predicted p_success and touch-set size predict risk about as well as the realised
  size does. Flag for split-by-concern any slice with predicted p_success < 0.8, or predicted dS above the band median
  together with more than 2 concerns.
- **Review stop rule.** In December, total review iterations had p90 = 4 overall and 5 in the medium band. EV/slot-h
  falls from 14.7 (all PRs) to 6.1 (4 or more iterations) and 3.7 (10 or more). At more than 4 total iterations, halt
  and re-scope instead of iterating.
- **Halt-rate ceiling.** Track a rolling 20-PR halt rate per band (December: small 0.14, medium 0.18). Above 0.25 in a
  band, shrink that band's concern cap.
- **Forward test F3 and F4.** Use F3 (lambda = mean slot-h lost per bad outcome x portfolio EV/slot-h, mu = 1) and F4
  (w_m = 1). Ten forward flows cannot separate rho differences of about 0.03. Pre-register predictions and judge on
  paired regret over at least 30 flows, or decide on cost/simplicity at 10.

### Definitions

- **Size:** code files and lines (excluding `plans/`, `executions/`, `holon-knowledge/` generated artifacts), packages
  (`apps/<x>` or top-level directory), concerns (distinct non-test, non-markdown source directories), diff dispersion
  (Shannon entropy in bits of changed lines across directories).
- **Slot-hours:** wall clock from the intent's epoch (`I-<epoch>`, written by the wrapper at Stage 1) to the latest
  review-loop summary / ready-for-review event / PR creation, capped at merge. `slot_h_group` starts at the first intent
  of a re-cut group (same slug minus `-vN`/`-rN`).
- **Queue hours:** AddedToMergeQueue to merged. **Maintainer wait:** ready to enqueue.
- **ENTROPY (outcome uncertainty):** |predicted EV - actual EV|, its SD per band, |dS error|, diff dispersion, concerns,
  duration deviation |ln slot-h - band median ln slot-h|, and CV of slot-h per band. The composite is the mean
  percentile of EV error, dispersion and duration deviation.
- **RISK (probability x cost of a bad outcome):**
  - halts: failed, halted_for_human or sync_conflict summaries on the intent;
  - re-cut;
  - extra review iterations: total iterations minus 1;
  - review-loop restarts;
  - lost hours: re-cut wall clock plus re-execution span;
  - coordinator-failure refs;
  - bug EV drag > 0;
  - revert.

  The composite is the mean percentile of halts, extra iterations, restarts, lost hours and re-cut.

- **EV:** planner `predicted_metrics.ev` and calibrator `actual_metrics.ev` from the Stage 5 calibration row of the PR's
  execution branch. Actual EV is an LLM calibrator score, bounded per PR.

### NOT_MEASURED (with reason)

- **CI reruns:** Actions run attempts would need one API call per PR, about 850 calls under current host load. The proxy
  is `ci_fix` ledger actions (44 PRs) and commit counts in the CSV.
- **Tokens:** executor tokens only, on 163 PRs from late November onward. Review-loop and calibration tokens are not
  recorded. The token quota and its utilisation are not recorded at all.
- **Active slot occupancy:** slot-hours are wall clock and include parked or halted idle time; the checkpoint state file
  keeps only the latest run, and `todo/flow-*.log` files are not joined.
- **Re-cut linkage:** joined by slug base only, so re-cuts with a new slug are missed. Bean-to-PR linkage is not
  available; coordinator-failure refs are joined by PR number only, so bean-only refs are dropped.
- **Main breakage:** not joined to PRs. One revert found: HAC #159, reverted by #160.
- **Missing calibration rows:** 84 merged flow PRs (HAC 67, COH 17), mostly the earliest era. They and the 45 closed PRs
  are listed in the CSV with the reason; 88 non-flow or open PRs are listed too.
- **Counterfactual partitions:** each bean was cut once, so the backtest ranks realised slices; it cannot measure what
  the other cut of the same work would have delivered. That needs the prospective test (bean 0908 phase 3).

## 2. Sample

| repo | state  | calibration    | PRs |
| ---- | ------ | -------------- | --- |
| coh  | CLOSED | no-calibration | 10  |
| coh  | MERGED | calibrated     | 127 |
| coh  | MERGED | no-calibration | 17  |
| hac  | CLOSED | no-calibration | 35  |
| hac  | MERGED | calibrated     | 592 |
| hac  | MERGED | no-calibration | 67  |

Analysed set (merged, calibrated, slot-hours in (0,200)): **718** PRs (HAC 592, COH 126). Excluded as unmeasurable
slot-hours: coh#42 (340.7 h). Closed-unmerged flow PRs: 45 (no calibration; used only for waste/risk counts). Non-flow
or open PRs: 88 (listed in the CSV with the reason).

| intent month | model family | PRs |
| ------------ | ------------ | --- |
| 2026-10      | claude       | 20  |
| 2026-10      | gemini       | 10  |
| 2026-11      | claude       | 196 |
| 2026-11      | gemini       | 140 |
| 2026-11      | unknown      | 3   |
| 2026-12      | claude       | 175 |
| 2026-12      | gemini       | 174 |

Band sizes (code files = changed files outside plans/, executions/ and holon-knowledge/; generated flow artifacts
excluded):

| band         | merged+cal | closed |
| ------------ | ---------- | ------ |
| small <15    | 608        | 35     |
| medium 15-30 | 80         | 8      |
| large >30    | 30         | 2      |

## 3. Distributions by size band

### 3.1 By code files

| band         | n merged+cal | n closed | med files | med lines | mean EV pred | mean EV act | mean signed err (act-pred) | med abs EV err | SD signed err | med slot-h | CV slot-h | med maintainer-wait h | EV/slot-h (portfolio) | risk-adj EV/slot-h | med per-PR EV/h | halt rate | re-cut rate | mean extra review iters | lost h (re-cut+rework) |
| ------------ | ------------ | -------- | --------- | --------- | ------------ | ----------- | -------------------------- | -------------- | ------------- | ---------- | --------- | --------------------- | --------------------- | ------------------ | --------------- | --------- | ----------- | ----------------------- | ---------------------- |
| small <15    | 608          | 35       | 5.00      | 313.50    | 40.36        | 46.72       | 6.36                       | 7.73           | 11.26         | 0.68       | 3.06      | 0.95                  | 18.51                 | 17.84              | 50.82           | 0.22      | 0.03        | 1.61                    | 160.33                 |
| medium 15-30 | 80           | 8        | 19.00     | 937.50    | 33.86        | 37.33       | 3.47                       | 17.91          | 30.36         | 1.45       | 2.08      | 0.90                  | 7.10                  | 6.58               | 15.54           | 0.51      | 0.05        | 5.97                    | 9.80                   |
| large >30    | 30           | 2        | 44.00     | 4630.00   | 39.58        | 50.45       | 10.87                      | 20.81          | 32.00         | 2.53       | 1.44      | 0.77                  | 5.16                  | 5.16               | 14.13           | 0.77      | 0.00        | 9.14                    | 69.10                  |

### 3.2 By changed code lines

| band           | n merged+cal | n closed | med files | med lines | mean EV pred | mean EV act | mean signed err (act-pred) | med abs EV err | SD signed err | med slot-h | CV slot-h | med maintainer-wait h | EV/slot-h (portfolio) | risk-adj EV/slot-h | med per-PR EV/h | halt rate | re-cut rate | mean extra review iters | lost h (re-cut+rework) |
| -------------- | ------------ | -------- | --------- | --------- | ------------ | ----------- | -------------------------- | -------------- | ------------- | ---------- | --------- | --------------------- | --------------------- | ------------------ | --------------- | --------- | ----------- | ----------------------- | ---------------------- |
| lines <250     | 256          | 11       | 3.00      | 118.50    | 40.29        | 43.16       | 2.87                       | 4.56           | 8.34          | 0.58       | 3.56      | 0.85                  | 17.44                 | 17.12              | 52.68           | 0.17      | 0.02        | 1.15                    | 45.88                  |
| lines 250-1000 | 347          | 24       | 7         | 470       | 40.58        | 47.44       | 6.86                       | 10.92          | 15.97         | 0.86       | 2.54      | 0.99                  | 16.58                 | 15.68              | 46.31           | 0.30      | 0.05        | 2.42                    | 100.14                 |
| lines >1000    | 115          | 10       | 15        | 1897      | 35.12        | 46.91       | 11.79                      | 17.07          | 24.65         | 1.33       | 2.10      | 1.05                  | 8.67                  | 8.45               | 26.92           | 0.45      | 0.02        | 5.25                    | 93.22                  |

### 3.3 By code files, within model family (era control)

**gemini**

| band         | n merged+cal | n closed | med files | med lines | mean EV pred | mean EV act | mean signed err (act-pred) | med abs EV err | SD signed err | med slot-h | CV slot-h | med maintainer-wait h | EV/slot-h (portfolio) | risk-adj EV/slot-h | med per-PR EV/h | halt rate | re-cut rate | mean extra review iters | lost h (re-cut+rework) |
| ------------ | ------------ | -------- | --------- | --------- | ------------ | ----------- | -------------------------- | -------------- | ------------- | ---------- | --------- | --------------------- | --------------------- | ------------------ | --------------- | --------- | ----------- | ----------------------- | ---------------------- |
| small <15    | 304          | 35       | 4.00      | 323.50    | 42.89        | 48.35       | 5.46                       | 6.57           | 9.70          | 0.68       | 3.50      | 1.32                  | 19.27                 | 18.26              | 53.48           | 0.18      | 0.05        | 1.38                    | 91.55                  |
| medium 15-30 | 13           | 8        | 19        | 934       | 35.84        | 34.19       | -1.65                      | 0.74           | 24.36         | 1.87       | 2.07      | 0.72                  | 3.39                  | 2.20               | 5.73            | 0.46      | 0.23        | 6.80                    | 7.81                   |
| large >30    | 7            | 2        | 37        | 2723      | 64.58        | 59.65       | -4.94                      | 7.38           | 28.92         | 0.88       | 1.62      | 0.73                  | 13.25                 | 13.25              | 104.41          | 0.57      | 0.00        | 11.80                   | 0                      |

**claude**

| band         | n merged+cal | n closed | med files | med lines | mean EV pred | mean EV act | mean signed err (act-pred) | med abs EV err | SD signed err | med slot-h | CV slot-h | med maintainer-wait h | EV/slot-h (portfolio) | risk-adj EV/slot-h | med per-PR EV/h | halt rate | re-cut rate | mean extra review iters | lost h (re-cut+rework) |
| ------------ | ------------ | -------- | --------- | --------- | ------------ | ----------- | -------------------------- | -------------- | ------------- | ---------- | --------- | --------------------- | --------------------- | ------------------ | --------------- | --------- | ----------- | ----------------------- | ---------------------- |
| small <15    | 302          | 35       | 5.00      | 294.50    | 37.73        | 44.96       | 7.23                       | 8.93           | 12.59         | 0.69       | 2.60      | 0.69                  | 18.01                 | 17.68              | 46.89           | 0.26      | 0.02        | 1.79                    | 68.78                  |
| medium 15-30 | 67           | 8        | 19        | 938       | 33.48        | 37.94       | 4.46                       | 20.31          | 31.30         | 1.44       | 1.67      | 0.90                  | 8.78                  | 8.57               | 19.30           | 0.52      | 0.01        | 5.84                    | 1.99                   |
| large >30    | 22           | 2        | 63.50     | 5232.50   | 31.83        | 50.03       | 18.21                      | 26.46          | 29.65         | 3.53       | 1.30      | 0.64                  | 4.22                  | 4.22               | 10.50           | 0.82      | 0.00        | 8.91                    | 69.10                  |

### 3.4 Size curve (finer file bins, all analysed PRs)

| files | n   | mean EV act | EV/slot-h portfolio | med EV/h | med slot-h | halt rate | extra iters | med abs err | SD signed err | mean signed err |
| ----- | --- | ----------- | ------------------- | -------- | ---------- | --------- | ----------- | ----------- | ------------- | --------------- |
| 0-2   | 108 | 43.29       | 22.49               | 64.27    | 0.54       | 0.12      | 0.57        | 4.71        | 6.18          | 3.89            |
| 3-5   | 230 | 47.72       | 30.01               | 55.57    | 0.62       | 0.20      | 1.08        | 5.88        | 11.35         | 4.93            |
| 6-9   | 159 | 49.54       | 9.90                | 34.39    | 0.81       | 0.31      | 2.53        | 10.88       | 11.24         | 8.92            |
| 10-14 | 111 | 43.97       | 29.50               | 48.72    | 0.81       | 0.23      | 2.44        | 9.58        | 13.66         | 8.08            |
| 15-21 | 58  | 38.18       | 7.67                | 17.91    | 1.38       | 0.52      | 5.09        | 18.15       | 30.75         | 2.13            |
| 22-29 | 22  | 35.08       | 5.87                | 5.62     | 1.96       | 0.50      | 8.47        | 14.32       | 29.04         | 6.98            |
| 30-59 | 16  | 56.77       | 13.94               | 24.10    | 2.30       | 0.69      | 10.43       | 18.18       | 25.14         | 12.67           |
| 60-+  | 14  | 43.22       | 2.65                | 3.58     | 9.11       | 0.86      | 7.86        | 37.06       | 38.26         | 8.81            |

## 4. Fitted size relationships

| model                              | n   | intercept | slope per ln(files) | slope 95% bootstrap CI | R^2  |
| ---------------------------------- | --- | --------- | ------------------- | ---------------------- | ---- |
| EV actual ~ ln(files)              | 715 | 47.83     | -1.04               | [-3.607, 1.420]        | 0.00 |
| EV predicted ~ ln(files)           | 715 | 44.13     | -2.42               | [-4.150, -0.749]       | 0.01 |
| ln(slot-h) ~ ln(files)             | 715 | -0.75     | 0.41                | [0.306, 0.528]         | 0.09 |
| ln(EV/slot-h) ~ ln(files) [EV>0]   | 650 | 3.62      | -0.10               | [-0.233, 0.070]        | 0.00 |
| P(halt) ~ ln(files) (linear prob.) | 715 | 0.02      | 0.14                | [0.105, 0.177]         | 0.08 |
| extra review iters ~ ln(files)     | 679 | -1.10     | 1.92                | [1.331, 2.731]         | 0.10 |
| abs EV err ~ ln(files)             | 715 | 0.54      | 5.87                | [4.585, 7.097]         | 0.18 |
| signed EV err ~ ln(files)          | 715 | 3.70      | 1.38                | [-0.756, 3.267]        | 0.01 |
| ln(EV/slot-h) ~ ln(files) [gemini] | 309 | 3.48      | -0.04               | [-0.352, 0.279]        | 0.00 |
| ln(slot-h) ~ ln(files) [gemini]    | 323 | -0.61     | 0.35                | [0.158, 0.577]         | 0.06 |
| P(halt) ~ ln(files) [gemini]       | 323 | 0.08      | 0.07                | [0.005, 0.135]         | 0.02 |
| signed EV err ~ ln(files) [gemini] | 323 | 6.40      | -0.91               | [-3.616, 1.458]        | 0.00 |
| ln(EV/slot-h) ~ ln(files) [claude] | 339 | 3.78      | -0.15               | [-0.314, 0.041]        | 0.01 |
| ln(slot-h) ~ ln(files) [claude]    | 389 | -0.91     | 0.46                | [0.339, 0.612]         | 0.12 |
| P(halt) ~ ln(files) [claude]       | 389 | 0.03      | 0.15                | [0.115, 0.195]         | 0.11 |
| signed EV err ~ ln(files) [claude] | 389 | 2.50      | 2.39                | [-0.412, 4.880]        | 0.02 |

## 5. Entropy vs risk

Spearman rho with 95% bootstrap CI (400 resamples of the real rows). Composite entropy = mean percentile of abs EV
error, diff dispersion and duration deviation (|ln slot-h - band median|); composite risk = mean percentile of halts,
extra review iterations, review-loop restarts, lost hours and re-cut.

| entropy measure      | risk measure         | n   | rho   | 95% CI        |
| -------------------- | -------------------- | --- | ----- | ------------- |
| abs EV err           | halts                | 718 | 0.29  | [0.21, 0.36]  |
| abs EV err           | re-cut               | 718 | 0.03  | [-0.04, 0.10] |
| abs EV err           | extra review iters   | 682 | 0.39  | [0.31, 0.46]  |
| abs EV err           | review-loop restarts | 718 | 0.16  | [0.09, 0.25]  |
| abs EV err           | lost h               | 718 | 0.10  | [0.02, 0.18]  |
| abs EV err           | CF ledger refs       | 718 | 0.03  | [-0.03, 0.10] |
| abs EV err           | bug EV drag>0        | 718 | 0.15  | [0.09, 0.20]  |
| abs EV err           | RISK composite       | 718 | 0.39  | [0.32, 0.45]  |
| abs dS err           | halts                | 718 | 0.15  | [0.07, 0.23]  |
| abs dS err           | re-cut               | 718 | 0.10  | [0.05, 0.15]  |
| abs dS err           | extra review iters   | 682 | 0.27  | [0.21, 0.35]  |
| abs dS err           | review-loop restarts | 718 | 0.07  | [-0.01, 0.15] |
| abs dS err           | lost h               | 718 | 0.16  | [0.09, 0.22]  |
| abs dS err           | CF ledger refs       | 718 | 0.03  | [-0.04, 0.10] |
| abs dS err           | bug EV drag>0        | 718 | 0.09  | [-0.01, 0.18] |
| abs dS err           | RISK composite       | 718 | 0.28  | [0.21, 0.35]  |
| diff dispersion bits | halts                | 718 | 0.28  | [0.21, 0.34]  |
| diff dispersion bits | re-cut               | 718 | 0.11  | [0.04, 0.17]  |
| diff dispersion bits | extra review iters   | 682 | 0.29  | [0.22, 0.37]  |
| diff dispersion bits | review-loop restarts | 718 | 0.18  | [0.11, 0.25]  |
| diff dispersion bits | lost h               | 718 | 0.13  | [0.06, 0.21]  |
| diff dispersion bits | CF ledger refs       | 718 | -0.01 | [-0.08, 0.05] |
| diff dispersion bits | bug EV drag>0        | 718 | 0.14  | [0.09, 0.20]  |
| diff dispersion bits | RISK composite       | 718 | 0.33  | [0.26, 0.39]  |
| concerns             | halts                | 718 | 0.28  | [0.19, 0.35]  |
| concerns             | re-cut               | 718 | 0.09  | [0.02, 0.16]  |
| concerns             | extra review iters   | 682 | 0.25  | [0.16, 0.32]  |
| concerns             | review-loop restarts | 718 | 0.18  | [0.12, 0.27]  |
| concerns             | lost h               | 718 | 0.12  | [0.05, 0.19]  |
| concerns             | CF ledger refs       | 718 | 0.01  | [-0.06, 0.08] |
| concerns             | bug EV drag>0        | 718 | 0.17  | [0.09, 0.23]  |
| concerns             | RISK composite       | 718 | 0.28  | [0.20, 0.35]  |
| duration deviation   | halts                | 718 | 0.29  | [0.22, 0.36]  |
| duration deviation   | re-cut               | 718 | -0.02 | [-0.10, 0.06] |
| duration deviation   | extra review iters   | 682 | 0.25  | [0.18, 0.32]  |
| duration deviation   | review-loop restarts | 718 | 0.29  | [0.22, 0.37]  |
| duration deviation   | lost h               | 718 | 0.08  | [-0.01, 0.17] |
| duration deviation   | CF ledger refs       | 718 | 0.04  | [-0.04, 0.12] |
| duration deviation   | bug EV drag>0        | 718 | -0.00 | [-0.10, 0.10] |
| duration deviation   | RISK composite       | 718 | 0.27  | [0.20, 0.35]  |
| ENTROPY composite    | halts                | 718 | 0.42  | [0.36, 0.49]  |
| ENTROPY composite    | re-cut               | 718 | 0.07  | [0.00, 0.14]  |
| ENTROPY composite    | extra review iters   | 682 | 0.48  | [0.42, 0.54]  |
| ENTROPY composite    | review-loop restarts | 718 | 0.32  | [0.26, 0.38]  |
| ENTROPY composite    | lost h               | 718 | 0.14  | [0.05, 0.22]  |
| ENTROPY composite    | CF ledger refs       | 718 | 0.03  | [-0.04, 0.11] |
| ENTROPY composite    | bug EV drag>0        | 718 | 0.15  | [0.11, 0.20]  |
| ENTROPY composite    | RISK composite       | 718 | 0.50  | [0.45, 0.56]  |

### 5.1 Size vs entropy, risk and value

| size measure | outcome              | n   | rho   | 95% CI         |
| ------------ | -------------------- | --- | ----- | -------------- |
| files        | abs EV err           | 718 | 0.38  | [0.32, 0.45]   |
| files        | abs dS err           | 718 | 0.44  | [0.37, 0.50]   |
| files        | diff dispersion bits | 718 | 0.58  | [0.52, 0.63]   |
| files        | concerns             | 718 | 0.53  | [0.46, 0.58]   |
| files        | duration deviation   | 718 | 0.08  | [0.01, 0.15]   |
| files        | ENTROPY composite    | 718 | 0.53  | [0.48, 0.58]   |
| files        | halts                | 718 | 0.29  | [0.22, 0.37]   |
| files        | re-cut               | 718 | 0.08  | [0.03, 0.12]   |
| files        | extra review iters   | 682 | 0.38  | [0.31, 0.44]   |
| files        | review-loop restarts | 718 | 0.21  | [0.14, 0.29]   |
| files        | lost h               | 718 | 0.12  | [0.05, 0.19]   |
| files        | CF ledger refs       | 718 | -0.00 | [-0.07, 0.06]  |
| files        | bug EV drag>0        | 718 | 0.15  | [0.09, 0.21]   |
| files        | RISK composite       | 718 | 0.38  | [0.32, 0.45]   |
| files        | EV actual            | 718 | -0.04 | [-0.12, 0.04]  |
| files        | EV predicted         | 718 | -0.19 | [-0.27, -0.12] |
| files        | EV/slot-h            | 718 | -0.19 | [-0.27, -0.11] |
| files        | slot-h               | 718 | 0.25  | [0.19, 0.32]   |
| files        | signed EV err        | 718 | 0.30  | [0.23, 0.38]   |
| lines        | abs EV err           | 718 | 0.45  | [0.39, 0.52]   |
| lines        | abs dS err           | 718 | 0.39  | [0.31, 0.46]   |
| lines        | diff dispersion bits | 718 | 0.30  | [0.22, 0.37]   |
| lines        | concerns             | 718 | 0.22  | [0.13, 0.29]   |
| lines        | duration deviation   | 718 | 0.12  | [0.04, 0.19]   |
| lines        | ENTROPY composite    | 718 | 0.44  | [0.38, 0.51]   |
| lines        | halts                | 718 | 0.26  | [0.19, 0.33]   |
| lines        | re-cut               | 718 | 0.03  | [-0.02, 0.08]  |
| lines        | extra review iters   | 682 | 0.40  | [0.33, 0.47]   |
| lines        | review-loop restarts | 718 | 0.21  | [0.13, 0.28]   |
| lines        | lost h               | 718 | 0.10  | [0.04, 0.17]   |
| lines        | CF ledger refs       | 718 | -0.03 | [-0.10, 0.05]  |
| lines        | bug EV drag>0        | 718 | 0.12  | [0.05, 0.18]   |
| lines        | RISK composite       | 718 | 0.38  | [0.31, 0.45]   |
| lines        | EV actual            | 718 | 0.09  | [0.02, 0.18]   |
| lines        | EV predicted         | 718 | -0.09 | [-0.16, -0.02] |
| lines        | EV/slot-h            | 718 | -0.16 | [-0.23, -0.08] |
| lines        | slot-h               | 718 | 0.28  | [0.21, 0.35]   |
| lines        | signed EV err        | 718 | 0.42  | [0.35, 0.49]   |
| packages     | abs EV err           | 718 | 0.03  | [-0.06, 0.11]  |
| packages     | abs dS err           | 718 | 0.19  | [0.11, 0.26]   |
| packages     | diff dispersion bits | 718 | 0.37  | [0.31, 0.43]   |
| packages     | concerns             | 718 | 0.36  | [0.29, 0.42]   |
| packages     | duration deviation   | 718 | 0.13  | [0.06, 0.19]   |
| packages     | ENTROPY composite    | 718 | 0.25  | [0.18, 0.32]   |
| packages     | halts                | 718 | 0.16  | [0.08, 0.23]   |
| packages     | re-cut               | 718 | 0.05  | [-0.02, 0.13]  |
| packages     | extra review iters   | 682 | 0.14  | [0.07, 0.22]   |
| packages     | review-loop restarts | 718 | 0.09  | [0.01, 0.17]   |
| packages     | lost h               | 718 | 0.08  | [0.01, 0.16]   |
| packages     | CF ledger refs       | 718 | -0.00 | [-0.08, 0.08]  |
| packages     | bug EV drag>0        | 718 | 0.03  | [-0.05, 0.12]  |
| packages     | RISK composite       | 718 | 0.16  | [0.09, 0.23]   |
| packages     | EV actual            | 718 | -0.17 | [-0.24, -0.09] |
| packages     | EV predicted         | 718 | -0.31 | [-0.37, -0.23] |
| packages     | EV/slot-h            | 718 | -0.26 | [-0.33, -0.19] |
| packages     | slot-h               | 718 | -0.07 | [-0.15, 0.00]  |
| packages     | signed EV err        | 718 | 0.03  | [-0.05, 0.10]  |

### 5.2 Entropy-risk coupling within model family and band

| family / band         | n   | rho(entropy, risk) | 95% CI        |
| --------------------- | --- | ------------------ | ------------- |
| gemini / small <15    | 304 | 0.42               | [0.31, 0.51]  |
| gemini / medium 15-30 | 13  | -0.01              | [-0.56, 0.50] |
| gemini / large >30    | 7   | NOT_MEASURED (n<8) | -             |
| gemini / all          | 324 | 0.43               | [0.32, 0.53]  |
| claude / small <15    | 302 | 0.44               | [0.35, 0.52]  |
| claude / medium 15-30 | 67  | 0.30               | [0.05, 0.51]  |
| claude / large >30    | 22  | 0.54               | [0.10, 0.82]  |
| claude / all          | 391 | 0.51               | [0.43, 0.58]  |

### 5.3 Divergent cases (entropy and risk disagree)

High entropy (>=0.70) with low risk (<=0.45): 15 PRs; low entropy (<=0.40) with high risk (>=0.70): 6 PRs (of 718).
Examples:

| PR      | files | lines | entropy score | risk score | abs EV err | halts | extra iters  | halt causes | title                                                                  |
| ------- | ----- | ----- | ------------- | ---------- | ---------- | ----- | ------------ | ----------- | ---------------------------------------------------------------------- |
| hac#615 | 26    | 993   | 0.95          | 0.39       | 20.31      | 0     | 0            | -           | feat(hac): Nineteen functions in the sandbox executor package have a c |
| hac#102 | 19    | 2196  | 0.84          | 0.43       | 32.50      | 0     | NOT_MEASURED | -           | fix(review-loop): decide Stage 4 by the real reviewer ensemble and dro |
| hac#602 | 12    | 222   | 0.81          | 0.39       | 13.14      | 0     | 0            | -           | feat(hac): Today a flow re-cut after a halted first attempt (for examp |
| hac#99  | 15    | 400   | 0.81          | 0.43       | 24.98      | 0     | NOT_MEASURED | -           | test: run the unit suite in parallel and make test git hermetic and ch |
| hac#104 | 6     | 261   | 0.79          | 0.43       | 19.47      | 0     | NOT_MEASURED | -           | fix(agent-runner): pass the Claude permission bypass as CLI parameters |
| hac#109 | 9     | 1181  | 0.78          | 0.43       | 25.60      | 0     | NOT_MEASURED | -           | ci: add a CI timing regression gate to every workflow job              |
| coh#141 | 9     | 390   | 0.27          | 0.88       | 0.98       | 1     | 2            | scope       | feat(coh): Measured on main 62c5c14: an AST pass over src/ and scripts |
| coh#95  | 1     | 160   | 0.35          | 0.76       | 0.11       | 2     | 11           | review-cap  | feat(coherence): tests/test_import_cycle_ratchet.py currently skips al |
| hac#523 | 4     | 1801  | 0.37          | 0.74       | 7.63       | 2     | 5            | review-cap  | feat(hac): Split test_host_worktree_sandbox and test_ci_bookkeeping_ga |
| hac#729 | 2     | 190   | 0.36          | 0.74       | 0.14       | 2     | 5            | review-cap  | feat(hac): pr held on unverified ci                                    |
| coh#48  | 16    | 478   | 0.25          | 0.74       | 0.06       | 2     | 5            | review-cap  | feat(coherence): Python modules and tests in the parsers and providers |
| coh#67  | 3     | 778   | 0.34          | 0.70       | 0.01       | 1     | 5            | tests       | feat(coherence): src/holon_coherence/proxy/dashboard.py embeds a 378-l |

## 6. Predictors of risk

| predictor                     | n   | rho vs RISK composite | CI             | rho vs halts | CI             | rho vs extra iters | CI             |
| ----------------------------- | --- | --------------------- | -------------- | ------------ | -------------- | ------------------ | -------------- |
| lines                         | 718 | 0.38                  | [0.32, 0.44]   | 0.26         | [0.20, 0.33]   | 0.40               | [0.32, 0.47]   |
| files                         | 718 | 0.38                  | [0.31, 0.44]   | 0.29         | [0.22, 0.36]   | 0.38               | [0.31, 0.45]   |
| predicted dS (ex-ante)        | 718 | 0.37                  | [0.31, 0.43]   | 0.23         | [0.16, 0.30]   | 0.37               | [0.31, 0.44]   |
| intent time (later=higher)    | 718 | -0.36                 | [-0.42, -0.30] | -0.37        | [-0.44, -0.30] | -0.35              | [-0.41, -0.27] |
| predicted p_success (ex-ante) | 718 | -0.35                 | [-0.41, -0.28] | -0.20        | [-0.28, -0.12] | -0.39              | [-0.45, -0.32] |
| touch-set size (ex-ante)      | 617 | 0.34                  | [0.26, 0.41]   | 0.22         | [0.15, 0.29]   | 0.32               | [0.25, 0.40]   |
| diff dispersion               | 718 | 0.33                  | [0.26, 0.40]   | 0.28         | [0.22, 0.35]   | 0.29               | [0.23, 0.37]   |
| concerns                      | 718 | 0.28                  | [0.21, 0.35]   | 0.28         | [0.20, 0.37]   | 0.25               | [0.17, 0.32]   |
| claude family (1/0)           | 718 | 0.17                  | [0.10, 0.23]   | 0.16         | [0.10, 0.23]   | 0.21               | [0.12, 0.28]   |
| packages                      | 718 | 0.16                  | [0.09, 0.22]   | 0.16         | [0.08, 0.23]   | 0.14               | [0.07, 0.22]   |
| admission overrides (overlap) | 718 | 0.12                  | [0.03, 0.20]   | 0.19         | [0.09, 0.27]   | 0.12               | [0.02, 0.20]   |
| plan refreshes (main moved)   | 718 | 0.11                  | [0.04, 0.18]   | 0.11         | [0.02, 0.19]   | 0.10               | [0.03, 0.17]   |
| predicted EV (ex-ante)        | 718 | 0.07                  | [0.00, 0.14]   | 0.06         | [-0.02, 0.13]  | 0.03               | [-0.06, 0.10]  |

Halt causes (keyword-classified from failed/halted ledger summary text; one PR can carry several):

| cause      | small <15 | medium 15-30 | large >30 |
| ---------- | --------- | ------------ | --------- |
| conflict   | 3         | 7            | 3         |
| infra      | 7         | 7            | 6         |
| other      | 4         | 1            | 1         |
| quota      | 3         | 1            | 0         |
| review-cap | 105       | 35           | 21        |
| scope      | 5         | 2            | 0         |
| tests      | 21        | 6            | 5         |

Coordinator-failure ledger entries joined to a PR by PR number, by category and band (bean-only refs cannot be joined to
a PR):

| category           | small <15 | medium 15-30 | large >30 |
| ------------------ | --------- | ------------ | --------- |
| bookkeeping        | 3         | 0            | 1         |
| brief              | 18        | 0            | 1         |
| conflict-handling  | 5         | 0            | 0         |
| intent-scope       | 31        | 5            | 0         |
| measurement        | 2         | 0            | 0         |
| overlap-scheduling | 9         | 1            | 1         |
| post-merge         | 6         | 1            | 0         |
| readiness-check    | 17        | 5            | 2         |
| resume-checkpoint  | 6         | 0            | 0         |
| verification       | 4         | 0            | 0         |

Closed (unmerged) flow PRs by band: small <15: 35, medium 15-30: 8, large >30: 2; lower-bound slot-hours consumed
(intent start to PR open): small <15: 50.3 h, medium 15-30: 9.9 h, large >30: 0.8 h.

## 7. Outliers and causes

### 7.1 Longest slot-hours

| PR      | band         | files | lines | slot-h | EV pred | EV act | halts | extra iters | halt causes                     | CF refs                 | family | title                                                                  |
| ------- | ------------ | ----- | ----- | ------ | ------- | ------ | ----- | ----------- | ------------------------------- | ----------------------- | ------ | ---------------------------------------------------------------------- |
| hac#460 | medium 15-30 | 15    | 1026  | 80.04  | 53.69   | 69.66  | 0     | 1           | -                               | -                       | gemini | feat(hac): Per-runner mount rules, default settings, and model-discove |
| coh#96  | small <15    | 9     | 935   | 76.16  | -2.00   | -0.07  | 4     | 37          | infra;tests                     | -                       | gemini | feat(coherence): Add a fail-closed bookkeeping-only PR CI gate in scri |
| hac#457 | small <15    | 8     | 9     | 74.47  | 44.04   | 50.24  | 2     | 9           | quota                           | CF-0082:intent-scope    | gemini | feat(hac): scripts/measure_deleted_why_comments.py identifies 10 unmat |
| hac#458 | small <15    | 7     | 14    | 74.22  | 37.20   | 42.66  | 2     | 6           | infra;review-cap                | -                       | gemini | feat(hac): scripts/measure_deleted_why_comments.py identifies 14 unmat |
| coh#95  | small <15    | 1     | 160   | 71.50  | 0.26    | 0.37   | 2     | 11          | review-cap                      | -                       | gemini | feat(coherence): tests/test_import_cycle_ratchet.py currently skips al |
| hac#612 | small <15    | 8     | 287   | 60.90  | 47.40   | 55.71  | 1     | 2           | review-cap                      | -                       | claude | feat(hac): Correct the planner's predicted EV with the median residual |
| hac#202 | large >30    | 249   | 13695 | 45.87  | 27.70   | 63.29  | 4     | 6           | infra;review-cap                | -                       | claude | feat(touchset): Running several flows concurrently on overlapping file |
| hac#206 | large >30    | 357   | 5612  | 43.77  | 33.50   | -37.51 | 4     | 4           | conflict;infra;other;review-cap | -                       | claude | feat(shortref): A flow branch is I-{epoch}-{slug}/P-{epoch}-{hex}-{age |
| hac#230 | large >30    | 118   | 6391  | 42.01  | 45.80   | 71.19  | 7     | 54          | infra;review-cap;tests          | -                       | claude | feat(review): Two Stage 4 outcome defects. (A) On consensus approval t |
| hac#283 | large >30    | 301   | 18648 | 38.36  | 4.80    | 57.74  | 3     | 11          | infra;tests                     | -                       | claude | feat(resolve): When a flow branch conflicts with its target branch, th |
| coh#145 | small <15    | 0     | 0     | 35.85  | -0.41   | -0.03  | 0     | 0           | -                               | -                       | claude | chore(calibration): calibration for merged PR #124                     |
| hac#604 | medium 15-30 | 21    | 483   | 32.93  | 38.42   | 59.89  | 0     | 1           | -                               | CF-0140:readiness-check | claude | feat(hac): Antigravity quota ladder uses only models agy recognises    |

### 7.2 Largest abs EV error

| PR      | band         | files | lines | slot-h | EV pred | EV act | halts | extra iters  | halt causes                     | CF refs | family | title                                                                  |
| ------- | ------------ | ----- | ----- | ------ | ------- | ------ | ----- | ------------ | ------------------------------- | ------- | ------ | ---------------------------------------------------------------------- |
| hac#133 | small <15    | 4     | 562   | 1.82   | 91.71   | -2.21  | 1     | 24           | review-cap                      | -       | gemini | feat(treat): Treat knowledge and wisdom facts as immutable append-only |
| hac#146 | medium 15-30 | 26    | 2612  | 2.11   | 74.88   | -8.48  | 2     | 6            | review-cap                      | -       | gemini | feat(unique): Plan IDs (P-{timestamp}-{agent}-{model}) and execution I |
| hac#219 | large >30    | 41    | 4299  | 21.81  | 66.11   | -9.11  | 6     | 39           | review-cap;tests                | -       | gemini | feat(checkpoint): Checkpoint persistence and migration (save_checkpoin |
| hac#125 | small <15    | 6     | 1342  | 5.27   | 64.91   | -8.92  | 1     | 0            | review-cap                      | -       | gemini | feat(stage): Put resolution inside the flow engine's Stage 4 review lo |
| hac#206 | large >30    | 357   | 5612  | 43.77  | 33.50   | -37.51 | 4     | 4            | conflict;infra;other;review-cap | -       | claude | feat(shortref): A flow branch is I-{epoch}-{slug}/P-{epoch}-{hex}-{age |
| hac#224 | medium 15-30 | 15    | 951   | 0.99   | 63.70   | -7.11  | 2     | 6            | review-cap                      | -       | claude | feat(review): The Stage 4 review loop writes rows to holon-knowledge/l |
| hac#166 | medium 15-30 | 19    | 653   | 1.04   | 42.72   | -24.31 | 2     | 9            | conflict;review-cap             | -       | claude | feat(refcap): A decomposed flow builds branch names that exceed GitHub |
| hac#117 | medium 15-30 | 21    | 2706  | 3.66   | 41.45   | -24.56 | 1     | NOT_MEASURED | other                           | -       | claude | refactor(cli): split cli into self-registering command modules (Bean 0 |
| hac#148 | medium 15-30 | 16    | 862   | 0.93   | 28.58   | -36.65 | 2     | 6            | review-cap                      | -       | claude | feat(resolver): The Stage 4 resolver's pre-push verification (_verify_ |
| hac#197 | small <15    | 12    | 675   | 0.74   | 44.50   | -19.81 | 2     | 4            | review-cap                      | -       | claude | feat(calbrnch): On a decomposed flow, Stage 5 calibration failed with  |
| hac#211 | medium 15-30 | 18    | 905   | 0.96   | 44.16   | -18.21 | 2     | 1            | conflict;review-cap             | -       | claude | feat(refresh): A flow refused at Stage 3 admission because its touch s |
| hac#187 | medium 15-30 | 26    | 864   | 5.55   | 33.16   | -28.71 | 3     | 9            | review-cap;tests                | -       | claude | feat(measure): The flow documents that Stage 3 carries the executor co |

### 7.3 Most halts

| PR      | band         | files | lines | slot-h | EV pred | EV act | halts | extra iters | halt causes                     | CF refs | family  | title                                                                  |
| ------- | ------------ | ----- | ----- | ------ | ------- | ------ | ----- | ----------- | ------------------------------- | ------- | ------- | ---------------------------------------------------------------------- |
| hac#260 | large >30    | 67    | 7708  | 13.01  | 19.15   | 57.69  | 9     | 9           | infra;review-cap;tests          | -       | claude  | feat(github): The flow package issues GitHub CLI calls from many modul |
| hac#169 | medium 15-30 | 15    | 173   | 20.59  | 38.10   | -14.31 | 7     | 28          | review-cap                      | -       | claude  | feat(ids): Two flows that start within the same second produce identic |
| hac#184 | medium 15-30 | 17    | 532   | 3.52   | 39.59   | -20.41 | 7     | 31          | review-cap;scope;tests          | -       | claude  | feat(calsync): Stage 5 created the calibrated branch from the local ex |
| hac#230 | large >30    | 118   | 6391  | 42.01  | 45.80   | 71.19  | 7     | 54          | infra;review-cap;tests          | -       | claude  | feat(review): Two Stage 4 outcome defects. (A) On consensus approval t |
| hac#143 | small <15    | 11    | 1192  | 12.56  | 47.66   | 66.63  | 6     | 36          | review-cap                      | -       | claude  | feat(persist): Persist the Stage 4 review loop sandbox across iteratio |
| hac#174 | small <15    | 7     | 421   | 4.80   | 35.20   | -13.31 | 6     | 18          | infra;other;review-cap;tests    | -       | claude  | feat(stubfetch): The test tests/flow/stages/test_children.py::TestChil |
| hac#219 | large >30    | 41    | 4299  | 21.81  | 66.11   | -9.11  | 6     | 39          | review-cap;tests                | -       | gemini  | feat(checkpoint): Checkpoint persistence and migration (save_checkpoin |
| hac#229 | small <15    | 8     | 449   | 12.11  | 46.80   | 54.94  | 6     | 10          | conflict;review-cap;tests       | -       | unknown | feat(antigravity): Two defects affect containerised antigravity-agent  |
| hac#268 | small <15    | 11    | 373   | 17.04  | 61.88   | 67.77  | 6     | 50          | infra;review-cap                | -       | gemini  | feat(claude): Claude Code has an experimental code mode, switched on w |
| hac#275 | medium 15-30 | 22    | 2652  | 13.03  | 18.21   | 63.47  | 6     | 26          | conflict;infra;review-cap;tests | -       | claude  | feat(unit): The unit suite of apps/sandbox-executor has 6,638 cases wh |
| hac#170 | medium 15-30 | 17    | 634   | 1.54   | 40.75   | -13.31 | 5     | 14          | review-cap                      | -       | claude  | feat(creds): HOLON_AGENT_KEY is the generic credential channel and, fo |
| hac#222 | medium 15-30 | 22    | 247   | 16.50  | 72.94   | 78.21  | 5     | 38          | infra;review-cap                | -       | gemini  | feat(purge): The gemini-agent runner has been superseded by antigravit |

### 7.4 Largest PRs (code files)

| PR      | band      | files | lines | slot-h | EV pred | EV act | halts | extra iters | halt causes                     | CF refs                                                   | family  | title                                                                  |
| ------- | --------- | ----- | ----- | ------ | ------- | ------ | ----- | ----------- | ------------------------------- | --------------------------------------------------------- | ------- | ---------------------------------------------------------------------- |
| hac#344 | large >30 | 2920  | 88965 | 10.42  | 39.27   | 48.64  | 1     | 3           | review-cap                      | CF-0016:readiness-check;CF-0018:brief;CF-0020:bookkeeping | claude  | feat(prune): holon-knowledge/kb/failure_modes/ holds about 3,435 KB-fa |
| hac#206 | large >30 | 357   | 5612  | 43.77  | 33.50   | -37.51 | 4     | 4           | conflict;infra;other;review-cap | -                                                         | claude  | feat(shortref): A flow branch is I-{epoch}-{slug}/P-{epoch}-{hex}-{age |
| hac#283 | large >30 | 301   | 18648 | 38.36  | 4.80    | 57.74  | 3     | 11          | infra;tests                     | -                                                         | claude  | feat(resolve): When a flow branch conflicts with its target branch, th |
| hac#202 | large >30 | 249   | 13695 | 45.87  | 27.70   | 63.29  | 4     | 6           | infra;review-cap                | -                                                         | claude  | feat(touchset): Running several flows concurrently on overlapping file |
| hac#314 | large >30 | 210   | 11295 | 22.52  | 16.46   | 61.44  | 0     | 1           | -                               | -                                                         | claude  | feat(ledger): Every flow appends rows to the same three canonical ledg |
| hac#131 | large >30 | 164   | 7995  | 0.47   | 85.08   | 92.46  | 1     | 0           | review-cap                      | -                                                         | gemini  | feat(fix): Fix resolver run_turn argument signature in review_loop.py  |
| hac#334 | large >30 | 155   | 12777 | 7.80   | 4.45    | 57.39  | 0     | 6           | -                               | -                                                         | claude  | feat(no): Stage 4 and Stage 5 currently re-run the full 3-reviewer ens |
| hac#230 | large >30 | 118   | 6391  | 42.01  | 45.80   | 71.19  | 7     | 54          | infra;review-cap;tests          | -                                                         | claude  | feat(review): Two Stage 4 outcome defects. (A) On consensus approval t |
| hac#238 | large >30 | 100   | 4853  | 0.60   | 48.80   | 60.44  | 1     | 1           | review-cap                      | -                                                         | claude  | feat(cli): Remove the --skip-review option from the holon flow runner. |
| hac#176 | large >30 | 90    | 4822  | 0.76   | 47.95   | 56.06  | 1     | 6           | review-cap                      | -                                                         | claude  | feat(scrubcreds): Four tests in apps/sandbox-executor/tests/test_cli.p |
| hac#147 | large >30 | 73    | 27558 | 1.00   | 27.39   | -32.01 | 2     | 8           | review-cap                      | -                                                         | claude  | feat(split): Split apps/sandbox-executor/src/sandbox_executor/flow.py  |
| hac#165 | large >30 | 69    | 5645  | 0.66   | 35.00   | -4.91  | 2     | 1           | conflict;review-cap             | -                                                         | unknown | feat(worktree): Only part of the flow works in the host-provisioned wo |

## 8. Formula backtest

Scores use only ex-ante inputs: planner predicted EV, plan touch-set size, and estimates from PRs merged before the
intent started. T = band median slot-h, Q = band median queue-h, M = band median maintainer wait, P(clean) = 1 - band
rate of halt/re-cut/revert, RISK = band bad-outcome rate, ENTROPY = band SD of signed EV error, U = band median tokens
per slot-h over p90 (0 where unmeasured). The target is realised EV / (slot-h + queue-h). Regret: on each UTC day with
at least 4 PRs, the top half by score is compared with the hindsight top half, normalised so 0 = best and 1 = worst.

Backtest set: 688 merged calibrated PRs with at least 30 earlier merges to estimate from (expanding window, estimates
use only PRs merged before the intent started). Ex-ante size = plan touch-set size (n with a touch set: 617); PRs
without one use the global prior.

Parameters at the end of the window: lambda = 6.51 slot-h lost per bad outcome x 45.0 median EV/slot-h = 292.9 EV units
per expected bad outcome (variant with the portfolio EV/slot-h 14.5: lambda = 94.7); band SD of signed EV error (the
entropy term) = 25.2; P(clean) by touch-set band and T (median slot-h) are re-estimated per PR; token normaliser (p90
tokens per slot-hour) = 1489724.

| formula                     | n   | rho vs realised EV/h | 95% CI       | rho small | rho medium | rho large | rho vs risk-adj EV/h | rho vs EV/wall-h (incl. maintainer wait) | mean normalised regret (0 best, 1 worst) | median EV/h lost per pick | days | n with tokens | rho vs tokens/slot-h |
| --------------------------- | --- | -------------------- | ------------ | --------- | ---------- | --------- | -------------------- | ---------------------------------------- | ---------------------------------------- | ------------------------- | ---- | ------------- | -------------------- |
| B0 predicted EV only        | 688 | 0.48                 | [0.42, 0.55] | 0.48      | 0.12       | 0.48      | 0.45                 | 0.51                                     | 0.32                                     | 19.02                     | 27   | 163           | -0.12                |
| B1 smallest touch set first | 688 | 0.13                 | [0.04, 0.20] | 0.03      | 0.05       | -0.21     | 0.13                 | 0.12                                     | 0.41                                     | 27.21                     | 27   | 163           | 0.03                 |
| F1 EV/(T+Q)                 | 688 | 0.49                 | [0.43, 0.55] | 0.49      | 0.01       | 0.27      | 0.46                 | 0.54                                     | 0.34                                     | 20.24                     | 27   | 163           | -0.19                |
| F2 EV*P(clean)/(T+Q)        | 688 | 0.49                 | [0.42, 0.56] | 0.45      | 0.07       | 0.29      | 0.46                 | 0.55                                     | 0.36                                     | 20.24                     | 27   | 163           | -0.20                |
| F3 mu=0                     | 688 | 0.42                 | [0.33, 0.48] | 0.38      | 0.24       | 0.24      | 0.39                 | 0.43                                     | 0.36                                     | 18.90                     | 27   | 163           | -0.11                |
| F3 mu=0.5                   | 688 | 0.40                 | [0.33, 0.48] | 0.37      | 0.25       | 0.24      | 0.38                 | 0.42                                     | 0.36                                     | 18.90                     | 27   | 163           | -0.11                |
| F3 mu=1                     | 688 | 0.39                 | [0.31, 0.47] | 0.35      | 0.29       | 0.22      | 0.37                 | 0.41                                     | 0.36                                     | 18.90                     | 27   | 163           | -0.11                |
| F3 mu=2                     | 688 | 0.37                 | [0.29, 0.44] | 0.33      | 0.30       | 0.21      | 0.34                 | 0.40                                     | 0.36                                     | 18.90                     | 27   | 163           | -0.11                |
| F3 lambda=portfolio, mu=0   | 688 | 0.51                 | [0.44, 0.58] | 0.49      | 0.07       | 0.36      | 0.49                 | 0.56                                     | 0.35                                     | 19.85                     | 27   | 163           | -0.19                |
| F3 lambda=portfolio, mu=1   | 688 | 0.51                 | [0.44, 0.57] | 0.46      | 0.30       | 0.51      | 0.49                 | 0.55                                     | 0.32                                     | 18.12                     | 27   | 163           | -0.19                |
| F3 lambda=0, mu=1           | 688 | 0.52                 | [0.45, 0.58] | 0.47      | 0.08       | 0.37      | 0.49                 | 0.56                                     | 0.32                                     | 19.85                     | 27   | 163           | -0.19                |
| F4 w_m=0                    | 688 | 0.49                 | [0.41, 0.55] | 0.45      | 0.07       | 0.29      | 0.46                 | 0.55                                     | 0.36                                     | 20.24                     | 27   | 163           | -0.20                |
| F4 w_m=0.25                 | 688 | 0.50                 | [0.43, 0.56] | 0.46      | 0.09       | 0.32      | 0.48                 | 0.55                                     | 0.34                                     | 20.24                     | 27   | 163           | -0.17                |
| F4 w_m=1                    | 688 | 0.52                 | [0.45, 0.58] | 0.47      | 0.09       | 0.35      | 0.49                 | 0.54                                     | 0.34                                     | 18.12                     | 27   | 163           | -0.13                |
| F4 w_m=0.25 beta=0          | 688 | 0.50                 | [0.44, 0.56] | 0.46      | 0.08       | 0.32      | 0.48                 | 0.55                                     | 0.34                                     | 20.24                     | 27   | 163           | -0.17                |

Recent window only (intents from 2026-12-01, the current engine and runner mix):

| formula                     | n   | rho vs realised EV/h | mean normalised regret | days |
| --------------------------- | --- | -------------------- | ---------------------- | ---- |
| B0 predicted EV only        | 349 | 0.59                 | 0.22                   | 10   |
| B1 smallest touch set first | 349 | 0.20                 | 0.47                   | 10   |
| F1 EV/(T+Q)                 | 349 | 0.60                 | 0.26                   | 10   |
| F2 EV*P(clean)/(T+Q)        | 349 | 0.59                 | 0.25                   | 10   |
| F3 mu=0                     | 349 | 0.53                 | 0.22                   | 10   |
| F3 mu=0.5                   | 349 | 0.53                 | 0.22                   | 10   |
| F3 mu=1                     | 349 | 0.53                 | 0.22                   | 10   |
| F3 mu=2                     | 349 | 0.53                 | 0.22                   | 10   |
| F3 lambda=portfolio, mu=0   | 349 | 0.60                 | 0.25                   | 10   |
| F3 lambda=portfolio, mu=1   | 349 | 0.60                 | 0.25                   | 10   |
| F3 lambda=0, mu=1           | 349 | 0.61                 | 0.25                   | 10   |
| F4 w_m=0                    | 349 | 0.59                 | 0.25                   | 10   |
| F4 w_m=0.25                 | 349 | 0.58                 | 0.25                   | 10   |
| F4 w_m=1                    | 349 | 0.57                 | 0.25                   | 10   |
| F4 w_m=0.25 beta=0          | 349 | 0.59                 | 0.25                   | 10   |

Token utilisation (executor tokens from calibration actual_metrics; measured on 163 of 688 PRs, all from late November
onward; review-loop and calibration tokens NOT_MEASURED):

| band         | n   | median executor tokens | median tokens per slot-h | EV per million tokens |
| ------------ | --- | ---------------------- | ------------------------ | --------------------- |
| small <15    | 155 | 244908                 | 265220.27                | 74.74                 |
| medium 15-30 | 8   | 1315152.00             | 1043934.62               | 21.93                 |
| large >30    | 0   | NOT_MEASURED           | NOT_MEASURED             | NOT_MEASURED          |
