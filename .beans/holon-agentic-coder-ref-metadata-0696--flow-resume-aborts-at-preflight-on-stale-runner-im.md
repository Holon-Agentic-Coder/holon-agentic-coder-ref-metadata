---
# holon-agentic-coder-ref-metadata-0696
title: "Flow resume aborts at preflight on stale runner image after batch post-merge"
status: todo
type: task
priority: normal
created_at: 2026-12-04T03:03:40Z
updated_at: 2026-12-04T03:03:46Z
---

## Notes

## Resolution

## Problem

After the batch post-merge of HAC PRs #542-#567 the host `holon` CLI tracked main at 693f81789, but the runner images
were still labelled `org.holon.source-commit` 063d0f67. Resuming the flow hac-split-review-loop-entry (PR #568) from its
checkpoint then aborted at pre-flight with
`UNKNOWN: image holon/agent-antigravity built from 063d0f67...; host engine at 693f8178...; build inputs differ`. A
manual `install_holon.py --holon-only --skip-tools --no-sync` fixed it.

## Acceptance Criteria

- post-pr-merge rebuilds the holon images whenever it reinstalls the holon CLI after merges that change src, entrypoint
  or the Dockerfile, so the image source-commit label matches the host engine.
- run_holon_flow.py, on a pre-flight UNKNOWN caused only by a stale image label, rebuilds the images once (through
  install_holon.py, never restarting Docker) and retries instead of exiting 1.
