---
# holon-agentic-coder-ref-metadata-0911
title:
  "Audit slice economics reads only each flow's latest wrapper run: halt rate 0.012 vs 0.14-0.22 from gh, EV per
  slot-hour overstated about 3x"
status: completed
type: bug
priority: high
tags:
  - audit
  - slice-economics
created_at: 2026-12-10T07:11:16Z
updated_at: 2026-12-10T11:39:07Z
---

## Notes

Found by the 2026-12-10T07:06:42Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`, Aspects
11 and 12).

`measure_slice_economics.py` builds one record per flow slug from `.subagent/flow_<slug>_state.json`, which keeps only
the latest wrapper run (`SLOT_HOURS_SCOPE`). Earlier halted, killed or resumed runs are overwritten, so:

- HAC halt rate reads **0.012** (Coherence 0.0), against **0.14** (small band) to **0.18** (medium) in December and 0.22
  over all small PRs in the gh-timeline audit of 718 PRs (`docs/ev-entropy-risk-audit-2026-12-10T06-49-26Z.md`).
- HAC `risk_adjusted_ev_per_slot_hour` reads **54.6** (small 59.5, medium 38.9, large 26.1), against a portfolio **18.5
  / 7.1 / 5.2** from the gh audit, which counts every attempt and maintainer wait. The script figure is about 3x too
  high and is labelled "upper bound" only in its scope string.
- Resume rate reads 0.335, so a third of flows had earlier runs whose slot-hours are not in the denominator.
- Re-cuts, review iterations and merge-queue wait stay `NOT_MEASURED` although `gh` has them; this audit filled them by
  hand for the 12 window PRs (review-iteration median 2, queue median 19.2 min, maintainer ready-to-queue median 9.7
  min, 1 re-cut of 12).
- Coherence EV is on a different scale (predicted 0.47 on `COH #170` against 28-60 on HAC), so the two repositories' EV
  per slot-hour (6.2 vs 54.6) cannot be compared or summed (see 0909).

A drafter that ranks slices by this figure sees halts as almost free, which is the opposite of the 0908 finding (P(halt)
+0.14 per ln(files)).

HAC home: the executions ledger and `holon status` (one run row per wrapper attempt with start, end, exit and halt
kind), so the audit reads the target's own telemetry instead of harness state files (port tracked by 0887).

## Acceptance

- Every wrapper attempt is recorded (append-only, one row per run: slug, attempt, start, end, exit code, halt kind,
  resume-of), and `slice_economics` sums slot-hours over all attempts of a slug; `SLOT_HOURS_SCOPE` no longer says
  "latest wrapper run".
- Halt rate counts a slug with any halted attempt; on the 2026-12-10 data it agrees with the gh audit within 0.05 per
  band.
- Review-iteration median, merge-queue wait median (enqueue to merge), maintainer ready-to-queue median and re-cut rate
  are read from the `gh` PR timeline (cached per audit run) and leave `NOT_MEASURED` when `gh` is unavailable.
- EV per slot-hour is reported per repository only; no cross-repository sum until EV shares one scale (0909).
- A test feeds two attempts of one slug (one halted, one merged) and asserts both appear in the halt rate and the
  slot-hours.
- Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Every wrapper attempt is now counted. `run_holon_flow.py` appends one row per run to `.subagent/flow_runs.jsonl`
(`flow_runs.py`: slug, attempt, pid, start, end, exit code, status, halt kind, reached-stage, resume-of, PR, calibration
files). The audit reads attempts from `ecosystem_audit/scripts/flow_attempts.py`: every `LAUNCH`/`RESUME` block of
`todo/flow-<slug>.log` (exit from the `holon-run` step end, verify failure, repository, PR and calibration lines; no
exit line = `killed` unless the pid is alive or the flow checkpoint says `completed`), run-ledger rows (replacing the
block of the same pid) and the latest state file only for slugs with neither. `slice_economics` sums slot-hours over all
attempts; `SLOT_HOURS_SCOPE` now names every attempt. Halt rate counts a slug with any halted attempt or any
`failed`/`halted_for_human`/`sync_conflict` summary in the raw executions ledger (superseded rows included), reported as
`halt_rate` with its `wrapper_halt_rate` and `ledger_halt_rate` parts, overall and per band. `gh_pr_timeline.py` reads
review iterations (consensus reviews per PR), merge-queue wait (first enqueue to merge), maintainer ready-to-queue wait
and re-cuts (slug minus `-vN`/`-rN` with a closed PR) from one cached `gh api graphql` read per audit run; without `gh`
each stays `NOT_MEASURED` with the reason. A re-cut flow earns no EV. EV per slot-hour is reported per repository only;
`normalised_ev_per_slot_hour` divides credited EV by the repository's mean absolute merged actual EV (method stated in
`ev_normalisation`), never summed across repositories. Aspect notes, the ecosystem_audit SKILL and
`.agents/self-improvement-audit.md` describe the new figures. Tests: 10 new or changed in
`tests/test_ecosystem_audit_slice_economics.py` (two attempts of one slug, one halted, one merged, both in halt rate and
slot-hours; run-ledger override and killed/running attempts; ledger halts; gh timeline parsing, paging and failure;
re-cut EV; normalisation; the wrapper's run rows); full harness suite 1060 passed.

On the 2026-12-10 data (HAC origin/main, COH origin/main): HAC 195 flows, 300 attempts, EV/slot-h 35.4 (s/m/l
44.0/32.1/26.1; was 54.6 and 59.5/38.9/26.1), normalised 0.62; halt 0.379 (wrapper 0.318, ledger 0.154), resume 0.359,
re-cut 0.038, review iterations median 1, queue wait median 0.3 min, ready-to-queue median 42 min. COH 54 flows, 67
attempts, EV/slot-h 3.81, normalised 1.97, halt 0.296. Against the gh audit on the same PRs (151 HAC and 47 COH PRs of
its CSV that have flow logs), the ledger part reproduces its halt rate exactly per band (HAC small 0.196, medium 0.125;
COH small 0.114, medium 0.667). The combined halt rate is higher (HAC small 0.35, medium 0.25; COH small 0.27) because
the gh audit's definition misses wrapper-level halts that wrote no failed summary (pipeline halts in plan, execute and
calibrate, killed attempts); its figures are a lower bound. EV per slot-hour stays above the gh audit's portfolio 18.5 /
7.1 / 5.2 because slot-hours here are attempt wall time (idle time between attempts is not a slot-hour), logs start
2026-12-07, and older flows contribute only their latest state-file run.

HAC home: the executions ledger and `holon status` (one run row per wrapper attempt) once the wrapper is ported (0887).
