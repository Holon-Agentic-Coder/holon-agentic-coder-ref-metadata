---
# holon-agentic-coder-ref-metadata-0943
title: "Slot keeper scopes open-PR overlap by target repository and skips fulfilled or own-PR queue entries"
status: completed
type: bug
priority: high
tags:
  - harness
  - scheduling
  - slots
created_at: 2026-12-13T13:41:26Z
updated_at: 2026-12-13T13:58:47Z
---

## Notes

- Evidence (2026-12-13T13:37:52Z session-start audit, `todo/slot-keeper.log`, `.agents/scripts/slot_keeper.py`,
  `.agents/scripts/slot_keeper_holds.py`):
  1. `fetch_open_pr_files()` (`.agents/scripts/slot_keeper.py:175-189`) fetches open PRs across both `DEFAULT_REPOS`
     (`Holon-Agentic-Coder/holon-agentic-coder` and `Holon-Agentic-Coder/holon-coherence`) into a flat
     `dict[int, list[str]]` keyed only by PR number (discarding repo identity and colliding if two repos share a PR
     number), and `pull_request_holders()` (`slot_keeper_holds.py:158-159`) checks every open PR across both
     repositories against every queued entry regardless of `entry.target_worktree`. As a result, Coherence PR #185
     (`feat(coh): ty beside mypy v3`, touching `.github/workflows/test-hygiene.yml`) blocked HAC bean `0933`
     (`todo/intent-0933-hac-ty-beside-mypy.json`) on `overlap:.github/workflows/test-hygiene.yml:pr:185` across 30
     consecutive 4-minute keeper passes (`2026-12-13T11:38:47Z` to `13:35:41Z`, ~4 slot-hours idle at `cap=2`).
  2. `slot_keeper` also launched already-fulfilled intents whose PRs had already merged on `origin/main` (`0928` at
     `2026-12-12T12:50:35Z` after PR #789 merged `2026-12-10T23:07:49Z`, wasting `545.6 s`; `0933` HAC at
     `2026-12-13T11:18:54Z` after PR #793 merged `2026-12-11T00:00:46Z`, wasting `693.7 s`), and launched `0931`
     (`2026-12-13T08:31:02Z`) without `own_pr` matching PR #796, wasting `326.6 s` before Stage 3 refused on
     self-overlap.
- Proposed change: key open PR files by `(repo, number)` (deriving `owner/repo` from `entry.target_worktree`'s git
  remote or repo mapping) and pass only same-repo PR holders into `pull_request_holders()`; skip and prune queue entries
  whose bean is `completed`/`scrapped` or whose intent slug already has a merged PR on `origin/main`; auto-detect
  `own_pr` from matching open PR head/slug when `entry.own_pr` is unset.
- Expected gain / cost: eliminates false cross-repo holds (~4 slot-hours idle in one 2-hour window) and prevents 5–12
  min wasted Stage 3 no-op / self-overlap launches; small (~60 lines in `.agents/scripts/slot_keeper*.py` + tests).
- HAC home: `launcher/` admission and `holon status` when slot-keeper / queue scheduling is ported under bean `0887`.

## Acceptance

- [x] `fetch_open_pr_files` and `pull_request_holders` scope open-PR overlap checks strictly to the repository matching
      `entry.target_worktree`, keying PRs by `(repo, number)` so PR numbers never collide across repositories.
- [x] Queue entries whose bean status is `completed`/`scrapped` or whose intent slug already has a merged PR on the
      target repository's `origin/main` are skipped and dropped from the queue rather than launched.
- [x] When `entry.own_pr` is omitted, an open PR whose head branch matches the entry's slug is recognised as `own_pr`
      rather than causing a self-overlap hold or Stage 3 refusal.
- [x] Tests under `tests/` cover cross-repo PR non-interference (same path and same PR number in different repos),
      dropping fulfilled entries, and `own_pr` auto-detection under `uv run pytest`.

## Resolution

- Completed on `2026-12-13T13:58:47Z` (building on `8a46129`):
  - `.agents/scripts/slot_keeper_holds.py`: added `target_repo`, `repo_matches`, and tuple `(repo, number)` support in
    `pull_request_holders`; added `entry_slug`, `branch_matches_slug`, `matching_own_prs`, `origin_main_has_slug`, and
    `fulfilled_reason` (`completed`/`scrapped` bean status, merged GitHub PR head, or `origin/main` intent/plan);
    forwarded `own_pr` via `--supersedes` in `flow_argv`.
  - `.agents/scripts/slot_keeper_queue.py` and `.agents/scripts/slot_keeper.py`: added `fetch_open_pr_heads`,
    `fetch_merged_pr_heads`, `Environment.open_pr_heads`/`merged_pr_heads` (preserving backward compatibility),
    `PassResult.dropped`, and `--supersedes` in `OPTIONS_WITH_VALUE`; `run_pass` drops fulfilled entries before
    `parked_holders` and resolves `own_pr` per target repo.
  - `tests/test_slot_keeper.py`: verified tuple-keyed cross-repo PR non-interference, dropping fulfilled entries (bean
    status, merged PRs, and local `origin/main`), and `own_pr` auto-detection with `--supersedes`
    (`uv run pytest tests/test_slot_keeper.py`: 27 passed).
