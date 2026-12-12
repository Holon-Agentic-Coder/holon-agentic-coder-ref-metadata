---
# holon-agentic-coder-ref-metadata-0809
title: "HAC ci_head_checks includes schedule workflow suites on origin/main in base_ci_gate"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ci
  - preflight
created_at: 2026-12-07T16:04:33Z
updated_at: 2026-12-07T20:34:35Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`). Target-repo companion to harness bean `0807`.

### Evidence

- `apps/sandbox-executor/src/sandbox_executor/flow/github/ci_head_checks.py:65-78` (`probe_head_checks` /
  `latest_checks_for_head`) reads `/commits/{sha}/check-runs` and `/commits/{sha}/check-suites` and deduplicates only by
  `(check_suite_id, name)`.
- On `2026-12-07T13:51:25Z`, GitHub triggered delayed `schedule` workflow `Test - Unit` (`47835136401`) on `main` HEAD
  `e5ee26ef` alongside `push` workflow `Test - Unit` (`47830993575`). Because `ci_head_checks.py` retains check suites
  regardless of workflow trigger event, `base_ci_gate.py` sees delayed `schedule` runs as `PENDING` or `CANCELLED` on
  `origin/main` even when all `push` workflows are green (`15:00Z–15:48Z`).

### Proposed Change

1. In `apps/sandbox-executor/src/sandbox_executor/flow/github/ci_head_checks.py` (used by `base_ci_gate.py`), exclude
   check runs belonging to `schedule` workflow runs (e.g., via `actions/runs?head_sha={sha}` run event lookup) when
   probing a branch head such as `origin/main`, while keeping fail-closed fallback when workflow metadata cannot be
   read.
2. Add hermetic tests in `apps/sandbox-executor/tests/flow/github/test_ci_head_checks.py` and `test_base_ci_gate.py`
   replaying a `push` green suite alongside a `schedule` pending/cancelled suite on the same SHA.

### Expected Gain & Cost

- Prevents delayed GitHub `schedule` crons on `main` from stalling `base_ci_gate.py` across Stage 2 and Stage 3 of every
  active flow.
- Cost: small bounded `ci_head_checks.py` filter + unit tests in one HAC flow.
- 2026-12-07T16:27:57Z: Launched HAC flow hac-ci-head-checks-exclude-schedule (f9c47ea8,
  antigravity-agent/gemini-4-neon, HOLON_TURN_STALL_SECONDS=600, --bean 0809) off green main e5ee26ef.
- 2026-12-07T18:40:40Z: PR #676 (a314d755) APPROVED 3/3 iter 3, 18/18 CI green, calibrated EV 70.62/76.04, certified in
  BATCH READY: #664 #668 #670 #671 #672 #673 #674 #675 #676 on e5ee26ef; awaiting human merge.

## Acceptance

- `ci_head_checks.probe_head_checks` ignores check runs from `schedule`-triggered workflow runs when `push` (or PR) runs
  exist for that SHA, falling back fail-closed if run metadata is unreadable.
- `uv run pytest` and `uv run task lint` pass with hermetic tests covering `push` + `schedule` suites on the same SHA.

## Resolution

Delivered via [PR #676](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/676) and merged into `main`
(`6af8259b`):

- **Key Architectural Deliverables**: Updated `flow/github/ci_head_checks.py` (`probe_head_checks`) to exclude check
  runs from `schedule`-triggered workflow runs when probing branch heads while preserving fail-closed fallback when
  workflow run metadata cannot be read.
- **Verification & Tests**: Added hermetic tests in `tests/flow/github/test_ci_head_checks.py` and
  `tests/test_base_ci_gate.py`. `pr_readiness` (`--record`): `READY` on head `a314d755`, consensus `APPROVED` on
  `5bd17601`, 18/18 CI `SUCCESS`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed; Stage 5
  calibration `success` (`plans/I-1796660925-hac-ci-head-checks-exclude/P-1796660956-ANA-G4N_calibration.md`).
