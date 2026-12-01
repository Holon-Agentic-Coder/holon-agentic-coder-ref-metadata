---
# holon-agentic-coder-ref-metadata-0634
title: "Coherence: migrate remaining 36 env reads to CoherenceSettings and bound wire-log disk"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - config
  - resilience
  - refactor
created_at: 2026-11-27T12:12:09Z
updated_at: 2026-12-01T07:00:50Z
---

## Notes

### Evidence (2026-11-27 fifth-merge Coherence audit, `4a02926b`)

- Bean `0529` closed after [PR #81](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/81) (`ffb48044`,
  `settings.py`) and [PR #82](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/82) (`4a02926b`,
  `Dockerfile`), yet two acceptance items from `0529` remain incomplete in `holon-coherence@4a02926b`:
  1. **36 direct `os.getenv`/`os.environ` call sites across 11 `src/` modules outside `settings.py`** (`settings.py`
     currently serves only `commands/runner.py`, `commands/web_token.py`, and `ringer_orchestrator.py`):
     - `commands/agents.py:198,201,221,246`, `commands/ca.py:35`, `commands/docker_ops.py:145`,
       `commands/metrics.py:56,83,219`, `commands/start.py:142,370,385,401`
     - `container/lifecycle.py:58,154,160,162,496`, `host_local.py:219,255`
     - `mitm_addon.py:87` (import-time `CACHE_DIR` freeze), `proxy/addon.py:72,200,213`
     - `proxy/wire_log.py:43,48,52,54,87,147` (import-time `WIRE_LOG_DIR` freeze + duplicated bool parsing)
     - `proxy/steps/route_local_target.py:41`, `proxy/steps/serve_dashboard.py:75,76,91`,
       `proxy/steps/wire_record.py:32,33`
  2. **Wire-log disk rotation & duplicate `turn_*.json` / `transactions.jsonl` overhead** in `proxy/wire_log.py`
     (`PR #69` bounded `_pending_wire_log_futures`, but disk files still grow unbounded).

### Proposed Change

1. Expand `CoherenceSettings.from_env()` in `src/holon_coherence/settings.py` to cover the remaining env vars
   (`CACHE_DIR`, `WIRE_LOG_DIR`, `ENABLE_WIRE_LOGGING`, `WIRE_LOG_MAX_PENDING`, `HOLON_PASSIVE_MONITORING`,
   `COHERENCE_TOKEN_REDUCTION`, `HOLON_CONTAINER_NAME`, `HOLON_IN_CONTAINER`, `HOLON_LOCAL_LLM_BASE`,
   `HOLON_WIRE_LOG_BASE_DIR`, `HOLON_COHERENCE_API_TOKEN`, `HOLON_COHERENCE_WEB_PASSWORD`, `AGY_MODEL`,
   `HOLON_LOCAL_MODEL`, `HOLON_AGENT_ID`, `HOLON_ROLE`, `HOLON_WEB_INSPECTOR`) and migrate the 11 remaining modules,
   eliminating import-time freezes in `mitm_addon.py` and `proxy/wire_log.py`.
2. Add bounded disk rotation / pruning for wire logs in `proxy/wire_log.py` (with unit tests).

### Expected Gain & Cost

- Completes single-source env configuration and eliminates import-time env freezes and unbounded wire-log disk growth.
- Cost: 2 focused slices (~150 lines + unit tests).

## Acceptance Criteria

- [x] All runtime `os.getenv` / import-time env freezes across the 11 remaining `src/holon_coherence/` modules route
      through `CoherenceSettings.from_env()` with unit tests in `tests/test_settings.py`.
- [x] Wire-log disk output in `proxy/wire_log.py` enforces bounded size/file retention with unit tests.
- [x] `uv run pytest` and `uv run task lint` pass with zero docstrings or comments and untouched `module_budgets.json`.

## Flow

- **Slice 1 (`2026-11-27`, `coherence-proxy-settings-env`):** Migrates env reads across the 6 proxy/addon modules
  (`mitm_addon.py`, `proxy/addon.py`, `proxy/wire_log.py`, `proxy/steps/wire_record.py`,
  `proxy/steps/serve_dashboard.py`, `proxy/steps/route_local_target.py`) through `CoherenceSettings.from_env()` in
  `settings.py`, tested in `tests/test_settings.py`, `tests/proxy/test_wire_log.py`, `tests/proxy/test_steps.py`, and
  `tests/test_mitm_addon.py` (closed halted PR #89 after Stage 4 `touch_set_violation` on `tests/proxy/test_steps.py`
  and re-cut cleanly with expanded scope per `CF-0074`). Completed all 5 stages via `antigravity-agent`/`gemini-4-neon`
  and merged as [PR #91](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/91) (merge commit `35fc74e4b7`,
  head `0fc7e557`, review `APPROVED` on `e8c2e498`, calibration
  `plans/I-1795799285-coherence-proxy-settings-env/P-1795799308-ANA-G4N_calibration.md`, predicted EV `-1.06`, actual EV
  `0.19`, delta `+1.25`, 10/10 CI checks `SUCCESS`). Remaining `commands/*`, `host_local.py`, `container/lifecycle.py`,
  and wire-log disk retention are deferred to Slice 2 (`todo/intent-coverage-0634.json`).
