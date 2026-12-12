---
# holon-agentic-coder-ref-metadata-0828
title:
  "post_merge_prune.py has no flag to limit its todo/.subagent sweep to the merged PRs; post-merge runs narrow it with a
  scratch --harness-root"
status: completed
type: bug
priority: high
tags:
  - harness
  - post-merge
  - cleanup
created_at: 2026-12-08T11:44:56Z
updated_at: 2026-12-08T22:18:56Z
---

## Notes

Logged by the fifth-merge self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md`). Target:
harness script `.agents/scripts/post_merge_prune.py` and `.agents/skills/post_pr_merge/SKILL.md` (directly editable
harness files).

- **Evidence:** in this window all three post-merge runs (HAC `#682` with coherence `#154`; coherence `#155`; HAC `#686`
  with `#687`) passed a scratch `--harness-root` to `post_merge_prune.py` so that its transient cleanup would not walk
  the live `todo/` and `.subagent/` while `8` flows, their drivers and an audit were reading and writing there (reported
  by the coordinator; the runs left no log line of their own, which is part of the finding).
- **Cause:** `main()` always calls `clean_transients(args, ..., sweep=not failed)`. With `sweep` true it runs
  `clean_workspace.clean_todo_files(root, ...)` over every file in `todo/` and
  `clean_workspace.prune_archived_subagent_bundles(root, ...)` over every archive in `.subagent/`, neither scoped to the
  PRs given with `--pr`. The parser (`build_parser`, lines `299-309`) has no flag for it; `--harness-root` is the only
  lever, and pointing it at a scratch directory also switches off the wanted, scoped part (`clean_flow_todo_files` for
  the merged slugs and the `only_prs` / `only_slugs` `.subagent` archive).
- **Cost:** each post-merge run builds a scratch root by hand (a step the skill does not describe, so every subagent
  rediscovers it), and the merged flows' own files stay behind: `todo/flow-hac-pr-hold-clear-v2.log`,
  `flow-coh-heldout-new-open-defects.log`, `flow-coh-scrub-four-secret-shapes.log`,
  `flow-hac-host-push-dns-backoff.log`, `flow-hac-ci-startup-failure-detect-v2.log` and
  `flow-coh-keep-tool-results-separate.log` were all still present at `2026-12-08T11:41Z`.
- **Proposed change:** add `--no-sweep` (or make the scoped cleanup the default and the workspace-wide sweep opt-in with
  `--sweep-stale`), so one run can remove exactly the merged PRs' flow files and review artifacts in the real harness
  root and nothing else; print one `SWEEP: skipped (--no-sweep)` or `SWEEP: <n> file(s)` line so the choice is on
  record; document the flag in the `post-pr-merge` skill section 4a and drop the scratch-root workaround.
- **Expected gain:** removes one hand step from every post-merge run (`3` in this window) and the leftover flow files;
  the workspace-wide sweep stays available to `clean-workspace`, which is the skill meant to run it.
- **Related:** `0792` (prune refuses superseded open PRs), `0756` (the sweep was added), `CF-0132` (the unscoped default
  once deleted another flow's attempt logs).

## Acceptance

- [x] `post_merge_prune.py --repo <repo> --pr <N> --no-sweep` against a fixture harness root removes the merged intent's
      `todo/flow-<slug>.log`, its attempt logs and the PR's `.subagent` artifacts, and leaves every other `todo/` file
      and every other `.subagent` archive untouched, including files older than `--todo-recent-hours`.
- [x] Without the flag the behaviour chosen as default is covered by a test, and the run prints one line saying whether
      the workspace-wide sweep ran and how many files it removed.
- [x] `.agents/skills/post_pr_merge/SKILL.md` section 4a names the flag and no longer needs a scratch `--harness-root`;
      `uv run pytest` passes.

## Resolution

Added `--no-sweep` to `.agents/scripts/post_merge_prune.py`. With it the run does only the scoped cleanup (the merged
intents' `todo/` flow files and the named PRs' `.subagent` artifacts) in the real harness root and skips both
workspace-wide passes (`clean_todo_files` and `prune_archived_subagent_bundles`). The default stays the sweep, so
existing callers are unchanged. Every run prints exactly one `SWEEP:` line: `SWEEP: skipped (--no-sweep)`,
`SWEEP: skipped (an intent was refused)` or `SWEEP: <n> file(s)`. One behaviour change: the expired-archive prune is now
part of the sweep, so it is also skipped when an intent is refused (it used to run regardless).
`.agents/skills/post_pr_merge/SKILL.md` section 4a names the flag, says to pass it whenever other flows are live, and
tells agents not to use a scratch harness root. Tests in `tests/test_post_merge_prune.py`:
`test_no_sweep_removes_only_the_merged_flows_files`, `test_the_default_run_sweeps_stale_files_and_reports_the_count`,
`test_a_refused_intent_reports_the_skipped_sweep`, `test_the_post_merge_skill_names_the_no_sweep_flag`; three are
registered under `post-merge-transients-cleaned` in `.agents/invariants.yml`. `uv run pytest`: 794 passed.
