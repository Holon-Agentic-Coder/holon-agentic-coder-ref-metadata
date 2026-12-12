---
# holon-agentic-coder-ref-metadata-0882
title: "Ready-to-merge comment supersedes on-hold comment on halted PRs"
status: todo
type: task
priority: normal
created_at: 2026-12-09T20:50:55Z
updated_at: 2026-12-09T20:50:55Z
---

## Notes

Rule (maintainer, 2026-12-09): a PR that carries an on-hold comment and later becomes ready to merge gets a "Ready to
merge" comment naming the head SHA and superseding the on-hold comment. Bean 0795 (completed) covers only the on-hold
side.

## Acceptance

- [ ] A check (script plus test) fails closed when a PR that is READY per the readiness script has an on-hold comment
      with no later "Ready to merge" comment.
- [ ] The engine posts the "Ready to merge" comment itself when it marks a halted PR ready, naming the head SHA.
- [ ] The registry entry halted-pr-draft-and-comment returns to enforced.

## Resolution
