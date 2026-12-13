---
# holon-agentic-coder-ref-metadata-0575
title: "Process invariants still without an automatic check (registry gaps)"
status: in-progress
type: task
priority: high
tags:
  - harness
  - invariants
  - tests
created_at: 2026-11-26T23:22:20Z
updated_at: 2026-12-13T17:13:09Z
---

## Origin

The invariant registry (Bean 0573, `.agents/invariants.yml`) lists these hard rules as `missing` or `partial` with no
dedicated bean. Parent: Bean 0562.

## Gaps

- Sole change path: no check that a target-repository change came from a flow (for example a server-side ruleset that
  rejects pushes to non-flow branches, plus a PR-body gate).
- Default Holon coding model and the Subagents model tiers: no gate that a launch used the named ladder.
- Never merge a PR that targets `main`: no server-side guard (branch protection requiring a human reviewer).
- Tests only via `uv run pytest`: no scan of skills, scripts and docs for bare `pytest`, `unittest` or `PYTHONPATH`.
- Flow concurrency and merge backfill: no counter that refuses a fifth concurrent flow.
- Coordinator failure ledger: format is checked, but not that every halt, park or wasted run produced a row.
- Self-improvement audit: ordering is checked, but not that one ran at session start or after every fifth merge.
- Git hooks: installed by hand until the installer is run; no check that a clone has them.

## Check

Each gap gets its check, proven to fail on a reconstructed violation and to pass on the clean state, then its registry
entry moves to `enforced`.

## Common acceptance

- The check runs automatically; no agent has to remember it.
- Self-explaining code invariant in anything written: no docstrings, no comments except `# why:`.
- Target-repository work goes through `holon flow`; the intent never names harness paths or bean ids.

## Notes

- 2026-12-13T15:08:00Z: Enforced in harness and wired into .agents/invariants.yml: tests-only-via-uv-run-pytest (new
  .agents/scripts/check_test_commands.py + tests/test_check_test_commands.py, wired into staged_validation.py and
  test-hygiene.yml); flow-concurrency (wired check_slot_utilisation.py, slot_keeper.py, launch_readiness.py,
  run_holon_flow.py, and tests/test_check_slot_utilisation.py); self-improvement-audit wired check_audit_log.py and
  tests/test_check_audit_log.py (bean 0641); default-holon-coding-model wired check_coding_model.py, flow_fallback.py,
  tests/test_check_coding_model.py, and tests/test_flow_fallback.py (partial); hooks-installed added
  install_git_hooks.py --check and test_check_flag_reports_missing_stale_and_non_executable_hooks (partial). Remaining
  on 0575: sole-change-path (server-side ruleset and target PR gate), never-merge-into-main (GitHub branch protection
  requiring human reviewer), default-holon-coding-model & subagents-follow-model-tiers launch-time enforcement,
  coordinator-failure-ledger halt-row coverage check, self-improvement-audit session-start / 5-merge trigger check,
  single-commit-and-bean-id-path direct git commit refusal, and hooks-installed auto-check on clone.
- 2026-12-13T17:13:09Z: Enforced all 6 remaining local-checkable registry entries and upgraded them to enforced in
  .agents/invariants.yml: default-holon-coding-model, subagents-follow-model-tiers, hooks-installed,
  single-commit-and-bean-id-path, coordinator-failure-ledger (halt coverage), and self-improvement-audit (session-start
  / 5-merge trigger). Remaining strictly external GitHub server-side / target-PR-gate entries kept missing under 0575:
  sole-change-path and never-merge-into-main (separate from 0566 flow-branch force-push rulesets).
