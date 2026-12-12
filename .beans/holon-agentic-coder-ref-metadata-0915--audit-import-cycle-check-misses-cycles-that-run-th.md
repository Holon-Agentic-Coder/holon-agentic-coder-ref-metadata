---
# holon-agentic-coder-ref-metadata-0915
title: "Audit import-cycle check misses cycles that run through a package __init__.py"
status: todo
type: task
priority: normal
created_at: 2026-12-10T09:16:02Z
updated_at: 2026-12-10T09:16:09Z
---

## Notes

- The ecosystem audit's `import_cycle_count` (Aspect 1; `.agents/skills/ecosystem_audit/scripts/`, computed in
  `measure_codebase.py` via `detect_import_cycles` in `ast_metrics_import_graph.py`) reported no new cycle for a
  prototype that moved 6 calibration helpers into HAC's `calibration/` package. The test suite then failed with a
  circular import running through `calibration/__init__.py` (see bean 0584 note, 2026-12-10).
- So the audit undercounts cycles and Aspect 1 is overstated.
- Likely cause: `collect_imports` records only the importing module's dotted names; `build_internal_import_graph` maps
  an import to a known module only by longest-prefix match. A `from pkg import name` where `pkg/__init__.py` re-exports
  `name` from a sibling leaves no edge to the sibling, and `pkg/__init__.py` edges to its submodules are not followed
  through re-exports.
- Scope: the same rule belongs in HAC's own import-cycle check (scripts/ or ratchet tests).

## Acceptance

- [ ] the cycle graph includes edges from a package's `__init__.py` re-exports and from `from pkg import name` resolving
      through `__init__`
- [ ] a test reproduces an `__init__`-mediated cycle and the audit counts it
- [ ] the next audit report states the corrected count
- [ ] HAC home: HAC's own import-cycle check (scripts/ or the ratchet tests) gets the same rule

## Resolution
