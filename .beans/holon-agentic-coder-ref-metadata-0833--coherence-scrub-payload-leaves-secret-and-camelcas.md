---
# holon-agentic-coder-ref-metadata-0833
title: "Coherence: scrub_payload leaves *_secret and camelCase token dict keys unredacted"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - security
created_at: 2026-12-08T12:43:16Z
updated_at: 2026-12-09T03:27:03Z
---

## Notes

Found while probing coherence `origin/main` `3d05016` (throwaway detached worktree) for bean `0831` (floor of
open-defect tasks in the held-out benchmark). Reproduced with a one-line probe:

`scrub_payload({"webhook_secret": "abc123"})` and `scrub_payload({"githubToken": "abc123"})`
(`src/holon_coherence/scrubbing.py`) return the value unchanged: `_SECRET_DICT_KEY_PATTERN` has `[a-z0-9_-]+[-_]token`
and `[a-z0-9_-]+[-_]password` but no `*_secret` form, and it needs a separator before `token`, so a camelCase key
lowercased to `githubtoken` does not match. `scrub_headers` redacts both keys through its
`"token" in key or "secret" in key` rule (`dbPassword` is left by both).

Bean `0831` adds the held-out benchmark tasks `defect_scrub_payload_webhook_secret`,
`defect_scrub_payload_camel_case_token`; this bean is the fix. Fixing it lowers the benchmark's open-task count, so
check the floor (bean `0831`) and log new defects first if it would drop below it.

- 2026-12-08T13:53:54Z: Readiness: defect reproduced in a throwaway detached worktree of coherence origin/main c58132c
  (both probes return abc123; benchmark total 49, passed 41, open_tasks 8). Prototype (scrubbing.py only, +2 lines,
  discarded): benchmark 49/43/open 6, uv run pytest 2595 passed, task lint and typecheck pass. Scope
  src/holon_coherence/scrubbing.py + tests/test_scrubbing.py, file-disjoint from bean 0837 (host_addresses.py,
  test_host_addresses.py); neither is a ratchet path; whole_tree_ratchets.json on origin/main has list-valued scan_roots
  and ratchet_paths. launch_readiness exit 0, no open coherence PRs. Launching flow coh-scrub-secret-camel-keys on
  claude-agent/claude-fable-5-2 (maintainer runner switch 2026-12-08), HOLON_TURN_STALL_SECONDS=600. Open-task count
  after the fix: 6 (floor 5).
- 2026-12-08T14:22:10Z: Flow coh-scrub-secret-camel-keys completed all 5 stages in 24.2 min on
  claude-agent/claude-fable-5-2 with no halt or park (Stage 3 admitted alongside the bean 0837 flow; no stall-budget
  review error): coherence PR #161 (head 714a52c3), consensus APPROVED 3/3 at iteration 1 (0 findings), calibration
  plans/I-1796738251-coh-scrub-secret-camel-keys/P-1796738279-CLA-CF5.2_calibration.md in the PR diff (EV predicted
  10.37, actual 10.93), CI 12/12 green, MERGEABLE/CLEAN. Code diff: scrubbing.py +6/-3 (144 lines),
  tests/test_scrubbing.py +44; scanned: one '# why:' comment, no docstrings. Expected benchmark on merge: 49 total, 43
  passed, open_tasks 6 (5 once the 0837 fix also merges; floor 5 holds). Awaiting maintainer merge.
- 2026-12-09T03:27:03Z: Post-merge: PR #161 merged into holon-coherence main at 6d8c6a8 (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- `scrub_payload` redacts `webhook_secret` and `githubToken` values; regression tests cover each.
- The matching held-out `defect_*` tasks pass, without editing the benchmark handlers.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.
- Expected benchmark movement on coherence `origin/main` `c58132c`: `python -m holon_coherence.benchmark` goes from
  total 49, passed 41, open_tasks 8 to total 49, passed 43, open_tasks 6; the open-task floor of 5 holds.

## Resolution

Delivered via [PR #161](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/161) and merged into `main`
(`6d8c6a8`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: `scrub_payload` redacts `*_secret` dict keys and camelCase token keys
  (`webhook_secret`, `githubToken`) through an extended `_SECRET_DICT_KEY_PATTERN` (`scrubbing.py`,
  `tests/test_scrubbing.py`).
- **Verification & Tests**: head `714a52c3` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-scrub-secret-camel-keys` on claude-agent/claude-fable-5-2.
