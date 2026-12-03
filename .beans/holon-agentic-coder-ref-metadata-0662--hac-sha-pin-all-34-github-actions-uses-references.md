---
# holon-agentic-coder-ref-metadata-0662
title: "HAC: SHA-pin all 34 GitHub Actions uses references across .github/workflows"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - security
  - ci
created_at: 2026-12-02T23:18:00Z
updated_at: 2026-12-03T01:05:40Z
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

- Every third-party `uses:` entry in `.github/workflows/*.yml` is pinned to a 40-char commit SHA with a version comment.
- A hygiene test fails on any newly added unpinned third-party Action ref.
- `uv run pytest` passes.

## Notes

- Launched `holon flow` with `todo/intent-0662-hac-sha-pin-github-actions.json` (`claude-agent` / `claude-opus-5-5`)
  targeting `apps/holon-agentic-coder/flow-hac-sha-pin-github-actions` across all `36` third-party `uses:` references in
  `13` `.github/workflows/*.yml` files (disjoint backfill for `HAC PR #478`).

## Resolution
