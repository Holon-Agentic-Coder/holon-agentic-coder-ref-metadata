---
# holon-agentic-coder-ref-metadata-0791
title: "pr_readiness verify-sweep checks omitted open PRs, prunes combined-check worktrees, and aligns backfill cap doc"
status: completed
type: task
priority: high
tags:
  - harness
  - merge
  - hygiene
created_at: 2026-12-07T00:18:54Z
updated_at: 2026-12-13T13:45:59Z
---

## Notes

Found by the 2026-12-07T00:14:33Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T00-14-33Z.md`).

### Evidence

- **Uncertified open PR merged alongside verified sweep (`COH #145`):** After bean `0788` landed
  `pr_readiness.py --verify-sweep`, `.agents/ledger/batch-readiness.jsonl` row 17 (`2026-12-07T00:03:37Z`) certified
  `COH #143`, `#146`, and `#147` on `94e7b768`, omitting open follow-up `COH #145`
  (`chore(calibration): calibration for merged PR #124`, opened `23:29:17Z`). All four (`#143 #145 #146 #147`) merged
  together at `00:06:44Z–00:07:21Z`, and `HAC #625` merged at `00:06:12Z` without a `batch-readiness.jsonl` row.
  `--verify-sweep` currently validates only the PR numbers passed on the CLI and does not warn or fail when other ready
  open PRs on the same target repo are omitted.
- **Leaked `combined-check-*` worktrees:** `git -C apps/holon-agentic-coder/main worktree list` still retains two
  orphaned `/private/var/folders/.../T/combined-check-7n2sdmgm/tree` (`9cabb9da9`) and `combined-check-_89bxtu3/tree`
  (`988ccd0dc`) registrations from interrupted `combined_check.py` runs because `combined_check.py` does not prune stale
  `combined-check-*` temp worktrees on startup or handle `SIGINT`/`SIGTERM` cleanup.
- **Harness concurrency doc drift (`.agents/pr-merging.md:94-95`):** Line 92 states `up to 8 concurrent flows (was 4)`,
  while lines 94–95 still say `fewer than 4 holon-flow background subagents` (`parked flows do not count toward the 4`).

### Proposed Change

1. In `.agents/scripts/pr_readiness.py --verify-sweep`, query open PRs (`gh pr list --state open`) on the target
   repository and fail/warn (requiring explicit `--allow-partial-sweep` when intentionally holding a PR) if any other
   ready open PR on that repo is omitted from the sweep; also support `--all-ready` to evaluate/verify all ready open
   PRs together.
2. In `.agents/scripts/combined_check.py`, clean up stale orphaned `combined-check-*` worktree registrations whose
   backing temp directories are missing or older than the lock threshold, and register signal cleanup for
   `SIGINT`/`SIGTERM`.
3. Update `.agents/pr-merging.md:94-95` from `4` to `8` to match line 92 and `AGENTS.md`.

### Expected Gain & Cost

- Prevents uncertified follow-up or calibration PRs (`COH #145`) from slipping alongside verified merge sweeps,
  eliminates leaked temp worktrees in `apps/*/main`, and removes contradictory concurrency caps in
  `.agents/pr-merging.md`.
- Cost: small harness script + doc update with unit tests in `tests/test_pr_readiness.py` and
  `tests/test_combined_check.py`.
- 2026-12-07T01:55:20Z: Fifth-merge audit (2026-12-07T01:48:29Z): both window merge sweeps (HAC #626-#629 at
  01:14Z-01:15Z, HAC #630 + COH #150-#151 at 01:40Z-01:42Z) merged with 0 new rows in batch-readiness.jsonl (row 17 at
  00:03:37Z remains latest); 2 orphaned combined-check-* worktrees remain in apps/holon-agentic-coder;
  pr-merging.md:94-95 still says 4 vs 8.
