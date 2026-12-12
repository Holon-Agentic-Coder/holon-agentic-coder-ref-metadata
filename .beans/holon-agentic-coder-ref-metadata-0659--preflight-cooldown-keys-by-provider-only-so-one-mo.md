---
# holon-agentic-coder-ref-metadata-0659
title: "Preflight cooldown keys by provider only so one model spend limit blocks healthy fallback models"
status: completed
type: bug
priority: high
tags:
  - holon-agentic-coder
  - flow
  - quotas
created_at: 2026-12-01T12:47:30Z
updated_at: 2026-12-03T00:45:44Z
---

## Notes

### Evidence (2026-12-01 session-start audit)

- Observed live at `2026-12-01T12:43:59Z`: `holon doctor --agent claude-agent --model claude-fable-5-2` exited
  `QUOTA_EXHAUSTED` with `"You've hit your monthly spend limit. Switch to another model to continue."` and wrote
  `~/.holon/preflight-cooldown/claude.json` (`"provider": "claude"`, `"model": "claude-fable-5-2"`, `300s` TTL).
- Immediately afterwards, `holon doctor --agent claude-agent --model claude-opus-5-5` returned `QUOTA_EXHAUSTED`
  (`Provider cooldown active for 'claude' (300s remaining; resets at 2026-12-01T12:48:59Z). Skipping container probe.`)
  from the `claude-fable-5-2` marker, even though the error explicitly instructs switching to another model.
- Root cause: `apps/sandbox-executor/src/sandbox_executor/preflight_cooldown.py:77-80` (`marker_path`) keys markers
  solely by `normalise_agent_id(agent)` (`<provider>.json`), and `read_active_cooldown(agent)` (lines 175-190) and
  `active_cooldown_result(agent, model)` (lines 266-281) ignore `model`.
- Impact:
  1. `run_holon_flow.py` auto-fallback (`claude-fable-5-2` -> `claude-opus-5-5`) hits the `claude.json` marker on
     pre-flight for `claude-opus-5-5`, falsely treating healthy lower-tier models as `QUOTA_EXHAUSTED` without probing.
  2. Any `holon doctor` or flow probe on `claude-fable-5-2` locks out all `claude-agent` models on the host for 300 s.
- Related: Bean `0612` added `preflight_cooldown.py` for _org-level_ spend limits (`org's monthly spend limit`), where
  provider-wide cooldown is intended; `0625` covers Stage 3/4 ladder step-down and Stage 2/resolver quota recording.
- **Confirmed again (`2026-12-01`–`2026-12-02` fifth-merge audit):**
  `todo/flow-exec-notes-format-before-commit.log:14-65` (`HAC #471`) hit this exact lockout
  (`Provider cooldown active for 'claude' (248s remaining; resets at 2026-12-01T12:48:59Z)` from the `claude-fable-5-2`
  probe), falsely exhausting `claude-opus-5-5` -> `claude-sonnet-4-6` -> `claude-haiku-4-5` before relaunching at
  `12:50:17Z`. Although `PR #474` (`0625`, `c176d4a3`) added `record_model_cooldown` and `read_active_model_cooldown`,
  `preflight_cooldown.py:329` (`sync_cooldown_for_result`) still calls provider-wide `record_cooldown(...)` on every
  `QUOTA_EXHAUSTED` pre-flight result, so this bug remains live on `main`.

### Proposed Change

1. Classify org/account-wide quota errors (e.g. `org's monthly spend limit`, `organization spending limit`,
   `credit balance is too low`) as provider-scoped cooldowns, and model-scoped errors (e.g. `monthly spend limit`
   without `org`, `Switch to another model to continue`, per-model rate limits) as `(provider, model)`-scoped cooldowns.
2. Key model-scoped markers by `(provider, model)` (or check `marker.model == model` when `scope == "model"`), so a
   `claude-fable-5-2` model spend limit never blocks `claude-opus-5-5` / `claude-sonnet-4-6` / `claude-haiku-4-5`, while
   an org-level limit still short-circuits the whole provider.
3. Update `tests/test_preflight_cooldown.py` with regression tests for model-scoped vs org-scoped spend limits.

### Expected Gain & Cost

- Eliminates 300 s false lockouts of healthy fallback models (`claude-opus-5-5`) after a `claude-fable-5-2` probe or
  auto-fallback step-down.
- Cost: one small slice in `preflight_cooldown.py` and `tests/test_preflight_cooldown.py`.

## Acceptance Criteria

- [ ] A `claude-fable-5-2` `"You've hit your monthly spend limit. Switch to another model to continue."` probe writes a
      model-scoped cooldown that blocks `claude-fable-5-2` without blocking `claude-opus-5-5`.
- [ ] An org-level spend limit (`"org's monthly spend limit"` / `"organization spending limit"`) still blocks all models
      for that provider.
- [ ] Regression tests pass under `uv run pytest`.

## Resolution

Merged into `holon-agentic-coder@main` via
[PR #475](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/475)
(`21b6839f20691fe993c985fc6854d7c0b4ac599d` at `2026-12-03T00:42:51Z`): added `preflight_quota_scope.py` and updated
`sync_cooldown_for_result` in `preflight_cooldown.py` so per-model spend/rate limits write model-scoped cooldowns
without blocking sibling fallback models, while org/account-wide spend limits continue to block the provider.

- **Readiness (`pr_readiness.py --record`)**: Head `ae0181ea` (`MERGED`), Consensus `APPROVED` on `eca50d57`, Stage 5
  calibration `calibrate=success`
  (`plans/I-1796253983-hac-model-scoped-cooldown/P-1796254006-CLA-CO5.5_calibration.md`), `16/16` CI checks `SUCCESS`.
