---
# holon-agentic-coder-ref-metadata-0959
title: "Automated checks for board-state invariants (definition-of-done, issue-state sync, no status labels)"
status: todo
type: task
priority: high
tags:
  - invariant
  - board-state
created_at: 2026-12-15T10:03:15Z
updated_at: 2026-12-15T10:11:14Z
---

## Notes

PR #342 landed three hard rules in `AGENTS.md` without their `.agents/invariants.yml` entries, so
`tests/test_invariant_registry.py` failed and `main` went red. The entries now land as `missing` backed by this bean;
the automation they await follows the port rule: build the checker here, port to the target repos once clean.

HAC home: apps/holon-agentic-coder/main/scripts (board-state gates port there once the harness checker is clean).

## Acceptance

- [ ] A check flags a Project #2 Done card whose linked issue carries unticked acceptance boxes
- [ ] A check flags a CLOSED issue sitting in Done with unverified acceptance (issue-state ↔ board column sync)
- [ ] A check flags any open issue carrying a Project #2 column name as a label
- [ ] The three `missing` registry entries move to `enforced` citing the new checks and this bean completes

## Resolution
