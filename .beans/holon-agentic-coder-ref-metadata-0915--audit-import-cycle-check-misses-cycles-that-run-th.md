---
# holon-agentic-coder-ref-metadata-0915
title: "Audit import-cycle check misses cycles that run through a package __init__.py"
status: completed
type: task
priority: normal
created_at: 2026-12-10T09:16:02Z
updated_at: 2026-12-13T14:13:54Z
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

- [x] the cycle graph includes edges from a package's `__init__.py` re-exports and from `from pkg import name` resolving
      through `__init__`
- [x] a test reproduces an `__init__`-mediated cycle and the audit counts it
- [ ] the next audit report states the corrected count (verified on HAC `08bafd214`, COH `753b608a2`, harness
      `d406be26f`; next `ecosystem_audit.py` report written to `docs/` will record it)
- [ ] HAC home: HAC's own import-cycle check (scripts/ or the ratchet tests) gets the same rule (tracked in bean `0947`
      for delivery via Holon flow)

## Resolution

- Updated `.agents/skills/ecosystem_audit/scripts/ast_metrics_import_graph.py`:
  - `collect_imports` now computes relative-import anchor `pkg_parts` from the package itself when `relpath` is an
    `__init__.py` (`_package_parts`), instead of stripping the package name with `[:-1]`. Relative imports in
    `__init__.py` (such as `from .sibling import helper` or `from . import sibling`) now resolve to `pkg.sibling`.
  - `build_internal_import_graph` now resolves direct callees via `_direct_callees` and adds ancestor package
    `__init__.py` edges whenever a module outside that package imports one of its submodules
    (`ancestor in known and ancestor != mod and not mod.startswith(f"{ancestor}.")`), matching Python's import
    initialization order without creating false self-package cycles for intra-package submodule imports.
- Added `test_detect_import_cycles_catches_init_reexports_and_submodule_init_traversal` in
  `tests/test_ecosystem_audit_imports_and_ledger.py` covering both the `pkg.ev` + `pkg/__init__.py` cycle shape from
  bean `0584`, the `from pkg import name` re-export cycle shape, and an acyclic intra-package `from . import b` check.
- Re-measured on detached worktrees: `holon-agentic-coder` (`08bafd214`) now reports 1 SCC of 14 modules (including
  `sandbox_executor.flow` alongside the 7 earlier modules); `holon-coherence` (`753b608a2`) reports 0 cycles; harness
  (`d406be26f`) reports 0 cycles.
- HAC home (`apps/sandbox-executor/tests/test_import_cycle.py`) tracked in bean `0947` (cannot hand-patch HAC outside a
  Holon flow).
