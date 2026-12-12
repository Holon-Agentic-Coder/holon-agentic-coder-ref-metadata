---
# holon-agentic-coder-ref-metadata-0815
title: "HAC Stage 4 raises bounded rerun budget for capacity-cancelled and infra-failed CI runs"
status: completed
type: bug
priority: high
tags:
  - hac
  - flow
  - ci
  - stage-4
created_at: 2026-12-07T21:08:53Z
updated_at: 2026-12-08T02:46:11Z
---

## Notes

Child execution slice of bean `0813`. Logged after the 2026-12-07T20:51:56Z fifth-merge audit
(`docs/ecosystem-audit-report-2026-12-07T20-51-56Z.md`) observed `21/579` check runs (`3.6%`) across `#668`–`#678`
cancelled due to pre-step `macos-latest` runner capacity (`0` real failures), where `ci_failure_routing.py` capped
reruns at `1` per commit head/run (`CI_NOISE_RERUNS = 1`) and sent subsequent capacity cancels to the Stage 4 resolver.

- 2026-12-07T21:10:30Z: Launched holon flow hac-s4-capacity-cancel-reruns (gemini-4-neon, agent 6417bc1d) against main
  38b54c436.
- 2026-12-07T22:52:39Z: PR #680 (052ed8f2f) completed all 5 stages (3/3 APPROVED, 18/18 CI passed, calibrated EV 75.07
  -> 74.94, MERGEABLE/CLEAN); per-head READY verified, combined 4-PR batch check #664 #672 #679 #680 running.

## Acceptance

- `ci_failure_routing.py` defines per-class bounded rerun caps (`NOISE_CANCELLED` >= 3, `NOISE_INFRA` >= 2,
  `NOISE_TIMING` kept at 1 while preserving `CI_NOISE_RERUNS = 1` export) and `route_failure` enforces each class's cap
  per commit head/run.
- `ci_noise_rerun.py` continues rerunning within the bounded cap when a rerun ends still red with `NOISE_CANCELLED` or
  `NOISE_INFRA` (stopping immediately on `DEFECT`, baseline block, dispatch failure, or cap exhaustion) instead of
  sending repeated capacity cancels to the Stage 4 resolver after 1 attempt.
- Hermetic unit tests in `test_ci_failure_routing.py` and `test_ci_noise_rerun.py` cover multi-attempt
  capacity-cancel/infra reruns, cap exhaustion handoff to resolver, and immediate defect handoff; `uv run pytest` and
  `uv run task lint` pass.

## Resolution

Delivered via [PR #680](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/680) and merged into `main`
(`f238db02`, head `052ed8f2`, merged `2026-12-08T02:25:03Z`):

- **Key Architectural Deliverables**: Added per-class bounded Stage 4 rerun budgets (`NOISE_CANCELLED >= 3`,
  `NOISE_INFRA >= 2`, `NOISE_TIMING = 1` with `CI_NOISE_RERUNS = 1` preserved) and a bounded rerun loop in
  `ci_failure_routing.py` and `ci_noise_rerun.py`.
- **Verification & Tests**: Added hermetic tests in `test_ci_failure_routing.py` and `test_ci_noise_rerun.py`; `18/18`
  GitHub CI checks passed and push-to-main CI confirmed `MAIN GREEN` at `f238db02`.
- **Holon Flow Traversal**: Completed all 5 stages (Intent -> Plan -> Execute -> Review Loop 3/3 `APPROVED` ->
  Calibration EV `75.07 -> 74.94`).
