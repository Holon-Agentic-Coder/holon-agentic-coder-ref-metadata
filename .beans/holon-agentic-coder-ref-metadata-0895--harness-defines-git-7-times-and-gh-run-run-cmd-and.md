---
# holon-agentic-coder-ref-metadata-0895
title: "Harness defines git 7 times and gh, run, run_cmd and utc_now 2-3 times each: one shared helper module"
status: completed
type: task
priority: normal
tags:
  - harness
  - self-improvement-audit
created_at: 2026-12-10T00:32:52Z
updated_at: 2026-12-10T06:08:23Z
---

## Notes

Found by the 2026-12-10T00:27:27Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md`, harness
column; harness measured at `HEAD` `f6869796f` with `--repo <harness root> --ref HEAD`). Scope: `.agents/scripts/`,
`.agents/skills/*/scripts/`, `tests/` (54 source files, 18,951 LOC; 48 test files, 712 tests).

### Evidence

- `def git` is defined in 7 harness scripts; `utc_now`, `run_cmd` and `run` in 3 each; `gh` in 2. Scripts reach each
  other through `sys.path.insert` rather than a package. Harness Aspect 6 (extensibility and seams): 6.5.

### Port or patch

Patch with one shared module now (`.agents/scripts/harness_git.py` or a small `.agents/lib/` package); when the scripts
move to HAC, these become calls into HAC's own git/gh helpers in `apps/sandbox-executor/src/sandbox_executor/flow/`.

### Size: large increments

One turn: 18 duplicate definitions to 0.

## Acceptance

- [x] One shared harness module defines git, gh, subprocess-run and UTC time helpers; 0 duplicate definitions of `git`,
      `gh`, `run`, `run_cmd` or `utc_now` remain in harness scripts.
- [x] Existing tests pass unchanged with `uv run pytest`.

## Resolution

One turn: 18 duplicate definitions to 0 (one implementation each in `.agents/scripts/harness_shell.py`).

- `harness_shell.py` holds `git` (with `check`, `env`, `optional_locks`), `git_checked` (raises the caller's error
  type), `git_stdout`, `gh` (stdin, injectable runner, caller's error type), `run_captured`, `run_cmd`, `run_echoed`,
  `stdout_or_raise`, `failure_text`, `utc_now` and `utc_stamp`.
- Removed: `git` from `post_merge_prune`, `combined_check`, `harness_commit`, `check_main_worktrees`, `sync_main`,
  `launch_readiness`, `resolve_known`; `gh` from `beans_to_issues`, `launch_readiness`; `run` from `lowest_model`,
  `launch_readiness`; `run_cmd` from `clean_workspace`, `install_holon`, `install_coherence`; `utc_now` from
  `timestamps`, `slot_keeper`, `run_holon_flow`. `combined_check.run` stays: it is the combined-suite entry point, not a
  subprocess helper (named in the check's allow-list with a `# why:`).
- Every flow-used script keeps its CLI and messages: `--help` output of 16 scripts is byte-identical to `HEAD`, and
  `launch_readiness`/`harness_commit` raise the same `GhFailure`/`HarnessCommitError` text. All 1,001 existing tests
  pass unchanged (1,014 with the new ones).
- Gate: `check_code_shape.py` reports any harness script under `.agents/` that defines a shared helper name, on staged
  blobs (pre-commit, `harness_commit.py`) and over the tree (`tests/test_harness_shell.py`); registered as the
  `shared-shell-helpers` invariant.
