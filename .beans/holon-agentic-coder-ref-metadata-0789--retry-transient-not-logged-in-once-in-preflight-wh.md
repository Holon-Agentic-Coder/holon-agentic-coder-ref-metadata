---
# holon-agentic-coder-ref-metadata-0789
title: "Retry transient NOT_LOGGED_IN once in preflight when antigravity session directory exists"
status: completed
type: bug
priority: normal
tags:
  - flow
  - preflight
  - holon-agentic-coder
created_at: 2026-12-06T23:37:38Z
updated_at: 2026-12-07T01:20:11Z
---

## Notes

Found by the 2026-12-06T23:29:16Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-06T23-29-16Z.md`).

### Evidence

- In `todo/flow-hac-split-test-children.log` (`0787`), the `23:29:04Z` launch probed `antigravity-agent`
  (`gemini-4-neon`) via `holon/agent-antigravity` seconds after `0762 v2` (`23:28:58Z`) and `0743` (`23:28:58Z`) started
  containers against the same `~/.holon/sessions/antigravity` session mount.
- Attempt 1/3 logged
  `Pre-flight probe for antigravity-agent (gemini-4-neon) returned transient UNKNOWN on attempt 1/3; retrying in 2s.`,
  then attempt 2 returned `NOT_LOGGED_IN` (`Error: authentication required. Run 'agy' to log in, then retry.`) and
  aborted in `45.3 s` (`exit 1`) because `preflight.py` (`_is_retryable_unknown`) only retries
  `PreflightStatus.UNKNOWN`.
- Relaunching `2.8 min` later (`23:32:43Z`) with no manual `agy` login succeeded immediately.

### Proposed Change

1. In `apps/sandbox-executor/src/sandbox_executor/preflight.py`, when `get_agent_session_mounts(agent)` succeeded
   (session directory exists on host) and a container probe returns `PreflightStatus.NOT_LOGGED_IN` under concurrent
   launches or after `UNKNOWN`, allow one bounded retry after a short backoff before failing closed.
2. Keep missing-session / missing-credential host checks (`_missing_credential_output`,
   `MissingAntigravitySessionError`) failing immediately with zero retries.
3. Add hermetic unit tests in `apps/sandbox-executor/tests/test_preflight.py` covering transient `UNKNOWN` ->
   `NOT_LOGGED_IN` -> `OK` recovery when a session directory exists vs immediate fail-closed when credentials are
   genuinely missing.

### Expected Gain & Cost

- Eliminates spurious `45 s` preflight aborts and `~3 min` coordinator relaunch delays during concurrent
  `antigravity-agent` flow launches.
- Cost: small targeted change in `preflight.py` + unit tests via `holon flow`.
- 2026-12-07T00:21:52Z: Launched HAC flow hac-preflight-retry-not-logged (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main ef28e340; launch_readiness, intent-check, and intent_coverage green.

## Acceptance

- `apps/sandbox-executor/src/sandbox_executor/preflight.py` retries `PreflightStatus.NOT_LOGGED_IN` once after backoff
  during container probing when the host agent session directory exists, while still failing immediately without retries
  when host session/credentials are absent.
- Hermetic tests in `apps/sandbox-executor/tests/test_preflight.py` verify transient `NOT_LOGGED_IN` recovery and
  persistent `NOT_LOGGED_IN` fail-closed behavior via `uv run pytest`.
- Code in `holon-agentic-coder` remains self-explaining (no docstrings or explanatory comments except `# why:`
  comments).

## Resolution

Delivered via [PR #628](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/628) and merged into `main`
(`bfcb8ee9`, `hac-preflight-retry-not-logged`):

- **Key Architectural Deliverables**:
  - Added `_MAX_NOT_LOGGED_IN_RETRIES = 1` and `_should_retry_probe` in
    `apps/sandbox-executor/src/sandbox_executor/preflight.py`, updating `_run_probe_with_retries` to retry
    `PreflightStatus.NOT_LOGGED_IN` at most once after backoff when container probing follows successful host
    session/credential checks (`mounts.get_agent_session_mounts` and `_missing_credential_output`), while still failing
    closed immediately with zero retries when host session or credentials are absent.
- **Verification & Tests**:
  - Updated `apps/sandbox-executor/tests/test_preflight.py` and `apps/sandbox-executor/tests/test_preflight_retries.py`
    to cover transient `UNKNOWN -> NOT_LOGGED_IN -> OK` and `NOT_LOGGED_IN -> OK` recovery, bounded fail-closed behavior
    after 1 retry on persistent `NOT_LOGGED_IN`, and zero-sleep immediate failure on missing host session/credentials
    (`301 passed, 0 failed`; preflight + exit-error suite `374 passed, 0 failed`).
  - Full `uv run task test` (`13481 passed, 8 skipped, 0 failed`), `uv run task lint`, and
    `scripts/check_module_budgets.py` (`preflight.py` 508 <= 548 lines) passed.
- **Readiness (`pr_readiness.py 628 --record`) & Holon Flow Traversal**:
  - `READY`: head `84f3cb14c02dd42c2d180daa91b6c674302888e5`, consensus `APPROVED` on `606e0c2e`, `18/18` CI checks
    `SUCCESS`, Stage 5 calibration `calibrate=success`
    (`plans/I-1796602931-hac-preflight-retry-not-logged/P-1796602957-ANA-G4N_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed cleanly.
