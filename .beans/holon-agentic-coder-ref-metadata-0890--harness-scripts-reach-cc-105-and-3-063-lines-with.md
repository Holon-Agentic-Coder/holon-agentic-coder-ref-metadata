---
# holon-agentic-coder-ref-metadata-0890
title: "Harness complexity: max CC 105 and 10 functions at CC 34 or more, to CC 15 or less with a C901 gate"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:31:40Z
updated_at: 2026-12-10T06:20:38Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- Max CC 105 (`.agents/skills/bean_progress/scripts/bean_progress.py` `build_in_flight_rows`), then
  `run_holon_flow.run_flow` 66, `beans_to_issues.build_plan` 49, `bean_progress.match_live_flows` 48 (nesting 7),
  `bean_progress._derive_notes` 44, `measure_codebase._aggregate_files` 37, `bean_progress.resolve_blockers` 36,
  `batch_ledger.verify_sweep` 35, `post_merge_prune.main` 35, `bean_progress.scan_worktrees` 34. Max nesting 8; 56
  `noqa` comments. HAC: max CC 15, nesting 4.
- `bean_progress` bugs keep recurring in exactly these functions (beans 0388, 0426).

### Port or patch

- `run_holon_flow.run_flow`: port, not refactor. Its preflight steps (runner-image, base-ci, coverage refusal) are
  engine steps; HAC home `apps/sandbox-executor/src/sandbox_executor/flow/` and `.../launcher/` (inventory: bean 0887).
- `bean_progress`, `beans_to_issues`: patch now; their long-term home is a `holon status` command under
  `apps/sandbox-executor/src/sandbox_executor/cli/` with the GitHub-issues move (0216, 0218).
- The rest: patch.

### Size: large increments

Max CC 105 to 15 in at most two turns: turn 1 decomposes every function at CC 34+ outside `run_flow` (105 to under 34,
10 hotspots to 1); turn 2 takes every remaining function to CC 15 and nesting 4 and turns on ruff `C901`
(max-complexity 15) fail-closed.

## Acceptance

- [x] Max CC 15 and max nesting 4 in harness Python (`run_holon_flow.run_flow` excepted only while its port is open,
      with a `# why:` naming the port bean).
- [x] ruff `C901` with max-complexity 15 is on for `.agents/` and `tests/`; 0 complexity `noqa`.

## Resolution

Done in one turn (both planned turns at once), gate fail-closed.

- Before: max CC 105 (`bean_progress.build_in_flight_rows`), max nesting 8, at least 60 functions over CC 15 or nesting
  4 (56 in the audit's top-10-per-file listing plus 4 more found when every function was measured). After: max CC 15 and
  max nesting 4 in every harness function, measured with the audit's own `ast_metrics` formula, except
  `run_holon_flow.run_flow` (CC 66), which carries a `# why:` naming its port bean 0887.
  `run_holon_flow.build_flow_state` (25) was refactored too.
- Pure refactors into private helpers, lookup tables and small dataclasses across `bean_progress`, `clean_workspace`,
  the four `ecosystem_audit` scripts, `beans_to_issues`, `batch_ledger`, `check_beans`, `check_failure_ledger`,
  `git_guard`, `invariant_registry`, `main_ci_check`, `launch_readiness`, `pr_readiness`, `post_merge_prune`, `stamp`,
  `wait_for`, `intent_coverage`, `install_holon`, `prioritise_beans`, `resolve_known`, `limit_reset` and `watch_limits`.
  `--help` output is byte-identical for every changed CLI; outputs were compared against `HEAD` on the live `.beans/`
  (bean_progress, beans_to_issues, prioritise_beans), 200,000 random shell strings (git_guard) and a frozen tree (audit
  metrics). 1,019 tests pass.
- Gates: ruff `C90` with `max-complexity = 15` (only `run_holon_flow.py` ignored, with a `# why:`; 0 complexity `noqa`);
  `check_code_shape.py` fails on any function over CC 15 or nesting 4 using the audit's formula, on staged blobs
  (pre-commit, `harness_commit.py`) and over the tree (`tests/test_check_code_shape.py`); registered as the
  `complexity-limits` invariant (partial on 0887 for `run_flow`).
