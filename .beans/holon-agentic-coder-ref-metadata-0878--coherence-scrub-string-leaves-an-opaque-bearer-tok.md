---
# holon-agentic-coder-ref-metadata-0878
title: "Coherence: scrub_string leaves an opaque bearer token in an Authorization header line"
status: todo
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-09T18:35:51Z
updated_at: 2026-12-09T18:38:22Z
---

## Notes

Found while probing coherence `origin/main` `95b68f27` (throwaway detached worktree) for new held-out open-defect tasks
(bean `0876`, so the open-task floor of bean `0847` holds once beans `0834`-`0836` are fixed). Reproduced with a
one-line probe:

`scrub_string('curl -H "Authorization: Bearer abc123opaque" https://h/v1')` returns the input unchanged: only JWT-shaped
bearer tokens are caught, so an opaque bearer token in a header line (an agent's curl command, a logged request) is kept
in the wire record, while `scrub_headers` redacts the same `authorization` header.

Bean `0876` adds the held-out benchmark task `defect_scrub_string_bearer_header_line`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0847`) and log new defects first if it would drop
below it.

## Acceptance

- An `Authorization: Bearer <token>` (and `Basic`) header line in free text comes back without the token; a regression
  test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution
