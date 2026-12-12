---
# holon-agentic-coder-ref-metadata-0897
title: "Stage 3 executor git commands time out under host load and leave a stale index.lock that breaks the resume"
status: in-progress
type: task
priority: normal
created_at: 2026-12-10T01:23:03Z
updated_at: 2026-12-10T23:52:49Z
---

## Notes

2026-12-10: bean 0409's flow (hac-unchanged-diff-recheck) failed Stage 3 when the executor's git status --porcelain hit
its 60 s timeout (host load average 25-38 with five flows and several full pytest runs at once). The resume then failed
on git checkout -b with exit 128 because the timed-out run left .git/worktrees/<flow>/index.lock behind; the only open
handle was the Docker VM file share, not a git process. The coordinator removed the lock by hand. Ledger CF-0184.

- 2026-12-10T02:27:24Z: Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md): risk is live.
  At 02:24Z, load averages 47.85/63.45/57.52, three flows (hac-s4-ci-line-at-verdict, hac-s5-ci-queue-not-budget,
  hac-unchanged-diff-recheck third run) were each waiting on git status --porcelain after Stage 3 turns of 98, 101 and
  58 min, the same call that timed out in CF-0184. Root load cause tracked in bean 0898 (host-wide full-suite limit).
  HAC home: sandbox_executor entrypoint/partial_resume.py and the executor git runner.
- 2026-12-10T09:09:12Z: Drafter: todo/intent-0897-hac-stale-lock-linked-worktree.json (slug
  hac-stale-lock-linked-worktree): fixes the CF-0184 root cause - in a linked flow worktree .git is a gitfile, so
  repair._probe_git_repo/_needs_lock_cleanup and git_locks._remove_abandoned_locks never saw
  .git/worktrees/<flow>/index.lock, and start_execution_branch ran checkout -b with no cleanup. Change:
  reviewer_result_store's gitfile resolver becomes git_paths.worktree_git_dir (+ index_lock_path); git_locks scans it;
  the warning printer moves to git_locks.clear_abandoned_locks and runs in repair and just before checkout -b on resume.
  8 files (6 src, 2 tests), +84/-43, 1 concern. Acceptance 1 delivered with the existing age rule
  (HOLON_GIT_LOCK_AGE_SECONDS, default 60 s), not 'older than the previous run's start' nor a container process check;
  acceptance 2 (git timeout scaling/retry) and the slow-git-status test left to a later slice. Prototype on HAC main
  c9cad497a (scratchpad prototype-hac-stale-lock-linked-worktree.patch): both new tests fail on main and pass with the
  fix; NPM_CONFIG_OFFLINE=true uv run task test 14931 passed, 10 skipped, 0 failed under the suite lock; lint green
  (wrappers 128/310, cycles unchanged). launch_readiness --bean 0897 exit 0, No overlap, no Refused. Sizing: EV 35,
  P(clean) 0.85, 1.0 slot-h, F3 17.0, F4 16.4. Not launched.
- 2026-12-10T10:53:58Z: PR #780 head d70c171935b1081322392ae719139a76a450ded8, approved (3/3 reviewers), calibrated
  (E-1796894558 calibrated branch,
  plans/I-1796894237-hac-stale-lock-linked-worktree/P-1796894295-CLA-CO5.5_calibration.md in PR diff), model
  claude-opus-5-5, MERGEABLE/CLEAN, not draft. Acceptance 2-3 not delivered by this intent (left to later slice).
