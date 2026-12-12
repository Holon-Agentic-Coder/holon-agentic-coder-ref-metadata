---
# holon-agentic-coder-ref-metadata-0926
title: "HAC model registry lists stale models for the sonnet and haiku families"
status: completed
type: bug
priority: normal
tags:
  - hac
  - model-registry
created_at: 2026-12-10T12:41:11Z
updated_at: 2026-12-10T23:20:34Z
---

## Notes

`holon models --json --agent claude-agent` lists one model per family, hard-coded in the engine's model registry:
`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-4-6` and `claude-haiku-4-5`. The Claude runner offers newer sonnet
models (the `antigravity-agent` rows of the same listing already show `claude-sonnet-5-5`), so the harness tier probe
(`.agents/scripts/lowest_model.py --probe holon --runner claude-agent`) resolves the middle and lowest tiers to older
models than the runner serves. This is an engine gap, not a harness one: the probe only reads what `holon models`
reports.

HAC home: the engine's model registry (the code behind `holon models`), which should list the current models of each
family, discovered from the runner rather than hard-coded.

- 2026-12-10T13:13:44Z: Intent drafted (not launched): todo/intent-0926-hac-model-registry-current.json, slug
  hac-model-registry-current, 5 files (runners/claude_models.py new, runners/claude.py, tests/conftest.py,
  tests/test_claude_model_discovery.py new, docs/agents.md), about 270 lines; claude registry discovered from the
  Anthropic models endpoint with the runner's credential, newest per family, declared table as fallback. Prototype full
  suite 14963 passed, lint clean; launch_readiness --bean exit 0, no overlap. Predicted EV 6, P(clean) 0.8, about 1.2
  slot-hours.
- 2026-12-10T13:23:01Z: Intent amended per coordinator (not launched): lists every model the endpoint returns plus
  unlisted declared models, newest first per family, aliases on the newest active member; model_tiers.tier_ladder keeps
  one rung per family. 6 files (adds model_tiers.py), about 350 added lines. Full suite 14982 passed on base 3a834409,
  lint clean; launch_readiness --bean exit 0, no overlap. EV 6, P(clean) 0.75, about 1.3 slot-hours.
- 2026-12-10T16:34:34Z: PR #786 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/786), head
  4652b4eee2865a1777eb9a43c5da615fbd16b4ba, approved (3 reviewers 0/0/0), calibrated
  (plans/I-1796909435-hac-model-registry-current/P-1796909489-CLA-CO5.5_calibration.md), CI green, MERGEABLE/CLEAN,
  model claude-opus-5-5
- 2026-12-10T23:14:49Z: Post-merge (2026-12-10): PR #786 (719dcc23 on main) added runtime model discovery
  (claude_models.py) and test_claude_model_discovery.py covering a new family member (acceptance 1 and 2). Still open:
  lowest_model.py --probe holon --runner claude-agent --ladder resolving each tier to the newest model (acceptance 3)
  not yet verified.

## Acceptance

- [x] `holon models --json --agent claude-agent` lists the current models of each family the runner offers, discovered
      from the runner at run time rather than from a fixed table.
- [x] A test feeds the registry a runner listing with a new model in an existing family and asserts it is listed.
- [x] `lowest_model.py --probe holon --runner claude-agent --ladder` then resolves each tier to the newest model of its
      family without a harness change.

## Resolution

PR #786 (`5d539287e`, merged 2026-12-10T23:04:59Z) delivered every acceptance item. Evidence:

- `runners/claude_models.py` on HAC `origin/main` discovers the Claude models from the Anthropic models endpoint at run
  time (`discover_claude_models`, declared table only as fallback); installed `holon models --json --agent claude-agent`
  lists 15 models, including `claude-sonnet-5-5`, `claude-sonnet-5` and `claude-haiku-5-5`.
- `tests/test_claude_model_discovery.py::test_a_new_family_member_takes_the_family_aliases` and
  `test_models_json_lists_every_served_claude_model_newest_first_per_family` feed a listing with a new family member.
- `lowest_model.py --probe holon --runner claude-agent --ladder` with no harness change: lowest `claude-haiku-5-5`,
  middle `claude-sonnet-5-5`, top `claude-fable-5-2`, each the newest of its family.
