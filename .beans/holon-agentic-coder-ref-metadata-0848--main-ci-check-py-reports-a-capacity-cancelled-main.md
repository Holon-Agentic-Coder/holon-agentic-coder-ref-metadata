---
# holon-agentic-coder-ref-metadata-0848
title: "main_ci_check.py reports a capacity-cancelled main CI job as still pending after 900 s instead of cancelled/red"
status: completed
type: task
priority: normal
created_at: 2026-12-08T22:41:58Z
updated_at: 2026-12-08T23:21:34Z
---

## Notes

Seen on HAC main bc9eec7d after PRs #690-#693 merged: Test - Unit run 48173152937 ended failure because unit
(macos-latest, shard 2 of 2) was cancelled for runner capacity (never acquired a runner, zero steps). main_ci_check.py,
started after the job had completed as cancelled, still exited 2 with "still pending after 900 s", logged no bean and
printed no HOLD LAUNCHES line. Related: bean 0842 (engine base CI gate, same capacity-cancel shape).

## Acceptance

- [x] A completed-cancelled job on the main head is reported as capacity-cancelled (or red), not pending, without
      waiting out the pending budget.
- [x] The report names the run and job so it can be re-run; a test covers the cancelled shape.

## Resolution

Delivered in the harness: `.agents/scripts/main_ci_check.py` records each pre-step capacity cancel (no runner, zero
steps) on `CommitCi.capacity_cancelled` with its job name, workflow run id and job id. The post-merge head check stops
waiting as soon as one is seen and prints
`MAIN CI CAPACITY-CANCELLED: <repo> <sha> not confirmed: <job> (run <id>, job <id>) ...; re-run with gh run rerun <id> --repo <repo> --failed`
(exit 2, no bean, no `HOLD LAUNCHES`, because it is not a code failure). A real failure beside it is still `MAIN RED`; a
re-run that passes replaces the cancelled check run and gives `MAIN GREEN`. `settled_ci` keeps its old behaviour by
default, so the base-CI gate of `run_holon_flow.py` (`flow_base_ci.py`) still waits out its pending budget unchanged.
`.agents/skills/post_pr_merge/SKILL.md` Step 1b documents the new line. Tests in `tests/test_main_ci_check.py` cover the
cancelled shape, the no-wait, the unchanged gate wait, red beside a cancel and green after a re-run.
