---
# holon-agentic-coder-ref-metadata-0421
title: "Executor killed with exit code -9 when concurrent role containers exhaust the shared Docker VM memory"
status: in-progress
type: bug
priority: high
tags:
  - flow
  - docker
  - reliability
  - holon-agentic-coder
created_at: 2026-11-24T12:20:00Z
updated_at: 2026-12-05T14:49:03Z
---

## Problem

The Stage 3 executor of the flow for Bean 0403 failed at 10:47:34Z on 2026-11-24 with
`Plan execution failed with exit code -9`, 30.5 minutes into execution and after four plan steps were committed. The
wrapper exited 1 and no pull request existed.

## Evidence

- Docker Desktop's VM has 7.75 GiB and 18 CPUs, shared by every role container; no per-container memory limit is set on
  the role containers (only the sidecar sets `--memory=256m`).
- `docker events` for 10:40Z to 10:52Z shows `oom` events on four `holon/agent-claude` containers, including the
  executor's own container (started 10:17:03Z, the execution id E-1795515423) at 10:42:11Z and 10:44:51Z. That container
  then ended with exit 0 at 10:47:34Z, the instant the engine recorded -9: the kernel killed the agent process inside
  the VM and the entrypoint exited cleanly, so the host saw only a SIGKILL status.
- At that time six or more role containers ran at once (Antigravity and Claude, two of them near 1.7 GiB each while
  running test suites). Host memory was healthy (96 percent free, no swap), so the pressure was inside the Docker VM.
- The turn supervisor did not kill the turn: no stall, budget or timeout line sits in the flow log before the failure.

Not confirmed: which process inside the container held the memory at the moment of the kill (no per-process figures were
captured).

## Goal

- Raise the concurrency guard so that the number of concurrent role containers (or their summed memory) is checked
  against the Docker VM's `MemTotal` before Stage 3 starts a container.
- Give each role container an explicit `--memory` limit so that one container is killed alone rather than starving
  others, and report an OOM kill (`docker inspect` `OOMKilled`) as its own failure reason instead of `exit code -9`.
- Treat an OOM kill as resumable: the resume should adopt the committed steps (it did on 2026-11-24, finishing Stage 3
  in 6 minutes).

## Notes

- The 0403 resume at 10:54Z, with four containers running, completed Stage 3 without a further kill.
- Related: Bean 0396 (flow runs and sessions), Bean 0418 (preserving a passing execution).
- 2026-12-05T13:12:14Z: Flow hac-container-mem-xdist-cap completed all 5 stages on claude-agent/opus: PR #601
  (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/601), consensus 3/3 APPROVED at review iteration 1 (0
  critical/important/nit), calibrated (EV predicted 62.04, actual 75.82), CI 18/18 green, MERGEABLE/CLEAN. Awaiting
  maintainer merge; still open after merge: Stage 3 admission against VM MemTotal and OOMKilled as its own failure
  reason.
- 2026-12-05T14:49:03Z: PR #601 merged 2026-12-05T14:39:33Z (726c6ba): role containers now DEFAULT_MEMORY_LIMIT 3584m
  plus xdist cap; bean stays open for the Stage 3 admission check against VM MemTotal and OOMKilled as its own failure
  reason.

## Notes

- 2026-11-24: the maintainer raised Docker Desktop's memory from 8 GB to 32 GB at about 12:50Z, removing the shared-VM
  memory pressure recorded above. Overlaps with Bean 0415 (same cause, scrapped).

## Resolution (superseded)

Closed 2026-11-24 when the Docker VM went from 8 GB to 32 GB, with "reopen if an exit code -9 kill recurs at 32 GB". It
recurred on 2026-12-05 (bean 0733: 30 `oom` events in 12 minutes across seven executor containers, five stuck containers
with `OOMKilled: true`), so the bean is reopened.

## Decision (maintainer, 2026-12-05)

Lower each Holon role container's memory limit from 12 GiB to about 4 GiB so the limits of every concurrently possible
container fit the Docker VM (8 flows x 12 GiB = 96 GiB claimed against a VM `MemTotal` of 31.4 GiB, 18 CPUs).

Chosen value: **`3584m` (3.5 GiB) per role container**. Sum at the 8-flow cap: 8 x 3.5 GiB role containers + 8 x 256 MiB
token-reduction sidecars = 30 GiB, leaving about 1.4 GiB of the 31.4 GiB VM for the daemon, preflight containers and
page cache. A flat 4 GiB would claim 32 GiB + 2 GiB of sidecars = 34 GiB, over the VM. A review-loop container runs its
reviewer ensemble inside one container, so one flow holds one role container at a time.

## Where the limit is set (hard-coded in holon-agentic-coder; no harness knob)

