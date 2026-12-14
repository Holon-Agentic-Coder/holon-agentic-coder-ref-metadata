---
# holon-agentic-coder-ref-metadata-0384
title:
  "The 90 s stall budget cuts long-thinking models: every Fable 5.2 reviewer failed, and the loop retried unchanged"
status: completed
type: bug
priority: high
tags:
  - flow
  - budgets
  - stage-4
  - models
  - holon-agentic-coder
created_at: 2026-11-23T12:40:00Z
updated_at: 2026-12-13T21:43:03Z
---

## Problem

With `--model claude-fable-5-2` every Stage 4 reviewer was cut: "review turn cut short: review stall budget of 90 s
exceeded after 90.2 s" (PR #260 iterations 1 to 3, PR #263 iteration 1, 2026-11-23). `HOLON_TURN_STALL_SECONDS` defaults
to 90 s of silence on the stream; Fable thinks longer than that before it streams anything. Planning and execution on
Fable were not cut. Setting `HOLON_TURN_STALL_SECONDS=600` fixed it (PR #260 approved 3/3 in a 38.8-minute round).

Each failed round cost a full ensemble launch, and the flow was resumed three times with nothing changed before the
cause was noticed: the failure reads as "the reviewer ensemble did not complete", not as a configuration problem.

## Goal

- Liveness is not only streamed text: thinking, tool-call and keep-alive events count, so a model that is working is not
  treated as stalled.
- The stall default depends on the runner and model capability (or scales with the turn timeout) instead of one 90 s
  constant; the resolved value is in the budgets log line.
- When every reviewer of a round is cut by the stall budget, the stage fails with a message that names the budget and
  the variable to raise, and the review loop does not count it as a review iteration.
- A resume that would repeat a round that failed identically (same head, same budget) refuses with that message instead
  of running it again.

## Audit evidence (2026-11-26T03:50Z, fifth-merge audit)

- Not only Fable Stage 4 reviewers: on `2026-11-26T01:04:45Z`, `0371` sub-intent 2 (`#311`) Stage 3 executor on
  `claude-agent / claude-opus-5-5` was killed by
  `Stopping agent turn: execute stall budget of 90 s exceeded after 90.5 s` after **`20.93 min`**
  (`todo/flow-ledger-fragments-and-promotion.log:1782-1820`), forcing a manual resume with
  `HOLON_TURN_STALL_SECONDS=600`.
- **Audit evidence (2026-12-04 fifth-merge audit, `holon-agentic-coder@693f81789`):** `PR #563`
  (`hac-pytest-migrate-unittest-b25`, `antigravity-agent / gemini-4-neon`) hit the `90s` Stage 3 stall timeout at
  `00:01:45Z` (`4.5m` elapsed, `5ea2e66c` partial commit in `todo/flow-0176-b25.log`), forcing manual resume at
  `00:02:48Z` (`+1.05m` idle) with `HOLON_TURN_STALL_SECONDS=600`.

## Notes

- 2026-12-07T01:55:20Z: Fifth-merge audit (2026-12-07T01:48:29Z): default 90s plan stall budget cut 3 distinct Stage 2
  gemini-4-neon runs (5 kills total): HAC #630 a1 (90.2s + 90.1s -> failed Stage 2, 275.5s wasted), COH #150 (90.1s
  salvaged 0B, retried inside 335.6s Stage 2), and bean 0767 (90.1s salvaged 1278B + 90.0s salvaged 1128B missing ##
  Touch Set, committed touch_set:null plan branch before 0785 check failed Stage 2 in 466.4s).
