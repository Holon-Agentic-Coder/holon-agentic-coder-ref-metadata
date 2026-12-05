---
# holon-agentic-coder-ref-metadata-0747
title: "HAC: decompose the four CC 19 functions and retire complexity noqa escapes (25)"
status: in-progress
type: task
priority: normal
tags:
  - self-improvement
  - hac
  - complexity
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-05T15:19:33Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

HAC@9935ff189: four functions at CC **19**: `flow/review/loop_finalize.py` `_finalize_loop` (245),
`knowledge/records.py` `reconcile_records` (108), `redaction.py` `trusted_url_authority` (122), `scaffold.py`
`_update_gitignore` (534); next `flow/stages/calibrate.py` `_calibrate_execution_branch` CC 18. Max nesting 6. **25**
`# noqa` comments in non-test code. Complexity stays at 9.2 (bar CC <= 15, nesting <= 4, no complexity escapes).

- 2026-12-05T14:20:18Z: in-progress: slice 1 flow hac-cc19-decompose-s1 (reconcile_records, trusted_url_authority,
  _finalize_loop + complexity-gate ratchet) launched on claude-agent/opus; scaffold.py _update_gitignore deferred (open
  PR #600 holds scaffold.py), calibrate.py _calibrate_execution_branch deferred (stage5-merged-pr-finish flow holds it);
  CC 16-18 functions, nesting and PLR0913 escapes are later slices.
- 2026-12-05T15:10:04Z: slice 1 PR #610 (hac-cc19-decompose-s1) approved 3/3 at review iteration 1 (0/0/0, no nits) and
  calibrated (EV predicted 40.7, actual 51.46); MERGEABLE/CLEAN, CI green; awaiting maintainer merge. Remaining:
  scaffold.py _update_gitignore (after PR #600), calibrate.py _calibrate_execution_branch (after
  stage5-merged-pr-finish), CC 16-18 functions, nesting > 4, PLR0913/PLR0915 escapes.
- 2026-12-05T15:15:33Z: slice 2 flow hac-cc16-18-nesting-s2 launched on claude-agent/opus (base origin/main aac09d5
  after #608/#610 merged): CC 16-19 functions in 19 src functions incl. _update_gitignore and
  _calibrate_execution_branch, 8 nesting>4 functions, plus a function-level CC<=15/nesting<=4 ratchet in
  tests/test_complexity_gate.py (frozen allowlist: agent_runner.py _clear_dir_contents, resolve_credentials and turns.py
  _drain_readers, held by flow hac-claude-runner-token-usage). Root scripts/ (measure_ci_head_durations.py CC 17-18 and
  6 nesting>4 functions) is slice 3.
- 2026-12-05T15:19:33Z: slice 1 PR #610 merged 2026-12-05T15:11:29Z (aac09d5f, MAIN GREEN, sweep with #608; no BATCH
  READY row, batch check aborted on merge); slice 2 running; scaffold.py _update_gitignore, calibrate.py
  _calibrate_execution_branch, CC 16-18, nesting and PLR escapes remain.

## Acceptance

- No HAC function above CC 15 or nesting 4; no behaviour change.
- Every remaining `# noqa` names a rule other than complexity and is justified; a shrink-only count guards it.

## Gain and cost

Moves HAC Complexity to about 9.5. Two or three small flows.

## Resolution
