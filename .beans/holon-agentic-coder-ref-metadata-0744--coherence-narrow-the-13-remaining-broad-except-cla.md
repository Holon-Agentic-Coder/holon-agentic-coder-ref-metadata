---
# holon-agentic-coder-ref-metadata-0744
title: "Coherence: narrow the 13 remaining broad except clauses behind a shrink-only ratchet"
status: completed
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - resilience
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T12:33:39Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

coherence@55c0576: 0 bare, 0 silent-pass (since #117), **13 broad `except Exception`** clauses in non-test code. Bean
0712 (completed) halved them from 26 and #115 added a silent-pass ratchet, but the broad count has no ratchet.
Resilience is 9.1 (bar: fail-closed boundaries, every catch narrow or justified).

## Acceptance

- Each remaining broad catch is narrowed to the exceptions the call raises, or kept at a process boundary with a
  `# why:` reason and logging.
- A shrink-only ratchet keyed by symbol (module plus function, not path, so a move carries it; see 0725 option 3) fails
  on any new broad catch.

## Gain and cost

Moves coherence Resilience to about 9.5. One flow.

- 2026-12-05T11:58:20Z: flow `coh-broad-except-ratchet` launched (claude-agent/claude-opus-5-5) in
  apps/holon-coherence/flow-coh-broad-except-ratchet; 14 broad handlers on main (12 src + 2 scripts): narrow 8, keep 6
  boundaries, symbol-keyed exact ratchet (total 6).
- 2026-12-05T12:21:28Z: PR https://github.com/Holon-Agentic-Coder/holon-coherence/pull/129 approved 3/3 at review
  iteration 2 (iteration 1: one Testing Nit, applied by the resolver), calibrated (EV predicted -1.49, actual -0.1),
  12/12 CI green, MERGEABLE/CLEAN. Broad handlers 14 -> 6 (boundaries only, each with '# why:'); ratchet
  BROAD_EXCEPT_ALLOWANCE keyed '<module>:<qualname>', exact, total 6. Awaiting maintainer merge.

## Resolution

Delivered via [coherence PR #129](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/129) and merged into
`main` (`5b3e6ef`, 2026-12-05T12:28:56Z; head `e24c6637`, review `APPROVED` on `053ff47b`, 12/12 CI `SUCCESS`):

- **Key Architectural Deliverables**: broad `except Exception` handlers cut from 14 (12 src + 2 scripts) to 6: 8
  narrowed to the exceptions the call raises, 6 kept at process boundaries with a `# why:` reason and logging.
- **Verification & Tests**: shrink-only, exact ratchet `BROAD_EXCEPT_ALLOWANCE` keyed by `<module>:<qualname>` (total 6)
  fails on any new broad catch; main CI green on `5b3e6efd`.
- **Holon Flow Traversal**: all 5 stages done (consensus 3/3 at iteration 2, the Testing Nit applied; Stage 5
  calibration `plans/I-1796472160-coh-broad-except-ratchet/P-1796472182-CLA-CO5.5_calibration.md`). Flow branches pruned
  (PRUNED CLEAN).