- 2026-12-10T11:57:18Z: Drafter: todo/intent-0897-hac-git-status-timeout-floor.json (slug hac-git-status-timeout-floor),
  acceptance 2 and the slow-git-status part of 3. git.run_git gives any 'status' call a 300 s floor
  (INDEX_REFRESH_TIMEOUT_SECONDS) instead of the caller's 60 s; other commands and None keep their timeout. Fixed floor,
  not a retry: a status killed at its timeout already leaves index.lock (refresh holds it), so a retry would still break
  the next checkout; no --no-optional-locks because many tests pin git argv. Evidence: hac-unchanged-diff-recheck Stage
  1 status took 122 s; Stage 3 stage_conflicts.detect_stage_conflicts status killed at 60 s. 2 files (git.py +6,
  tests/test_git.py +43), 1 concern; acceptance 1 excluded (open PR #780). Prototype on HAC main 1b54be0b8 (scratchpad
  prototype-hac-git-status-timeout-floor.patch): new shim test (2 s status under 1 s timeout) and parametrized timeout
  test fail without the floor and pass with it; NPM_CONFIG_OFFLINE=true uv run task test 14956 passed, 10 skipped, 0
  failed under the suite lock; lint green (wrappers 120/310, mypy clean). launch_readiness --bean 0897 exit 0, No
  overlap, no Refused. Not in either sweep scope. Sizing: EV 25, P(clean) 0.92, 0.7 slot-h, F3 13.0, F4 8.5. Not
  launched.
- 2026-12-10T12:15:16Z: 2026-12-10 post-merge: PR #780 (stale lock linked worktree) merged at a80064b5c-series commit
  f66adcd13 (head d70c17193). Delivered: stale-lock cleanup for linked worktrees (acceptance 1 partly: uses the existing
  60 s age rule, not 'older than the previous run start' and no container process check). Remaining: acceptance 1 exact
  rule, acceptance 2 (git timeout scales/retries under load; intent hac-git-status-timeout-floor not yet merged),
  acceptance 3 (tests for slow git status).
- 2026-12-10T14:58:01Z: PR #783 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/783, head
  e129b1c62c5c06560d997f95ac531875a0d5e22c, review approved (3/3 reviewers, consensus iteration 2), calibrated
  (plans/I-1796904274-hac-git-status-timeout-floor/P-1796908528-CLA-CO5.5_calibration.md, covers execution head
  2896f823eb59), model claude-opus-5-5, MERGEABLE/CLEAN, not draft, CI 18/18 pass on final head
- 2026-12-10T23:14:49Z: Post-merge (2026-12-10): PR #783 (merge commit c6b069d7, on main via 719dcc23) delivered the git
  timeout floor (acceptance 2). Left open: confirm stale index.lock removal on resume logs its removal (acceptance 1)
  and a slow-git-status test (acceptance 3, test_git.py) against main before closing.
- 2026-12-10T23:20:34Z: Verification on HAC origin/main ef7281bb0 (PRs #780, #783 merged): acceptance 2 delivered by
  run_git's 300 s floor for status (INDEX_REFRESH_TIMEOUT_SECONDS, git.py:48-68; a fixed floor, not scaling or a retry,
  because a killed status already leaves index.lock); acceptance 3 delivered by
  tests/test_resume_tip.py::test_a_resume_in_a_linked_worktree_clears_an_abandoned_index_lock and
  tests/test_git.py::test_run_git_status_outlasts_caller_timeout. Remaining: acceptance 1 as written.
  entrypoint/git_locks.clear_abandoned_locks runs before checkout -b on resume (partial_resume.py:156) and logs each
  removal, but it removes by a fixed age rule (HOLON_GIT_LOCK_AGE_SECONDS, default 60 s), not 'older than the previous
  run's start', and does not check for a git process in the flow's containers. Bean stays open for that item.
- 2026-12-10T23:52:49Z: Drafted intent hac-resume-lock-run-start (todo/intent-0897-hac-resume-lock-run-start.json,
  prototype todo/prototype-hac-resume-lock-run-start.patch, 5 files): ExecutionRun records its start and
  prepare_workspace sweeps locks modified before it when no git process is listed (/proc or ps); age rule kept side by
  side. Suite 15104 passed on ef7281bb0, lint green, launch_readiness exit 0 no overlap. EV 22, P(clean) 0.88. Not
  launched.

## Acceptance

- [ ] On resume, the engine removes a worktree index.lock older than the previous run's start when no git process in the
      flow's containers holds it, and logs that it did.
- [x] The executor's git timeout scales or retries under load instead of failing Stage 3 on one slow git status.
- [x] Tests cover a stale lock on resume and a slow git status.

## Resolution
