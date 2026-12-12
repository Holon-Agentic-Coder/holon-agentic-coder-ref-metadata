---
# holon-agentic-coder-ref-metadata-0866
title: "main accepts a squash merge while a PR check is still running: no required status checks on HAC or Coherence"
status: completed
type: bug
priority: high
tags:
  - harness
  - merge
  - guardrail
created_at: 2026-12-09T12:46:00Z
updated_at: 2026-12-09T20:55:58Z
---

## Notes

Found by the 2026-12-09T12:42:32Z self-improvement audit (`docs/ecosystem-audit-report-2026-12-09T12-42-32Z.md`).

### Evidence

- HAC PR `#707` was squash-merged at `12:25:39Z` with head `87e7e8c8a`. Its check `unit (macos-latest, shard 1 of 2)` on
  that head was still running and completed at `12:26:09Z` (success). The flow's Stage 5 was still waiting on that CI
  and logged `final head CI: success` at `12:26:22Z`; the bean commit saying the PR was ready landed at `12:27:04Z`. The
  merge came before both.
- `gh api repos/Holon-Agentic-Coder/holon-agentic-coder/rules/branches/main` lists `deletion`,
  `required_linear_history`, `copilot_code_review`, `pull_request` (`required_approving_review_count: 0`),
  `non_fast_forward`, `merge_queue` and `code_quality`. There is no `required_status_checks` rule, and classic branch
  protection returns `404 Branch not protected`. Coherence is the same (no `required_status_checks`).
- So nothing on GitHub stops a merge while a PR check is pending or red. The only gate is the maintainer reading the PR,
  and for this five-PR sweep no batch-ready row was recorded either (beans `0838`, `0864`).
- The check passed, so `main` stayed green (`fb5e8073b`: all `7` workflows success). This time it was luck.

### Proposed change

1. The maintainer adds a `required_status_checks` rule to the `main` ruleset of both repositories. It lists the jobs
   that always report: the aggregate gate jobs, `hygiene`, `unit (ubuntu-latest)`, `integration`, and the `macOS gate`
   that decides whether the macOS shards run. Jobs that a path filter skips must report success when skipped, so
   doc-only PRs are not blocked.
2. A harness check (`.agents/scripts/`, run in CI and at session start) reads both rulesets through `gh api` and fails
   when `required_status_checks` is missing or empty. Register it in `.agents/invariants.yml`.

### Expected gain and cost

- Gain: a PR whose check is still running or red cannot reach `main`, whoever merges it. Cost: one ruleset change by the
  maintainer, plus a short check script and its test.
- 2026-12-09T14:07:07Z: Did not create the ruleset. Every merge in both repos goes through the merge queue (last 10
  merged PRs each: added_to_merge_queue), and no workflow on origin/main of either repo triggers on merge_group (0
  merge_group runs ever). A required check would never report on the queue commit and every entry would fail after the
  60 min check timeout. Nothing on GitHub was changed. Split the prerequisite into flow beans 0869 (HAC) and 0870
  (Coherence); they list the check names to require once merge_group runs. Added
  .agents/scripts/check_required_checks.py (reads repos/<repo>/rules/branches/main, fails closed when no active
  required_status_checks rule has a check; live run: MISSING for both), tests/test_check_required_checks.py, invariant
  main-requires-status-checks (partial; 0866, 0869, 0870) and post-pr-merge Step 1c (report, no halt).
- 2026-12-09T14:42:31Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): second merge
  ahead of the flow: #713 was added to the merge queue at 14:01:47Z and merged at 14:01:56Z (9 s; the queue waits on no
  check) while Stage 5 was still waiting on final-head CI for f92b459 (green at 14:03:17Z). All five window PRs went
  through the queue in 9-18 s. Flow side tracked in new bean 0871 (draft until Stage 5 ends).
- 2026-12-09T20:55:58Z: Main required status checks live. Rulesets: HAC 29140381, COH 29140384 (new,
  required_status_checks only, strict off, ~DEFAULT_BRANCH; existing rulesets untouched). HAC: hygiene (ubuntu-latest),
  unit (ubuntu-latest), unit (macos-latest, shard 1 of 2), unit (macos-latest, shard 2 of 2), integration
  (ubuntu-latest), build (ubuntu-latest), build (macos-latest), build, macOS gate, Workspace survival (ubuntu-latest),
  ledger-invariants, scan, self-doc-behavior, commit-trailers. COH: hygiene (ubuntu-latest), unit (ubuntu-latest), unit
  (macos-latest), make (ubuntu-latest), make (macos-latest), integration (ubuntu-latest), docker-build, macOS gate,
  ledger-invariants, no-harness-references, commit-trailers. Left out: CodeQL, Analyze (python/actions) (default code
  scanning, no merge_group run); build-images, ci-durations, promote-ledger (dispatch/schedule only).
  check_required_checks.py passes for both.

## Acceptance

- [x] Both `main` rulesets have a `required_status_checks` rule whose contexts cover every PR workflow, and a doc-only
      PR is not blocked.
- [x] A harness check fails when the rule is missing, and it has an entry in `.agents/invariants.yml`.
- [x] Tests cover the check under `uv run pytest`.

## Resolution

New required_status_checks rulesets: HAC 29140381, Coherence 29140384; check lists in the notes.
