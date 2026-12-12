---
# holon-agentic-coder-ref-metadata-0662
title: "HAC: SHA-pin all 34 GitHub Actions uses references across .github/workflows"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - security
  - ci
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-03T02:47:48Z
---

## Problem

`holon-agentic-coder` workflows still reference third-party GitHub Actions by floating major version tags rather than
immutable 40-character commit SHAs, leaving CI builds exposed to mutable tag supply-chain drift (Aspect 9).

## Evidence

- `ecosystem-audit` at `c176d4a3a` (`2026-12-02T23:12:44Z`) detected `34` unpinned GitHub Actions `uses:` references
  across `13` workflow files in `.github/workflows/`.

## Proposed Change

1. Resolve and pin every third-party `uses:` reference in `.github/workflows/*.yml` to its 40-character commit SHA with
   the matching version tag comment (e.g. `# v4`).
2. Add a hygiene check/test that rejects any newly introduced unpinned third-party GitHub Action `uses:` reference.

## Acceptance Criteria

- Every third-party uses entry in .github/workflows/*.yml is pinned to a 40-char commit SHA with a version comment.
- A hygiene test fails on any newly added unpinned third-party Action ref.
- `uv run pytest` passes.

## Notes

- Launched `holon flow` with `todo/intent-0662-hac-sha-pin-github-actions.json` (`claude-agent` / `claude-opus-5-5`)
  targeting `apps/holon-agentic-coder/flow-hac-sha-pin-github-actions` across all `36` third-party `uses:` references in
  `13` `.github/workflows/*.yml` files (disjoint backfill for `HAC PR #478`).

## Resolution

- Merged
  [Holon-Agentic-Coder/holon-agentic-coder#487](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/487)
  (`6a5c4531fda3a44606ed9c8a2cf151b824ad58f3`, `2026-12-03T02:40:35Z`; `pr_readiness.py 487 --record` = `READY`,
  consensus `APPROVED` on `5c12e571`, `18/18` checks `SUCCESS`, calibrated at
  `plans/I-1796260102-hac-sha-pin-github-actions/P-1796260359-CLA-CO5.5_calibration.md`).
- Pinned all 36 third-party GitHub Actions `uses:` references across `.github/workflows/*.yml` to verified 40-char
  commit SHAs and added `apps/sandbox-executor/tests/test_workflow_action_pins.py`; pruned worktree
  `flow-hac-sha-pin-github-actions`.
