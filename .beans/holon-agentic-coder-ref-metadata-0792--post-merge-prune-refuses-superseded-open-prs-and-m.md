---
# holon-agentic-coder-ref-metadata-0792
title: "post_merge_prune refuses superseded open PRs and misses renamed v2 slugs"
status: completed
type: bug
priority: high
tags:
  - harness
  - merge
  - prune
created_at: 2026-12-07T01:54:20Z
updated_at: 2026-12-13T13:58:29Z
---

## Notes

Found by the 2026-12-07T01:48:29Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T01-48-29Z.md`).

### Evidence

- **Superseded open PRs blocked `post_merge_prune.py` (`COH #148` vs `#151`, `COH #149` vs `#150`):** After `COH #150`
  (`coh-why-tests-batch2-v2`, superseding `#149`) and `COH #151` (`coh-retire-steps-compat-v2`, superseding `#148`)
  merged into `holon-coherence` `main` (`01:41:21Z–01:42:38Z`), `post_merge_prune.py` matched `#148`
  (`I-1796602965-coh-retire-steps-compat/`) as an earlier attempt via `base_slug`, hit
  `REFUSED: ... open pull request on ...` at `.agents/scripts/post_merge_prune.py:166-168`, set `failed = True` (which
  also disabled `clean_transients(..., sweep=True)` on line 330), and exited `1` (`POST-MERGE PRUNE FAILED`).
- **Renamed v2 slugs are invisible to `base_slug` matching:** `COH #150` (`coh-why-tests-batch2-v2`) dropped `restore-`
  from `COH #149` (`coh-restore-why-tests-batch2`), and `HAC #631` (`hac-s4-resolver-push-batch-v2`) shortened `stage4-`
  from `HAC #622` (`hac-stage4-resolver-push-batch`), so `gather_intents()` (`post_merge_prune.py:134`) only sees the
  earlier attempt when the base slug happens to match identically.
- As a result, `flow-coh-restore-why-tests-batch2` (`#149`), `flow-coh-retire-steps-compat` (`#148`), and their
  local/origin `I-*` branches remain stranded in `apps/holon-coherence`, and the exact same refusal awaits `HAC #631` vs
  `#622` upon merge.

### Proposed Change

1. In `.agents/scripts/post_merge_prune.py`, accept `--supersedes <PR>` (and/or discover `Supersedes #N` /
   `--supersedes` markers from the merged PR body or checkpoint) so earlier attempts with renamed `-v2` slugs (`#149`,
   `#622`) are matched alongside `base_slug` matches.
2. Add a `--close-superseded` path (used by `post-pr-merge` Step 4a once the superseding PR is confirmed `MERGED`) that
   closes confirmed superseded open PRs via `gh pr close <N> --comment "Superseded by merged PR #<M>"` (never
   `gh pr merge`) before bundling and pruning their worktrees and branches.
3. Isolate superseded-attempt open-PR refusals so an unclosed superseded PR does not block pruning the merged PR's own
   branches or running `clean_transients(..., sweep=True)` (while still returning non-zero when `--close-superseded` is
   not requested and an intent remains unpruned).

### Expected Gain & Cost

- Eliminates manual post-merge `gh pr close` / worktree cleanup interventions and prevents `POST-MERGE PRUNE FAILED`
  halting post-merge sweeps whenever a `--supersedes` re-cut merges.
- Cost: small `.agents/scripts/post_merge_prune.py` + `.agents/skills/post_pr_merge/SKILL.md` update and unit tests in
  `tests/test_post_merge_prune.py`.
- 2026-12-08T11:33:35Z: Evidence (post-merge of HAC #686/#687): post_merge_prune.py --pr 686 --pr 687 --dry-run REFUSED
  I-1796677853-hac-ci-startup-failure-detect/ (open pull request: superseded draft #681, already carrying the engine's
  holon-pr-superseded-by:#687 marker), and --pr 681 refused with 'PR #681 is OPEN, not MERGED/CLOSED'. Workaround: gh pr
  close 681 by hand with a comment naming #687, then the same prune run bundled and removed the earlier attempt (PRUNED
  CLEAN, 3 intents). --close-superseded would have removed the manual step.

## Acceptance

- `.agents/scripts/post_merge_prune.py` discovers superseded open PRs via `--supersedes` (or PR metadata) in addition to
  `base_slug`, even when the `-v2` slug was shortened (`#149 -> #150`, `#622 -> #631`).
- With `--close-superseded` (wired into `post-pr-merge` Step 4a after verifying the superseding PR is `MERGED`),
  confirmed superseded open PRs are closed cleanly (`gh pr close`), bundled to `todo/stale-worktree-backups/`, and
  pruned without leaving `REMAINING` refs or failing `clean_transients`.
- Hermetic unit tests in `tests/test_post_merge_prune.py` cover both renamed-slug superseded PR matching and
  `--close-superseded` cleanup; `uv run pytest` passes.

## Resolution

Delivered in harness commit on branch `post-merge-batch-800`:

- **Superseded PR Discovery (Renamed `-v2` Slugs & Metadata)**: Added `.agents/scripts/post_merge_prune_superseded.py`
  and `.agents/scripts/post_merge_prune_plans.py` alongside `.agents/scripts/post_merge_prune.py` and
  `.agents/scripts/post_merge_prune_intents.py` to accept repeatable `--supersedes <PR>` flags and automatically
  discover superseded PRs from merged PR bodies (`Supersedes #N`, `--supersedes N`, `<!-- holon-pr-supersedes:#N -->`),
  worktree checkpoints (`superseded_pull_requests`), and open PR `<!-- holon-pr-superseded-by:#M -->` markers in
  addition to `base_slug` matching.
- **`--close-superseded` Path & Refusal Isolation**: Added `--close-superseded` (and wired it into
  `.agents/skills/post_pr_merge/SKILL.md` Step 4a) to close confirmed superseded open PRs via
  `gh pr close <N> --comment "Superseded by merged PR #<M>"` (never `gh pr merge`, and only when the superseding PR is
  confirmed `MERGED` and no local run-lock/process/parked-checkpoint refusal applies) before bundling to
  `todo/stale-worktree-backups/` and pruning branches/worktrees. Unclosed superseded-attempt open PRs still return exit
  code 1 without blocking pruning of the merged PR's own branches, its `todo/`/`.subagent/` cleanup, or
  `clean_transients(..., sweep=True)`.
- **Verification**: Added hermetic unit tests in `tests/test_post_merge_prune.py` covering renamed-slug discovery,
  `holon-pr-superseded-by` marker discovery, `--close-superseded`, isolated open-PR refusal, safety guards, dry-run, and
  `SKILL.md` wiring. Verified with `uv run pytest`, `ruff`, `mypy`, `ty`, `check_self_explaining.py`, and
  `check_code_shape.py`.