- 2026-12-07T02:40:54Z: Fifth-merge audit (2026-12-07T02-34-54Z): batch-readiness.jsonl row 18 (2026-12-07T02:14:17Z)
  certified HAC #632-#634 after #632 (02:13:34Z) and #633 (02:14:10Z) had already merged, while HAC #631 (02:17:23Z) and
  COH #152 (02:16:11Z) merged with no batch-readiness row. The 2 combined-check-* temp worktrees are now gone, though
  detached hac-measure-s2 (aac09d5f9) remains in apps/holon-agentic-coder; pr-merging.md:94-95 still says 4 vs 8.
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): batch-readiness.jsonl rows 19-22 certified 6/6 merged
  PRs (#635-#637, #638-#640) before merge (100% compliance), while detached hac-measure-s2 (aac09d5f9) worktree remains
  in apps/holon-agentic-coder.
- 2026-12-07T11:02:06Z: Fifth-merge audit (2026-12-07T10:54:44Z): batch-readiness.jsonl row 23 (08:47:24Z) failed git
  fetch because PR #645 merged at 08:46:22Z and its remote ref was deleted (filter MERGED PRs before git fetch);
  #641/#642/#645/#646/#648 merged without READY rows (#648 alongside row 25), and row 26 (10:41:28Z) was logged 2.4m
  after #654 merged (10:39:03Z).
- 2026-12-07T12:34:49Z: Fifth-merge audit (2026-12-07T11:55:38Z): 5/8 merged PRs (#655, #658, #660, #661, COH #153)
  merged without pre-merge READY rows in batch-readiness.jsonl; the #656/#657/#659 READY row (11:19:30Z) was logged 2.5m
  after all three merged (11:16:51Z-11:17:09Z); #655 & #658 also merged with calib: [] mid-Stage 5.
- 2026-12-07T16:05:26Z: Fifth-merge audit (2026-12-07T15-57-19Z): PR #667 (0713 s10) merged at 13:28:47Z without being
  included in batch-readiness.jsonl row 30 (13:14:13Z, which certified only #662 #663 #665 #666); leftover worktrees
  hac-measure-s2 (aac09d5f9), flow-hac-replan-scope-stale-error (3135e709f), and flow-hac-resolver-historical-plans
  (f315f975e) remain in apps/holon-agentic-coder.
- 2026-12-07T20:57:42Z: Fifth-merge audit (2026-12-07T20-51-56Z): `PR #677` (`1aec9bb35`) and `PR #678` (`38b54c436`)
  merged at `20:29Z` with `0` rows in `batch-readiness.jsonl` (row 35 at `18:40:29Z` covered `#664..#676`; row 36 at
  `20:48:55Z` covered `#664 #672`); `hac-measure-s2` (`aac09d5f9`) detached worktree remains in
  `apps/holon-agentic-coder`.
- 2026-12-08T10:13:51Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md): `#664`, `#672`,
  `#679`, `#680` merged at `02:24:09Z-02:25:03Z` on 2026-12-08 while the last `batch-readiness.jsonl` row (row 37,
  `2026-12-07T23:51:41Z`) for exactly those four PRs reads `not-ready` (`origin/main itself is red`), although GitHub
  showed `origin/main@38b54c436` `7/7` green; no later `ready` row exists. The red was the host combined check hitting
  the npm registry behind TLS inspection (`0817`), i.e. a false-negative verdict followed by an uncertified merge.
  Leftover detached worktree `hac-measure-s2` (`aac09d5f9`) remains.
- 2026-12-08T11:46:06Z: Fifth-merge audit (2026-12-08T11-41-21Z): 6 PRs merged since 10:16:16Z (HAC #682, #686, #687;
  coherence #154, #155, #156) and .agents/ledger/batch-readiness.jsonl still has 37 rows, the last one the not-ready row
  of 2026-12-07T23:51:41Z. All 6 merged 2.8-16.4 min after approval with main green afterwards, so no harm was done, but
  no readiness verdict was recorded for any of them.
- 2026-12-08T12:45:10Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): 6 more merges (HAC #683
  #684 #685 #688 at 12:23:31Z-12:24:26Z, coherence #157, #158) and batch-readiness.jsonl still has 37 rows (CF-0162).
  #683-#685 were last synced with origin/main at dc6692f90 and merged on top of #686 and #687 with no combined check;
  main 4aa9dc527 is 7/7 green. Bean 0838 proposes that the flow driver writes the row itself.
- 2026-12-10T04:12:24Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): CF-0190: HAC
  #740 and #741 merged at 01:41Z but were still reported ready to merge until 03:19Z, and post-merge ran 1.5 h late.
  pr_readiness, and any ready list built from it, must re-read PR state with gh, and print every MERGED PR as post-merge
  due instead of ready. HAC home: holon status.

## Acceptance

- `.agents/scripts/pr_readiness.py --verify-sweep` checks open PRs on the target repository and flags/blocks when other
  ready open PRs are omitted without `--allow-partial-sweep` (and `--all-ready` supports certifying all ready open PRs).
- `.agents/scripts/combined_check.py` prunes orphaned `combined-check-*` worktree registrations and cleans up on signal
  termination.
- `.agents/pr-merging.md` lines 92–95 consistently state `8` concurrent flows (never `4`), and `uv run pytest` passes on
  the updated readiness and combined-check tests.
- `pr_readiness.py` re-reads every listed PR's state with `gh` and reports a MERGED or CLOSED PR as post-merge due,
  never as ready (CF-0190), with a test.

## Resolution

- Completed on `2026-12-13T13:45:59Z`:
  - `.agents/scripts/pr_readiness.py`, `.agents/scripts/pr_readiness_evaluate.py`, and
    `.agents/scripts/pr_readiness_report.py`: added `--allow-partial-sweep` and `--all-ready` flags, queried open PRs on
    the target repository in `--verify-sweep` so omitted ready open PRs block unless `--allow-partial-sweep` is given,
    and marked `MERGED`/`CLOSED` PRs as `post-merge due` (`ready=False`) rather than `READY`.
  - `.agents/scripts/combined_check.py`: added `prune_stale_worktrees()` to clean up orphaned/expired `combined-check-*`
    worktree registrations on startup and `_worktree_signal_cleanup()` for `SIGINT`/`SIGTERM` cleanup.
  - `.agents/pr-merging.md`: updated lines 97–98 from `4` to `8` concurrent flows to match line 95 and `AGENTS.md`.
  - Tests: added unit tests in `tests/test_pr_readiness.py` and `tests/test_combined_check.py`; `uv run pytest` passed
    (`1185 passed`).
