---
# holon-agentic-coder-ref-metadata-0738
title: "Ecosystem audit counts packages imported only via submodules as unimported"
status: completed
type: task
priority: normal
tags:
  - harness
  - ecosystem-audit
created_at: 2026-12-05T11:26:49Z
updated_at: 2026-12-05T11:37:26Z
---

## Problem

`compute_hub_and_dead_modules` in `.agents/skills/ecosystem_audit/scripts/ast_metrics.py` reports a package as
unimported when its `__init__.py` module name (`pkg.sub`) has zero fan-in, even though callers import its submodules
(`pkg.sub.mod`), which always executes the package `__init__`. The 2026-12-05 audit therefore reported holon-coherence
"unimported 2" (`proxy.normalise`, `proxy.translation`), and bean 0527 carried that as a cleanup item.

## Evidence

On holon-coherence `origin/main` `a58dc6d`: `proxy/normalise/anthropic.py` is imported by `mitm_addon.py:45`,
`proxy/__init__.py:12`, `proxy/steps/route_local_target.py:9`, `proxy/steps/clean_payload.py:9` and three tests;
`proxy/translation/gemini_openai.py` by `mitm_addon.py:63`, `proxy/__init__.py:30`, `proxy/steps/sse_tap.py:8`,
`proxy/steps/load_exchange.py:7`, `proxy/steps/route_local_target.py:12` and `tests/proxy/test_translation.py`.

## Acceptance Criteria

- A package counts as imported when any of its submodules is imported; a regression test in the audit scripts covers
  `pkg.sub` with only `pkg.sub.mod` imported.

## Notes

## Resolution

Fixed in `ast_metrics.py`: `compute_hub_and_dead_modules` now credits every ancestor package of each imported module
(absolute, `import pkg.sub.mod` and relative imports alike) once per caller, excluding the caller itself. Regression
test `test_package_imported_only_via_submodules_is_not_dead` in `tests/test_ecosystem_audit.py` failed before the fix
and passes after (`uv run pytest tests/test_ecosystem_audit.py`: 11 passed).

Re-measured holon-coherence `origin/main` `a58dc6d` in a throwaway detached worktree: unimported modules 2
(`holon_coherence.proxy.normalise`, `holon_coherence.proxy.translation`) before, **0** after. The bean 0527 cleanup item
for these two packages was a false positive.
