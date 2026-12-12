---
# holon-agentic-coder-ref-metadata-0768
title:
  "Ecosystem audit hub fan-in counts the parent package of every submodule import, so a lazy package root cannot lower
  it"
status: completed
type: task
priority: normal
created_at: 2026-12-05T13:25:52Z
updated_at: 2026-12-05T14:50:53Z
---

## Notes

- Found while verifying bean 0758 (coherence PR #134, lazy package root). On the PR head the root
  `src/holon_coherence/__init__.py` imports no subsystem, yet `measure_codebase.py` still reports `holon_coherence` as
  the top hub with fan-in 137 (136 before). The hub count credits the parent package for every `holon_coherence.<x>`
  import, so it measures package nesting, not coupling to the root's own code, and no change to the root can move it.
  Aspect 1 scoring that cites this hub is therefore unreachable through the target repo.
- Fix idea: in the hub computation in `.agents/skills/ecosystem_audit/scripts/measure_codebase.py` / `ast_metrics.py`,
  count an edge to a package only when the import names the package itself (`import pkg`, `from pkg import name` where
  `name` is not a submodule), not when it is the parent of the imported module.
- 2026-12-05T14:50:53Z: Last acceptance item re-measured after coherence PR #134 merged: ecosystem_audit.py --repo
  apps/holon-coherence/main --ref origin/main on 50f52d0 lists no holon_coherence hub above 100; holon_coherence itself
  is absent from hub_modules, top hub holon_coherence.settings fan-in 28 (then host_local 18, payload_cleaner 15).
  Acceptance met on merged main.

## Acceptance

- The audit's hub fan-in for a package counts only imports that bind names from the package's own `__init__`, not
  imports of its submodules; a test pins this with a synthetic package.
- Re-running the audit on coherence main after PR #134 merges no longer lists `holon_coherence` with fan-in above 100.

## Resolution

- `compute_hub_and_dead_modules` in `.agents/skills/ecosystem_audit/scripts/ast_metrics.py` now counts hub fan-in from
  direct imports only: each import resolves to its longest known module, and the bare module a from-import records is
  skipped so its bound names decide (`from pkg import attr` credits `pkg`, `from pkg import sub` and `import pkg.sub`
  credit `pkg.sub`). Dead-module detection keeps bean 0738's ancestor crediting, so a package used only through its
  submodules is still not reported dead.
- Tests: `test_hub_fan_in_counts_only_direct_imports_of_a_package` added; the 0738 test now pins that parent packages
  get no hub fan-in while staying out of the dead list. Full `uv run pytest` green.
- Re-measured on coherence `origin/main` (archived copy): `holon_coherence` no longer appears among the hubs; the top
  hub is `holon_coherence.settings` (fan-in 28).
