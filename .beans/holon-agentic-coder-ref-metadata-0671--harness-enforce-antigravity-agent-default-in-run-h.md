---
# holon-agentic-coder-ref-metadata-0671
title: "Harness: enforce antigravity-agent default in run_holon_flow.py and probe via run_preflight_probe"
status: completed
type: task
priority: high
created_at: 2026-12-03T02:52:10Z
updated_at: 2026-12-13T15:23:43Z
---

## Notes

### Evidence (`CF-0094`, 2026-12-03 fifth-merge audit)

- `CF-0094` (`2026-12-03T01:46:59Z`, category `brief` — `14/95` rows in `.agents/ledger/coordinator-failures.jsonl`,
  `88.4%` repeat rate): Wave 1 and Wave 2 `holon-agentic-coder` flows (`PR #475`–`#487`, `12` flows total) were launched
  on `claude-agent / claude-opus-5-5` instead of the `AGENTS.md` default `antigravity-agent / gemini-4-neon` because
  `holon doctor` (`validate=True`) rejected `gemini-4-neon` under Bean `0647`, even though
  `sandbox_executor.preflight.run_preflight_probe('antigravity-agent', 'gemini-4-neon')` returns `PreflightStatus.OK`
  (and `gemini-4-neon` completed `#488` in `23.14 min` and `#489` in `38.75 min` vs Opus median `59.59 min`).
- `.agents/skills/holon_flow/scripts/flow_gates.py` and `run_holon_flow.py` currently accept `--agent claude-agent`
  without checking `HOLON_MAINTAINER_AUTH` or probing `antigravity-agent` cooldown/availability first.

### Proposed Change

1. Update `.agents/skills/holon_flow/scripts/flow_gates.py` and `run_holon_flow.py` (plus
   `.agents/scripts/slot_keeper.py`) so launching with a non-`antigravity-agent` runner requires either
   `HOLON_MAINTAINER_AUTH` (maintainer approval) or a failing
   `run_preflight_probe("antigravity-agent", "gemini-4-neon")` / active cooldown marker.
2. Add a harness helper/pre-launch check that probes `run_preflight_probe` instead of `holon doctor`'s static
   `validate=True` list, and cover the refusal and cooldown-bypass paths with unit tests under `tests/`.

### Expected Gain & Cost

- Prevents accidental `claude-opus-5-5` quota burn across whole waves when `antigravity-agent / gemini-4-neon` is
  healthy (`12` flows in `CF-0094`, plus `~28 min`/flow wall-time gain on `#488`/`#489` vs `#483`–`#487`).
- Cost: small harness-only gate + unit tests.

## Acceptance Criteria

- [x] `run_holon_flow.py` / `flow_gates.py` refuses `--agent claude-agent` (or any non-default runner) when
      `antigravity-agent / gemini-4-neon` passes `run_preflight_probe` unless `HOLON_MAINTAINER_AUTH` authorises the
      override.
- [x] Unit tests under `tests/` cover both the refusal path and the authorised/cooldown-exhausted path under
      `uv run pytest`.

## Resolution

Completed via harness changes (building on `0411`, `0925`, `0844`):

- Added `run_preflight_probe` (invoking `sandbox_executor.preflight.run_preflight_probe` via the installed `holon`
  Python interpreter, falling back to `flow_quota.run_quota_probe`) and `non_default_runner_refusal` to
  `.agents/skills/holon_flow/scripts/flow_gates.py`.
- Wired `non_default_runner_refusal` into `.agents/skills/holon_flow/scripts/run_holon_flow.py` preflight,
  `.agents/scripts/slot_keeper.py` `main()`, `.agents/scripts/make_brief.py` `WRAPPER_CHECKS`, and `tests/conftest.py`
  test isolation.
- Added unit tests in `tests/test_flow_gates.py` covering refusal when `antigravity-agent / gemini-4-neon` passes
  `run_preflight_probe`, `HOLON_MAINTAINER_AUTH` override, active quota marker bypass, and `quota_exhausted` probe
  marker recording.
