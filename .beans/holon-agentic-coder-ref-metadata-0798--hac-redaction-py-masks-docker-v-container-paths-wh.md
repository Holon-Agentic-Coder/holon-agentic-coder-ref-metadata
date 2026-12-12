---
# holon-agentic-coder-ref-metadata-0798
title:
  "HAC: redaction.py masks Docker -v container paths when temp dir suffix ends in secret keyword
  (test_pi_runner_with_local_llm flake)"
status: completed
type: bug
priority: high
tags:
  - hac
  - redaction
  - flakiness
created_at: 2026-12-07T07:27:50Z
updated_at: 2026-12-07T10:49:43Z
---

## Notes

Found by the 2026-12-07T07:21:49Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T07-21-49Z.md`).

### Evidence

- On `PR #636` (`0dd7030c`, `2026-12-07T02:58:37Z`, run `47739140537`), `unit (ubuntu-latest)` failed (`1` of `150`
  window runs) on `apps/sandbox-executor/tests/test_container_launch_characterisation.py::test_pi_runner_with_local_llm`
  while `51096704` passed unchanged: `-v <TMP>/home/.holon/tmp/holon-pi-agent-<ID>:/home/holon/.holon-pi-agent:rw` was
  redacted to `-v <TMP>/home/.holon/tmp/holon-pi-agent-<ID>:*******`.
- In `apps/sandbox-executor/src/sandbox_executor/redaction.py:249`,
  `r"\b[a-zA-Z0-9_-]*(?:token|...|pwd|...|auth|...|_pat|-pat|...)\b"` treats a hyphenated directory name such as
  `holon-pi-agent-<ID>` as a single word (`-` is inside the class). Whenever
  `tempfile.mkdtemp(prefix="holon-pi-agent-")` produces a random `<ID>` ending in `pwd`, `auth`, `key`, `token`, `_pat`,
  etc., `redact_text()` treats `<dir>:/home/holon/.holon-pi-agent:rw` as `<secret_key>:<secret_value>` and masks the
  container mount target.

### Proposed Change

1. Update `apps/sandbox-executor/src/sandbox_executor/redaction.py` so filesystem paths (such as a preceding `/` or a
   bind-mount `:<container_path>` target beginning with `/`) are not matched as bare `<secret_key>:<value>` pairs, while
   preserving secret masking for actual `key: value` / `KEY=value` / URL userinfo patterns.
2. Add deterministic regression tests in `apps/sandbox-executor/tests/test_url_credential_redaction.py` (or
   `test_env_files_and_redaction.py`) covering `-v /tmp/holon-pi-agent-abc12pwd:/home/holon/.holon-pi-agent:rw`.

### Expected Gain & Cost

- Eliminates a rare `~1/50k` CI unit-test flake and prevents mangling real Docker `-v` mount logs.
- Cost: small regex/boundary refinement and hermetic unit test.
- 2026-12-07T09:03:48Z: Launched holon flow (todo/intent-0798-hac-redaction-docker-mount-path.json) under gemini-4-neon
  to replace the full-container-path redaction rule for -v mounts with the host-side source path.
- 2026-12-07T10:30:55Z: PR #652 (hac-redaction-docker-mount-path) completed all 5 stages (APPROVED 3/3 on c8ace989,
  18/18 CI green, calibrated EV 55.68/51.83 delta -3.85, pr_readiness READY).

## Acceptance

- `redact_text` in `apps/sandbox-executor/src/sandbox_executor/redaction.py` leaves `-v` bind-mount specs like
  `/tmp/holon-pi-agent-abc12pwd:/home/holon/.holon-pi-agent:rw` (and similar paths ending in `pwd`, `auth`, `key`,
  `token`, `_pat`) unredacted while preserving all existing credential redaction tests.
- Regression unit test covers a path suffix ending in secret keywords (`pwd`, `auth`, `_pat`); `uv run pytest` and
  `uv run task lint` pass.

## Resolution

Delivered via [PR #652](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/652) and merged into `main`
(`cac3c0597e882b60a78098bd0d8e47efbdd83ad2`, head `26219bfe66c58360159f2304fe66493ca825d9c3`):

- **Key Architectural Deliverables**: Updated `apps/sandbox-executor/src/sandbox_executor/redaction.py` so Docker `-v`
  bind-mount container paths are not masked when a temp directory suffix ends in a secret keyword.
- **Verification & Tests**: Added deterministic regression tests in `apps/sandbox-executor/tests/test_redaction.py`;
  `18/18` PR CI checks `SUCCESS` and `MAIN GREEN` on `76dcaa48`.
- **Holon Flow Traversal**: All 5 stages completed (`APPROVED` on `c8ace989`; Stage 5 calibration
  `plans/I-1796634317-hac-redaction-docker-mount-path/P-1796634352-ANA-G4N_calibration.md`, calibrated EV
  `55.68 / 51.83`, delta `-3.85`).
