---
# holon-agentic-coder-ref-metadata-0822
title: "Coherence: scrub_payload and scrub_string leave four more secret shapes unredacted"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-08T10:27:38Z
updated_at: 2026-12-08T11:22:11Z
---

## Notes

Found while auditing coherence `origin/main` `d64ba57` for bean `0790` (real open defects for the held-out benchmark).
Each reproduces on `d64ba57` with a one-line probe (`src/holon_coherence/scrubbing.py`):

- `scrub_payload({"aws_secret_access_key": "abc123"})` returns the value unchanged: `_SECRET_DICT_KEY_PATTERN` has no
  entry for it and `_AWS_SECRET_ACCESS_KEY_PATTERN` only matches `key=value` text, not a bare dict value.
- `scrub_payload({"github_token": "abc123"})` returns the value unchanged, while `scrub_headers` redacts the same key
  through its `"token" in key` rule (also `bearer_token`, `oauth_token`, `db_password`).
- `scrub_string("https://h/cb?refresh_token=abc123&id_token=zzz999")` is returned unchanged: `_URL_QUERY_SECRET_PATTERN`
  lists `token`, `access_token` and `auth_token` only.
- `scrub_string("https://user:hunter2@host/path")` is returned unchanged: URL userinfo passwords are never scrubbed.

Wire logs and cache scrubbing use these functions, so each shape can reach disk in clear text. Bean `0790` adds one
held-out benchmark task per shape; this bean is the fix.

- 2026-12-08T10:52:58Z: Readiness on coherence origin/main df6a9c7 (PR #154 merged, so the four held-out defect tasks
  are on main and score 35/41): all four probes still return the secret unchanged; no open coherence PR;
  launch_readiness exit 0; intent-check Missing none (proposed companions proxy/scrubbing.py,
  tests/proxy/test_scrubbing.py, tests/test_mitm_addon_wire_and_edge.py left out: a throwaway prototype touching only
  scrubbing.py passed the full suite 2550, lint, typecheck and lifted the benchmark to 39/41; **all** unchanged so the
  proxy shim needs no edit). No budget or ratchet file needed (scrubbing.py 138/200). Launched as flow
  coh-scrub-four-secret-shapes (antigravity-agent, gemini-4-neon), scope src/holon_coherence/scrubbing.py +
  tests/test_scrubbing.py.
- 2026-12-08T11:11:24Z: Flow coh-scrub-four-secret-shapes completed all 5 stages in one pass (14.4 min,
  antigravity-agent gemini-4-neon): coherence PR #155 head 5c42dc0, Stage 4 consensus APPROVED 3/3 at iteration 1 (0
  critical, 0 important, 0 nit), calibration
  plans/I-1796727403-coh-scrub-four-secret-shapes/P-1796727431-ANA-G4N_calibration.md in the PR diff (EV predicted
  11.44, actual 12.62), CI all green, MERGEABLE/CLEAN. Own diff is src/holon_coherence/scrubbing.py (+5/-2) and
  tests/test_scrubbing.py (+87); no docstrings or non-why comments. Awaiting maintainer merge; bean stays in-progress
  until post-pr-merge.

## Acceptance

- The four probes above return redacted values; regression tests cover each.
- The matching held-out `defect_*` tasks pass, without editing the benchmark handlers.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #155](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/155) and merged into `main`
(`0f9b3b33`, merged 2026-12-08T11:12:56Z by the maintainer):

- **Key Architectural Deliverables**: `src/holon_coherence/scrubbing.py` (+5/-2) now redacts the four shapes named
  above: `aws_secret_access_key` as a dict key, dict keys carrying `token`/`password` (such as `github_token`),
  `refresh_token`/`id_token` URL query parameters and URL userinfo passwords.
- **Verification & Tests**: `tests/test_scrubbing.py` (+87) adds a regression test per shape. `pr_readiness.py --record`
  on head `5c42dc04`: READY (consensus ok, calibration ok, pipeline ok), all 12 merge-time checks `SUCCESS`.
  Push-to-main CI on the merged head: `MAIN GREEN` `0f9b3b33` (`main_ci_check.py`).
- **Holon Flow Traversal**: flow `coh-scrub-four-secret-shapes` completed all 5 stages in one pass (Intent -> Plan ->
  Execute -> Review Loop 3/3 APPROVED at iteration 1 -> Calibration
  `plans/I-1796727403-coh-scrub-four-secret-shapes/P-1796727431-ANA-G4N_calibration.md`).
- **Post-merge**: coherence `main` fast-forwarded to `0f9b3b33`, `holon-coherence:latest` rebuilt and the CLI
  reinstalled, the flow's worktree and its `I-1796727403-coh-scrub-four-secret-shapes/` branches pruned locally and on
  origin (`PRUNED CLEAN`).
