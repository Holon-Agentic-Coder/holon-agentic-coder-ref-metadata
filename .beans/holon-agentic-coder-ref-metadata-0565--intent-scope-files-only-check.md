---
# holon-agentic-coder-ref-metadata-0565
title: "Check: intent scope lists files only, never directories or globs"
status: completed
type: task
priority: high
tags:
  - invariants
  - intent
  - overlap
  - holon-agentic-coder
created_at: 2026-11-26T23:09:56Z
updated_at: 2026-12-04T02:39:53Z
---

## Instruction (maintainer, 2026-11-27 local)

"For the invariants that are not explicitly checked or there's no tests, create a bean so the invariants NEVER slip
through." Parent: Bean 0562.

## Invariant

Intent scope lists files. Directories and globs widen the touch set and block every other flow at Stage 3.

## Check

- `holon intent-check` fails on a scope entry that is a directory, ends in `/`, or contains glob characters; it also
  warns on known hub files (`flow/lazy_exports.py`, `conftest.py`, `docs/*.md`, `scripts/pre_commit_check.py`).
- Stage 1 refuses such an intent the same way (not only the CLI check).

## Common acceptance

- The check runs automatically (pre-commit hook and/or CI, and the flow gate where it applies); no agent has to remember
  it.
- The check is proven to fail on a real or reconstructed violation (a test with today's evidence) before it is trusted,
  and passes on the cleaned state.
- Self-explaining code invariant in anything written: no docstrings, no comments except `# why:`.
- Target-repository work goes through `holon flow`; the intent never names harness paths or bean ids.

## Progress

- 2026-11-27: PR #363 merged (`cde6ea40`, combined with bean 0564). Delivered: `intent-check` exits 2 on a directory,
  trailing-slash or glob scope entry and warns on the four hub files (`intent_payload_rules.py`); Stage 1 refuses slash
  and glob entries through `validate_intent_questions`; tests in `test_intent_payload_rules.py` and
  `test_intent_scope_check.py`.
- Remaining: Stage 1 does not refuse an existing directory entry, because `validate_intent_questions` has no worktree
  and the code leaves that case to `intent-check`. The acceptance item "Stage 1 refuses such an intent the same way" is
  therefore partly delivered. Kept open for that item.
- **Slice 2 ([PR #565](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/565), merged into `main` as
  `9c134ece1cfaccd1bb5be795ba4772be388e0a23` at `2026-12-04T02:26:07Z`, `hac-stage1-refuse-dir-scope`):** Completed all
  5 stages (`antigravity-agent` / `gemini-4-neon`), forwarding `worktree` from `IntentStage.validation_error()`
  (`flow/stages/intent.py`) and `entrypoint/intent_creator.py:main()` through
  `validate_intent_questions(..., worktree=...)` (`flow/intent_questions.py`) into `check_intent_payload` with hermetic
  tests in `tests/flow/test_intent_questions.py` so Stage 1 refuses bare existing directory scope entries. Verified via
  `pr_readiness.py 565 --record` (`READY`, head `6cc9f58dbeeb88a53c98812ca9e55796b246bf63`, consensus `APPROVED` on
  `23019e89`, `18/18` CI `SUCCESS`, Stage 5 calibration `calibrate=success` at
  `plans/I-1796343046-hac-stage1-refuse-dir-scope/P-1796343071-ANA-G4N_calibration.md`, Predicted EV `35.87` / Actual EV
  `41.77`, ΔEV `+5.90`, `gates: consensus=ok, calibration=ok, pipeline=ok`). Worktree
  `flow-hac-stage1-refuse-dir-scope`, local/remote `I-1796343046-hac-stage1-refuse-dir-scope/*` branches, and state file
  pruned.

## Resolution

Delivered via [PR #363](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/363) (`cde6ea40`) and
[PR #565](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/565)
(`9c134ece1cfaccd1bb5be795ba4772be388e0a23`): both `holon intent-check` and Stage 1 (`IntentStage.validation_error` /
`validate_intent_questions`) now refuse directory, trailing-slash, and glob scope entries identically.
