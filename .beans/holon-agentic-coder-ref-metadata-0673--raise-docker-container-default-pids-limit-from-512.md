---
# holon-agentic-coder-ref-metadata-0673
title: "Raise Docker container DEFAULT_PIDS_LIMIT from 512 to 4096 to prevent Stage 3 thread exhaustion"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - docker
  - flow
created_at: 2026-12-03T04:11:05Z
updated_at: 2026-12-03T07:14:53Z
---

## Problem

PR #490 (`542ff14a8`) set `DEFAULT_PIDS_LIMIT = 512` in
`apps/sandbox-executor/src/sandbox_executor/launcher/containers.py`. Under Linux cgroups, `--pids-limit` caps total
processes + OS threads; multi-turn `agy` + `pytest-xdist` Stage 3 containers reach `499–512+` threads, crashing bean
0656 (`RuntimeError: can't start new thread` in `turns.py:502`) and wedging bean 0531 at `512/512` PIDs.

## Proposed Change

Raise `DEFAULT_PIDS_LIMIT` from `512` to `4096` in `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py`
(with a brief `# why:` comment recording that `agy` + `pytest-xdist` multi-turn containers exceed 512 threads) and
update the corresponding assertions in `apps/sandbox-executor/tests/test_container_resource_limits.py` and
`apps/sandbox-executor/tests/test_container_launch_characterisation.py`.

## Acceptance Criteria

- `DEFAULT_PIDS_LIMIT` in `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py` is `4096`, and default
  role container launch commands pass `--pids-limit=4096`.
- `apps/sandbox-executor/tests/test_container_resource_limits.py` and
  `apps/sandbox-executor/tests/test_container_launch_characterisation.py` assert `--pids-limit=4096` (and custom
  `pids_limit` overrides still work).
- `uv run pytest` passes on the container resource-limit and launch-characterisation tests.

## Notes

- Target repository: `holon-agentic-coder`.
- `holon intent-check` reported zero missing files and 9 advisory companion proposals (`agent_runner.py`, `budgets.py`,
  `cli/__init__.py`, `git_flow.py`, `launcher/__init__.py`, `launcher/root_ca.py`, `launcher/run_tracking.py`,
  `tests/test_launcher_sidecar.py`, `tests/test_replan_feedback_file_dispatch.py`), excluded because `ContainerLaunch`
  interfaces stay unchanged and none assert `--pids-limit=512`.
- `intent_coverage.py --bean 0673` exited `0`; 0 scope overlap with all active/ready flows (`0647`, `0652`, `0192`,
  `0534`, `0629`, `0666`, `0531`, `0656`).

## Resolution

Delivered via [PR #497](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/497) and merged into `main`
(`f009800b761e3f871b13b229cbedc22dfadf0a9a`):

- **Key Deliverables**: Raised `DEFAULT_PIDS_LIMIT` from `512` to `4096` in
  `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py` (with `# why:` comment) and updated default
  `--pids-limit=4096` assertions in `tests/test_container_resource_limits.py` and
  `tests/test_container_launch_characterisation.py`.
- **Verification & Readiness (`pr_readiness.py 497 --record`)**: Head `73f056d5ef56cef1cb0d9b394095d2a57347754e`,
  Consensus `APPROVED` (`4d5eba77`), `18/18` CI `SUCCESS`, Stage 5 calibration at
  `plans/I-1796271195-hac-raise-pids-limit/P-1796271217-ANA-G4N_calibration.md`.
- **Holon Flow Traversal**: Full 5 stages completed on `antigravity-agent` / `gemini-4-neon`; rebuilt `holon` images and
  CLI cleanly; worktree and branches pruned.
