---
# holon-agentic-coder-ref-metadata-0694
title: "HAC: Stage 4 CI gate requires core PR workflows before accepting CodeQL-only all_passed"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - ci
  - stage-4
  - review
created_at: 2026-12-04T02:52:27Z
updated_at: 2026-12-04T05:21:41Z
---

## Problem

In `apps/sandbox-executor/src/sandbox_executor/flow/github/ci.py:36-38,80-82`, `_wait_for_ci_registration` exits as soon
as `probe_ci_checks` returns `source == "github_cli"`, which happens whenever `gh pr checks` returns _any_ non-empty
list. During GitHub Actions dispatch lag, CodeQL's dynamic workflow (`CodeQL`, `Analyze (actions)`, `Analyze (python)`)
registers in `~40 s` while `test-unit.yml`, `make.yml`, `test-hygiene.yml`, and `test-integration.yml` may still be
unqueued; Stage 4 then records `all_passed=True` on `total=3` CodeQL-only checks and approves without waiting for
`unit`, `hygiene`, or `build`.

## Evidence (2026-12-04 fifth-merge audit, `holon-agentic-coder@693f81789`)

- **`PR #567` (`hac-split-env-registry`):** `85873e01` (`execute:`) committed at `00:48:12Z` and PR `#567` opened at
  `00:48:48Z`. GitHub Actions only created the 3 CodeQL checks (`00:48:54Z->00:53:54Z`) before Stage 4 finished at
  `00:57:48Z`; `REV-1796345868` in `holon-knowledge/ledger/pending/executions/I-1796344135-hac-split-env-registry.jsonl`
  recorded `ci_checks_summary: {"total": 3, "passed": 3, "all_passed": true}` (CodeQL-only!) and approved, leaving
  `unit`/`hygiene`/`build` completely unrun until Stage 5 `c24d09a1` (`28.97 m`).

## Proposed Change

1. Update `flow/github/ci.py` (`_wait_for_ci_registration` and `summarise_ci_checks` / `ci_policy.py`) so CI
   registration and Stage 4 `all_passed` wait for at least the core required CI check set (or workflow-derived required
   checks such as `hygiene` / `unit` / `build` when present in `.github/workflows/`) rather than treating CodeQL-only
   `total=3` as complete CI registration.
2. Add hermetic unit tests in `apps/sandbox-executor/tests/flow/github/test_ci.py` and `tests/test_review_ci_wait.py`
   verifying that CodeQL-only check lists keep waiting for core PR workflows until timeout (falling back explicitly if
   unavailable rather than marking full CI passed).

## Expected Gain & Cost

- Prevents Stage 4 from approving PR heads where only CodeQL ran during GitHub Actions registration delays (`#567`),
  avoiding unverified PR heads and Stage 5 CI surprises.
- Cost: small change in `flow/github/ci.py` / `ci_policy.py` and hermetic tests.

## Acceptance Criteria

- [ ] Stage 4 `_wait_for_ci_registration` and `ci_policy` do not treat a CodeQL-only check list (`Analyze`/`CodeQL`
      without core PR checks such as `unit` / `hygiene` / `build` when defined by repo workflows) as full CI
      registration or `all_passed=True`.
- [ ] Hermetic tests cover CodeQL-only lag vs full core-check registration and pass under `uv run pytest` and
      `uv run task lint`.

## Notes

- Target repository: `holon-agentic-coder` (`693f81789`).

## Resolution

Delivered via [PR #574](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/574) and merged into `main`
(`3d29f5509`):

- **Key Deliverables**: Stage 4 CI registration (`flow/github/ci.py`, `ci_policy.py`, `ci_final_head.py`) waits for the
  core PR workflows instead of accepting a CodeQL-only check list as `all_passed`; tests in
  `tests/flow/github/test_ci.py`, `test_ci_policy.py`, `test_ci_final_head_registration.py`,
  `tests/test_review_ci_wait.py`.
- **Verification**: `pr_readiness.py 574 --record`: READY: PR #574 (Holon-Agentic-Coder/holon-agentic-coder) — head
  `fa9f8f35` (gates: consensus=ok, calibration=ok, pipeline=ok)
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
