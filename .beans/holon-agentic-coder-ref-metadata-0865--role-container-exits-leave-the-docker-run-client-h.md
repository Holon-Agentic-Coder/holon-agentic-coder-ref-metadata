---
# holon-agentic-coder-ref-metadata-0865
title: "Role container exits leave the docker run client hung in 43% of runs and the out-of-band removal always fails"
status: completed
type: bug
priority: normal
tags:
  - flow
  - holon-agentic-coder
  - reliability
created_at: 2026-12-09T12:01:43Z
updated_at: 2026-12-09T20:56:18Z
---

## Notes

Found by the 2026-12-09T11:58:40Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T11-58-40Z.md`). Target repository: `holon-agentic-coder` (the engine's role
container runner), through the Holon flow. Related: `0733` (completed: the infinite hang became a `15 s` grace window),
`0651` (closed-pipe orphans).

### Evidence

- Window flows (`hac-md-gate-no-floating-npx`, `hac-resolver-step-down-sticks`, `hac-ratchets-config-schema-pin`,
  `hac-tests-npm-offline`): `21` role containers, `9` logged "entered state=removing ... while docker run client pid=N
  is still waiting", then "Detaching hung docker run client ... after 15.00s removal grace window" and "Out-of-band
  removal failed ...; leaving queued for reaper sweep". The out-of-band removal failed `9/9` times.
- All `flow-hac-*.log` files: `462` role runs, `122` hung clients, `105` failed out-of-band removals. The reaper then
  removes the containers at flow end ("Reaped 0 process(es) and 2 container(s)").
- Each hang costs `~20 s` (grace plus the failed removal) on the critical path: executor exit, review container exit and
  Stage 5 roles; about `1 min` per flow, and the leftover containers sit on the shared Docker VM until the flow ends.

### Proposed change

1. Find why the `docker run --rm -i` client does not return once the container reaches `removing` (stdin pipe left open
   by the host, or `--rm` racing the host's own `docker rm`), and close it at the source so the grace path is the
   exception.
2. Make the out-of-band removal succeed or log why (`docker rm -f` exit code and stderr), instead of always deferring to
   the reaper.

### Expected gain and cost

- Gain: about `20 s` per affected role exit (`~1 min` per flow) and no stranded containers between a role exit and flow
  end.
- Cost: one engine change in the container runner and a test with a fake client that stays alive after removal.
- 2026-12-09T12:46:39Z: Fifth-merge audit (2026-12-09T12:42:32Z): 4 hung docker run client exits in each of the 5 window
  flows (20 in total, 15 s grace plus about 5 s each), and the out-of-band removal failed in every case. The fix flow
  hac-detached-removal-in-progress was refused at pre-flight on a stale image at 12:38:20Z (CF-0174, bean 0696) and
  relaunched at 12:41:33Z.
- 2026-12-09T12:49:18Z: Slice 1 drafted on HAC origin/main f1b8ee97 (re-checked on fb5e8073):
  todo/intent-0865-hac-detached-removal-in-progress.json (touch set flow/process_reaper.py,
  tests/flow/test_detached_removal_in_progress.py new). Cause of the always-failing out-of-band removal: every detach
  names state=removing, i.e. the daemon is already removing the container for --rm, so 'docker rm -f' gets 'removal of
  container ... is already in progress' (exit 1); 'docker rm -f' of a missing container exits 0. Fix: on that stderr,
  wait off the critical path (holon-rm thread) via docker inspect until the container is gone, then clear the pending
  entry; any other failure logs exit code and stderr. Prototype: 5 new tests, 27 reaper/cleanup tests pass, task lint
  green. holon intent-check Missing none (advisory proposals only); launch_readiness exit 0; intent_coverage COVERED.
  Why the client waits on a slow daemon removal (grace window) is not addressed in this cut.
- 2026-12-09T14:17:13Z: PR #716 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/716), head
  5b04efcde9d6f95d31ec30d1caf85a1909597749, review consensus approved (3/3 claude-agent/claude-opus-5-5), calibrated
  (plans/I-1796820109-hac-detached-removal-in-progress/P-1796820140-CLA-CO5.5_calibration.md, EV predicted 54.59 actual
  53.38), final-head CI success, MERGEABLE/CLEAN, model claude-opus-5-5. Halted once at calibrate on a cancelled macOS
  shard; resumed from checkpoint.

## Acceptance

- [x] In a flow of at least four role containers, no "Detaching hung docker run client" line appears, or each one is
      followed by a successful removal.
- [x] A failed out-of-band removal logs the `docker rm` exit code and stderr.
- [x] A test covers a client that stays alive after its container enters `removing`.

## Acceptance (slice 1: the out-of-band removal waits for the daemon's own removal and logs why it failed)

- A detached role container whose removal the Docker daemon already has in progress is removed out-of-band without
  waiting for the reaper sweep: the out-of-band removal waits off the critical path until the container is gone, then
  clears its pending-removal entry and logs one 'Docker daemon finished removing detached container' line, so each
  'Detaching hung docker run client' line is followed by a successful removal.
- A failed out-of-band removal logs the docker rm exit code and stderr (or 'docker unavailable' when docker is missing)
  and leaves the container queued for the reaper sweep.
- A hermetic test covers a client that stays alive after its container enters removing: the in-progress removal finished
  by the daemon, an in-progress removal that outlasts the wait, another docker failure, a missing docker binary and a
  plain successful removal; no test calls docker or sleeps for real.

## Resolution

Delivered via [PR #716](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/716) (slice 1: the out-of-band
removal waits for the daemon's own removal and logs why a removal failed).

Merged into `main`: PR #716 (`2e83f51`).
