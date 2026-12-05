---
# holon-agentic-coder-ref-metadata-0773
title: "Launch overlap preflight script: refuse flow launch when open PRs or local flows hold intent files"
status: scrapped
type: task
priority: normal
tags:
  - harness
  - coordination
created_at: 2026-12-05T14:56:52Z
updated_at: 2026-12-05T15:03:52Z
---

## Notes

CF-0133, CF-0140 and CF-0142 are one coordinator failure: a flow brief went out while an open target PR or a local flow
already held a file the bean could not avoid. The prose rule kept failing, so the check becomes a script and a wrapper
preflight.

## Acceptance

- `.agents/scripts/launch_overlap.py --repo <apps/<repo>|owner/name> --files ... | --intent <intent.json>` lists every
  file shared with an open PR (gh pr diff --name-only) or a local `flow-*` worktree (latest plan branch Touch Set, else
  diff vs origin/main), naming the PR number or flow slug; ledger, plans, executions and holon-knowledge files are
  ignored; `--exclude-slug` skips the flow itself; exit 1 on overlap, 0 clear, 2 when gh fails.
- `run_holon_flow.py` runs it as `preflight:overlap` before a new launch and refuses (exit 2) with the overlap list
  unless `--allow-overlap` is passed; resumes and running wrappers are unaffected.
- Documented in the holon_flow skill and coordination.md (briefs run it before writing an intent); invariants.yml entry
  with its tests; tests use a fake gh and tmp git repos only; `uv run pytest` green.

## Resolution

Scrapped as a duplicate of bean 0775: the overlap script landed as the first slice of 0775 as
`.agents/scripts/launch_readiness.py` (overlap check) with its `preflight:overlap` wrapper step.
