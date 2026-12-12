---
# holon-agentic-coder-ref-metadata-0782
title: "ecosystem_audit.py reports tokens_median from partial n/total rows without coverage or NOT_MEASURED guard"
status: completed
type: task
priority: normal
created_at: 2026-12-06T21:17:47Z
updated_at: 2026-12-07T07:19:30Z
---

## Notes

Found by the 2026-12-06 fifth-merge self-improvement audit (`todo/ecosystem-audit-report-2026-12-06T21-09-56Z.json` on
`holon-agentic-coder@d617f4b0`).

### Evidence

- After `HAC #613` and `HAC #614` (executed on `antigravity-agent`) recorded `actual_metrics.tokens`,
  `.agents/skills/ecosystem_audit/scripts/measure_agent_loop.py:168-198` computed `tokens_median = 71654.5` from just
  `2` of `531` calibration rows (`0.38%` coverage; `529` rows still have `tokens: null`, and zero post-`#614` Claude
  runs are calibrated yet).
- Once at least one row has non-null `tokens`, `ecosystem_audit.py` silently drops `tokens_per_verified_merge` from
  `not_measured` without showing sample coverage (`n / total`) or guarding against misleading sparse medians.

### Proposed Change

1. Record `tokens_measured_count` and `tokens_total_count` in `measure_agent_loop.py` and display `n/total` alongside
   `tokens_median` in `ecosystem_audit.py` Aspect 12.
2. Keep `tokens_per_verified_merge` marked `NOT_MEASURED` (or `PARTIAL (n/total)`) when coverage is below a minimum
   sample threshold (for example, fewer than `5` recent calibration rows).

### Expected Gain & Cost

- Prevents premature Aspect 12 token claims from `n=2/531` samples while tracking token telemetry rollout accurately
  over time.
- Cost: small harness script + unit test update in `.agents/skills/ecosystem_audit/`.
- 2026-12-06T21:44:00Z: Fifth-merge audit (2026-12-06T21:38:10Z): holon-coherence now also populated
  tokens_median=107878.0 from n=3/102 calibration rows (2.94%, [97598, 107878, 175992]), and HAC moved to n=3/533 rows
  (0.56%, tokens_median=84755.0). Both repos remain below the <5 row threshold without coverage counts or NOT_MEASURED
  guard.
- 2026-12-06T23:38:13Z: Fifth-merge audit (2026-12-06T23:29:16Z): HAC tokens_median jumped +130% (84,755.0 -> 195,371.0)
  as sample size moved from 3/533 (0.56%) to 11/541 (2.03%), and COH moved 107,878.0 -> 102,738.0 from 4/103 (3.88%);
  confirms both n/total count and percentage coverage are needed alongside tokens_median even once n >= 5.
- 2026-12-07T00:19:29Z: Fifth-merge audit (2026-12-07T00:14:33Z): HAC tokens_median moved 195,371.0 -> 185,832.5 on
  n=12/542 calibration rows (2.21%), and COH moved 102,738.0 -> 92,017.0 on n=7/107 (6.54%); ecosystem_audit.py still
  omits n/total coverage and percentage.
- 2026-12-07T01:55:21Z: Fifth-merge audit (2026-12-07T01:48:29Z): HAC tokens_median shifted 185,832.5 -> 152,568.0 on
  n=17/547 calibration rows (3.11%), COH stayed 92,017.0 on n=9/109 (8.26%); ecosystem_audit.py still omits n/total
  sample coverage.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): HAC tokens_median shifted 152,568.0 -> 132,132.0 on
  n=21/551 calibration rows (3.81%), and COH moved 92,017.0 -> 88,117.0 on n=10/110 (9.09%); ecosystem_audit.py still
  omits n/total sample coverage.
- 2026-12-07T07:19:30Z: Implemented in ecosystem_audit harness scripts: measure_agent_loop.inspect_holon_knowledge emits
  tokens_measured_count and tokens_total_count, measure_agent_loop retains tokens_per_verified_merge in not_measured
  with PARTIAL (n/total) when measured < MIN_TOKEN_SAMPLE_COUNT (5), and ecosystem_audit.render_markdown displays
  n/total coverage in Aspect 12; verified in tests/test_ecosystem_audit.py
  (test_tokens_median_sample_coverage_and_minimum_threshold passed).

## Acceptance

- `measure_agent_loop.py` emits `tokens_measured_count` (and `tokens_total_count`) alongside `tokens_median`.
- `ecosystem_audit.py` displays `n/total` sample coverage in Aspect 12 and retains a `NOT_MEASURED` / partial-coverage
  notice when measured token rows are below the minimum sample threshold (`< 5` rows).
- Existing and new unit tests under `tests/` pass via `uv run pytest`.

## Resolution
