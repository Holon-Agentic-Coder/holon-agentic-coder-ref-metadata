---
# holon-agentic-coder-ref-metadata-0795
title: "HAC: revert halted PRs to draft and post on-hold comment referencing superseding PR"
status: completed
type: task
priority: high
tags:
  - self-improvement
  - holon-agentic-coder
  - flow
  - pr-lifecycle
created_at: 2026-12-07T02:18:26Z
updated_at: 2026-12-07T15:50:03Z
---

## Problem

When a `holon flow` halts mid-lifecycle after already opening a non-draft PR (for example `HAC PR #622` on `CF-0146`,
`COH PR #148` on `CF-0149`, and `COH PR #149` on `CF-0148`), the PR stays in the open ready-for-review state with no
indication to the human maintainer that it is on hold or which superseding PR is taking over it. Maintainer rule
(2026-12-07): if a PR is halted it must revert back to draft state so the maintainer knows it is on hold, with a comment
on the PR saying it is on hold and referencing the PR that is taking over it.

## Proposed Change

1. In `holon-agentic-coder`'s flow engine / PR lifecycle helper, when `holon flow` halts or exits non-approved with an
   open non-draft PR, call `gh pr ready --undo <pr>` to revert the PR to draft and post an idempotent on-hold comment
   naming the halt cause.
2. When a superseding flow (`--supersedes <pr>`) opens or registers its replacement PR, verify the superseded PR is in
   draft state and post an idempotent on-hold comment referencing the replacement PR (`#<new_pr>`) taking over it.
3. Cover both transitions, idempotency (already draft / already commented), and fail-soft handling on `gh` errors with
   unit tests.

## Notes

- 2026-12-07T11:11:51Z: Launching flow hac-halted-pr-draft-on-hold on green 76dcaa48.
- 2026-12-07T13:14:13Z: PR #662 (hac-halted-pr-draft-on-hold) READY for human merge (BATCH READY #662/#663/#665/#666 on
  9d933e61): head 17d0437c, APPROVED on f4ae5155, 18/18 CI green, Stage 5 calibrated (EV 73.75 / 75.64, delta +1.89).

## Acceptance

- When `holon flow` halts or exits non-approved with an open non-draft PR, it automatically reverts that PR to draft
  (`gh pr ready --undo <pr>`) and posts an idempotent on-hold comment citing the halt reason.
- When a superseding flow (`--supersedes <pr>`) opens or registers its replacement PR, it ensures the superseded PR is
  in draft state and posts an idempotent comment referencing the replacement PR (`#<new_pr>`) taking over it.
- Unit tests cover both transitions, idempotency (already draft / already commented), and fail-soft handling on `gh`
  errors.

## Resolution

Delivered via [PR #662](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/662) and merged into `main`
(`792a4086607fdd0ce028b955647cead51b7212df`, head `17d0437c2e3848f2b0da89874c4bde05b455cf51`, `MAIN GREEN` on
`e5ee26ef`):

- **Key Architectural Deliverables**: Added `flow/github/pr_halt.py` (`hold_halted_pr`, `hold_superseded_prs`,
  `is_flow_approved`, `on_hold_marker`, `superseded_marker`) and `gh` lifecycle helpers in `flow/github/adapter.py`
  (`pr_lifecycle_view`, `pr_mark_draft`, `pr_post_comment`), wired into `flow/pipeline.py` and `flow/stages/review.py`
  so halted flows automatically revert open non-draft PRs to draft (`gh pr ready --undo`) with an idempotent on-hold
  comment and superseding flows reference the replacement PR.
- **Verification & Tests**: Added `apps/sandbox-executor/tests/flow/github/test_pr_halt.py`; 18/18 PR CI checks passed,
  `APPROVED` on `f4ae5155`, and `MAIN GREEN` confirmed on `e5ee26ef`.
- **Holon Flow Traversal**: All 5 stages (`Intent -> Plan -> Execute -> Review Loop -> Calibration`) completed
  successfully (`plans/I-1796642068-hac-halted-pr-draft-on-hold/P-1796642098-ANA-G4N_calibration.md`, EV `73.75` /
  `75.64`, delta `+1.89`).
