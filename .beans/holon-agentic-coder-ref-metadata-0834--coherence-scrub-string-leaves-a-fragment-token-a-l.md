---
# holon-agentic-coder-ref-metadata-0834
title: "Coherence: scrub_string leaves a fragment token, a leading form password and an empty-user URL password"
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

Three shapes pass through `scrub_string` (`src/holon_coherence/scrubbing.py`) unchanged:
`https://h/cb#access_token=abc123&token_type=bearer` (OAuth implicit-flow fragment; `_URL_QUERY_SECRET_PATTERN` needs
`?` or `&` before the name), `password=hunter2&user=bob` (a form-encoded string whose first field is the secret;
`user=bob&password=hunter2` is redacted) and `https://:hunter2@host/path` (`_URL_USERINFO_PASSWORD_PATTERN` needs at
least one user-name character).

Bean `0831` adds the held-out benchmark tasks `defect_scrub_string_fragment_access_token`,
`defect_scrub_string_leading_form_password`, `defect_scrub_string_empty_user_url_password`; this bean is the fix. Fixing
it lowers the benchmark's open-task count, so check the floor (bean `0831`) and log new defects first if it would drop
below it.

- 2026-12-09T18:38:14Z: Intent drafted: todo/intent-0834-coh-scrub-fragment-form-bytes.json (slug
  coh-scrub-fragment-form-bytes; 2 files: src/holon_coherence/scrubbing.py, tests/test_scrubbing.py), covering this bean
  and 0835 together because both change scrubbing.py. Prototype on coherence origin/main 95b68f27 in a throwaway
  detached worktree: full uv run pytest 2662 passed, task lint and typecheck green; patch
  todo/prototype-coh-scrub-fragment-form-bytes.patch. Coverage todo/intent-coverage-0834.json. Held-out floor: launch
  together with 0876 (adds five open tasks) and do not merge before 0876, or the open-task count falls below the floor
  of 5.
- 2026-12-09T19:43:52Z: PR #167 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/167), head
  db78e7b4728eabb4e47f6bdfa5b594efe9294d0f, review consensus approved (3/3 reviewers, 0 open findings), calibrated
  (plans/I-1796841636-coh-scrub-fragment-form-bytes/P-1796841663-CLA-CO5.5_calibration.md on calibrated branch, included
  in PR), model claude-opus-5-5 on claude-agent, CI green on final head, MERGEABLE/CLEAN

## Acceptance

- [x] The three strings above come back without `abc123` or `hunter2`; regression tests cover each.
- [x] The matching held-out `defect_*` tasks pass, without editing the benchmark handlers.
- [x] `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #167](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/167) and merged into `main`
(`62f9bd7`). Acceptance ticked against the PR's own evidence: parametrized regression test over the three strings in
`tests/test_scrubbing.py`, the four held-out handlers `scrub_string_redacts_fragment_access_token`,
`..._leading_form_password`, `..._empty_user_url_password` and `scrub_headers_redacts_bytes_authorization` pass on the
PR head. Review consensus approved, calibrated on the PR head, CI green on the final head.
