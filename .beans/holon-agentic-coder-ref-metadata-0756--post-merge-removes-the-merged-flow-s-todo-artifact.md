---
# holon-agentic-coder-ref-metadata-0756
title: "Post-merge removes the merged flow's todo/ artifacts through a guarded script"
status: completed
type: task
priority: normal
created_at: 2026-12-05T12:33:34Z
updated_at: 2026-12-05T12:46:11Z
---

## Notes

Maintainer decision (2026-12-05): post-PR-merge also cleans the harness `todo/`, and (coordinator, same day) the
`.subagent/` backlog of merged/closed PR review artifacts and flow state files.

## Acceptance

- [x] `post_merge_prune.py` removes each cleared merged flow's `todo/` log and `.log.attemptN` files, and its intent and
      coverage files only when the bean is completed; runs the guarded `todo/` sweep; archives the PR's
      `.subagent/<repo>_pr<N>_*` and `flow_<slug>_state.json` files; reports `TODO REMOVED/KEPT` and
      `SUBAGENT REMOVED/KEPT`.
- [x] Never removes files of live/parked flows or held locks, recent files, open-bean files, audit reports, backups or
      `local-llm-eval_*`.
- [x] `clean_workspace.py --subagent-only` cleans every artifact of a merged/closed PR, flow state files of finished PRs
      and stray files past retention; `--keep-pr` / `--keep-slug` hold files.
- [x] Tests in temp dirs, failing before and passing after; invariant `post-merge-transients-cleaned`.

## Resolution

Delivered on the harness branch. Backlog run (dry-run then real, holding holon-coherence#124, holon-agentic-coder#592
and coh-split-ab-test-command): 812 `.subagent/` files processed (807 archived, 5 stray files older than 30 days
deleted), 409 archived files past the 30-day retention pruned, 112 kept; `.subagent/` went from 996 entries (12 MB) to
485 (9.5 MB). `todo/` had nothing removable (every candidate recent or of an open bean). The first test run of the
extended `post_merge_prune.py` ran its new `todo/` sweep against the real harness before the tests passed
`--harness-root` and deleted three old `todo/flow-flow-references-github-issues.log.attemptN` files; the tests now
always pass a temp `--harness-root`.