- 2026-12-07T03:50:49Z: Launched Slice 1 flow hac-model-stall-budget (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main d3206da2 for non-text liveness signals, model/default stall budget scaling, and
  HOLON_TURN_STALL_SECONDS breach diagnostics.
- 2026-12-07T07:03:42Z: Post-merge PR #640 (Slice 1 hac-model-stall-budget, merged 7984828a, head aac456e3, APPROVED on
  167696a4, Stage 5 calibrated plans/I-1796615523-hac-model-stall-budget/P-1796615550-ANA-G4N_calibration.md, 18/18 CI
  green): scaled default HOLON_TURN_STALL_SECONDS from 90s to 300s (capped by finite HOLON_TURN_TIMEOUT_SECONDS) for
  long-thinking models/runners/effort modes in budget_limits.py/budgets.py, classified thinking/tool_call/keep_alive
  stream events toward liveness in turns.py, added HOLON_TURN_STALL_SECONDS remediation to stall BudgetBreach.describe()
  in budgets_timer.py, synced
  env_registry_budget_proxy.py/config_env_keys.py/docs/budgets.md/docs/environment_variables.md, and added unit tests.
  Remaining: Slice 2 Stage 4 review-loop stall non-iteration-counting and identical-head retry refusal.
- 2026-12-07T07:28:22Z: Fifth-merge audit (2026-12-07T07-21-49Z): prior to PR #640 merging at 07:00:12Z, 5 of 6 window
  flows hit the 90s stall budget (PR #636 Reviewer 3 cut at 90.1s wasting 13.45m + 70s idle + 7.83m iter 2; PR #639 hit
  90s twice in Stage 2 forcing resume +4.95m + 67s idle; PR #637/#638/#640 each salvaged once in Stage 2). Slice 2
  (Stage 4 stall non-iteration-counting and identical-head retry refusal) remains.
- 2026-12-07T08:14:40Z: Bug found on PR #643 (hac-align-prettier-version): even after #640 merged
  resolve_default_stall_seconds()=300.0, config_env.py:33 still injects budgets.DEFAULT_STALL_SECONDS ('90') into
  DEFAULTS/env, causing load_budgets() to treat HOLON_TURN_STALL_SECONDS='90' as an explicit override and still kill
  Stage 2 gemini-4-neon at 90s unless HOLON_TURN_STALL_SECONDS=600 is passed; include config_env.py fix alongside
  Slice 2.
- 2026-12-07T08:25:50Z: Launched Slice 1b flow hac-config-env-stall-default (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main de54ca82: removes budgets.ENV_TURN_STALL ('90') from config_env.DEFAULTS so
  apply_to_environ() stops shadowing budgets.resolve_default_stall_seconds() (300s) at CLI startup (intent
  todo/intent-0384-hac-config-env-stall-default.json, coverage todo/intent-coverage-0384.json).
- 2026-12-07T09:40:53Z: PR #649 (hac-config-env-stall-default) completed all 5 stages (APPROVED 3/3, 18/18 CI green,
  calibrated EV 69.73/65.51 delta -4.22, pr_readiness READY).
- 2026-12-07T10:27:01Z: Post-merge PR #649 (Slice 1b hac-config-env-stall-default, merged
  188bbebdf68889a7d803f94d16df8861664b0051, head 4246ae4a30640cdc232f231f069083a9f3b5bf3f, APPROVED on b4dfef49, Stage 5
  calibrated plans/I-1796631972-hac-config-env-stall-default/P-1796632026-ANA-G4N_calibration.md, 18/18 CI SUCCESS, MAIN
  GREEN on 98aa0409): removed config_env.DEFAULTS HOLON_TURN_STALL_SECONDS='90' shadow. Remaining: Slice 2 (Stage 4
  review-loop non-iteration-counting & identical-head refusal).
- 2026-12-07T11:11:51Z: Confirmed container stall root cause on 76dcaa48: launcher/container_env.py:68 forwards
  HOLON_AGENT_ID only while budget_limits.py:46-50 reads HOLON_AGENT/HOLON_MODEL, causing 0392 Stage 2 90s stall kill
  despite #649. Launching Slice 1c hac-container-agent-stall-env.
