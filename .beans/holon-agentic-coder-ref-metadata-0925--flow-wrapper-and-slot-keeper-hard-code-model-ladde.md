---
# holon-agentic-coder-ref-metadata-0925
title: "Flow wrapper and slot keeper hard-code model ladders instead of resolving tiers"
status: completed
type: task
priority: normal
tags:
  - harness
  - model-tiers
created_at: 2026-12-10T12:34:09Z
updated_at: 2026-12-13T14:37:25Z
---

## Notes

Maintainer decision 2026-12-10: harness docs and skills name tiers (lowest, middle, top), and the concrete model is
resolved at time of use with `.agents/scripts/lowest_model.py --tier`/`--ladder`. The docs now follow it (guarded by
`tests/test_tier_names_not_models.py`), but harness code still carries fixed models:

- `.agents/skills/holon_flow/scripts/run_holon_flow.py`: `FALLBACK_LADDER_CLAUDE` and `FALLBACK_LADDER_ANTIGRAVITY` list
  concrete ids, and the `--model` help names a default model.
- `.agents/scripts/slot_keeper_queue.py`: `DEFAULT_MODEL` is a concrete id.
- `.claude/agents/Explore.md`: frontmatter `model:` pins a model, which model-tiers.md forbids.

For `claude-agent` the probe resolves every tier today; for `antigravity-agent` it exits 1 (codenamed models with no
size marker and no tier metadata in `holon models --json`), so that runner's ladder still comes from the "Default Holon
coding model" hard rule in AGENTS.md until the runner listing carries an order.

Related engine gap: bean 0926 (the engine's model registry lists stale sonnet and haiku models, so the middle and lowest
tiers resolve to older models than the runner serves; fixed in HAC, not here).

## Acceptance

- [x] `run_holon_flow.py` steps down by tier, resolving each step with `lowest_model.py --probe holon --runner <r>`, and
      falls back to the AGENTS.md hard rule only when the probe exits 1.
- [x] `slot_keeper_queue.py` resolves its default model the same way instead of a constant.
- [x] The Explore agent definition names no model.
- [x] A test fails on a concrete Claude or Gemini id in harness Python outside test fixtures and the hard-rule fallback.

## Resolution

- Added `.agents/skills/holon_flow/scripts/flow_fallback.py` (`probe_runner_tiers`, `resolve_tier_model`,
  `resolve_model_arg`, `runner_ladder`, `resolve_next_model`), probing
  `.agents/scripts/lowest_model.py --probe holon --runner <r> --tier <tier> --ladder` and falling back to the AGENTS.md
  `ANTIGRAVITY_HARD_RULE_LADDER` only when the probe exits 1 for `antigravity-agent`.
- Updated `.agents/skills/holon_flow/scripts/run_holon_flow.py` to remove `FALLBACK_LADDER_CLAUDE` and
  `FALLBACK_LADDER_ANTIGRAVITY`, delegate step-down to `flow_fallback.resolve_next_model`, and resolve `--model` (when
  omitted or given as a tier name `top`/`middle`/`lowest`) via `flow_fallback.resolve_model_arg` while preserving
  explicit `--agent`/`--model` CLI flags.
- Updated `.agents/scripts/slot_keeper_queue.py`, `.agents/scripts/slot_keeper_holds.py`, and
  `.agents/scripts/slot_keeper.py` to replace `DEFAULT_MODEL` with `default_model()` /
  `flow_fallback.resolve_model_arg`.
- Removed `model: haiku` from `.claude/agents/Explore.md`.
- Extended `tests/test_tier_names_not_models.py` to fail on any concrete Claude or Gemini id in `.agents/**/*.py`
  outside test fixtures and `flow_fallback.py`'s hard-rule fallback, and to verify `.claude/agents/Explore.md` names no
  `model:`.
- Updated `tests/test_flow_fallback.py`, `tests/test_flow_completion.py`, and `tests/test_slot_keeper.py` with tier
  resolution and fallback tests.
