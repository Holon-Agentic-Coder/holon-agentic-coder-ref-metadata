---
# holon-agentic-coder-ref-metadata-0733
title:
  "holon flow hangs forever when a role container finishes but Docker removal stalls (container Dead, docker run --rm
  never returns)"
status: todo
type: bug
priority: high
tags:
  - self-improvement
  - flow
  - docker
created_at: 2026-12-05T11:02:05Z
updated_at: 2026-12-05T12:09:43Z
---

## Notes

Seen 2026-12-05T11:02:17Z on flow hac-resolver-out-of-set-widen: the Stage 3 executor container finished at 10:50:28Z
(exit 0, State.OOMKilled true, Status "removing", Dead) and `docker run --rm` never returned, so `holon flow` sat silent
for 10+ minutes after "execute: ok" and never pushed the execution branch. `docker rm -f` answered "removal ... already
in progress". At the same time every holon container on the host was Dead (reviewers-skip-ci-wait planner,
touchset-prose-bullets, main-red-batch-fix review-loop, heldout-open-defects, resolver-flaky-rerun,
supersede-pr-admission executors), so the daemon itself was failing; the engine has no watchdog for a container that has
exited but whose client does not return.

### Read-only Docker diagnosis (2026-12-05, merged from a duplicate draft)

#### Symptom

Role containers run as `docker run --rm -i` (`launcher/containers.py` `credentials()`), and `run_tracking.run_tracked`
waits on the client process (`proc.wait()`). With `--rm` the client returns only when the daemon reports
`wait?condition=removed`, so a slow removal stalls the stage after the agent has finished. Observed 2026-12-05 with 8
flows running: flow `hac-reviewers-skip-ci-wait` executor did its last git step at 10:40:35Z, its container died at
10:40:38Z, the daemon answered `wait?condition=removed` at 10:53:37Z, and the engine logged the Stage 3 result at
10:53:57Z (13 min lost). Read-only diagnosis (no Docker restart, prune or removal by this investigation).

#### Evidence (docker events, docker inspect, Docker Desktop VM `init.log`)

- Die to destroy, 10:00Z to 11:02Z: every container before 10:19Z was destroyed in the same second it died. Afterwards:
  `main-red-batch-fix` executor 10:19:15 to 10:20:50 (95 s); `reviewers-skip-ci-wait` executor 10:40:38 to 10:53:37 (13
  min); `agy-ladder-known-models` executor 10:42:52 to 11:00:35 (17 min 43 s); the other seven (`main-red-batch-fix`
  review-loop died 10:49:04, `resolver-out-of-set-widen` executor 10:50:32, `heldout-open-defects` executor 10:54:10,
  `reviewers-skip-ci-wait` planner 10:56:24, `supersede-pr-admission` executor 10:56:52, `resolver-flaky-rerun` executor
  10:56:56, `touchset-prose-bullets` executor 10:58:58) plus a 3-second `holon-preflight-3f6192d6a63e` all destroyed
  together at 11:01:54Z.
- Removals completed one at a time, and the whole queue cleared in one second, including a preflight container with an
  almost empty writable layer. That points to a daemon-wide serialisation (one slow removal blocks every later one), not
  to the size of each container's own layer.
- `docker inspect` of the stuck containers: `Status: removing`, `Dead: true`, `Error: ""`, `AutoRemove: true`; no
  unmount or `EBUSY` error anywhere in `init.log`, `console.log` or `com.docker.backend.log`; `docker diff` returned
  `RWLayer is unexpectedly nil` (layer already released, container record not yet deleted).
- Writable layers were large: `docker system df` showed 8 containers holding 31.17 GB at 10:59Z and 315 kB at 11:01Z.
  Docker Desktop's post-removal `fstrim /var/lib/docker` trimmed 15.1 GiB (10:53:47 to 10:54:13), 49.6 GiB (10:54:45 to
  11:01:25, 40 s) and 71.2 GiB (11:02:04), against 0.7 to 11.4 GiB per trim between 10:05Z and 10:25Z. The containerd
  snapshotter (`overlayfs`, `io.containerd.snapshotter.v1`) deletes these multi-GB layers file by file inside the VM.
- Memory pressure in the VM at the same time: 30 `oom` events between 10:28:38Z and 10:40:02Z across seven executor
  containers (agy-ladder 9, supersede-pr-admission 7, heldout-open-defects 4, three with 3, reviewers-skip-ci-wait 1);
  five of the seven stuck containers have `OOMKilled: true`. Each role container gets `--memory=12g --cpus=2`; eight
  concurrent containers can claim 96 GiB against a VM `MemTotal` of 31.4 GiB (18 CPUs).
- Not the cause: host disk (792 GiB free), Docker.raw (97 GiB allocated), worktree bind mounts (no unmount errors; bind
  mounts need no unmount from the snapshotter).

#### Cause

Best-supported, not confirmed at daemon-lock level: removal of large writable layers under VM memory and I/O pressure is
serialised in the daemon/containerd, so one slow removal queues all later `--rm` removals; the engine's stage clock
waits on that queue because the `--rm` client only returns after removal. Not confirmed: which lock (moby container
store, containerd metadata, or the snapshotter) holds the queue; that needs a daemon goroutine dump, which is out of
scope for a read-only check.

#### Proposal (engine side)

1. Decouple stage completion from removal: run role containers without `--rm` (keep `--name` and the `holon.flow.run`
   label), take the exit code from `docker wait <name>` (or the attached client returning on `condition=not-running`),
   then remove the container out of band (`docker rm` in a background reaper with a timeout, retried by the existing
   stale-run sweep keyed on the label). A slow removal then never stalls a stage.
2. Keep the writable layer small: put the venv (`UV_PROJECT_ENVIRONMENT=/home/holon/.cache/holon-venv`), uv cache,
   pytest tmp and other caches on a per-run named volume or `--tmpfs` instead of the container layer, so removal and
   fstrim have little to delete.
3. Report: log `die` and `removed` times separately in the flow log so the stall is visible, and warn when removal
   exceeds 60 s.
4. Memory: the summed `--memory` of concurrent role containers (12 GiB each) should be admitted against the VM
   `MemTotal`; bean 0421 (completed) said to reopen if OOM kills recurred at 32 GB, and they have.

### Memory limit decision (2026-12-05)

The maintainer decided to lower each role container's memory limit from 12 GiB to about 4 GiB. Chosen `3584m` (8 x 3.5
GiB + 8 x 256 MiB sidecars = 30 GiB of the 31.4 GiB VM). It is hard-coded at
`apps/sandbox-executor/src/sandbox_executor/launcher/containers.py:28` with no harness knob, so it goes through a Holon
flow once HAC `main` is green (PR #597); the measured need (`-n auto` = 18 xdist workers on 2 CPUs, 5.9 GiB anon) means
the same flow must cap xdist at 4 workers. Proposal, measurement and file/line detail: bean 0421 (reopened).

## Acceptance

- The engine detects a role container that has exited (or is Dead/removing) while its `docker run` client is still
  waiting, stops waiting within a bounded time, reads the result it left, and continues or fails the stage with a
  resumable checkpoint naming the Docker state.
- A test simulates a client that never returns after the container exits and asserts the bounded wait.

- A flow stage returns within seconds of its container's exit even when a removal is slow (test with a fake docker that
  delays removal).
- No role container is left behind: the reaper removes it later or the next sweep does.
- `uv run pytest` green in the target repository.
