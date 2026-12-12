---
# holon-agentic-coder-ref-metadata-0762
title: "coherence wire-log secret redaction gaps"
status: completed
type: bug
priority: high
tags:
  - coherence
  - security
created_at: 2026-12-05T12:51:43Z
updated_at: 2026-12-07T00:11:59Z
---

## Notes

Confirmed on holon-coherence `main` 5b3e6ef by the bean 0745 flow (re-read on `origin/main` 5b3e6ef in a throwaway
worktree). All four gaps live in `src/holon_coherence/scrubbing.py`, so one flow fixes them together.

1. **(high, security) `x-api-key` key not redacted in payloads.** `scrub_payload` (scrubbing.py:114) only redacts keys
   matching `_SECRET_DICT_KEY_PATTERN` (scrubbing.py:75-77), which is anchored and has no `x-` prefix, so a body key
   `x-api-key` keeps its value. `scrub_headers` (scrubbing.py:89) redacts the same name through `_SECRET_HEADER_NAMES`
   (scrubbing.py:21-38, entry `x-api-key` at :26). Header and payload rules disagree.
2. **(high, security) `openai_api_key` key not redacted in payloads.** Same anchored pattern: `api[-_]?key` matches only
   the whole key, so a provider-prefixed key such as `openai_api_key` passes through `scrub_payload` unredacted.
3. **(high, security) `client_secret=` and `password=` query values kept by `scrub_string`.**
   `_URL_QUERY_SECRET_PATTERN` (scrubbing.py:40-42) lists only
   `key|api_key|apiKey|api-key|apikey|token|access_token|auth_token|secret`; `scrub_string` (scrubbing.py:80-86)
   therefore leaves `?client_secret=...` and `&password=...` values in URLs.
4. **(high, security) depth limit fails open.** `scrub_payload(data, max_depth=50)` returns `data` unchanged when
   `max_depth <= 0` (scrubbing.py:115-116), so any secret nested deeper than 50 levels reaches the wire log unredacted.
   It must fail closed: redact or drop the subtree beyond the limit.

- **Held-out benchmark open-defect tasks**: these defects are open-defect tasks in the coherence held-out benchmark
  added by the bean 0745 flow (holon-coherence PR #132). Fixing them raises coherence pass@1; once they are fixed the
  benchmark needs new real open defects (verified on main, never synthetic) so pass@1 stays below saturation (the bean
  0745/0715 rule). The fixing flow must update the matching benchmark task expectations in the same change.
- 2026-12-05T14:58:52Z: Audit 2026-12-05T14-54-27Z: the coherence held-out benchmark (#132) fails 5 of 35 tasks at
  50f52d0 (pass@1 0.857); 4 of them are this bean's redaction defects (scrub_payload_redacts_x_api_key,
  scrub_payload_redacts_openai_api_key, scrub_string_redacts_query_secrets, scrub_payload_redacts_past_depth_limit, as
  named in held_out_defect_handlers.py). Fixing them is the main lever for coherence Self-improvement 9.1 -> 9.5.
- 2026-12-06T21:13:54Z: Launched flow coh-wire-log-redaction-fixes (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T21:27:28Z: parked 2026-12-06: blocked by red Coherence main 12617509 (test_shallow_wrapper_ratchet.py after
  #141+#142 sweep, repair bean 0783); Stage 3 also hit touch_set_violation on tests/test_mitm_addon_wire_and_edge.py:72
  (TestScrubPayload.test_max_depth_guard asserts == deep) — add tests/test_mitm_addon_wire_and_edge.py to
  scope/constraints and resume/re-cut once Coherence main is green.
- 2026-12-06T23:27:30Z: Unparked after Coherence PR #144 restored MAIN GREEN (94e7b768); backed up failed v1
  (todo/stale-worktree-backups/coh-wire-log-redaction-fixes-20261206.bundle), logged CF-0147, and launched v2
  (coh-wire-log-redaction-v2) with tests/test_mitm_addon_wire_and_edge.py in scope.
- 2026-12-06T23:44:52Z: PR #146 (coh-wire-log-redaction-v2, head 5b26a4c4) verified READY: consensus APPROVED on
  c9259d88, Stage 5 calibrated (P-1796599897-ANA-G4N_calibration.md, EV pred 0.90 / actual 0.43, delta -0.47), 12/12 CI
  green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions; awaiting maintainer merge (combined check
  #143+#146 queued).

## Acceptance

- `scrub_payload` redacts the value under `x-api-key`, `openai_api_key` (and other provider-prefixed `*_api_key` /
  `*-api-key` keys), with one shared secret-name rule for headers and payload keys.
- `scrub_string` redacts `client_secret=` and `password=` query values (and `client-secret`, `passwd`).
- `scrub_payload` beyond its depth limit returns a redacted placeholder (or drops the subtree), never the raw data.
- Each gap has a regression test through `uv run pytest` that fails on 5b3e6ef and passes after the fix.
- The held-out benchmark tasks for these four defects are updated to pass, and new real open-defect tasks (or a recorded
  follow-up) keep coherence pass@1 below saturation.

## Resolution

Delivered via [PR #146](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/146) (`coh-wire-log-redaction-v2`,
head `5b26a4c4`), merged into `holon-coherence` `main` (`09c9ebed`):

- **Key Deliverables**: Fixed all four `src/holon_coherence/scrubbing.py` wire-log redaction gaps (`x-api-key`,
  provider-prefixed `*_api_key`/`*-api-key` payload keys, `client_secret=`/`password=` URL query values, and fail-closed
  `max_depth` redaction) alongside updated regression tests and the matching held-out benchmark expectations.
- **Verification & Readiness**: `pr_readiness.py 146 --repo Holon-Agentic-Coder/holon-coherence --record` reported
  `READY` (`gates: consensus=ok, calibration=ok, pipeline=ok`, `APPROVED` on `c9259d88`, Stage 5 `calibrate=success` at
  `plans/I-1796599753-coh-wire-log-redaction-v2/P-1796599897-ANA-G4N_calibration.md`, `12/12` CI checks `SUCCESS`);
  post-merge `main_ci_check.py` confirmed `MAIN GREEN` at `5cc09778`.
- **Holon Flow Traversal & Benchmark Follow-up**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration)
  completed; follow-up bean `0790`
  ([holon-agentic-coder-ref-metadata-0790](holon-agentic-coder-ref-metadata-0790--coherence-add-new-real-open-defect-tasks-to-held-o.md))
  logged to add new verified real open-defect tasks to the held-out benchmark per the bean 0745/0715 rule.
