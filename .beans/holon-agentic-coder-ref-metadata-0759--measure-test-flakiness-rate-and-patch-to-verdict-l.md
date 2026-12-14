---
# holon-agentic-coder-ref-metadata-0759
title: "Measure test flakiness rate and patch-to-verdict latency so Verification can reach 9.5 in both repos"
status: completed
type: task
priority: normal
tags:
  - audit
  - verification
  - holon-agentic-coder
  - holon-coherence
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-13T14:30:25Z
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
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): PR #636 commit 0dd7030c hit a 1/150 flaky CI failure
  in unit (ubuntu-latest) (test_pi_runner_with_local_llm redacted mount path when mkdtemp suffix ended in secret keyword
  -> filed as bean 0798); passed unchanged on 51096704.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): across 400 CI runs on HAC #641-#654, 6 failed and 4
  cancelled (hosted macOS capacity & concurrency); PR #648 (7b77a00) hit 1 timing-gate noise rerun. flake_rate and
  patch_to_verdict_seconds_median remain NOT_MEASURED.
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): 336 check runs across 21 CI heads (1 failure: #656
  Workspace survival Timing gate flake; 1 cancel: #658 unit macos-latest shard 2 of 2), each forcing ~20m
  resolver+iter-2 churn. flakiness_rate and patch_to_verdict_latency_seconds remain NOT_MEASURED.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): 234 check runs across 13 CI heads on #662-#667 (4
  iter-1 failures, 1 cancel on #665); 4 active flows (#664, #671, #672, #673) hit 1800s Stage 4 CI wait budget during
  macOS backlog, 0713s12/#670 hit 2 pre-step macos-latest cancels, and delayed schedule run 47835136401 caused 3
  pre-step cancels on e5ee26ef (0806). flakiness_rate and patch_to_verdict_latency_seconds remain NOT_MEASURED.
- 2026-12-07T20:57:42Z: Fifth-merge audit (2026-12-07T20-51-56Z): `795` check runs across 11 window PRs (`#668`–`#678`
  `579`, `#664` `144`, `#672` `72`) had `0` failures and `30` (`3.8%`) pre-step `macos-latest` capacity cancels, plus
  `11` GitHub Actions `startup_failure` runs (`0` check-runs) on `#677`/`#678`. `test_flakiness_rate` and
  `patch_to_verdict_latency_seconds` remain `NOT_MEASURED`.

## Acceptance

- [x] `ecosystem_audit.py --json` reports `flake_rate` (per job and overall) and `patch_to_verdict_seconds_median` for
      each repo, or `NOT_MEASURED` with a reason when `gh` is unavailable.
- [x] The Markdown report shows both in the Verification row and in the per-audit history table.
- [x] Tests use recorded run fixtures (no network) and cover a same-SHA fail-then-pass rerun.

## Resolution

- Added `.agents/skills/ecosystem_audit/scripts/gh_ci_fetch.py`,
  `.agents/skills/ecosystem_audit/scripts/gh_ci_verification.py`, and
  `.agents/skills/ecosystem_audit/scripts/verification_history.py`, wired into `measure_agent_loop.py`,
  `ecosystem_audit.py`, `ecosystem_audit_aspects.py`, and `ecosystem_audit_report.py`.
- Computes `flake_rate` (overall and `flake_rate_by_job`) from same-SHA fail-then-pass CI job sequences (including
  in-place `run_attempt > 1` reruns via `gh api`) and `patch_to_verdict_seconds_median` from PR push time to last
  required check completion, falling back explicitly to `NOT_MEASURED` with reason when `gh` or remote is unavailable.
- Renders both in `## Snapshot Metrics`, the Aspect 7 Verification row, and `## Verification per Audit` history table,
  covered by hermetic recorded-fixture tests in `tests/test_ecosystem_audit_ci_verification.py`.
