---
# holon-agentic-coder-ref-metadata-0396
title: "A flow run survives the agent session that started it"
status: completed
type: feature
priority: high
tags:
  - flow
  - wrapper
  - harness
  - reliability
created_at: 2026-11-24T08:30:00Z
updated_at: 2026-12-13T16:43:44Z
---

## Problem

`run_holon_flow.py` runs as a child of the agent session that launched it. On 2026-11-24 a session restart at about
07:19Z killed four wrappers at once (Beans 0387, 0197, 0216, 0225), left a role container running without an owner, and
the flows stayed stopped until the maintainer asked for them to be resumed. An earlier network outage did the same to
the watchers.

## Goal

- A flow is started under a supervisor that does not depend on any agent session, so a restart, a crash or a closed
  terminal changes nothing for the flow.
- One runner per checkpoint, enforced by a lock that also sees live role containers (Bean 0390).
- Any session can list the supervised flows, attach to their logs and ask one to stop.
- The driving subagent becomes a watcher: it can die and be replaced without touching the flow.

## Notes

- Occurrence (2026-11-24, about 12:50Z): the Docker restart that applied the memory increase killed every running flow's
  containers and stopped two flows. A flow supervisor that survives such events would have restarted or reported them.
- Logged from Bean 0394 (no unnecessary waiting in the holon flow), on the maintainer's word of 2026-11-24.
- Harness-side first (the wrapper and the skill); an engine-side `holon flow --detach` can follow.
- Related: Bean 0390 (two runners on one checkpoint), Bean 0385 (flow log empty while the wrapper waits).
- 2026-12-09T11:04:40Z: Audit 2026-12-09T11:01:04Z: the Mac slept from about 06:05Z to 11:00Z (battery, lid closed).
  Every subagent died, and with them four flow wrappers in Stage 3 (hac-tests-npm-offline,
  hac-ratchets-config-schema-pin, hac-md-gate-no-floating-npx, hac-resolver-step-down-sticks). That is about 4.9 h idle
  each, and nothing resumed them until a coordinator was restarted by hand at 11:00Z. The logs hold no exit record for
  the dead runs. A supervisor outside the agent session would have resumed them on wake. Sleep detection and the battery
  warning are bean 0862.

## Audit evidence, 2026-11-26 (flow time audit)

Flow time audit (`todo/flow-time-audit-2026-11-26.md`): one network outage on 2026-11-25 about 06:24 to 07:01Z stopped
three flows (pre-flight UNKNOWN in the overlap poll of `ledger-fragments-and-promotion`, resolver ENOTFOUND in
`workspace-survival-job-parallel`, Docker down in the `calibration-merge-adapted-file` resync). None was relaunched
until 22:47 to 23:11Z: about 16.5 h idle each, 67 % of all measured flow time in the sample. See Bean 0480 for the
wrapper-side wait-and-retry; this bean's supervisor is what would relaunch after it gives up.

## Resolution

- Combined with beans `0605` (`--detach`, `foreground_run_refusal`, `FlowHeartbeat`), `0651` (`execute_flow_process` new
  session with file-backed log preventing `SIGPIPE`, `reap_orphaned_containers`), and `slot_keeper_wake.py`
  (session-independent LaunchAgent auto-resume), added `.agents/skills/holon_flow/scripts/flow_control.py` and wired
  `active_runner_refusal`, `--list`, `--attach <slug>`, and `--stop <slug>` into `run_holon_flow.py` (and registered
  `active_runner_refusal` in `.agents/scripts/make_brief.py`).
- `active_runner_refusal` rejects duplicate launches before preflight or flow-log writes when `.subagent/flows/` or the
  engine lock `holon-flow-run-<slug>.lock` (including live `holon.flow.run` containers) already has a live runner.
- Any session can list supervised flows, attach/tail their logs, and stop one cleanly via `SIGTERM`.
- Added unit tests in `tests/test_flow_control.py`. Optional engine-side `holon flow --detach` remains an HAC follow-up
  if desired; all harness-side criteria are delivered.
