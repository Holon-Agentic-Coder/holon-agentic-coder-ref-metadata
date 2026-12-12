---
# holon-agentic-coder-ref-metadata-0808
title: "flow_base_ci still hardcodes 600s pending timeout after 0803 closed without harness half"
status: completed
type: bug
priority: high
tags:
  - harness
  - preflight
  - ci
created_at: 2026-12-07T16:04:33Z
updated_at: 2026-12-07T16:25:38Z
---

## Notes

Found by the 2026-12-07T15:57:19Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T15-57-19Z.md`). Follow-up for the unshipped harness half of closed bean `0803`
(`PR #665`).

### Evidence

- Bean `0803` Acceptance explicitly required **both** `apps/sandbox-executor/src/sandbox_executor/base_ci_gate.py` (HAC)
  **and** `.agents/skills/holon_flow/scripts/flow_base_ci.py` + `tests/test_flow_base_ci.py` (harness) to stop aborting
  at `600 s` on `pending` (`0` failures) during `macos-latest` CI backlog.
- `HAC PR #665` merged at `13:28:11Z` (updating `base_ci_gate.py` to `BASE_CI_WAIT_SECONDS = 1200` + starting-base
  grace), and `0803` was marked `completed` at `15:50:03Z` **without updating the harness**.
- `.agents/skills/holon_flow/scripts/flow_base_ci.py:20` still hardcodes `DEFAULT_TIMEOUT_SECONDS = 600`. After
  `PR #665` merged, `flow_base_ci.py` aborted `0713s11` (`PR #673`) twice (`615.1 s` at `14:32:26Z` and `617.6 s` at
  `15:04:55Z`) and `0802` (`PR #664`) once (`616.3 s` at `15:16Z`) solely on `pending` `e5ee26ef`.

### Proposed Change

1. Update `.agents/skills/holon_flow/scripts/flow_base_ci.py` so `DEFAULT_TIMEOUT_SECONDS` matches `1200` (honouring
   `HOLON_BASE_CI_PENDING_SECONDS`), and on resume (when a flow already has an active PR or checkpointed plan/execution
   off a green ancestor `starting_base`) allow `pending` `origin/main` (`0` failed checks) to proceed with the resume
   (matching `base_ci_gate.py`'s starting-base grace).
2. Add hermetic tests in `tests/test_flow_base_ci.py` covering `1200 s` / `HOLON_BASE_CI_PENDING_SECONDS` and resume
   starting-base grace while still failing closed on any `RED` base failure.

### Expected Gain & Cost

- Eliminates `~10 min` `preflight:base-ci` timeout aborts on flow resumes during `macos-latest` backlogs (`0713s11`,
  `0802`).
- Cost: small bounded update to `.agents/skills/holon_flow/scripts/flow_base_ci.py` and `tests/test_flow_base_ci.py`.

## Acceptance

- `.agents/skills/holon_flow/scripts/flow_base_ci.py` uses a `1200 s` default pending budget (configurable via
  `HOLON_BASE_CI_PENDING_SECONDS`) and allows checkpoint resumes whose starting base commit is green to proceed when
  `origin/main` is `PENDING` with `0` failing checks (failing closed on `RED`).
- `uv run pytest tests/test_flow_base_ci.py` passes with hermetic regression tests.

## Resolution

- Updated [.agents/skills/holon_flow/scripts/flow_base_ci.py](.agents/skills/holon_flow/scripts/flow_base_ci.py) and
  [.agents/skills/holon_flow/scripts/run_holon_flow.py](.agents/skills/holon_flow/scripts/run_holon_flow.py) to raise
  `DEFAULT_TIMEOUT_SECONDS = 1200`, honour `HOLON_BASE_CI_PENDING_SECONDS` via `pending_timeout_seconds()`, and apply
  starting-base grace (`starting_base_sha_for_worktree`) on checkpoint resumes when `origin/main` is `PENDING` with `0`
  failures while remaining fail-closed on `RED` or unknown CI.
- Added hermetic tests in [tests/test_flow_base_ci.py](tests/test_flow_base_ci.py) verifying the `1200 s` default
  budget, `HOLON_BASE_CI_PENDING_SECONDS` overrides, and pending-vs-red resume behavior; `uv run pytest` and
  `uvx ruff check` pass.
