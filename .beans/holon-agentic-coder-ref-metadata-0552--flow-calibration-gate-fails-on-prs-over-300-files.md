---
# holon-agentic-coder-ref-metadata-0552
title: "Flow calibration-in-diff gate fails when the PR diff exceeds GitHub's 300-file limit"
status: completed
type: bug
priority: high
tags:
  - flow
  - review-loop
  - calibration
  - harness
created_at: 2026-11-26T22:59:29Z
updated_at: 2026-12-13T16:43:44Z
---

## Problem

PR #344 (prune-single-flow-kb-failures) reached 3/3 approval, calibration on the PR branch and MERGEABLE/CLEAN, but
`run_holon_flow.py` exited 1 with "Could not read the diff of PR #344; the calibration report is unverified."

Cause: `gh pr diff 344 --name-only` fails with HTTP 406 `too_large` because the diff has more than 300 files (the PR
touches about 3,019 files, mostly KB-failure deletions). The calibration-in-diff check reads the diff through that same
endpoint, so the gate reports an incomplete deliverable for a PR whose calibration report is in fact on the branch.

Verified by hand: the calibration file is in the PR head
(`plans/I-1795696249-.../P-1795696276-CLA-CO5.5_calibration.md`), branch head equals the remote head, and
`gh api repos/.../pulls/344/files --paginate` lists it.

## Fix direction

- Check calibration inclusion with `gh api repos/{repo}/pulls/{n}/files --paginate` (or
  `git diff --name-only origin/<base>...HEAD` on the flow worktree) instead of `gh pr diff`.
- Or treat HTTP 406 `too_large` as "check via files API", never as a failed deliverable.
- Add a regression test with a mocked 406 response for a PR over 300 files.

## Context

Found while resuming bean 0506 (PR #344) after PR #352 merged. Review of the 3,019-file diff itself fit the prompt (no
"Prompt is too long" on iterations 2 and 3).

## Notes

- 2026-12-13T16:15:26Z: Fixed pr_readiness_report.py / pr_readiness_evaluate.py / pr_readiness.py to detect truncated PR
  file lists (changedFiles > len(files) or len(files) >= 100), paginate gh api repos/{repo}/pulls/{n}/files --paginate
  --slurp, fall back to git diff --name-only on HTTP 406 too_large or >3000 files, and fail closed when unverified;
  added regression tests in tests/test_pr_readiness.py. Left 0552 open because sibling-owned
  .agents/skills/holon_flow/scripts/run_holon_flow.py (lines 641-648, verify_pr_and_calibration) still uses gh pr diff
  --name-only.

## Resolution

- Updated `verify_pr_and_calibration` in `.agents/skills/holon_flow/scripts/run_holon_flow.py` to query
  `gh api repos/{repo}/pulls/{pr}/files --paginate --slurp` (via `run_gh_with_retry`) instead of
  `gh pr diff --name-only`, fall back to local `git diff --name-only <base>...<head>` in `target_worktree` on HTTP
  406/422 or truncated API lists (`len(files) < changedFiles`), and fail closed when unverified.
- Added regression tests in `tests/test_flow_completion.py` covering paginated API responses over 300 files, HTTP 406
  fallback to local `git diff`, and fail-closed behaviour when both API and git fallback fail.
