---
# holon-agentic-coder-ref-metadata-0779
title: "Classify org/account-wide quota errors in review_failure and stop wrapper step-down on exhausted providers"
status: completed
type: bug
priority: high
tags:
  - flow
  - quotas
  - holon-agentic-coder
  - harness
created_at: 2026-12-06T13:47:44Z
updated_at: 2026-12-06T23:40:58Z
---

## Notes

Found by the 2026-12-06 session-start self-improvement audit.

### Evidence (2026-12-05T15:22Z–15:37Z flow logs)

- `apps/sandbox-executor/src/sandbox_executor/preflight_quota_scope.py` (`classify_quota_scope`, PR #475 / Bean `0659`)
  classifies `"org's monthly spend limit"`, `"organization spending limit"`, and `"credit balance is too low"` as
  `QuotaScope.PROVIDER`, because no other model on the same provider can succeed.
- However, `apps/sandbox-executor/src/sandbox_executor/review_failure.py:40` still defines
  `_ACCOUNT_WIDE_QUOTA_RE = re.compile(r"individual\s+quota\s+reached", re.IGNORECASE)` and does not call
  `classify_quota_scope`, so Stage 2/3/4 container failures hitting `"You've hit your org's monthly spend limit"` record
  `account_wide=False`.
- As a result, `quota_step_down.py` (`step_down_for_quota`) stepped down from `claude-opus-5-5` to `claude-sonnet-4-6`
  and `claude-haiku-4-5` inside Stage 3/4 containers on `todo/flow-coh-shallow-wrapper-ratchet.log` (`15:22:46Z`–
  `15:24:07Z`), `todo/flow-hac-claude-runner-token-usage.log` (`15:24:04Z`–`15:25:22Z`), and
  `todo/flow-hac-merged-pr-calib-follow-up.log` (`15:36:46Z`–`15:37:12Z`), wasting 1–2 extra container runs per flow
  that all failed immediately with the same org monthly spend limit.
- Additionally, `review_failure.py:42` (`_CLOCK_RE`) failed to parse `"resets Dec 7, 7pm (UTC)"`, logging
  `"no reset time was named"`.
- In the harness wrapper `.agents/skills/holon_flow/scripts/run_holon_flow.py:1010-1042`, after `claude-opus-5-5` exited
  on `"org's monthly spend limit"`, `resolve_next_model` still invoked `holon flow` for `claude-sonnet-4-6` and
  `claude-haiku-4-5` even when `preflight` immediately rejected them with `Provider cooldown active for 'claude'` (seen
  across `flow-hac-calibrate-plan-ev-v2.log`, `flow-hac-repairs-base-ci-gate.log`,
  `flow-hac-merged-pr-calib-follow-up.log`, and `flow-coh-exit-boundary-ret-typing-v2.log`).

### Proposed Change

1. **Target (`holon-agentic-coder`):** In `review_failure.py`, derive `ReviewerFailure.account_wide` using
   `classify_quota_scope(excerpt) is QuotaScope.PROVIDER` (in addition to `individual quota reached` or moving both into
   `preflight_quota_scope`), so `describe()` appends `: account-wide` (`ACCOUNT_WIDE_MARKER`) and
   `quota_step_down.step_down_for_quota()` returns `None` immediately on org/account-wide limits without launching
   lower-rung models.
2. **Harness (`.agents/skills/holon_flow/scripts/run_holon_flow.py`):** Detect provider-wide quota exhaustion
   (`org's monthly spend limit`, `organization spending limit`, `credit balance is too low`,
   `Provider cooldown active for`) and halt immediately instead of stepping down `FALLBACK_LADDER_CLAUDE` /
   `FALLBACK_LADDER_ANTIGRAVITY` to sibling models on the same exhausted provider.

### Expected Gain & Cost

- Eliminates 1–2 wasted container/preflight retries per halted flow across all 8 concurrent slots whenever an org-level
  spend limit or provider cooldown is hit (~2–10 min saved per flow, zero spurious cooldown probe traffic).
- Cost: small two-part change (`holon-agentic-coder` via `holon flow` + harness `run_holon_flow.py`) with hermetic unit
  tests in both repos.
- 2026-12-06T21:13:54Z: Launched HAC flow hac-org-quota-classification (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T22:05:47Z: PR #618 ready for maintainer merge: head f18bdb12, consensus APPROVED on c24bf8c6, Stage 5
  calibrated (P-1796592750-ANA-G4N_calibration.md, EV predicted 65.12, actual 69.91, delta +4.79), 18/18 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions. Note: harness run_holon_flow.py provider-cooldown stop
  remains tracked for harness completion after merge.
- 2026-12-06T23:13:56Z: HAC PR #618 merged into main at 903904a2 (2026-12-06T23:05:09Z); pr_readiness.py --record READY
  on head f18bdb12 (APPROVED on c24bf8c6, Stage 5 calibrated P-1796592750-ANA-G4N_calibration.md, 18/18 CI green,
  consensus=ok, calibration=ok, pipeline=ok). Remaining: harness .agents/skills/holon_flow/scripts/run_holon_flow.py
  provider-wide quota stop (without stepping down to sibling models on the same exhausted provider) and tests in tests/.

## Acceptance

- In `holon-agentic-coder`, `review_failure.classify_failure()` sets `account_wide=True` for
  `"You've hit your org's monthly spend limit"` (and other `QuotaScope.PROVIDER` messages from
  `preflight_quota_scope.classify_quota_scope`), and `quota_step_down.step_down_for_quota()` returns `None` without
  stepping down to `claude-sonnet-4-6` or `claude-haiku-4-5`.
- Hermetic tests in `apps/sandbox-executor/tests/` replay `"You've hit your org's monthly spend limit"` across Stage 3/4
  failure classification and `quota_step_down`, passing `uv run pytest` and `uv run task lint` with self-explaining
  code.
- In the harness `.agents/skills/holon_flow/scripts/run_holon_flow.py`, provider-wide quota errors
  (`org's monthly spend limit` / `Provider cooldown active for`) stop without invoking sibling models on the same
  exhausted provider, covered by tests in `tests/`.

## Resolution

Delivered across `holon-agentic-coder` and harness wrapper:

- **Target Engine** ([PR #618](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/618), merged `903904a2`):
  Added `is_account_wide_quota()` in `preflight_quota_scope.py` and wired `review_failure.py` / `quota_step_down.py` so
  provider/org-level quota errors (`QuotaScope.PROVIDER`) set `account_wide=True` and halt `step_down_for_quota()`
  without spurious lower-tier container retries (`APPROVED` on `c24bf8c6`, calibrated
  `P-1796592750-ANA-G4N_calibration.md`, `18/18` CI passed).
- **Harness Wrapper** (`.agents/skills/holon_flow/scripts/run_holon_flow.py` & `tests/test_flow_fallback.py`): Added
  `PROVIDER_WIDE_QUOTA_PATTERNS` + `is_provider_wide_quota_error()` so `run_flow()` stops immediately on provider-wide
  quota exhaustion (`org's monthly spend limit`, `organization spending limit`, `credit balance is too low`,
  `provider cooldown active for`, `account-wide`) instead of stepping down to sibling models on the exhausted provider;
  verified with `uv run pytest tests/test_flow_fallback.py` (`31 passed`).
