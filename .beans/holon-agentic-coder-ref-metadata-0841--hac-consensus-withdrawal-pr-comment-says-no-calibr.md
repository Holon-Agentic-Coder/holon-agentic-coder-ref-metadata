---
# holon-agentic-coder-ref-metadata-0841
title:
  "HAC: consensus-withdrawal PR comment says no calibration commit was pushed, wrong on the deferred Stage 5 CI path"
status: completed
type: task
priority: normal
created_at: 2026-12-08T16:38:07Z
updated_at: 2026-12-08T22:41:58Z
---

## Notes

Found by the Stage 4 reviewers on HAC PR #693 (bean 0383 slice 1). When consensus is withdrawn in Stage 5, the PR
comment says "No calibration commit was pushed for this head". After PR #693, Stage 5 can calibrate and push before the
single final-head CI wait, so on that deferred path a calibration commit has been pushed and the sentence is false. Not
yet confirmed whether the execution record's follow-up candidates section lists it. Depends on PR #693 merging.

- 2026-12-08T22:18:34Z: Unblocked: HAC PR #693 (bean 0383 slice 1) merged into main as bc9eec7d, so the deferred Stage 5
  CI path this bean depends on is on main. Not launched by the post-merge run.
- 2026-12-08T22:41:58Z: Already delivered by HAC PR #693: review_restart._pushed_withdrawal swaps the sentence to 'This
  head carries the pushed calibration commits.' and tests/flow/test_stage5_deferred_head_ci.py covers both paths (triage
  read of origin/main bc9eec7d). Closing without a flow.

## Acceptance

- [ ] The withdrawal comment states truthfully whether a calibration commit was pushed, on both the deferred and the
      non-deferred path.
- [ ] A test covers the comment text on the deferred path.

## Resolution
