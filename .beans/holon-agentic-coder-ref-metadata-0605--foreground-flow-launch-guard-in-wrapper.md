---
# holon-agentic-coder-ref-metadata-0605
title: "Wrapper refuses a foreground flow run; the CF-0036 rule was broken again two hours later (CF-0038)"
status: completed
type: bug
priority: high
tags:
  - harness
  - holon-flow
  - wrapper
  - coordinator-failure
created_at: 2026-11-27T04:33:33Z
updated_at: 2026-12-13T16:07:52Z
---

## Evidence

- CF-0036 (02:18Z): a flow resumed in a foreground script outlived the wall clock and killed the engine; rule: launch
  every flow run with a short timeout so it moves to the background.
- CF-0038 (04:23Z): self-doc-tests-45 started in a foreground script with a 600 s timeout; wrapper and engine were
  killed during Stage 3. Same rule, same failure, 2 hours apart. A recorded rule that is broken again is a high-priority
  repeat (audit rule).
- Related halts: second CF-0028 row (03:40Z, host push rejected then a duplicate Stage 3 and a second execution branch)
  and CF-0035 (push rejected, no retry guard) both ended in a hand resume; bean 0600 covers the engine retry but is
  still todo.

## Goal

1. `run_holon_flow.py` (or the `holon flow` wrapper) detaches itself: it forks to the background, writes the log path
   and PID, and returns within a few seconds, whatever timeout the caller gave. A foreground run needs an explicit
   `--foreground` for the maintainer's terminal.
2. The wrapper writes a heartbeat to the checkpoint so a killed engine is recognised as dead with a reason, and an
   orphaned executor container is adopted or stopped by a defined step, not by luck.
3. A test starts the wrapper with a 600 s timeout in a subprocess and asserts it returns quickly and the run survives
   the parent's death.

## Expected gain and cost

Gain: removes a failure class that cost about 10 minutes of orphaned work each time and a hand resume; no brief wording
can fail again. Cost: a wrapper change (touch set: the wrapper and its test only).

## Notes

- Source: self-improvement audit 2026-11-27. Related: CF-0036, CF-0038, 0600, 0592.
- 2026-12-10T00:34:14Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): CF-0181
  (22:55Z) repeats CF-0177 (15:03Z): a flow wrapper launched as an unawaited promise; the rule was recorded and broken
  again the same day. A rule in a brief does not hold; the wrapper (or a launch helper) must refuse to start when its
  parent is not waiting on it. HAC home: the launcher (apps/sandbox-executor/src/sandbox_executor/launcher/) supervising
  the flow as a detached process, so no caller lifetime matters (see 0396).
- 2026-12-10T04:12:24Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): four more
  repeats in about 90 minutes, all high priority. CF-0186: the 0829 wrapper was awaited with 7200000 ms and killed at
  the 2 h mark during Stage 4; Stage 3 shows 6,839 s including the killed run. CF-0189: the 0867 wrapper was killed by
  its script's own 2 h limit and the executor container ran orphaned for about 20 min (bean 0651). CF-0188: the 0747
  wrapper was left as an unawaited promise and died 19 s in when its script threw; it was relaunched at 02:43Z. CF-0191:
  the driver brief itself carried the 7200000 ms await. The rule text has now failed eight times (CF-0036, 0038, 0177,
  0181, 0186, 0188, 0189, 0191), so only a self-detaching wrapper with a heartbeat will fix it. Large increment:
  detachment and heartbeat in one turn. HAC home: launcher/ supervises the flow as a detached process, and holon flow
  returns a run id at once.

## Resolution

- Added `foreground_run_refusal` in `.agents/skills/holon_flow/scripts/flow_gates.py` (registered in
  `.agents/scripts/make_brief.py` `WRAPPER_CHECKS`) refusing foreground TTY invocations of `run_holon_flow.py` unless
  `--foreground`, `--detach`, or `--dry-run` is passed, while preserving non-TTY, background, detached
  (`HOLON_FLOW_DETACHED=1`), and in-process test invocations.
- Added `--foreground` and `--detach` flags to `run_holon_flow.py` and `detach_flow_process` in
  `.agents/skills/holon_flow/scripts/flow_process.py`, spawning a new-session background child
  (`start_new_session=True`), printing the child PID and flow log path, and returning immediately while the child
  survives parent exit; combined with `FlowHeartbeat` and `dead_run_message` / `reap_orphaned_containers` in
  `host_sleep.py` / `flow_recovery.py`.
- Added hermetic tests in `tests/test_flow_gates.py` and `tests/test_flow_process_lifecycle.py`.
