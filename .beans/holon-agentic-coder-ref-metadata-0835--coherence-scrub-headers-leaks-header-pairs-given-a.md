---
# holon-agentic-coder-ref-metadata-0835
title: "Coherence: scrub_headers leaks header pairs given as bytes"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-08T12:43:16Z
updated_at: 2026-12-09T21:06:14Z
---

## Notes

Found while probing coherence `origin/main` `3d05016` (throwaway detached worktree) for bean `0831` (floor of
open-defect tasks in the held-out benchmark). Reproduced with a one-line probe:

`scrub_headers([(b"authorization", b"Bearer abc123")])` (`src/holon_coherence/scrubbing.py`) returns
`{"b'authorization'": "b'Bearer abc123'"}`: the name is passed through `str()`, so it becomes the repr
`b'authorization'`, matches no secret name, and the value's repr is stored in clear. The function accepts a list of
pairs, and raw mitmproxy header fields are bytes pairs.

Bean `0831` adds the held-out benchmark task `defect_scrub_headers_bytes_authorization`; this bean is the fix. Fixing it
lowers the benchmark's open-task count, so check the floor (bean `0831`) and log new defects first if it would drop
below it.

- 2026-12-09T18:38:14Z: Covered by the 0834 intent todo/intent-0834-coh-scrub-fragment-form-bytes.json (scrub_headers
  decodes bytes names and values via a latin-1 _header_text helper). Prototype full suite green on 95b68f27. Coverage
  todo/intent-coverage-0835.json.

## Acceptance

- [x] `scrub_headers` given bytes pairs decodes the names and redacts `authorization`; a regression test covers it.
- [x] The matching held-out `defect_*` task passes, without editing the benchmark handler.
- [x] `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #167](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/167) and merged into `main`
(`62f9bd7`). Acceptance ticked against the PR's own evidence: `test_scrub_headers_decodes_bytes_pairs` in
`tests/test_scrubbing.py` covers bytes header pairs; held-out `scrub_headers_redacts_bytes_authorization` passes. Review
consensus approved, calibrated on the PR head, CI green on the final head.
