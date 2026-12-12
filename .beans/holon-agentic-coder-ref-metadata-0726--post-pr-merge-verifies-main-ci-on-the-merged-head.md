---
# holon-agentic-coder-ref-metadata-0726
title: "post-pr-merge verifies main CI on the merged head and logs a fix bean at once when main is red"
status: completed
type: feature
priority: high
tags:
  - harness
  - post-merge
  - pipeline
created_at: 2026-12-05T09:58:57Z
updated_at: 2026-12-05T10:15:06Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (harness).

### Evidence

- After the 2026-12-05 merge sweep, coherence `main` went red on `5f19bae` and `ad42272` (bean 0724). The
  `post-pr-merge` skill (`.agents/skills/post_pr_merge/SKILL.md`) has no step that reads the CI result on the merged
  head of `main`, so the break was found by the audit, not by the post-merge run that processed the same PRs.
- Concurrent flows branch from `origin/main`; while `main` is red every new flow inherits the failure and its Stage 3
  pre-push and Stage 4 CI fail on a defect it did not make.

### Proposed change

- `post-pr-merge` waits for the push-to-main workflows on the merged head (bounded, about 10 min); when a required job
  fails it names the failing test, compares with the parent commit to find the PR that introduced it, logs a critical
  bean at once, and tells the coordinator to hold new launches on that repository until it is fixed.
- When several PRs merge in one sweep, check only the last merged head and bisect over the sweep on failure.

### Expected gain and cost

- Gain: a red `main` is detected minutes after the merge instead of at the next audit; no flow launches on a red base.
- Cost: one bounded wait per post-merge run, inside the post-merge subagent.

## Resolution

- New `.agents/scripts/main_ci_check.py --repo <owner>/<repo> --pr <N> [--pr <M> ...]`: waits (bounded, default 900 s
  per commit) for the check runs on the last merged commit of the sweep. Green: exit 0. Red: compares the sweep's base
  and each merge commit in merge order, names the first red PR (or `origin/main was already red`), logs one critical bug
  bean through `new_bean.py` with the failing jobs and breaking commit (re-runs reuse the open bean), prints
  `HOLD LAUNCHES: <repo>`, exit 1. Still pending at the deadline: exit 2, never reported green.
- `post-pr-merge` skill gains Step 1b running it on every sweep; Step 6 does not backfill on a held repository.
- Registry entry `post-merge-main-ci-verified` in `.agents/invariants.yml`; `tests/test_main_ci_check.py` (7 tests,
  failing before, passing after).
- Read-only check against the real 2026-12-05 coherence sweep (#111, #115, #116) names PR #115 as the first red merge
  (failing `unit (ubuntu-latest)`, `unit (macos-latest)`), matching bean 0724.
