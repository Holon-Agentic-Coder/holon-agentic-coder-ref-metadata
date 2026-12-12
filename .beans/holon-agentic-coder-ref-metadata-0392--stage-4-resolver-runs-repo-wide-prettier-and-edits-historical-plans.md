---
# holon-agentic-coder-ref-metadata-0392
title: "Stage 4 resolver runs repo-wide Prettier and mutates untouched historical plans/ files"
status: completed
type: bug
priority: high
tags:
  - review-loop
  - resolver
  - hygiene
  - prettier
  - holon-agentic-coder
created_at: 2026-11-24T07:20:00Z
updated_at: 2026-12-07T20:34:35Z
---

## Problem

During Stage 4 of PR #268 (`claude-code-mode-default-on`, 2026-11-24), the resolver polluted the PR diff with 36
unrelated historical files under `plans/` (34 historical `plans/*/*_calibration.md` reports plus 2 old plan files):

1. In iteration 2 (`1676ccbf`, `FIND-CI-002`), to fix a `hygiene` formatting finding, the resolver ran Prettier across
   the whole repository instead of scoping formatting to PR-changed files. Because the container Prettier version
   wrapped LaTeX math lines (`$cost\_error = ...$`) differently from GitHub Actions' Prettier version, 36 untouched
   historical files were modified.
2. In iteration 3 (`23d6f9c7`, `FIND-CI-003`), when CI `hygiene` flagged those newly reformatted historical files, the
   resolver inserted `<!-- prettier-ignore -->` above the math paragraphs across all 34 historical calibration reports
   instead of reverting untouched files back to `origin/main`.

A maintainer-instructed host-side cleanup (`ce56b34d`) was required to restore those 36 historical files before
re-running Stage 4 review.

## Goal

- The Stage 4 resolver (prompts and pre-push/post-turn guard) formats only files changed by the PR itself, never the
  entire repository.
- Any Stage 4 resolver commit touching historical `plans/` files outside the current intent's own `plans/<intent>/`
  directory is refused fail-closed (or reverted before commit/push).
- Container Prettier version matches CI (`hygiene` workflow) so formatting checks are deterministic across host,
  container, and CI.
- Add hermetic tests verifying out-of-scope historical `plans/` edits by a resolver are rejected.

## Acceptance

- `holon-config/prompts/review_loop.template.md` and `entrypoint/review_markdown_gate.py` restrict Stage 4 resolver
  markdown formatting strictly to files changed by the PR itself, never the entire repository.
- `entrypoint/review_markdown_gate.py` and `flow/review/resolver.py` refuse fail-closed (or revert prior to commit/push)
  any Stage 4 resolver edit touching historical `plans/` files outside the current intent's own `plans/<intent>/`
  directory.
- Hermetic tests in `tests/test_review_markdown_gate.py` and `tests/flow/review/test_resolver_historical_plans_guard.py`
  verify out-of-scope historical `plans/` edits by a resolver are rejected and `uv run pytest` plus `uv run task lint`
  pass with self-explaining code.

## Notes

- Container Prettier version parity with CI `hygiene` (original Goal item 3) was delivered by
  `Holon-Agentic-Coder/holon-agentic-coder#643` (`92c171aa0`).
- 2026-12-07T10:45:34Z: Added ## Acceptance (noting Prettier CI parity delivered by PR #643 / 92c171aa0) and launching
  flow hac-resolver-historical-plans-guard in subagent b13b2f55.
- 2026-12-07T11:11:51Z: Halted in Stage 2 (90s container stall kill) on truncated P-1796640912-ANA-G4N/_ (kept untouched
  as audit evidence); relaunching fresh v2 hac-resolver-hist-plans-v2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-07T11:53:34Z: Resumed hac-resolver-hist-plans-v2 (subagent b13b2f55-f676-4be0-b47f-b8dcedb43e18) from
  checkpoint after holon/* image rebuild to 9d933e61d.
- 2026-12-07T15:54:58Z: v2 halted in Stage 4 iter 1 on R2-F2 (draft PR #669, flow -> entrypoint import cycle /
  plan_paths.py omission, logged CF-0152). Launched v3 (--supersedes 669, 7-file scope incl. plan_paths.py +
  test_plan_paths.py) on e5ee26ef (subagent 9cacc806-940e-4be0-ae54-ec035b9ee94b).
- 2026-12-07T17:01:40Z: PR #674 (51c3bf34, superseding #669) APPROVED 3/3 iter 1, 18/18 CI green, calibrated EV
  71.705/74.02, certified in BATCH READY: #664 #668 #670 #671 #672 #673 #674 on e5ee26ef; awaiting human merge.

## Resolution

Delivered via [PR #674](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/674) and merged into `main`
(`e327d1b1`; draft `#669` closed as superseded, Prettier parity delivered earlier via
[PR #643](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/643) `92c171aa0`):

- **Key Architectural Deliverables**: Scoped Stage 4 resolver markdown formatting to PR-changed files in
  `holon-config/prompts/review_loop.template.md` and `entrypoint/review_markdown_gate.py`, and enforced fail-closed
  rejection of out-of-scope historical `plans/` edits outside `plans/<intent>/` via `plan_paths.py`,
  `entrypoint/review_markdown_gate.py`, and `flow/review/resolver.py`.
- **Verification & Tests**: Added hermetic tests in `tests/test_review_markdown_gate.py`, `tests/test_plan_paths.py`,
  and `tests/flow/review/test_resolver_historical_plans_guard.py`. `pr_readiness` (`--record`): `READY` on head
  `51c3bf34`, consensus `APPROVED` on `074d936c`, 18/18 CI `SUCCESS`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed; Stage 5
  calibration `success` (`plans/I-1796658968-hac-resolver-hist-plans-v3/P-1796658995-ANA-G4N_calibration.md`).
