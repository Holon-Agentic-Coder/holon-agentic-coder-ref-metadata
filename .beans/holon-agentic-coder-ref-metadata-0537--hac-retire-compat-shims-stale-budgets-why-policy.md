---
# holon-agentic-coder-ref-metadata-0537
title: "Retire legacy re-export shims, stale budget overrides, conftest allowlist, and allow # WHY comments"
status: todo
type: task
priority: normal
tags:
  - holon-agentic-coder
  - hygiene
  - clean-code
  - testing
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-13T13:41:56Z
---

## Problem

Over 834 lines of compatibility re-export shims expose `_`-private internals, 9 stale module-budget overrides and an
empty `token_reduction/` directory clutter the tree, `tests/conftest.py` carries a brittle hardcoded test-name allowlist
amid heavy white-box patching, and zero-comment enforcement in `tests/test_self_doc_modules.py` strips crucial "why"
explanations from subtle safety/platform invariants.

## Evidence

- 834 lines of compatibility shims exposing `_`-private symbols: `cli/__init__.py` (350L), `ledger/__init__.py` (167L),
  and `flow/lazy_exports*.py` (317L).
- 9 stale overrides in `holon-config/hygiene/module_budgets.json` (e.g. `flow/__init__.py` at 38L vs 522L cap) and
  orphaned empty `token_reduction/` directory.
- `tests/conftest.py:369-393`: hardcoded `_FEATURE_WORKTREE_CWD_TESTS` allowlist; 4 global autouse stubs
  (`lines 408-442`), 2,677 `monkeypatch`/`mock.patch` sites, and 84 private `_` imports across tests.
- `tests/test_self_doc_modules.py` (with stale `BASELINE_LINE_CEILINGS` at `line 190`) bans all inline comments, erasing
  critical rationale for non-obvious invariants (`local_llm.py:54-55` `0o777`, `git.py:71-72` `TypeError` retry,
  `ledger/lock.py:21` errno `45`, `git_flow.py:34-69` `.git` sentinels).

## Proposed Change

1. Update internal/test imports to reference canonical modules, delete the 834L compatibility shims and empty
   `token_reduction/` directory, and remove the 9 stale `module_budgets.json` overrides (coordinating with Bean `0489`).
2. Replace `_FEATURE_WORKTREE_CWD_TESTS` in `tests/conftest.py` with an explicit `@pytest.mark.allow_worktree_cwd`
   marker and shift new tests from `_`-private monkeypatching to adapter/contract seams.
3. Extend `tests/test_self_doc_modules.py` to explicitly permit `# WHY:` invariant comments on non-obvious
   platform/security constraints, refresh `BASELINE_LINE_CEILINGS`, and restore concise `# WHY:` annotations to the
   subtle invariants above.

## Acceptance Criteria

- Compatibility re-export shims and orphaned `token_reduction/` directory are removed; zero stale `module_budgets.json`
  caps remain above current+margin.
- `tests/conftest.py` contains no hardcoded test-function name allowlist.
- `test_self_doc_modules.py` permits `# WHY:` comments while continuing to reject redundant narrating comments.

## Notes

- Target repository: `holon-agentic-coder` (evaluated at `HEAD f1e18bcd`).
- Related existing beans: Bean `0379` (`__init__.py` logic), Bean `0405` (test cleanup), Bean `0489` (module budget
  step-down), Bean `0153` (self-doc).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- **Audit update (`2026-12-03T21:50:23Z`, `holon-agentic-coder@37380da37`):** `ecosystem_audit.py` reports `1` orphaned
  override (`apps/sandbox-executor/src/sandbox_executor/calibration.py`), `2` stale overrides
  (`apps/sandbox-executor/src/sandbox_executor/flow/__init__.py` `27/522L`, `scripts/ci_timing_noise.py` `312/434L`
  after `#522`), and `14` shrinkable overrides in `holon-config/hygiene/module_budgets.json`.
- **Audit update (`holon-agentic-coder@063d0f67d`, `#518`–`#548` wave):** `stale_override_count` grew **`2 -> 4`** after
  `#518` shrank `agent_defaults.py` (`294/494L`) and `#545` shrank `entrypoint/planner.py` (`181/655L`), joining
  `flow/__init__.py` (`27/522L`) and `scripts/ci_timing_noise.py` (`312/434L`); `1` orphaned (`calibration.py`) and `12`
  shrinkable overrides remain.
- **Audit update (`holon-agentic-coder@693f81789`, `#542`–`#567` wave):** `stale_override_count` grew **`4 -> 5`** after
  `#567` shrank `env_registry.py` (`32/931L`), joining `agent_defaults.py` (`294/494L`), `entrypoint/planner.py`
  (`181/655L`), `flow/__init__.py` (`27/522L`), and `scripts/ci_timing_noise.py` (`312/434L`); `1` orphaned
  (`calibration.py`) and `11` shrinkable overrides remain.

### Evidence (2026-12-05 fifth-merge audit, HAC `9935ff189`)

- Stale overrides rose 5 to 6: #581 split `flow/review/loop.py` to 164 lines and left its 950 override. Split flows
  never shrink their own override (budget file is maintainer-gated), so every split adds a stale entry; also
  `env_registry.py` 32/931, `flow/__init__.py` 27/522, `entrypoint/planner.py` 181/655, `agent_defaults.py` 294/494,
  `scripts/ci_timing_noise.py` 312/434; orphaned `calibration.py`. A standing maintainer approval for shrink-only
  override edits inside split flows would stop the drift.
- 2026-12-10T07:11:59Z: Audit 2026-12-10T07:06:42Z: HAC stale budget overrides rose from 6 to 8 (10 shrinkable) as the
  wrapper cut shrank files: env_registry.py 27 lines (override 931), flow/**init**.py 27 (522), flow/review/loop.py 267
  (950), entrypoint/planner.py 174 (655), scaffold.py 186 (669), agent_defaults.py 294 (494), executor/run.py 334 (418),
  scripts/ci_timing_noise.py 309 (434); orphaned override calibration.py. New dead module: #759 left
  flow/review/workspace.py holding only HOST_REVIEW_REFUSAL, which no production code reads (only
  tests/test_flow_export_map.py), so unimported modules went 0 to 1.
- 2026-12-10T15:35:00Z: Audit 2026-12-10T15:28:42Z: HAC stale budget overrides rose from 11 to 13 (Coherence fell from 6
  to 5); files over 350 lines fell from 12 to 10.
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z: HAC stale budget overrides rose from 13 to 14 after #792 shrank
  preflight.py (548 -> 342L); orphaned override calibration.py and unimported flow/review/workspace.py remain.
