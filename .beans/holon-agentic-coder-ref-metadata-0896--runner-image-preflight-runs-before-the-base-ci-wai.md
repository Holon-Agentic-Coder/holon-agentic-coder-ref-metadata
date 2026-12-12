---
# holon-agentic-coder-ref-metadata-0896
title: "Runner-image preflight runs before the base-ci wait and goes stale; run it after base-ci"
status: completed
type: task
priority: normal
created_at: 2026-12-10T00:46:09Z
updated_at: 2026-12-10T01:17:41Z
---

## Notes

`run_flow` ran `preflight:runner-image` before `preflight:base-ci`. A long base-ci wait lets origin/main and the main
worktree move (a post-merge sync), so the engine's own check then refused "image built from <old>; host engine at <new>"
(seen 2026-12-10, bean 0409 launch after a 12-minute wait). Fix: check, and rebuild, the image after base-ci. Wrapper
CLI unchanged.

- 2026-12-10T01:17:40Z: Resolution: preflight:runner-image now runs after preflight:base-ci in run_flow; tests pin the
  order. Full suite 995 passed.

## Acceptance

- [x] `preflight:runner-image` runs after `preflight:base-ci` in `run_flow`; CLI unchanged.
- [x] A test pins the order (base-ci before the image check) and that a stale image still refuses the launch.

## Resolution
