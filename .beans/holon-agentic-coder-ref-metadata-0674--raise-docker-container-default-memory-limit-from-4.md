---
# holon-agentic-coder-ref-metadata-0674
title: "Raise Docker container DEFAULT_MEMORY_LIMIT from 4g to 12g for xdist and agy headroom"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - docker
  - flow
blocked_by:
  - holon-agentic-coder-ref-metadata-0673
created_at: 2026-12-03T04:24:42Z
updated_at: 2026-12-03T11:31:40Z
---

## Problem

PR #490 (`542ff14a8`) set `DEFAULT_MEMORY_LIMIT = "4g"` in
`apps/sandbox-executor/src/sandbox_executor/launcher/containers.py`. Inside a 31.4 GiB / `NCPU=18` Docker Desktop VM,
`pytest -n auto` spawns 18 parallel workers alongside `antigravity-agent` (`agy`), reaching `3.94–3.999 GiB` and
triggering SIGKILL OOM (`exit code -9`) on bean 0647 Stage 4 resolver (`PR #495`) while throttling bean 0673 Stage 3 and
bean 0652 Stage 4 resolver.

## Proposed Change

Raise `DEFAULT_MEMORY_LIMIT` from `"4g"` to `"12g"` in
`apps/sandbox-executor/src/sandbox_executor/launcher/containers.py` (with a brief `# why:` comment recording that
`agy` + 18-core `pytest -n auto` workers exceed 4 GiB) and update `--memory=12g` expectations in
`apps/sandbox-executor/tests/test_container_resource_limits.py` and
`apps/sandbox-executor/tests/test_container_launch_characterisation.py`.

## Acceptance Criteria

- `DEFAULT_MEMORY_LIMIT` in `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py` is `"12g"`, and default
  role container launch commands pass `--memory=12g`.
- `apps/sandbox-executor/tests/test_container_resource_limits.py` and
  `apps/sandbox-executor/tests/test_container_launch_characterisation.py` assert `--memory=12g` while custom
  `memory_limit` overrides remain tested.
- `uv run pytest` passes on the container resource-limit and launch-characterisation tests.

## Notes

- Target repository: `holon-agentic-coder`.
- Sequenced after bean 0673 (`DEFAULT_PIDS_LIMIT = 4096`) because both touch `containers.py`,
  `test_container_resource_limits.py`, and `test_container_launch_characterisation.py`.
- `holon intent-check` against `main` (`542ff14a8`) for the identical 3-file scope reported zero missing files and 9
  advisory companion proposals excluded because `ContainerLaunch` interfaces stay unchanged and none assert
  `--memory=4g`.

## Resolution

- **Merged via [PR #498](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/498)
  (`a6532ed9751418545cffdae87ee1a15761d359fd` at `2026-12-03T11:27:14Z`):** Raised `DEFAULT_MEMORY_LIMIT` from `"4g"` to
  `"12g"` in `apps/sandbox-executor/src/sandbox_executor/launcher/containers.py` (with `# why:` comment documenting
  `agy` + 18-core `pytest -n auto` headroom) and updated `--memory=12g` assertions in
  `tests/test_container_resource_limits.py` and `tests/test_container_launch_characterisation.py`.
- **Readiness (`pr_readiness.py 498 --record`):** Head `7ed90a812c3da53a7ac001723fecf323fd2ecf05`, Consensus `APPROVED`
  (`e8cd53f5`), Stage 5 calibration at `plans/I-1796282185-hac-raise-memory-limit/P-1796282209-ANA-G4N_calibration.md`,
  `18/18` CI `SUCCESS`, `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Deployment & cleanup:** Rebuilt all Holon Docker images and reinstalled editable `holon`
  (`install_holon.py --holon-only`) at `3fdece020`, verified `DEFAULT_MEMORY_LIMIT = "12g"`, and pruned flow
  worktree/branches.
