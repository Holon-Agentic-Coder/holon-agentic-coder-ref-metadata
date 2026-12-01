---
# holon-agentic-coder-ref-metadata-0658
title: "gh prints an event-listen hint block on stdout, contaminating scripted reads"
status: todo
type: task
priority: normal
created_at: 2026-12-01T10:35:33Z
updated_at: 2026-12-01T10:35:33Z
---

## Notes

The installed `gh` prints a multi-line `hint: if you need to wait for this pull request ... use gh event listen ...`
block on **stdout** after `gh pr view` (and some `gh api` calls). Anything that pipes or redirects that output picks it
up:

- On 2026-12-01 the block leaked into local-llm-eval PR #20's description through a scripted body read. A review loop
  caught and fixed it.
- In this session the block also polluted `gh pr view --json ... --jq` results, which then had to be filtered by hand.

Proposed fix: find the setting or env var that turns the hint off (or a `gh` version without it), set it in the harness
environment, and add a check that `gh pr view <n> --json state --jq .state` prints exactly one line.

## Resolution
