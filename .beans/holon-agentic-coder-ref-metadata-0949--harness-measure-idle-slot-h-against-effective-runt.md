---
# holon-agentic-coder-ref-metadata-0949
title: "Harness: measure idle_slot_h against effective runtime cap instead of hardcoded 8 in check_slot_utilisation.py"
status: todo
type: task
priority: normal
tags:
  - harness
  - slots
  - audit
created_at: 2026-12-13T21:44:29Z
updated_at: 2026-12-13T21:44:29Z
---

## Notes

Found by the `2026-12-13T21:41:32Z` fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-13T21-41-32Z.md`, `todo/slot-keeper.log`).

- **Evidence:** During the `13:37:52Z`–`21:41:32Z` window (`8.07 h`), `slot_keeper` enforced the local macOS runtime cap
  `cap=2` (`live=2 cap=2` in `todo/slot-keeper.log`), and `ecosystem_audit.py` measured `busy_slot_hours=15.95` out of
  `16.14` local 2-slot capacity (**`98.8%` busy**, `all_empty_minutes=3`). Yet
  `.agents/scripts/check_slot_utilisation.py` (`measure_idle_slot_hours(..., cap=DEFAULT_CAP)` with `DEFAULT_CAP=8`) and
  `.agents/skills/ecosystem_audit/scripts/flow_log_signals.py` reported `idle_slot_h=48.58/64.53 (75.3%)` and
  `under_cap_minutes=484` (every minute of the 8-hour window), inflating idle share by 6 unreachable local slots.
- **Proposed change:** Resolve the effective runtime slot cap (using `slot_keeper_queue.resolve_runtime_cap()` or an
  explicit `--slot-cap` / `HOLON_FLOW_CAP`) in `check_slot_utilisation.measure_idle_slot_hours` and `ecosystem_audit` so
  `idle_slot_h` and `under_cap_minutes` reflect actual usable capacity on local (`cap=2`) and hosted (`cap=8`) runtimes,
  while optionally reporting `cap` alongside `total_slot_hours` (keeping backward-compatible schema).
- **Expected gain / cost:** Gives an accurate Aspect 12 idle-slot signal (`~1.2%` idle vs `75.3%` artifact) so real
  local slot stalls stand out immediately; small edit in `check_slot_utilisation.py`, `flow_log_signals.py`, and tests.
- HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` and `holon status` (port under bean `0887`).

## Acceptance

- [ ] `check_slot_utilisation.measure_idle_slot_hours` and `ecosystem_audit` resolve the effective runtime slot cap
      (defaulting to local `2` vs hosted `8`, overridable via `--cap` / env) and record `slot_cap` in `slot_utilisation`
      output.
- [ ] Hermetic tests under `tests/` cover both `cap=2` local and `cap=8` hosted idle-slot calculations under
      `uv run pytest`.

## Resolution
