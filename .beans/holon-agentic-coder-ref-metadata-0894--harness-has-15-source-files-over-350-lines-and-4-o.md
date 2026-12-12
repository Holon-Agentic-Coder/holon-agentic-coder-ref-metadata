---
# holon-agentic-coder-ref-metadata-0894
title: "Harness has 15 source files over 350 lines and 4 over 900: take them to 0 by split or port to HAC"
status: in-progress
type: task
priority: high
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:32:52Z
updated_at: 2026-12-10T06:28:23Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- 15 of 54 harness source files exceed 350 lines; 4 exceed 900:
  `.agents/skills/prioritise_beans/scripts/prioritise_beans.py` 3,063,
  `.agents/skills/bean_progress/scripts/bean_progress.py` 2,152, `.agents/skills/holon_flow/scripts/run_holon_flow.py`
  1,466, `.agents/skills/clean_workspace/scripts/clean_workspace.py` 1,216. Then `ecosystem_audit.py` 547,
  `beans_to_issues.py` 542, `slot_keeper.py` 514, `main_ci_check.py` 475. Tests: `tests/test_bean_progress.py` 1,027,
  `tests/test_clean_workspace.py` 929. HAC: 17 of 508 over 350, 0 over 900; Coherence 0.

### Port or patch

- `run_holon_flow.py`: port its preflight and launch steps into HAC (`apps/sandbox-executor/src/sandbox_executor/flow/`,
  `.../launcher/`) instead of splitting it; what remains in the harness is a thin launcher.
- `bean_progress.py`, `prioritise_beans.py`: split now (they are the harness's live dashboards); long-term home a
  `holon status` command under `apps/sandbox-executor/src/sandbox_executor/cli/` (0216, 0218).
- `clean_workspace.py` and the files under 600 lines: split.

### Size: large increments

15 files to 0 in at most two turns: turn 1 splits the 3 harness-only files over 900 lines into packages and both test
files over 900 (15 to under 8, 900+ to 0 apart from `run_holon_flow.py`); turn 2 splits the rest and adds a file-size
check (to 0, `run_holon_flow.py` gone or under 350 after its port).

## Acceptance

- [ ] No harness source file over 350 lines and no harness test file over 900 lines.
- [x] A file-size check in pre-commit and `Test - Hygiene` fails on a new harness source file over 350 lines.

## Resolution

Turn 1 and turn 2 done in one pass; one item remains, owned by the port bean 0887.

- Before: 15 harness source files over 350 lines (4 over 900, the largest `prioritise_beans.py` at 3,007) and 2 test
  files over 900. After: 1 source file over 350, `run_holon_flow.py` (1,414), which the bean ports into
  holon-agentic-coder (0887) instead of splitting; 0 test files over 900.
- Splits into sibling modules, every original keeping its CLI and the names tests and other scripts use:
  `prioritise_beans` 3,007 to 248 (+ document and data modules; narrative and override tables moved to
  `prioritise_beans_narrative.json` and `prioritise_beans_overrides.json`, `SKILL.md` updated), `bean_progress` 2,264 to
  150 (+14 modules), `clean_workspace` 1,280 to 146 (+6), `beans_to_issues` 594 to 187, `ecosystem_audit` 587 to 218,
  `slot_keeper` 512 to 313, `ast_metrics` 493 to 220, `main_ci_check` 487 to 132, `pr_readiness` 483 to 163,
  `post_merge_prune` 471 to 286, `measure_agent_loop` 464 to 172, `launch_readiness` 452 to 229, `git_guard` 405 to 234,
  `measure_codebase` 396 to 203, `event_watcher` 388 to 293. `tests/test_bean_progress.py` 1,005 to 686 (+
  `test_bean_progress_flows_merge.py`, `bean_progress_fixtures.py`).
- Byte-identical `--help` for all 13 CLIs; generated triage Markdown, bean-progress JSON/table and audit metric JSON
  compared equal to the pre-split code; 1,023 tests pass (one test's fixed script count became a lower bound).
- Gate: `check_code_shape.py` fails on a harness source file over 350 lines or a test file over 900, on staged blobs
  (pre-commit, `harness_commit.py`) and over the tree (`tests/test_check_code_shape.py`); only `run_holon_flow.py` is
  exempt, with a `# why:` naming 0887. Registered as the `file-size-limits` invariant (partial on 0887).
- Remaining: acceptance item 1 closes when 0887 ports `run_holon_flow.py` and drops it from `SIZE_EXEMPT`.