- `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py:28` `DEFAULT_MEMORY_LIMIT = "12g"` (with the
  `# why:` comment on line 27), used as the `ContainerLaunch.memory_limit` default (line 67) and emitted as `--memory=`
  in `_resource_limit_args()` (line 118). No caller passes `memory_limit`, no env var or setting reads it, and
  `HOLON_AGENT_SETTINGS` / `run_holon_flow.py` have no memory option. History: 4 GiB in PR #490, raised to 12 GiB in PR
  #498 (execution `E-1796282417-ANA-G4N`) because "multi-turn antigravity-agent and pytest-xdist workers exceed 4 GiB
  and get OOM-killed".
- Only `HOLON_*` and `GITHUB_TOKEN` are forwarded into role containers (`launcher/container_env.py` `_host_env`), so a
  pytest-xdist cap cannot be set from the harness either.
- The change therefore goes through a Holon flow (sole change path). Not launched: HAC `main` is red until PR #597
  merges.

## Measurement: tests inside a role container (2026-12-05)

Full HAC unit selection (`pytest --dist worksteal -m "not integration_test and not stress"`, origin/main 9935ff189) in
`holon/agent-claude:latest` with the production flags `--memory=12g --cpus=2 --pids-limit=4096`, sampling the container
cgroup's `memory.stat` `anon` and `memory.current` every 0.3 s:

| workers   | wall time | peak anon | peak memory.current (incl. page cache) | oom_kill |
| --------- | --------- | --------- | -------------------------------------- | -------- |
| `-n auto` | 361 s     | 5923 MiB  | 8080 MiB                               | 0        |
| `-n 4`    | 160 s     | 1938 MiB  | 6371 MiB                               | 0        |
| `-n 2`    | 187 s     | 1342 MiB  | 6898 MiB                               | 0        |

(Each run: 12923 passed, 10 failed, 1 error, the known red-`main` failures, identical across runs.)

Inside the container `os.cpu_count()`, `sched_getaffinity` and `psutil` all report 18 (the VM's CPUs; `--cpus=2` is a
CFS quota, not a CPU set), so `-n auto` starts 18 workers on 2 CPUs: 5.9 GiB of anonymous memory, which a 3.5 GiB or 4
GiB limit OOM-kills, and 2.3x slower than `-n 4`. This is the "pytest-xdist workers exceed 4 GiB" kill from PR #498.
With 4 workers the suite needs 1.9 GiB anon, leaving about 1.6 GiB of the 3.5 GiB limit for the agent CLI; page cache is
reclaimed under the limit rather than OOM-killed.

## Acceptance

- Each role container's `docker run` carries `--memory=3584m` by default, and `HOLON_CONTAINER_MEMORY_LIMIT` overrides
  it; an invalid value fails the launch with a clear error.
- Every role container's env carries `PYTEST_XDIST_AUTO_NUM_WORKERS=4`, overridable by `HOLON_CONTAINER_XDIST_WORKERS`.
- Both new variables are registered in the env registry and documented in `docs/environment_variables.md`.
- The resource-limit and launch-characterisation tests expect `--memory=3584m`; new tests cover both overrides.

## Proposed engine change (one flow, after PR #597 merges)

1. `containers.py`: `DEFAULT_MEMORY_LIMIT = "3584m"`, overridable by a new `HOLON_CONTAINER_MEMORY_LIMIT` env var
   (validated against Docker's size syntax; invalid value fails the launch with a clear error), so the harness can tune
   it per host without a code change. Update the `# why:` comment to cite the VM sum and the xdist cap.
2. Cap xdist inside every role container: add `PYTEST_XDIST_AUTO_NUM_WORKERS=4` to the container env (next to
   `SANDBOX_UV_ENV` in `agent_runner.py:185`, applied for every role, not only pinned-workspace roles), overridable by
   `HOLON_CONTAINER_XDIST_WORKERS`. pytest-xdist honours this variable for `-n auto`, so the prompts'
   `-n auto --dist worksteal` and `uv run task test` keep working unchanged in both target repositories.
3. Tests: `tests/test_container_resource_limits.py` and the five golden argv literals in
   `tests/test_container_launch_characterisation.py` move from `--memory=12g` to `--memory=3584m`; new tests for the env
   override (valid and invalid) and for `PYTEST_XDIST_AUTO_NUM_WORKERS` in the forwarded env.
4. Still open from the original goal: admit Stage 3 against the VM `MemTotal` and report `OOMKilled` as its own failure
   reason.

Risk to watch after the change: multi-turn antigravity-agent alone was named in PR #498; if a role container is still
OOM-killed with xdist capped, raise the limit to 4g and lower the flow cap instead of returning to 12g.
