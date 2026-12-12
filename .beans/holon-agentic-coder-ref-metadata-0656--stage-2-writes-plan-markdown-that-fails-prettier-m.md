---
# holon-agentic-coder-ref-metadata-0656
title: "Stage 2 writes plan markdown that fails Prettier; most PRs need a hand-pushed format commit"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - holon-coherence
  - flow
created_at: 2026-12-01T07:35:36Z
updated_at: 2026-12-03T17:09:45Z
---

## Notes

### Evidence (2026-12-01 session-start audit)

- Bean 0645 (HAC PR #461) formats python fences in plan markdown with ruff, but Stage 2 still does not run Prettier on
  the plan file. Five of the nine PRs merged since the 04:03Z audit carry a hand-pushed Prettier commit on their own
  plan: HAC #465 (`2ab0fc68` style: prettier format plan), #467 (`b6609f28`), #469 (`ffce273d`, pushed after Stage 4
  began), Coherence #101 (`dc22cae1`, plus `d86b9ec1` for the execution report) and #102 (`ddd358b8`).
- HAC #469: `Test - Hygiene` failed on the execution head `7210c93a`; the plan format commit came 4.5 min later,
  mid-review.
- Coordinator ledger repeats: CF-0087 (plan fence, 3 wasted Stage 4 iterations) and CF-0092 (plan format check run after
  Stage 3 started, fix committed to the wrong branch). Each flow brief now carries a manual plan format step; that
  manual step is the cost this bean removes.
- Each hand commit is one more head: one extra full CI run (about 8 min of runner time) and, when pushed mid-review, a
  moved head for Stage 4.

### Proposed change

1. Stage 2 runs Prettier (the target's pinned version and config) on the plan markdown before committing it, in the same
   step that already runs ruff on its python fences.
2. Stage 2 fails closed if `prettier --check` still fails on its own plan file.
3. Bean 0650 does the same for Stage 3 `executions/E-*.md`; together they let the coordinator drop the manual format
   step from every brief.

### Expected gain and cost

- Gain: no hand-pushed format commits (5 of 9 PRs today), no hygiene CI failure from the flow's own plan, one CI run
  less per affected flow, and one brief step and one coordinator failure category (CF-0087, CF-0092) gone.
- Cost: one engine slice in the Stage 2 commit path plus a test.

### Recovery note (re-cut from main after PR #476 / CF-0096)

- Superseded PR #476 (exhausted 25 Stage 4 review iterations because reviewers flagged `formatting.py` calling private
  `calibration_format._prettier_failure`, while `calibration_format.py` and `tests/flow/conftest.py` were outside
  scope).
- Closed PR #476, pruned the old worktree/branches, logged `CF-0096`, and re-cut
  `todo/intent-0656-hac-stage2-plan-prettier.json` from `origin/main` (`542ff14a8`) with `calibration_format.py`,
  `tests/flow/conftest.py`, and `tests/test_formatting.py` added to scope so `repository_prettier_failure` can be
  promoted as a clean public shared helper.
- `holon intent-check` reported zero missing files and 23 advisory companion proposals (excluded because external
  signatures like `format_calibration_report` and `converge_prettier` remain unchanged and other callers need no edits);
  `intent_coverage.py --bean 0656` exited `0`, and 8-way scope disjointness across active/ready flows is clean.
  Relaunched on `antigravity-agent` / `gemini-4-neon`.
- Re-cut Stage 2 succeeded (`plans/I-1796269935-hac-stage2-plan-prettier/P-1796269958-ANA-G4N.md`, checkpoint preserved
  at `apps/holon-agentic-coder/flow-hac-stage2-plan-prettier/.holon/flow/checkpoint-hac-stage2-plan-prettier.json`),
  then Stage 3 halted at `10.4m` on `RuntimeError: can't start new thread` (`turns.py:502`) due to `--pids-limit=512`
  (`CF-0097`). Parked behind bean `0673` for Stage 3 checkpoint resume once `0673` merges and `holon` reinstalls.

## Acceptance Criteria

- A plan with a misaligned table or list is committed Prettier-clean by Stage 2 (test asserts `prettier --check` passes
  on the committed file).
- Stage 2 fails with a named cause when Prettier cannot format its plan.
- Tests run under `uv run pytest`.

## Resolution

- **Merged via [PR #504](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/504)**
  (`a2db73ae53cf9928acb3b4269197cc306173b45a`, `2026-12-03T16:05:20Z`; `pr_readiness.py 504 --record` = `READY`, head
  `9a9a2026e81c697d8c88223981469f3b938798b7`, consensus `APPROVED` 3/3 `0/0/0` on `a096975d`, `18/18` CI `SUCCESS`,
  calibration at `plans/I-1796269935-hac-stage2-plan-prettier/P-1796269958-ANA-G4N_calibration.md`, ΔEV `+16.65`). Stage
  2 now formats plan markdown Prettier-clean and catches Prettier warnings cleanly without failing closed.
  Fast-forwarded `apps/holon-agentic-coder/main` to `a2db73ae53`, rebuilt Holon images (`holon 0.1.0`), and pruned
  worktree `flow-hac-stage2-plan-prettier` plus `I-1796269935-hac-stage2-plan-prettier/*` branches.
