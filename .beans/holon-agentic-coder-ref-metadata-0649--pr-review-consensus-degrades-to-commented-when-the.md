---
# holon-agentic-coder-ref-metadata-0649
title: "PR review consensus degrades to COMMENTED when the bot account is also the PR author (GitHub self-approval 422)"
status: todo
type: bug
priority: normal
tags:
  - flow
  - harness
created_at: 2026-12-01T02:25:18Z
updated_at: 2026-12-01T02:25:18Z
---

## Notes

### Evidence

- HAC PR #457: the review bot posts as the same GitHub account that authored the PR, so `gh pr review --approve` returns
  422 and the reviewer falls back to a COMMENTED review. Consensus of 3 APPROVED reviewers then does not show as an
  approval and the final gate waits on a state GitHub cannot reach.

### Proposed Change

Record consensus in a check run or commit status (or a label applied by the flow) that does not depend on a PR review
state, and have the final-head check read that. Keep the review comment as the human-readable record.

## Acceptance Criteria

- With author equal to reviewer, consensus 3/3 APPROVED yields a passing consensus status without a 422 retry loop.
- Tests run under `uv run pytest`.

## Resolution
