---
# holon-agentic-coder-ref-metadata-0759
title: "Measure test flakiness rate and patch-to-verdict latency so Verification can reach 9.5 in both repos"
status: todo
type: task
priority: normal
tags:
  - audit
  - verification
  - holon-agentic-coder
  - holon-coherence
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-05T12:39:28Z
---

## Notes

Self-improvement audit 2026-12-05T12:35:30Z (fifth merge).

- **Evidence:** both scorecards keep Aspect 7 (Verification) below 9.5 (HAC 9.4, coherence 9.3) because "test flakiness
  rate" and "patch-to-verdict latency" are `NOT_MEASURED` in every audit since 2026-12-03. Flakes are real and costly:
  HAC `Test - Stress` failed on `268a5962e` (run 47517285112, canary pollution, fixed by #598) and 0704 / 0667 / 0676
  were each a flake found by hand. Neither repo records reruns that flip a verdict.
- **Proposed change:** `ecosystem_audit.py` reads the last N `main` and PR workflow runs per repo through `gh api` and
  reports (1) flake rate = jobs that failed and then passed on the same head SHA without a new commit, per job, and (2)
  patch-to-verdict latency = median time from a PR head push to the last required check finishing. Both go in the JSON
  snapshot and the per-audit table.
- **Gain:** turns two `NOT_MEASURED` signals into numbers, so Verification can be scored against evidence and flaky jobs
  get beans from data. **Cost:** one audit-script module plus tests with recorded `gh` fixtures.

## Acceptance

- `ecosystem_audit.py --json` reports `flake_rate` (per job and overall) and `patch_to_verdict_seconds_median` for each
  repo, or `NOT_MEASURED` with a reason when `gh` is unavailable.
- The Markdown report shows both in the Verification row and in the per-audit history table.
- Tests use recorded run fixtures (no network) and cover a same-SHA fail-then-pass rerun.

## Resolution
