---
# holon-agentic-coder-ref-metadata-0738
title: "Ecosystem audit counts packages imported only via submodules as unimported"
status: todo
type: task
priority: normal
tags:
  - harness
  - ecosystem-audit
created_at: 2026-12-05T11:26:49Z
updated_at: 2026-12-05T11:26:57Z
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
