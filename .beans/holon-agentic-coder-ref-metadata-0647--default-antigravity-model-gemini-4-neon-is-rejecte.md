---
# holon-agentic-coder-ref-metadata-0647
title: "Default antigravity model gemini-4-neon is rejected by the installed holon CLI"
status: completed
type: bug
priority: normal
tags:
  - harness
  - holon-agentic-coder
created_at: 2026-12-01T00:31:21Z
updated_at: 2026-12-03T13:26:59Z
---

## Notes

Evidence (2026-11-30T23:13Z and 2026-12-01T00:30Z):

- `holon doctor --agent antigravity-agent --model gemini-4-neon` returns "Unrecognised model 'gemini-4-neon' for
  antigravity-agent. Supported: gemini-3.8-flash, -medium, -high".
- `holon models` after reinstall at HAC `148b0c90c` still lists no gemini-4 model; the antigravity list is detected from
  the local session, and `gemini-4` appears nowhere in HAC source.
- Yet `AGENTS.md`, `.agents/holon-flow.md`, the holon_flow skill and `.agents/scripts/slot_keeper.py` `DEFAULT_MODEL`
  name `gemini-4-neon` (ladder neon -> argon -> hydrogen -> 3.8-flash), and earlier flow state files record model
  `gemini-4-neon`.

Open question: either detection drops the model while quota is exhausted, or the wrapper maps it. Confirm how earlier
runs resolved `gemini-4-neon`.

Proposed fix:

- Make holon accept the ladder models, or fix the harness defaults to a model holon accepts.
- Add a check that the default model in `slot_keeper.py` is accepted by `holon models --json`.

### Update (2026-12-01 session-start audit): root cause confirmed in `runners/antigravity.py` and `agy models`

- `apps/sandbox-executor/src/sandbox_executor/runners/antigravity.py:111-119` statically hardcodes
  `default_model="gemini-3.8-flash-medium"` and
  `model_capabilities=("gemini-3.8-flash", "gemini-3.8-flash-medium", "gemini-3.8-flash-high")`; nothing queries
  `agy models`.
- `cli/doctor.py:59` passes `validate=True` to `resolve_model(...)`, rejecting `gemini-4-neon`, while
  `cli/preflight.py:25` and `cli/commands/_flow_resume.py:111` leave `validate=False` (default), which explains why
  earlier `holon flow` runs passed `gemini-4-neon` through to `agy` unvalidated while `holon doctor` and `holon models`
  reject it.
- Live `agy models` on `2026-12-01T12:44Z` outputs `gemini-4-neon-{low,medium,high,xhigh}`,
  `gemini-4-carbon-{low,medium,high}`, `gemini-4-hydrogen-{low,medium,high}`, orchestrator models, and claude models.
  Neither `gemini-4-argon` nor `gemini-3.8-flash` appears in `agy models` (`gemini-4-carbon` is the middle tier).
  Reconcile `runners/antigravity.py` (or dynamic discovery) together with `AGENTS.md`, `.agents/holon-flow.md`,
  `slot_keeper.py`, and `run_holon_flow.py` (`FALLBACK_LADDER_ANTIGRAVITY`).

## Acceptance Criteria

- [x] `runners/antigravity.py` supports dynamic discovery or current `gemini-4-neon*`, `gemini-4-carbon*`, and
      `gemini-4-hydrogen*` models so `holon doctor --agent antigravity-agent --model gemini-4-neon` succeeds without
      rejecting the model (and avoids passing unsupported `--effort` flags).
- [x] Unit tests under `apps/sandbox-executor/tests/` cover Antigravity model resolution and validation under
      `uv run pytest`.

## Resolution

- **Superseded Attempt (`PR #481`, `CF-0095`):** Closed `PR #481` after Stage 4 exhausted 25 iterations because
  `agent_defaults.py:44` (`RUNNER_CAPABILITIES` eager import-time `agy` call) and `cli/commands/models.py` were outside
  `intent.scope`, leaving carried findings unresolvable.
- **Re-cut (`2026-12-03`, `antigravity-agent` / `gemini-4-neon`):** Updated
  `todo/intent-0647-hac-antigravity-model-discovery.json` from `542ff14a8` adding `agent_defaults.py` and
  `cli/commands/models.py` (plus `os.killpg` stubbing in `test_runner_specs.py`) and relaunched
  `flow-hac-antigravity-model-discovery`. Stage 2 (`4.3m`) and Stage 3 (`16.2m`) succeeded and opened
  [PR #495](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/495) (head `4095ff1e`), then Stage 4 iter 1
  resolver exited `-9` (OOM at `3.94 GiB / 4 GiB`, `CF-0098`). Resumed after `0674` (`PR #498`,
  `DEFAULT_MEMORY_LIMIT=12g`) merged; completed all 5 stages and merged into `main` as
  `0785a9832da01687260abbef2d608e98cd4401fb` at `2026-12-03T13:16:16Z`.
  - **Readiness (`pr_readiness.py 495 --record`)**: Head `fa896313f7670a46dc10f9662aa300db14413ac4`, Consensus
    `APPROVED` (`5f16cb1a`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796269658-hac-antigravity-model-discovery/P-1796269681-ANA-G4N_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - **Status**: Closed; worktree and branches pruned.
