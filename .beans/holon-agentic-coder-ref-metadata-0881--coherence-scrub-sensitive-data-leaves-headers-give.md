---
# holon-agentic-coder-ref-metadata-0881
title: "Coherence: scrub_sensitive_data leaves headers given as name and value pairs"
status: todo
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-09T18:35:52Z
updated_at: 2026-12-09T18:38:22Z
---

## Notes

Found while probing coherence `origin/main` `95b68f27` (throwaway detached worktree) for new held-out open-defect tasks
(bean `0876`, so the open-task floor of bean `0847` holds once beans `0834`-`0836` are fixed). Reproduced with a
one-line probe:

`scrub_sensitive_data({"request": {"headers": [["authorization", "Bearer abc123"]]}})`
(`src/holon_coherence/hybrid_cache.py`) keeps `abc123`: `_scrub_nested_headers` calls `scrub_headers` only when the
`headers` value is a dict, although `scrub_headers` accepts a list of name/value pairs; the dict form is redacted.

Bean `0876` adds the held-out benchmark task `defect_cache_scrub_header_pair_list`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0847`) and log new defects first if it would drop
below it.

## Acceptance

- Headers given as a list of name/value pairs under a `headers` key are redacted; a regression test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution
