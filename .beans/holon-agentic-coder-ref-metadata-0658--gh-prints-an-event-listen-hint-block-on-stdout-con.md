---
# holon-agentic-coder-ref-metadata-0658
title: "gh prints an event-listen hint block on stdout, contaminating scripted reads"
status: completed
type: task
priority: normal
created_at: 2026-12-01T10:35:33Z
updated_at: 2026-12-13T17:13:09Z
---

## Notes

The installed `gh` prints a multi-line `hint: if you need to wait for this pull request ... use gh event listen ...`
block on **stdout** after `gh pr view` (and some `gh api` calls). Anything that pipes or redirects that output picks it
up:

- On 2026-12-01 the block leaked into local-llm-eval PR #20's description through a scripted body read. A review loop
  caught and fixed it.
- In this session the block also polluted `gh pr view --json ... --jq` results, which then had to be filtered by hand.

Proposed fix: find the setting or env var that turns the hint off (or a `gh` version without it), set it in the harness
environment, and add a check that `gh pr view <n> --json state --jq .state` prints exactly one line.

### Update (2026-12-01 session-start audit): verified stderr stream and lack of GH_* toggle

- Verified on `gh version 2.106.0 (2026-11-25)` against open PR `Holon-Agentic-Coder/local-llm-eval#26` separating `1>`
  and `2>`: `gh pr view <n> --json state --jq .state`, `--json state`, and human `gh pr view <n>` emit the 8-line
  `hint: ... gh event listen ...` block on **stderr** (open PRs only; merged PRs such as `holon-agentic-coder#469` emit
  no hint).
- Scripted reads pick up the block only when callers merge stderr into stdout (`2>&1`, `subprocess.STDOUT`, or shell
  runners that combine streams).
- Inspecting `/opt/homebrew/bin/gh` binary strings shows no `GH_*` env var or config toggle that disables the
  `event listen` hint (`GH_ACCESSIBLE_COLORS`, `GH_ACCESSIBLE_PROMPTER`, `GH_HOST`, `GH_PATH` only). Callers must keep
  `stderr` separate from `stdout` (or pass `2>/dev/null` when capturing PR bodies/JSON in shell), and harness checks
  should verify no script/skill captures combined `stderr` from `gh pr view`.
- 2026-12-13T17:13:09Z: Completed: audited .agents/ scripts and skills for gh stderr merging, documented stderr
  separation in rules.md, and added tests/test_gh_stderr_separation.py.

## Resolution

- Audited all `.agents/` Python scripts and skill Markdown/shell files: zero `gh` callers merge `stderr` into `stdout`
  (`stderr=subprocess.STDOUT` or `2>&1`).
- Documented the `stderr` separation rule (`gh` emits the `event listen` hint block on `stderr` for open PRs) in
  `.agents/rules.md`.
- Added regression tests in `tests/test_gh_stderr_separation.py` enforcing that no `.agents/` script or skill merges
  `stderr` into `stdout` on `gh` reads.
