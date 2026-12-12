---
# holon-agentic-coder-ref-metadata-0925
title: "Flow wrapper and slot keeper hard-code model ladders instead of resolving tiers"
status: todo
type: task
priority: normal
tags:
  - harness
  - model-tiers
created_at: 2026-12-10T12:34:09Z
updated_at: 2026-12-10T12:41:19Z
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

- [ ] `run_holon_flow.py` steps down by tier, resolving each step with `lowest_model.py --probe holon --runner <r>`, and
      falls back to the AGENTS.md hard rule only when the probe exits 1.
- [ ] `slot_keeper_queue.py` resolves its default model the same way instead of a constant.
- [ ] The Explore agent definition names no model.
- [ ] A test fails on a concrete Claude or Gemini id in harness Python outside test fixtures and the hard-rule fallback.

## Resolution
