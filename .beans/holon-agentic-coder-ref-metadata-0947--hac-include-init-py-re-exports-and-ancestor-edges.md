---
# holon-agentic-coder-ref-metadata-0947
title: "HAC: include __init__.py re-exports and ancestor edges in test_import_cycle.py"
status: todo
type: task
priority: normal
tags:
  - holon-agentic-coder
  - architecture
created_at: 2026-12-13T14:13:37Z
updated_at: 2026-12-13T14:13:54Z
---

## Notes

Follow-up from bean `0915` (ecosystem audit side fixed in
`.agents/skills/ecosystem_audit/scripts/ast_metrics_import_graph.py`).

In `apps/sandbox-executor/tests/test_import_cycle.py` (`module_import_graph`), importing a submodule from outside its
package (e.g. `calibration_predicted` importing `sandbox_executor.calibration.ev`) runs that package's `__init__.py`
first, and `from pkg import name` resolves through `pkg/__init__.py` re-exports. Currently `module_import_graph` only
records `target in paths` directly without adding ancestor package `__init__.py` edges for external submodule imports,
so it missed the `calibration/__init__.py` cycle surfaced during bean `0584` (note 2026-12-10) and excludes
`sandbox_executor.flow` (`flow/__init__.py`) from the active SCC.

HAC home: `apps/sandbox-executor/tests/test_import_cycle.py` (and
`apps/sandbox-executor/tests/test_import_cycle_ratchet.py` if top-level `__init__` re-exports cross nodes).

## Acceptance

- [ ] `apps/sandbox-executor/tests/test_import_cycle.py` (`module_import_graph`) includes ancestor package `__init__.py`
      edges when imported from outside that package and resolves `from pkg import name` through `__init__.py`
      re-exports.
- [ ] A synthetic test reproduces an `__init__.py`-mediated cycle and verifies `import_cycle_components` catches it.
- [ ] `MAX_MODULE_IMPORT_CYCLES` / existing cycle ratchets pass cleanly via a Holon flow.

## Resolution
