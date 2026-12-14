---
# holon-agentic-coder-ref-metadata-0862
title:
  "Host sleep on battery kills every running flow with no record; the wrapper detects sleep and flows resume on wake"
status: completed
type: bug
priority: high
tags:
  - harness
  - flow
  - reliability
created_at: 2026-12-09T11:03:47Z
updated_at: 2026-12-13T16:07:52Z
---

## Notes

Found by the 2026-12-09T11:01:04Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-09T11-01-04Z.md`).

### Evidence

- The Mac slept from about `06:05Z` to `11:00Z` on battery with the lid closed. Every subagent died and four flows
  stopped in Stage 3: `hac-tests-npm-offline` (executor dispatched `06:02:16Z`), `hac-ratchets-config-schema-pin`
  (`06:01:48Z`), `hac-md-gate-no-floating-npx` (`06:04:15Z`) and `hac-resolver-step-down-sticks` (Stage 3 from
  `06:02:10Z`).
- The flow logs hold no line between the executor dispatch and the `===== RESUME` header at `11:00:08-11:00:17Z`: no
  `step end`, no exit code, no "host slept" line. Only the next run's "Taking over flow run lock ... the holder exited
  without releasing it" shows that the wrapper died.
- Bean 0818's hold (`caffeinate -i -s -w <pid>`) prevents idle sleep and, with `-s`, system sleep only on AC power.
  macOS sleeps a closed-lid laptop on battery whatever assertion is held, so the hold cannot cover this case.
- Cost: about `4.9 h` of idle time on each of four flows (about `19.6` flow-hours) and one failed resume (bean 0861).
  The resumes ran only because the coordinator was restarted by hand.

### Proposed change

1. Pre-flight in `run_holon_flow.py` reads `pmset -g batt`; on battery it logs a warning line ("host on battery: lid
   close will sleep the host and stop this flow") and the launch report quotes it.
2. The wrapper writes a heartbeat (UTC time) to the flow's state file every minute and, on any wall-clock gap of more
   than five minutes between two heartbeats, logs `host slept <from> -> <to>` read from `pmset -g log` (Sleep/Wake
   lines), so the idle time is attributed and timed.
3. A wrapper killed with its parent leaves a record: the state file carries the last stage, step and heartbeat, and the
   next resume logs "previous run died at <stage/step> after <last heartbeat>" before it takes over the lock.
4. Wake-up resume: the supervisor of bean 0396 (or, until it exists, the slot keeper of bean 0592) lists flows whose
   heartbeat is stale and whose lock holder is dead and resumes them from their checkpoint once, without a coordinator.

### Expected gain and cost

- Gain: the `4.9 h` idle per flow becomes the time to wake plus a resume (about `1 min`); every sleep is visible in the
  log and in the timing tables (bean 0412).
- Cost: small wrapper change (pmset reads, a heartbeat thread, one log line); the wake resume depends on 0396/0592.

Related: 0818 (power assertion, completed), 0396 (flow survives its session), 0592 (slot keeper), 0630 (self-recovery),
0861 (resume of an unpushed execution branch).

- 2026-12-09T12:02:18Z: Audit 2026-12-09T11:58:40Z: the one flow whose process survived the sleep
  (hac-md-gate-no-floating-npx) logged 'WARN: host suspended ~17337 s during stage:execute' at its step end (wall
  18737.6 s, active 1400.4 s), so the engine already measures suspension when it lives through it; the record is missing
  only for the runs that died. Item 2 can reuse that measurement instead of a new pmset reader.

## Acceptance

- Pre-flight logs a battery warning when `pmset -g batt` reports battery power, and none on AC.
- A wall-clock gap of more than five minutes between heartbeats produces one `host slept` log line with the sleep and
  wake times.
- A resume after a wrapper that died without an exit record logs the stage, step and last heartbeat of the dead run.
- Flows stopped by a host sleep resume from their checkpoint after wake with no coordinator action (through 0396 or
  0592).
- Hermetic tests under `uv run pytest` cover the battery warning, the gap detection and the dead-run record.

## Resolution

- Added `battery_power_warning` in `.agents/skills/holon_flow/scripts/host_sleep.py` and wired it into
  `run_holon_flow.py` pre-flight so `pmset -g batt` on battery logs
  `host on battery: lid close will sleep the host and stop this flow` and quotes `battery_warning` in the flow state
  file, with no warning on AC or non-macOS.
- Added `FlowHeartbeat` in `host_sleep.py` writing 1-minute UTC heartbeats (`heartbeat_at`, `current_stage`,
  `current_step`) to `.subagent/flow_<slug>_state.json` and `run-<slug>.json`, detecting wall-clock gaps `> 300 s` and
  logging `host slept <from> -> <to>` from `pmset -g log` `Sleep`/`Wake` lines.
- Added `dead_run_message` and `mark_dead_run_interrupted` so resuming after a dead wrapper logs
  `previous run died at <stage>/<step> after <last heartbeat>` before taking over.
- Added `.agents/scripts/slot_keeper_wake.py` wired into `slot_keeper.py` (`run_pass`) to resume stale dead flows from
  their checkpoint once when their lock holder is dead.
- Added hermetic tests in `tests/test_flow_host_power.py` and `tests/test_slot_keeper.py`.
