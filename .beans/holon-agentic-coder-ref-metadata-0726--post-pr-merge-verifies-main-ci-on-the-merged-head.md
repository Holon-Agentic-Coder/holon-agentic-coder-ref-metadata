---
# holon-agentic-coder-ref-metadata-0726
title: "post-pr-merge verifies main CI on the merged head and logs a fix bean at once when main is red"
status: todo
type: feature
priority: high
tags:
  - harness
  - post-merge
  - pipeline
created_at: 2026-12-05T09:58:57Z
updated_at: 2026-12-05T09:59:54Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (harness).

### Evidence

- After the 2026-12-05 merge sweep, coherence `main` went red on `5f19bae` and `ad42272` (bean 0724). The
  `post-pr-merge` skill (`.agents/skills/post_pr_merge/SKILL.md`) has no step that reads the CI result on the merged
  head of `main`, so the break was found by the audit, not by the post-merge run that processed the same PRs.
- Concurrent flows branch from `origin/main`; while `main` is red every new flow inherits the failure and its Stage 3
  pre-push and Stage 4 CI fail on a defect it did not make.

### Proposed change

- `post-pr-merge` waits for the push-to-main workflows on the merged head (bounded, about 10 min); when a required job
  fails it names the failing test, compares with the parent commit to find the PR that introduced it, logs a critical
  bean at once, and tells the coordinator to hold new launches on that repository until it is fixed.
- When several PRs merge in one sweep, check only the last merged head and bisect over the sweep on failure.

### Expected gain and cost

- Gain: a red `main` is detected minutes after the merge instead of at the next audit; no flow launches on a red base.
- Cost: one bounded wait per post-merge run, inside the post-merge subagent.

## Resolution
