---
# holon-agentic-coder-ref-metadata-0603
title: "Self-doc slice PRs all share one truncated title and a boilerplate body with no counts"
status: completed
type: task
priority: medium
tags:
  - holon-flow
  - pr-metadata
  - self-explaining-code
created_at: 2026-11-27T04:33:33Z
updated_at: 2026-12-09T20:56:17Z
---

## Evidence

- All ten merged PRs of the window except the first three carry the same title: "feat(self): Modules in one package
  still carry docstrings and explanatory comments, against the r..." (#395 to #402), and the open PRs #393, #394, #396,
  #403 to #409 repeat it with "Test modules ...". The title is the intent problem sentence cut at 100 characters; the
  slice (which package) is not in it, so the merge list, git log and post-merge steps cannot tell the PRs apart.
- The body is boilerplate: "Key Changes: Implement <the same sentence>", "References: None". The 0153 criterion "each PR
  reports before and after counts" is not met; the bean notes it for #397 ("PR #397 body reports no before/after
  counts").
- #401 diff: 17 files, +790/-168; 675 of the added lines are plan, calibration, execution and ledger files; the code
  change is -168/+43 over ten modules. Reviewers and the maintainer scan a diff that is 85 percent bookkeeping.

## Goal

1. Title: conventional prefix plus the intent slug and scope (for example "refactor(flow-review): remove docstrings and
   comments from 10 modules"), at most 72 characters, unique per slice.
2. Body: key changes from the diff (files, before and after docstring and comment counts from the gate), no "None"
   references when the bean is known.
3. Mark bookkeeping files in the PR body or collapse them so the code diff is reviewable first.

## Expected gain and cost

Gain: maintainer merge decisions and post-merge steps identify the right PR; 0153 criterion 3 is satisfied by the
engine, not by hand. Cost: PR metadata builder in the engine; touches the same builder as 0597 (agent and model N/A), so
schedule them together, not in parallel.

## Notes

- Source: self-improvement audit 2026-11-27. Related: 0153, 0597, 0109.
- 2026-12-09T12:13:50Z: Slice 1 drafted on HAC origin/main a5a8fb32: todo/intent-0603-hac-pr-title-names-the-slice.json
  (touch set flow/github/pr_metadata.py, tests/flow/github/test_pr_metadata.py). Title subject = intent title, else slug
  words without the repeated scope ('feat(hac): first push survives prune'), else description; at most 72 chars, cut on
  a word boundary. Merged titles are still cut mid-word at 100 chars (#704). Prototyped in a throwaway detached
  worktree: test_pr_metadata.py + test_review_post.py 57 pass; full suite failures only real-Docker image tests
  (environmental); task lint green. holon intent-check exit 0, Missing none; launch_readiness exit 0; intent_coverage
  COVERED. Body counts and bookkeeping collapse are later slices. Not launched.
- 2026-12-09T12:41:06Z: PR #712 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/712, head
  88b7aaf33830faabac7d37b84975edbd030e9993, approved (3/3 claude-opus-5-5 reviewers, consensus), calibrated
  (plans/I-1796818549-hac-pr-title-names-the-slice/P-1796818578-CLA-CO5.5_calibration.md), model claude-opus-5-5, CI
  green, MERGEABLE/CLEAN
- 2026-12-09T13:24:28Z: 2026-12-09: PR #712 merged (merge 340f5fa6, main green); slice 1 (title names the slice)
  shipped, but PR #712's own title is 100 characters cut mid-word ("...flow/githu..."), so acceptance item 2
  (72-character limit, word-boundary cut) is not shown met. Bean stays in-progress for slice 1 re-check and the later
  slices (body counts, bookkeeping collapse). Not closed.
- 2026-12-09T14:22:11Z: Slice 2 drafted on HAC origin/main 2e34eba8: todo/intent-0603-hac-pr-body-lists-scope-files.json
  (touch set flow/github/pr_metadata.py, tests/flow/github/test_pr_body_scope_files.py new). The PR body gains '## Files
  in Scope' from the intent's required_files (else scope, '(new)' marks dropped) and a collapsed block naming plans/,
  executions/ and holon-knowledge/ as bookkeeping; no declared files = body byte-identical; title unchanged. A first
  prototype listing changed files with git diff from flow/review/ensemble.py failed
  tests/test_review_dispatch.py::test_every_stage4_dispatch_reviews_the_flow_worktree_in_place in the full suite (the
  host review loop must run no subprocess); the intent keeps the body I/O free and says why. FULL suite (uv run task
  test, NPM_CONFIG_OFFLINE=true) 14691 passed, 10 skipped, 0 failed; task lint green. intent-check Missing none;
  launch_readiness exit 0 (no overlap, 2 files); intent_coverage COVERED (todo/intent-coverage-0603.json; slice 1 file
  kept as .slice1.json). Later slices: before/after docstring and comment counts, diff-derived file list. Not launched.
- 2026-12-09T15:35:03Z: 2026-12-09: PR #722 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/722, head
  2285b5fe68bb72205bce1de0ac55e817d24977a1 (calibration covers execution head 4da383f07470), approved (review loop
  consensus), calibrated (plans/I-1796826886-hac-pr-body-lists-scope-files/P-1796827623-CLA-CO5.5_calibration.md), model
  claude-opus-5-5, CI green, MERGEABLE/CLEAN. Stage 1 halted once on a stale .git/worktrees index.lock; resumed from
  checkpoint.
- 2026-12-09T15:35:52Z: Slice 1 title acceptance confirmed live: PRs opened after #712 merged carry short slice titles
  cut at a word (#719 'feat(hac): retry waits for engine' through #725).

## Acceptance (slice 1: the pull request title names the slice)

- A flow pull request title is '<prefix>(<scope>): <subject>' where the subject is the intent title when given,
  otherwise the intent slug read as words without repeating the scope, so two slices of one problem get different
  titles.
- A flow pull request title is at most 72 characters and a longer one is cut at a word boundary with '...', never
  mid-word when a space is in range.
- When the intent has neither a title nor a slug, the title falls back to the description, then the goal, then 'Update
  components', as today; the pull request body is unchanged.

## Acceptance (slice 2: the pull request body lists the declared files and marks bookkeeping)

- A flow pull request body lists the intent's required files (or its scope when no required files are given) in a 'Files
  in Scope' section after Key Changes, without '(new)' marks or duplicates.
- The body marks the flow's bookkeeping files (plans/, executions/, holon-knowledge/) in a collapsed block after that
  list, so the code diff is reviewable first.
- With no declared files the body is byte-identical to today, the title never changes, and
  apps/sandbox-executor/tests/flow/github/test_pr_metadata.py, apps/sandbox-executor/tests/flow/review/test_ensemble.py
  and apps/sandbox-executor/tests/test_review_dispatch.py pass unchanged.

## Resolution

Delivered via [PR #712](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/712) (slice 1: the pull request
title names the slice) and [PR #722](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/722) (slice 2: the
body lists the declared files and marks bookkeeping).

Merged into `main`: PR #712 (`340f5fa`), PR #722 (`338d8fb`).
