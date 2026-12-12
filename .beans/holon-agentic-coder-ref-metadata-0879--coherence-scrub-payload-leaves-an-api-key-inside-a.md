---
# holon-agentic-coder-ref-metadata-0879
title: "Coherence: scrub_payload leaves an api_key inside a JSON-encoded string value"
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

`scrub_payload({"arguments": '{"api_key": "abc123"}'})` keeps `abc123`: an OpenAI tool call carries its arguments as a
JSON-encoded string, and `scrub_string` does not redact a `"api_key": "..."` pair inside a string, although
`scrub_payload` redacts the same key in a dict.

Bean `0876` adds the held-out benchmark task `defect_scrub_payload_json_string_api_key`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0847`) and log new defects first if it would drop
below it.

## Acceptance

- A secret key inside a JSON-encoded string value is redacted; a regression test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution
