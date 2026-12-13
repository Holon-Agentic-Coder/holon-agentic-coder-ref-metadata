---
# holon-agentic-coder-ref-metadata-0906
title: "Merge-queue watcher script: poll both targets for merged PRs and run post-merge per batch"
status: completed
type: feature
priority: high
created_at: 2026-12-10T06:33:27Z
updated_at: 2026-12-13T14:09:49Z
---

## Notes

- 2026-12-10T06:33:38Z: Maintainer rule 2026-12-10: the merge queue is long and gets in the way, so a merge-queue
  watcher always runs (AGENTS.md hard rule 'Merge-queue watcher', .agents/pr-merging.md). Today a low-tier subagent
  hand-rolls the poll with gh. Replace that with .agents/scripts/merge_queue_watcher.py: every ~4 min list PRs merged
  into main of holon-agentic-coder and holon-coherence since its last seen merge (state kept outside the tracked tree),
  count each repo's merge-queue length, and emit one batch per repo for the post-pr-merge skill. It never merges,
  enqueues or comments; it never closes a bean with undelivered acceptance items (multi-slice beans get a note); it
  prunes only the merged flows' worktrees. HAC home (port-learnings rule): a holon watch-merges command in the engine's
  github/ flow package, reusing its PR client, so the target repos run their own post-merge without the harness.
- 2026-12-10T12:12:56Z: Audit 2026-12-10T12:06:21Z: CF-0201 (watcher missed HAC #767 for 28 min because it listed only
  the 2 newest merged PRs) is the first failure of the hand-run watcher this bean replaces. The script must detect
  merges by mergedAt after its last handled timestamp with a limit that cannot drop a merge (or gh search
  merged:>=time); a test with 5 merges in one poll sees all 5.

## Acceptance

- [x] .agents/scripts/merge_queue_watcher.py polls both targets (default 240 s), records the last seen merge per repo
      outside the tracked tree, and prints one batch per repo (PR numbers, merge commits, head branches) plus each
      repo's merge-queue length.
- [x] It runs no gh merge, enqueue or comment command; a test asserts the gh calls are read-only.
- [x] A bean with unticked Acceptance items is noted, not closed; a test covers both cases.
- [x] Pruning is limited to the merged PRs' flow worktrees; a test covers an unrelated worktree left in place.
- [x] Merges are detected by `mergedAt` after the last handled time with no fixed small limit; a test with 5 merges in
      one poll sees all 5 (CF-0201).
- [x] .agents/pr-merging.md and the post_pr_merge skill name the script; tests under tests/ pass with uv run pytest.
- [x] A HAC port bean or issue is logged for holon watch-merges.

## Resolution

Implemented `.agents/scripts/merge_queue_watcher.py` (with `.agents/scripts/merge_queue_watcher_gh.py` and
`.agents/scripts/merge_queue_watcher_post.py`):

- Polls `Holon-Agentic-Coder/holon-agentic-coder` and `Holon-Agentic-Coder/holon-coherence` (default 240 s interval)
  using read-only `gh api graphql` queries with cursor pagination and `merged:>={last_seen}` filtering (with same-second
  PR deduplication), recording state outside the tracked tree at `.subagent/merge_queue_watcher_state.json`.
- Emits one batch per repo (PR numbers, merge commits, head branches) and each repo's `mergeQueue(branch: "main")`
  length, flagging queue lengths rising across 3 polls.
- Under `--apply`, notes beans that still have unticked `- [ ]` Acceptance items via `stamp.append_note` without closing
  them, closes beans with no unticked items via `stamp.set_status(..., "completed")`, and delegates scoped pruning to
  `post_merge_prune.py --no-sweep` so unrelated worktrees and files remain untouched.
- Updated `.agents/pr-merging.md` and `.agents/skills/post_pr_merge/SKILL.md` to name
  `.agents/scripts/merge_queue_watcher.py`, logged HAC port bean `0946`
  (`.beans/holon-agentic-coder-ref-metadata-0946--hac-add-holon-watch-merges-command-in-flow-github.md`), and verified
  with `tests/test_merge_queue_watcher.py`.
