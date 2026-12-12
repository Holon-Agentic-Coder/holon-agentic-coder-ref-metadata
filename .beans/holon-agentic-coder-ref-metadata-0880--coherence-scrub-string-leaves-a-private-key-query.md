---
# holon-agentic-coder-ref-metadata-0880
title: "Coherence: scrub_string leaves a private_key query value that scrub_payload redacts"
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

`scrub_string("https://h/cb?private_key=abc123&state=ok")` keeps `abc123`: `_URL_QUERY_SECRET_PATTERN` names key,
api_key, token, secret, client_secret, password and passwd, but not private_key, which `_SECRET_DICT_KEY_PATTERN` (and
so `scrub_payload`) redacts.

Bean `0876` adds the held-out benchmark task `defect_scrub_string_private_key_query`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0847`) and log new defects first if it would drop
below it.

## Acceptance

- A `private_key` query value is redacted and `state=ok` kept; a regression test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution
