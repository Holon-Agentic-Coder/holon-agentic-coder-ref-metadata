---
# holon-agentic-coder-ref-metadata-0877
title: "Coherence: scrub_string leaves a JSON-quoted aws_secret_access_key value"
status: todo
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-09T18:35:51Z
updated_at: 2026-12-09T18:38:21Z
---

## Notes

Found while probing coherence `origin/main` `95b68f27` (throwaway detached worktree) for new held-out open-defect tasks
(bean `0876`, so the open-task floor of bean `0847` holds once beans `0834`-`0836` are fixed). Reproduced with a
one-line probe:

`scrub_string('"aws_secret_access_key": "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"')`
(`src/holon_coherence/scrubbing.py`) returns the input unchanged: `_AWS_SECRET_ACCESS_KEY_PATTERN` allows a quoted value
(`["\']?`) but not the closing quote after the key name, so the JSON form `"key": "value"` never matches. The unquoted
`aws_secret_access_key=...` form is redacted.

Bean `0876` adds the held-out benchmark task `defect_scrub_string_json_aws_secret_access_key`; this bean is the fix.
Fixing it lowers the benchmark's open-task count, so check the floor (bean `0847`) and log new defects first if it would
drop below it.

## Acceptance

- The JSON-quoted form above comes back without the 40-character secret; a regression test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution
