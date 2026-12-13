---
# holon-agentic-coder-ref-metadata-0648
title: "Pre-launch intent scope check: coordinator-drafted intents list every file a gate or reader change must touch"
status: completed
type: bug
priority: high
tags:
  - flow
  - harness
created_at: 2026-12-01T02:25:18Z
updated_at: 2026-12-13T15:23:43Z
---

## Notes

### Evidence

- CF-0089: bean 0530 (coherence-mypy-src-gate) assumed mypy flagged only 12 scratch errors inside scope; it also flagged
  mitm_addon.py, proxy/routing.py, proxy/steps/_compat.py and proxy/wire_log.py outside the touch set, so Stage 4 never
  reached consensus despite 3/3 approvals at iterations 4 and 5.
- PR #99 (bean 0634 slice): the `transactions.jsonl` readers were missing from the intent scope.
- Third repeat of the intent-scope category after 0610/0627; the drafting subagent infers scope from the bean text.

### Proposed Change

Before a coordinator-drafted intent is launched, a script derives the candidate touch set from the repository: run the
gate command (mypy, ruff, budget check) on the base and list the failing files, and grep the repository for readers and
writers of every named artifact. The intent is refused or auto-widened when the derived set is not a subset of the
declared scope. Each assumption in the intent carries the command that tests it, run before launch.

### Audit evidence, 2026-12-01T04:01:37Z (fifth-merge audit: drafting cost after the stricter scope rules)

- Intent files grew with the scope rules: `intent-0639` 7.3 KB (17 scope paths, 6 criteria, 4 assumptions) and
  `intent-0617` 6.4 KB (4 paths, 2 criteria) against `intent-0519` 17.4 KB (19 paths, 10 criteria, 10 assumptions) and
  `intent-0643` 24.3 KB (26 paths, 11 criteria, 12 assumptions, a 4,344-character goal). The whole text is copied into
  the target's append-only `intents.jsonl`.
- The scope check in this bean should also report size: an intent with more than about 12 scope paths or 8 criteria is a
  candidate to split into slices before launch, since Stage 2 took 12 to 29 min on these intents (median 18.3 min over
  four successful planner runs today) and Stage 4 reviews every criterion on every iteration.

Audit 2026-12-04T05:24:59Z (repeat flag, high): intent-scope is the top coordinator-failure category (35 of 108 rows)
and recurred 3 times in this wave: CF-0106 (coh #108 self-doc guard test), CF-0107 (#574 `flow/lazy_exports.py`), and an
unlogged #573 Stage 2 halt at 03:19:55Z (`flow/review/cli.py` outside intent.scope, 4.0 min wasted) that has no CF row.
A pre-launch scope check would have caught all three.

### Audit evidence, 2026-12-05T11:51:47Z (repeat flag)

CF-0118: coherence #118 (`coh-split-mitm-start-tests`, bean 0711) halted at Stage 2 after 4.1 min
(`plan_touch_set_out_of_scope`): splitting a test file moved its `unittest.mock` usage into new files that
`tests/test_no_unittest_references.py` ALLOWLIST must name, and the intent omitted that guard. Path-keyed whole-tree
guards (budgets, unittest allowlist, silent-pass and complexity ratchets) are the recurring blind spot; the pre-launch
check should list every guard whose allowlist names a moved or split file. `intent-scope` is now 43 of 128 CF rows
(repeat rate 91.4%).

- 2026-12-10T04:12:24Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): CF-0192 is
  another intent-scope row; intent-scope is the most repeated category (61 of 193 rows). Bean 0409 v2 halted twice in
  Stage 4 (03:32Z and 03:56Z; about 1.5 h, draft PR #747 closed) because the resolver needed review_request.py and
  delta_review_request.py, which the intent had listed as out of scope. The derived touch set must follow a changed
  decision function to the prompt and request builders that render its new mode. HAC home: Stage 1 intent scope
  derivation in the flow.

## Acceptance Criteria

- [x] A test intent whose gate fails on a file outside scope is refused with the file list.
- [x] A test intent naming a ledger file is refused unless every reader of it in the repository is in scope.
- [x] Tests run under `uv run pytest`.

## Update (2026-12-01T07:36:03Z audit): intent-scope repeats again (high)

- CF-0093 (bean 0643, PR #468): a test asserting the exact ACT-CAL key list (`test_calibration_commit.py`) was outside
  the scope of an intent that adds four keys; Stage 4 halted twice (about 30 min) plus planner and executor runs lost to
  Docker drops. intent-check did not flag it. Same category as CF-0089 and CF-0090.
- Add to the pre-launch check: when an intent adds, removes or renames keys of a ledger row or any exact-output
  contract, grep the target tests for exact-match assertions on it and require those files in scope.

### Evidence (2026-12-05 fifth-merge audit)

- Coordinator ledger: 116 rows, `intent-scope` 40 (34%), repeat rate 90.5%. In this window the touch-set breaches on
  #580, #581 and #596 (bean 0414) are the CF-0104 rule (grep companion tests for names a change moves) not applied to
  split and cycle-breaking intents. High priority repeat.

## Resolution

Completed via harness changes (building on `0794` in `.agents/scripts/launch_readiness_companions.py`):

- Added `.agents/scripts/launch_readiness_gates.py` (`ledger_reader_findings`, `extract_gate_commands`,
  `gate_failure_refusals`) and wired it into `.agents/scripts/launch_readiness_companions.py` (`companion_report`) and
  `.agents/scripts/launch_readiness.py` (`--gate-cmd`).
- Refuses intents when declared gate commands fail on tracked files outside scope (printing the failing file list) or
  when `.jsonl` ledger/artifact files named in the intent have `.py` readers/writers in the repository outside scope;
  also emits `Advisory (intent-size)` when scope exceeds 12 paths or criteria exceed 8 items.
- Added unit tests in `tests/test_launch_readiness_companions.py`.