- 2026-12-07T12:42:12Z: v1 halted at Stage 3 on touch_set_violation (test_container_launch_characterisation.py, logged
  CF-0151). Dead v1 worktree removed; launched v2 (hac-container-agent-stall-env-v2, subagent
  5f7f89da-3482-4553-a3ac-59f60c127f3f) with 5-file scope on 9d933e61d.
- 2026-12-07T16:27:50Z: PR #668 (Slice 1c v2, 5f7f89da, head 5c26e3bb) APPROVED 3/3, 18/18 CI green, calibrated EV
  70.47/69.19, certified in BATCH READY: #668 #670 #671 #672 #673 on e5ee26ef; awaiting human merge.
- 2026-12-07T20:34:35Z: Post-merge: PR #668 (Slice 1c v2, merge d2b5d9f9, head 5c26e3bb, APPROVED on 4278e180, 18/18 CI
  SUCCESS, Stage 5 calibrated EV 70.47/69.19) merged cleanly; Slice 2 (Stage 4 review-loop stall non-iteration-counting
  and identical-head retry refusal) remains.
- 2026-12-13T20:12:36Z: HAC PR #807 (hac-review-stall-no-loop-v2, head e43e8fbb) READY: 3/3 APPROVED (0/0/0) iter 1,
  calibrated, 18/18 CI green, MERGEABLE/CLEAN, certified in 5-PR HAC batch #802 #803 #804 #806 #807 on origin/main
  08bafd21.

## Acceptance

- Thinking, tool-call, and keep-alive events keep active turns alive (delivered by PR #640).
- Resolved stall default scales for long-thinking models/runners without being shadowed by config_env.DEFAULTS '90',
  while honoring explicit HOLON_TURN_STALL_SECONDS overrides.
- When every reviewer of a round is cut by the stall budget, the failure names HOLON_TURN_STALL_SECONDS and is not
  counted as a review iteration, and an identical-head/same-budget retry refuses instead of looping.

## Resolution

- Slice 1c v2 delivered via [PR #668](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/668) (`d2b5d9f9`):
  updated `launcher/container_env.py` and `budget_limits.py` with tests in `tests/test_budgets.py`,
  `tests/test_container_env_stall.py`, and `tests/test_container_launch_characterisation.py`. `pr_readiness`
  (`--record`): `READY` on head `5c26e3bb`, consensus `APPROVED` on `4278e180`, 18/18 CI `SUCCESS`, Stage 5 calibration
  `success` (`plans/I-1796647355-hac-container-agent-stall-env-v2/P-1796647384-ANA-G4N_calibration.md`).
- Remaining: none; Slice 2 delivered via [PR #807](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/807)
  (`hac-review-stall-no-loop-v2`, merged into `main` as `ac27027635cdb021e03a98e5fd231016014b103a`):
  - **Key Architectural Deliverables**: Added `apps/sandbox-executor/src/sandbox_executor/flow/review/stall_guard.py`
    (`_handle_all_stall_round`, `_stall_retry_refusal`, `_stall_failure_message`), wired into
    `flow/review/loop_iteration.py` and `flow/review/loop.py`, with fallback handling in `flow/stages/review.py` so an
    all-stall round names `HOLON_TURN_STALL_SECONDS` without counting as a review iteration and
    identical-head/same-budget retries refuse before dispatching reviewers/resolvers.
  - **Verification & Tests**: Added `apps/sandbox-executor/tests/flow/review/test_stall_guard.py`.
    `intent_coverage.py --bean 0384 --check-closure --pr 807 --slug hac-review-stall-no-loop-v2` exited `0`.
    `pr_readiness.py 807 --repo Holon-Agentic-Coder/holon-agentic-coder --record`: head
    `e43e8fbb4dcf59da89f6f3b4be1363a2f46d7248`, consensus `APPROVED` on `48c5c1c6`, 18/18 CI `SUCCESS`.
  - **Holon Flow Traversal**: Completed all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration
    `calibrate=success` at `plans/I-1797187089-hac-review-stall-no-loop-v2/P-1797187152-PIA-Q3AOM_calibration.md`).