- **Slice 2 (`2026-11-27`, `coherence-commands-settings`):** Migrates `HOLON_PROXY_PORT`, `HOLON_LOCAL_LLM_BASE`, and
  `HOLON_COHERENCE_WEB` in `commands/agents.py` and `commands/start.py` through `CoherenceSettings.from_env()` without
  modifying `settings.py`, verified in `tests/commands/test_agents.py`, `tests/commands/test_start.py`, and
  `tests/commands/test_start_web.py` (`todo/intent-0634-coherence-commands-settings.json`). Completed all 5 stages via
  `antigravity-agent`/`gemini-4-neon` and merged as
  [PR #94](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/94) (merge commit `bcad21c86e`, head `fd154c4a`,
  review `APPROVED` on `215751b4`, calibration
  `plans/I-1795801603-coherence-commands-settings/P-1795801625-ANA-G4N_calibration.md`, predicted EV `-0.67`, actual EV
  `0.28`, delta `+0.95`, 10/10 CI checks `SUCCESS`). Bean remains `in-progress` for remaining `commands/ca.py`,
  `commands/metrics.py`, `host_local.py`, `container/lifecycle.py`, and wire-log disk retention.

- **Slice 3 (`2026-12-01`, `coherence-env-settings-core`):** Merged as
  [PR #98](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/98) (merge commit `5e24c3bf5b`, head `ddb13994`,
  review `APPROVED` on `c7c90c30`, calibration
  `plans/I-1796081182-coherence-env-settings-core/P-1796081208-CLA-CF5.2_calibration.md`, merge-time CI green on the PR
  head). Progress note only: the bean stays `in-progress` because the wire-log disk rotation slice is being re-cut and
  the remaining direct env reads are not yet migrated.
- **Slice 4 (`2026-12-01`, `coherence-wire-log-rotation`):** Merged as
  [PR #101](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/101) (merge commit `2809ad9079`, head
  `7b3cef3e`, review `APPROVED` on `1e74856b`, calibration
  `plans/I-1796092430-coherence-wire-log-rotation/P-1796094306-CLA-CF5.2_calibration.md`, 10/10 PR checks `SUCCESS`,
  main CI green on `2809ad9`). Adds `proxy/wire_log_store.py` (turn files capped at `MAX_TURN_FILES = 500`,
  `transactions.jsonl` rotated past 5 MiB) and `wire_log_files.py`, tested in `tests/proxy/test_wire_log_store.py` and
  `tests/test_wire_log_files.py`: the wire-log disk-retention item is delivered. Superseded PR #99
  (`coherence-wire-log-retention`) branches deleted. Bean stays `in-progress`: direct env reads remain on `2809ad9` at
  `commands/start.py:371` (`os.environ.get(HOST_LOCAL_ENV_VAR)`) and `commands/agents.py:223`
  (`os.environ.get("HOLON_PROXY_PORT")` for the invalid-port warning), so the env-migration item is not fully delivered.

- **Slice 5 (`2026-12-01`, `coherence-last-env-reads`):** Merged as
  [PR #103](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/103) (merge commit `3ef4677`, head `d5026369`,
  review `APPROVED` on `1236d2ac`, calibration
  `plans/I-1796099883-coherence-last-env-reads/P-1796099945-CLA-CO5.5_calibration.md`, 10/10 PR checks `SUCCESS`, main
  CI 6/6 green on `3ef4677`). Routes the last reads in `commands/start.py`, `commands/agents.py` and `host_local.py`
  through `settings.py`, tested in `tests/test_settings.py`, `tests/commands/test_agents.py`,
  `tests/commands/test_start_host_local.py` and `tests/test_host_local.py`.

## Resolution

Delivered across [PR #91](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/91),
[#94](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/94),
[#98](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/98),
[#101](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/101) and
[#103](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/103), final merge `3ef4677`:

- **Key Architectural Deliverables**: every runtime env read outside `settings.py` now goes through
  `CoherenceSettings.from_env()`. On `3ef4677` the only `os.environ` uses left in `src/` are subprocess env copies
  (`commands/agents.py:199`, `commands/runner.py:165`, `commands/ab_test.py:95`) and one write
  (`container/lifecycle.py:489`), not config reads. Wire-log disk retention is bounded (`proxy/wire_log_store.py`, PR
  #101).
- **Verification & Tests**: PR and main CI green (unit, integration, hygiene, make, docker-build). No slice touched
  `module_budgets.json`.
- **Holon Flow Traversal**: all 5 stages completed for each slice, with calibration files recorded above.
