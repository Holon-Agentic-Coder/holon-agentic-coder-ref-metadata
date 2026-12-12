---
# holon-agentic-coder-ref-metadata-0784
title:
  "Stage 4 review_report_dispositions truncates evidence at 500 chars before out_of_touch_set_evidence parses paths"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-4
  - holon-agentic-coder
created_at: 2026-12-06T21:43:13Z
updated_at: 2026-12-06T23:18:51Z
---

## Notes

Found by the 2026-12-06T21:38:10Z fifth-merge self-improvement audit (`todo/flow-coh-start-exit-boundary.log`,
`holon-coherence#143` on `holon-agentic-coder@82456afc6`).

### Evidence

- On `holon-coherence#143` (`todo/flow-coh-start-exit-boundary.log:209,223`), the Stage 4 resolver returned
  `FIND-CI-001` with `requires out-of-touch-set edit: tests/test_shallow_wrapper_ratchet.py` near the end of its
  `evidence` string.
- `apps/sandbox-executor/src/sandbox_executor/review_report_dispositions.py:164` runs
  `evidence = _inline(entry.get("evidence") or "", _MAX_REASON_CHARS) or None` where `_MAX_REASON_CHARS = 500`
  (`review_report_dispositions.py:11`), truncating `evidence` mid-path to `...tests/test_shallo...`.
- `apps/sandbox-executor/src/sandbox_executor/out_of_touch_set_evidence.py` (`named_paths` / `collect_requests`) then
  parses the already-truncated `disposition.evidence` and outputs the corrupted path `tests/test_shallo`
  (`Halting review loop at iteration 1: resolver needs out-of-touch-set edit(s) tests/test_shallo for finding(s) FIND-CI-001: tests/test_shallo outside the intent scope`).
  Any comma-separated path after char 500 is dropped or corrupted, breaking both halt diagnostics and automatic
  out-of-touch-set widening.

### Proposed Change

1. In `review_report_dispositions.py` (or a small helper shared with `out_of_touch_set_evidence.py`), preserve
   `requires out-of-touch-set edit: ...` marker lines intact when bounding `evidence` prose length (truncate only the
   surrounding prose, or extract and re-append the normalised marker line after `_inline(..., _MAX_REASON_CHARS)` so no
   named path is ever clipped or dropped).
2. Add hermetic regression tests in `apps/sandbox-executor/tests/` where `evidence` exceeds 500 characters before
   `requires out-of-touch-set edit: tests/test_shallow_wrapper_ratchet.py, scripts/ci_timing_record.py` and verify both
   paths survive intact through `FindingDisposition` parsing and `out_of_touch_set_evidence.collect_requests()`.

### Expected Gain & Cost

- Eliminates corrupted path diagnostics and missed auto-widening targets when Stage 4 resolvers emit long failure
  excerpts before the out-of-touch-set marker.
- Cost: small bounded edit in `review_report_dispositions.py` + `out_of_touch_set_evidence.py` and unit tests.
- 2026-12-06T22:16:12Z: Launched flow hac-preserve-out-of-touch-marker (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T23:09:20Z: PR #623 (hac-preserve-out-of-touch-marker, head 522939a0) verified READY: consensus APPROVED on
  bb6905d8, Stage 5 calibrated (P-1796595456-ANA-G4N_calibration.md, EV pred 67.85 / actual 65.45, delta -2.40), 18/18
  CI green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions, test_out_of_touch_set_evidence.py 317L <
  900L; awaiting maintainer merge (expanded 7-PR batch check queued).

## Acceptance

- `FindingDisposition.evidence` (or marker preservation in `review_report_dispositions.py`) never clips or drops
  `requires out-of-touch-set edit:` paths when `evidence` prose exceeds 500 characters.
- `out_of_touch_set_evidence.collect_requests()` recovers the full repository-relative path(s) from a >500-character
  resolver `evidence` payload whose marker sits past character 490.
- Existing and new tests under `apps/sandbox-executor/tests/` pass via `uv run pytest` and `uv run task lint` with
  self-explaining code.

## Resolution

Delivered via [PR #623](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/623)
(`hac-preserve-out-of-touch-marker`) and merged into `main` (`1f83cc66`, full SHA
`1f83cc66e4ed2f49f634985200c038eaba557ce6`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**:
  `READY: PR #623 (Holon-Agentic-Coder/holon-agentic-coder) — head 522939a0 (gates: consensus=ok, calibration=ok, pipeline=ok)`;
  review `APPROVED` on `bb6905d8`; 18/18 CI checks `SUCCESS`; Stage 5 calibration `calibrate=success`
  (`plans/I-1796595428-hac-preserve-out-of-touch-marker/P-1796595456-ANA-G4N_calibration.md`).
- **Key Architectural Deliverables**:
  - Updated `apps/sandbox-executor/src/sandbox_executor/review_report_dispositions.py` and
    `apps/sandbox-executor/src/sandbox_executor/out_of_touch_set_evidence.py` to extract
    `requires out-of-touch-set edit: ...` marker clauses before truncating surrounding evidence prose at
    `_MAX_REASON_CHARS = 500`, preserving the normalized marker clause and full repository-relative path list intact at
    the end while keeping non-marker prose bounded to 500 characters.
- **Verification & Tests**: Added hermetic regression tests in
  `apps/sandbox-executor/tests/test_out_of_touch_set_evidence.py` confirming >500-character evidence payloads preserve
  multi-path `requires out-of-touch-set edit:` markers across `FindingDisposition` parsing and
  `out_of_touch_set_evidence.collect_requests()`; 18/18 PR CI checks passed.
- **Holon Flow Traversal**: All 5 stages (Intent `I-1796595428-hac-preserve-out-of-touch-marker` -> Plan
  `P-1796595456-ANA-G4N` -> Execute `E-1796595717-ANA-G4N` -> Review Loop 1 iteration -> Calibration) completed
  successfully.
