---
# holon-agentic-coder-ref-metadata-0752
title: "main_ci_check logs a duplicate main-red bean when an open critical bean already covers the failure"
status: completed
type: bug
priority: high
tags:
  - harness
  - main-red
created_at: 2026-12-05T12:12:22Z
updated_at: 2026-12-05T12:15:18Z
---

## Notes

Found in the #597 post-merge: `main_ci_check.py` auto-logged critical bean 0751 for HAC main red on `268a5962`
(`Workspace survival (ubuntu-latest)`, main already red before the sweep) although open critical bean 0737 already
tracked the same failure (the two `test_flow_default_branch_worktree.py` review `--local` canary tests). Dedupe only
matched an open bean carrying the same `Breaking commit:` SHA, which a hand-written bean never has. 0751 was scrapped by
hand.

## Resolution

`.agents/scripts/main_ci_check.py` now looks for an existing bean before creating one: the open bean with the same
breaking commit, else an open `critical` bean that names the repository (owner/name, or the short name as a whole word,
so the `holon-agentic-coder-ref-metadata` bean prefix does not count as `holon-agentic-coder`) and every failing job,
else the bean given with the new `--known-bean <id>` option (validated before CI polling). Evidence (clock-read stamp,
head SHA, failing jobs, culprit, sweep) is appended to the end of that bean's Notes and `updated_at` is stamped; a rerun
on the same head appends nothing. The matcher selects 0737 for the real #597 verdict. Signature is job names only: the
check runs API gives no per-test names. Six new tests in `tests/test_main_ci_check.py` (four failed before the fix; the
two over-match guards pass on both); `post_pr_merge` SKILL.md Step 1b documents it.
