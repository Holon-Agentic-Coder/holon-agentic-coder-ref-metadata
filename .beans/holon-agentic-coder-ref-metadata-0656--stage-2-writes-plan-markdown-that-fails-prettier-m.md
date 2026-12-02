---
# holon-agentic-coder-ref-metadata-0656
title: "Stage 2 writes plan markdown that fails Prettier; most PRs need a hand-pushed format commit"
status: in-progress
type: bug
priority: high
tags:
  - holon-agentic-coder
  - holon-coherence
  - flow
created_at: 2026-12-01T07:35:36Z
updated_at: 2026-12-02T23:24:35Z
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

## Acceptance Criteria

- A plan with a misaligned table or list is committed Prettier-clean by Stage 2 (test asserts `prettier --check` passes
  on the committed file).
- Stage 2 fails with a named cause when Prettier cannot format its plan.
- Tests run under `uv run pytest`.

## Resolution
