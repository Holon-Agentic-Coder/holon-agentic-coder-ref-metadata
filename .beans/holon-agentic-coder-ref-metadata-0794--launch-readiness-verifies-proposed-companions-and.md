---
# holon-agentic-coder-ref-metadata-0794
title: "Launch readiness verifies Proposed companions and split-sibling symbol references to stop intent-scope halts"
status: completed
type: feature
priority: high
tags:
  - harness
  - intent-scope
  - launch-readiness
created_at: 2026-12-07T01:54:20Z
updated_at: 2026-12-13T13:56:49Z
---

## Notes

Found by the 2026-12-07T01:48:29Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md`). Complementary to Bean `0775` (which owns `CF-0133..CF-0144`
pre-launch checks).

### Evidence

- `.agents/ledger/coordinator-failures.jsonl` now has `150` rows with a `92.7%` repeat rate; `intent-scope` is the #1
  failure category (`53/150` rows = `35.3%`), and **all `4` newest rows (`CF-0146..CF-0149`)** are `intent-scope`
  repeats totaling `~72.9m` of wasted flow runs:
  - `CF-0149` (`COH #148`, `~17.6m` halted Stage 4 iter 1): `holon intent-check` explicitly listed
    `src/holon_coherence/proxy/wire_log.py` and `tests/proxy/test_wire_log.py` as `Proposed companions`, yet the
    coordinator excluded them without grepping `src/` and `tests/` for `sys.modules.get('holon_coherence.mitm_addon')`.
  - `CF-0148` (`COH #149`, `16.8m` halted Stage 4 iter 1): copied historical `tests/commands/test_start.py` without
    grepping split sibling files (`tests/commands/test_start*.py`) on current `origin/main`
    (`tests/commands/test_start_web.py:276-279`).
  - `CF-0147` (`0762` v1, `9.2m` halted Stage 3/2) & `CF-0146` (`HAC #622`, `31.1m` halted Stage 4): missed
    callers/tests of modified boundary symbols (`scrub_payload(..., max_depth=0)` and `sync_with_target` ->
    `target_sync_merge.py`).
- In addition, `COH #148` (`0530` v1) aborted in `0.0s` at Stage 1 (`00:22:06Z`) after worktree creation (`3.3s` + `28s`
  relaunch) because assumption `A3` lacked `assumption_validation` and `assumption_risk` entries in the intent JSON — a
  pure schema check `launch_readiness.py` can catch before touching git worktrees.

### Proposed Change

1. In `.agents/scripts/launch_readiness.py` (complementary to `0775`), validate intent JSON schema completeness for
   Stage 1 (`assumption_validation` and `assumption_risk` matching every `assumptions` id) before worktree creation.
2. Add a scope-completeness check in `launch_readiness.py` that runs `holon intent-check` (or reads its JSON output) on
   the intent and flags any `Proposed companions` that match symbols/module names being retired or boundary-modified in
   the intent goal, as well as missing split-sibling test paths (`<stem>_*.py` when `<stem>.py` holds no matching symbol
   on `origin/main`), requiring either inclusion or an explicit `--ack-excluded-companions` justification.

### Expected Gain & Cost

- Targets the single largest failure category (`intent-scope`, `35.3%` of all `150` CF rows; `4/4` recent
  `CF-0146..0149` rows) before `15–31m` flow runs launch with incomplete scope.
- Cost: small `.agents/scripts/launch_readiness.py` extension and hermetic tests in `tests/test_launch_readiness.py`.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): CF-0151 logged for 0384 v1
  (hac-container-agent-stall-env) hitting Stage 3 touch_set_violation on tests/test_container_launch_characterisation.py
  (5 exact env_file_lines snapshots asserted on forwarded_env()). Extend launch_readiness.py symbol-caller scan to grep
  tests/_characterisation_.py and env_file_lines snapshots when modifying container_env.py / forwarded_env().
- 2026-12-08T10:13:51Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md): coordinator-failure
  ledger repeat flagged: `intent-scope` is now `58/156` rows (`CF-0154` bean `0810`: `flow/review/records.py` +
  `test_carried_finding_clean_tree.py` omitted; `CF-0155` bean `0816`: `flow/github/forge.py`,
  `tests/flow/github/fake_github.py`, `test_forge_protocol.py` omitted when adding a GitHub operation to `adapter.py`).
  Both cost a full Stage 1-3 run (`24.5 min` and `35.2 min` of execute) before the touch-set refusal. The readiness
  check should treat a new `adapter.py` operation as requiring the `GitForge` protocol trio, and a persisted-verdict
  change as requiring `records.py`.

## Acceptance

- `.agents/scripts/launch_readiness.py` validates that every `assumptions` entry in an intent JSON has matching
  `assumption_validation` and `assumption_risk` entries before `run_holon_flow.py` creates a worktree.
- `launch_readiness.py` surfaces `holon intent-check` `Proposed companions` and split-sibling path checks for symbols
  named in the intent, refusing unacknowledged omissions of matching `src/`/`tests/` callers or split-sibling files.
- Unit tests in `tests/test_launch_readiness.py` replay the `CF-0148` (split sibling), `CF-0149` (dropped Proposed
  companion), and `COH #148` (missing `A3` assumption fields) cases; `uv run pytest` passes.

## Resolution

Delivered in `.agents/scripts/launch_readiness.py` (with `.agents/scripts/launch_readiness_assumptions.py`,
`.agents/scripts/launch_readiness_companions.py`, `.agents/scripts/launch_readiness_symbols.py`) and
`.agents/skills/holon_flow/scripts/run_holon_flow.py`:

- Stage 1 assumption schema validation (`assumption_schema_refusal`): validates every `assumptions` entry has matching
  `assumption_validation` and `assumption_risk` entries (including required risk fields, high-score untestable
  mitigation, and `pr_question` impact checks) in `launch_readiness.py` and in `run_holon_flow.py` before worktree
  creation (`preflight:assumption-schema`), while preserving backward compatibility for intents with omitted/empty
  `assumptions`.
- Scope-completeness companion & caller checks (`companion_report`, `--ack-excluded-companions`, `--intent-check-json`):
  - Surfaces `holon intent-check --json` `Proposed companions` and refuses unacknowledged omissions matching symbols or
    modules named in the intent (including `sys.modules` and `from pkg import mod` references).
  - Checks split-sibling `.py` files (`<stem>_*.py`) when `<stem>.py` holds no matching symbol/literal on
    `origin/main`/`HEAD` while a split sibling does.
  - Scans `*.py` files for retired/boundary-modified symbols and dotted modules, `container_env.py`/`forwarded_env`
    `env_file_lines` characterisation snapshots (`CF-0151`), `flow/review/records.py` +
    `test_carried_finding_clean_tree.py` (`CF-0154`), and the `GitForge` protocol trio on `adapter.py` operations
    (`CF-0155`).
- Tests: `tests/test_launch_readiness.py` (`COH #148`, `CF-0148`, `CF-0149` replays) and
  `tests/test_launch_readiness_companions.py` (`CF-0147`, `CF-0151`, `CF-0154`, `CF-0155`, `--intent-check-json`, schema
  edge cases); `uv run pytest tests/test_launch_readiness*.py` (93 passed) and `ruff` / `mypy` / `ty` /
  `check_code_shape.py` / `check_self_explaining.py` passed.
