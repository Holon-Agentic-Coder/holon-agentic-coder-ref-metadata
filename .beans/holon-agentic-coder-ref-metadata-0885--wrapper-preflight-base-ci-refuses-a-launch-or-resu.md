---
# holon-agentic-coder-ref-metadata-0885
title: "Wrapper preflight:base-ci refuses a launch or resume while main has a run only queued for a macOS runner"
status: completed
type: task
priority: normal
created_at: 2026-12-09T22:19:43Z
updated_at: 2026-12-09T23:08:09Z
---

## Notes

2026-12-09: the bean 0412 Stage 3 timing flow (PR #734) was refused on resume at preflight:base-ci because main's head
024f1f52 had a Test - Unit run whose only non-success job was a macOS shard queued or cancelled with no steps run
(runner capacity). The driver had to re-run the job and wait for main before resuming. With the macOS shortage this
blocks launches and resumes for an hour or more. Launch briefs already treat this as non-blocking (ledger CF-0176,
CF-0179); the wrapper does not.

## Acceptance

- [x] preflight:base-ci treats a main job that is queued, or cancelled or failed with no steps run ("not acquired by
      Runner"), as runner capacity and does not refuse on it; a job with a failing step still refuses.
- [x] Tests cover a queued-only run, a cancelled-no-steps run and a real failing step.

## Resolution

preflight:base-ci now settles at once and does not refuse when the only unfinished main jobs are queued for a runner,
and treats cancelled or failed jobs with no runner and no steps as runner capacity; a job with a failing step still
refuses. Tests added in tests/test_flow_base_ci.py.
