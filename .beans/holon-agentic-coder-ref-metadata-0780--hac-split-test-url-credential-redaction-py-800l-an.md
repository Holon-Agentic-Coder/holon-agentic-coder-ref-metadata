---
# holon-agentic-coder-ref-metadata-0780
title: "HAC: split test_url_credential_redaction.py (<800L) and gate test files at 900 lines"
status: completed
type: task
priority: normal
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - tests
  - modularity
created_at: 2026-12-06T13:47:44Z
updated_at: 2026-12-06T23:13:56Z
---

## Notes

Found by the 2026-12-06 session-start self-improvement audit (`ecosystem_audit.py` on `holon-agentic-coder@aac09d5f9`,
`todo/ecosystem-audit-report-2026-12-06T13-42-54Z.json`).

### Evidence

- `HAC #610` (`aac09d5f9`) added 42 lines to `apps/sandbox-executor/tests/test_url_credential_redaction.py`, growing it
  from `869L` to **`911L`** (`max_cc=20`) and regressing `ecosystem_audit.py` `tests.files_over_900` from `0` back to
  **`1`**.
- Three more test modules sit immediately below the `900L` threshold:
  - `apps/sandbox-executor/tests/test_flow_e2e_harness.py`: `899L`
  - `apps/sandbox-executor/tests/test_agent_runner.py`: `894L`
  - `apps/sandbox-executor/tests/test_review_loop_resolver.py`: `886L`
- `scripts/check_module_budgets.py:32` explicitly skips `tests/` (`tests are not budgeted`), and
  `tests/test_intent_scope_check.py:374` only emits an advisory warning at `900L`, so PRs repeatedly push test modules
  above `900L` without a CI hygiene failure (`#482`, `#513`, `#610`).

### Proposed Change

1. Split `apps/sandbox-executor/tests/test_url_credential_redaction.py` (`911L`, `max_cc=20`) into cohesive
   pure-`pytest` modules each strictly below `800L` (e.g., extracting `trusted_url_authority` and delimiter matrix
   tests), preserving all test coverage and keeping helper complexity `<= 15`.
2. Add a CI/hygiene line-ceiling check for `apps/*/tests/**/*.py` (default `900L`, shrink-only overrides if any) so
   future PRs cannot silently regress `tests.files_over_900`.

### Expected Gain & Cost

- Restores `tests.files_over_900 == 0` in `holon-agentic-coder` and prevents silent test-file bloat on the `886L–899L`
  near-threshold modules.
- Cost: small one-flow split + hygiene check in `holon-agentic-coder`.
- 2026-12-06T21:13:54Z: Launched flow hac-split-url-redaction-tests (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T21:23:45Z: Fifth-merge audit (e2042f6) noted HAC #614 grew apps/sandbox-executor/tests/test_agent_runner.py
  from 894L to 926L (tests.files_over_900: 1 -> 2). Verified Stage 2 plan P-1796591765-ANA-G4N already added
  test_agent_runner.py + test_agent_runner_commands.py via ## Scope Expansion so both >900L test files are split <800L
  alongside the 900L ceiling gate.
- 2026-12-06T21:54:54Z: PR #616 ready for maintainer merge: head e358647f, consensus APPROVED on 497e9691, Stage 5
  calibrated (P-1796591765-ANA-G4N_calibration.md, EV predicted 73.59, actual 76.34, delta +2.75), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions; test_url_credential_redaction.py 399L +
  test_url_authority_and_delimiters.py 557L, test_agent_runner.py 734L + test_agent_runner_commands.py 200L,
  scripts/check_module_budgets.py 210L (900L ceiling on apps/_/tests/\**/_.py).

## Acceptance

- `apps/sandbox-executor/tests/test_url_credential_redaction.py` is split into cohesive pure-`pytest` test modules each
  strictly below `800` lines with zero tests lost and helper cyclomatic complexity at most `15`.
- A hygiene check enforces a `900`-line ceiling across `apps/*/tests/**/*.py` so `tests.files_over_900` remains `0` in
  `ecosystem_audit.py`.
- `uv run pytest` and `uv run task lint` pass with self-explaining code (no docstrings or non-`# why:` comments).

## Resolution

Delivered via [PR #616](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/616) and merged into `main`
(`9fba42b6`, `2026-12-06T23:04:31Z`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**: `READY` — head `e358647f`, `APPROVED` on `497e9691`, Stage 5
  calibrated (`plans/I-1796591737-hac-split-url-redaction-tests/P-1796591765-ANA-G4N_calibration.md`), `18/18` CI checks
  passed (`consensus=ok, calibration=ok, pipeline=ok`).
- **Key Architectural Deliverables**:
  - Split `apps/sandbox-executor/tests/test_url_credential_redaction.py` (`399L`) and
    `apps/sandbox-executor/tests/test_url_authority_and_delimiters.py` (`557L`), and split
    `apps/sandbox-executor/tests/test_agent_runner.py` (`734L`) and
    `apps/sandbox-executor/tests/test_agent_runner_commands.py` (`200L`) so all modules remain below `800L`.
  - Added a `900L` ceiling check across `apps/*/tests/**/*.py` in `scripts/check_module_budgets.py` (`210L`).
- **Verification & Tests**: Added/updated `apps/sandbox-executor/tests/flow/test_module_budget_discovery.py` and
  `apps/sandbox-executor/tests/flow/test_module_budgets.py`; all `18/18` PR CI jobs green (`hygiene`, `unit`,
  `integration`, `self-doc-behavior`, `ledger-invariants`, etc.).
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully (`I-1796591737-hac-split-url-redaction-tests`, `P-1796591765-ANA-G4N`, `E-1796592080-ANA-G4N`).
