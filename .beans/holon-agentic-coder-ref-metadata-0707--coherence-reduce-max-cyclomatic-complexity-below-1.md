---
# holon-agentic-coder-ref-metadata-0707
title: "Coherence: reduce max cyclomatic complexity below 15 (ab_testing/evaluation.py CC 24)"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:17:03Z
updated_at: 2026-12-05T10:06:00Z
---

## Notes

The 2026-12-04T02:53:39Z audit reports holon-coherence max CC 24 (`ab_testing/evaluation.py`, 642L), holding coherence
Complexity at 8.0; HAC is at 19 with 0 functions CC >= 20.

intent-check 2026-12-04T05:20:40Z: proposed test companions tests/commands/test_start.py, tests/test_cli.py (974/720
lines, import host_local only for unchanged public names), tests/providers/test_registry.py,
tests/providers/test_cleaner_protocol.py and tests/test_clean_payload_single_copy.py (import gemini.py only for the
provider class) left out of scope: the refactor keeps every public name and behaviour, so they need no edit. Proposed
non-test companions are co-change heuristics, not affected.

## Acceptance

- No holon-coherence function has CC >= 15; `ab_testing/evaluation.py` is below 350 lines or split into cohesive
  modules.
- A ratchet test fails when any function exceeds the new max CC.
- No behaviour change; `uv run pytest` is green.

## Resolution

Delivered via [coherence PR #111](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/111) (`092b0db637`),
merged 2026-12-05: `ab_testing/evaluation.py` split into `scorecard.py`, `turn_summary.py`, `parity.py`,
`trace_loading.py`, `offline_replay.py` and `paired_runs.py`; `normalize_anthropic_request`, `host_local`,
`container/image.py` and other CC >= 15 functions decomposed; ratchet `tests/test_function_complexity_ratchet.py` added.
Post-merge `radon cc` on `main` max CC is 14. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus,
calibration and CI gates ok).
