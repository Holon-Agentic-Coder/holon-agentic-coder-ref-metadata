---
# holon-agentic-coder-ref-metadata-0709
title: "Coherence: decompose normalize_anthropic_request (CC 24, nesting 6), the real max-CC hotspot"
status: completed
type: task
priority: high
created_at: 2026-12-04T05:24:32Z
updated_at: 2026-12-07T01:33:34Z
---

## Notes

Measured 2026-12-04T05:24:59Z by the fifth-merge audit (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`) at
`holon-coherence@74d5864`: the max-CC function is
`src/holon_coherence/proxy/normalise/anthropic.py:normalize_anthropic_request` (line 18, **CC 24, nesting 6**), not
`ab_testing/evaluation.py` (its worst functions `_verify_paired_semantic_parity` / `_aggregate_dual_scorecard` are CC
18). Bean 0707 and its in-flight flow `flow-coh-split-ab-evaluation` target evaluation.py, so after it merges the repo
max CC stays 24 and Aspect 3 (Complexity) stays at 8.0. Next hotspots: `host_local.detect_host_addresses` 17,
`commands/runner.execute_interactive_process` 16, `host_local.decide_rewrite` 16.

Expected gain: coherence Aspect 3 8.0 -> ~9.0 together with 0707; cost: one small flow (one module plus its tests).

### Audit note, 2026-12-05T11:51:47Z

On coherence@55c0576 `normalize_anthropic_request` is no longer in the top-ten complexity list (all CC 13 or lower apart
from `commands/runner.py` `execute_interactive_process` CC 16 and `proxy/addon.py` `server_connect` CC 14), so this
hotspot looks resolved by the anthropic split (#116). The current hotspots are bean 0741. Candidate to verify and close.

## Acceptance

- `normalize_anthropic_request` is split into named steps; no function in `src/holon_coherence` has CC >= 15 or
  nesting > 4 once 0707 has also landed.
- The existing CC ratchet (or a new one) fails when any function exceeds the new ceiling.
- Behaviour unchanged; `uv run pytest` green.

## Resolution

Resolved on `holon-coherence` `main` (`5cc09778`):

- `src/holon_coherence/proxy/normalise/anthropic.py` (71 lines) was decomposed into named step helpers
  (`_pop_cache_control`, `_strip_message_cache_control`, `_strip_tool_cache_control`, `_drop_beta_headers`) in Coherence
  PR #111 (`092b0db`).
- Together with completed Bean `0741` (`test_function_complexity_ratchet.py`, `MAX_FUNCTION_COMPLEXITY = 14`,
  `MAX_BRANCH_COMPLEXITY = 15`, `MAX_NESTING_DEPTH = 4` with empty `NESTING_ALLOWANCE`), Coherence `main` (`5cc09778`)
  holds `max_cc = 14` and `max_nesting = 4` across `src/holon_coherence` and `scripts/`, verified by
  `docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md`.
