---
# holon-agentic-coder-ref-metadata-0466
title: "A flow stage that needs Docker aborts the moment the daemon is down instead of waiting"
status: completed
type: bug
priority: normal
tags:
  - flow
  - preflight
  - docker
created_at: 2026-11-25T22:49:00Z
updated_at: 2026-12-13T16:43:44Z
---

## Problem

Stage 5 of `calibration-merge-adapted-file` entered CALIBRATE at 07:01:44Z, then at 07:01:45Z the wrapper printed
"Docker daemon is not running. Please start Docker." and the run ended. The same log shows the daemon running at line 4
and line 310, so the daemon went away mid-run (an image rebuild or a restart; compare Bean 0402). The resume line says
"Pre-flight probe skipped: no remaining stage from 'calibrate' dispatches an agent runner", yet calibration still runs
containers, so the skip hides that Docker is needed.

## Evidence (self-improvement audit, 2026-11-25T22:49Z)

- `todo/flow-calibration-merge-adapted-file.log` lines 4, 310, 325 (PR #309, still open, `MERGEABLE`, approved head
  waiting for CI).
- `todo/flow-workspace-survival-job-parallel.log` lines 1078 to 1090: the daemon was back 12 s after the failure there,
  so the outage is short.
- Bean 0432 and the DNS bean cover resolver aborts; none covers the daemon check.

## Proposed change

- The Docker probe retries for a bounded time (for example 5 min at 15 s) before it fails the stage, and the probe runs
  for any remaining stage that starts a container, calibrate included.
- A failure after the wait names the stage so the flow resumes from it without redoing finished work.

## Expected gain and cost

Removes a manual resume for a seconds-long outage. Cost: a small retry loop in the wrapper pre-flight.

## Resolution

- Added `.agents/skills/holon_flow/scripts/flow_docker.py` (`wait_for_docker_daemon`, `resolve_flow_stage`,
  `stage_needs_docker`, `is_docker_daemon_error`) retrying `docker info` up to 300 s at 15 s intervals for every
  container-using stage including `calibrate`, naming the stage and `--from-stage <stage>` if the wait times out.
- Wired into `run_prerequisites_check` and `run_flow` (both pre-flight and mid-run `is_docker_daemon_error` recovery,
  resuming from checkpoint/stage once Docker returns) in `.agents/skills/holon_flow/scripts/run_holon_flow.py`.
- Added unit tests in `tests/test_flow_docker.py`. Note: HAC engine already implements container-dispatch daemon wait in
  `flow/dispatch_retry.py` (`_wait_for_engine`, 300 s) and `preflight_outage.py`, while `cli/preflight.py` skips only
  the agent-runner probe for `calibrate`.
