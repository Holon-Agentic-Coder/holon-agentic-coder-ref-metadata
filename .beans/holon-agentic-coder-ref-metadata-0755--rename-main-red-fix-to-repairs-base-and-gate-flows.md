---
# holon-agentic-coder-ref-metadata-0755
title: "Rename --main-red-fix to --repairs-base and gate flows on their base branch CI"
status: completed
type: task
priority: high
tags:
  - self-improvement
  - harness
  - flow
created_at: 2026-12-05T12:33:08Z
updated_at: 2026-12-05T12:34:04Z
---

## Notes

Maintainer decision (2026-12-05): rename the harness flag `--main-red-fix` to `--repairs-base`, because Holon is
fractal: a flow's base is `main` for a top-level intent but the parent plan branch for a child intent, and a red parent
branch should hold its other children too. Engine side logged as bean 0754.

## Acceptance

- [x] `--main-red-fix` renamed `--repairs-base <bean>` in `run_holon_flow.py`; `--main-red-fix` kept as a hidden
      (`argparse.SUPPRESS`) deprecated alias mapping to the same destination, for the resume of bean 0737's flow.
- [x] Step `preflight:main-ci` renamed `preflight:base-ci`; `flow_main_ci.py` renamed `flow_base_ci.py`.
- [x] Invariant `flow-refuses-red-target-main` renamed `flow-refuses-red-base` in `.agents/invariants.yml`.
- [x] Tests moved to `tests/test_flow_base_ci.py`, including the alias and base-branch tests.
- [x] Docs updated (`holon_flow/SKILL.md`, `post_pr_merge/SKILL.md`).
- [x] The gate checks CI on the flow's base branch where the wrapper can tell it.

## Resolution

Done in the harness. `flow_base_ci.py` adds `flow_base_branch(intent)`: the intent's `target_branch` (prefixes
`refs/heads/`, `refs/remotes/origin/`, `origin/` stripped), else `main`; `base_red_refusal` reads that branch's head and
check runs (ref URL-quoted, slashes kept), so a child intent on `P-.../_` is gated on its parent plan branch.
`run_holon_flow.py` runs it as `preflight:base-ci` and passes `repairs_base`. Limitation (recorded in 0754): a
`--target-worktree` other than `main` does not reveal the base (flow worktrees are cut `--no-track`), and children
decomposed inside `holon flow` never pass through the wrapper; both keep `main` or are ungated until the engine field
lands. New tests in `tests/test_flow_base_ci.py` (32; all failed before: module `flow_base_ci` missing): red parent
branch refuses, green parent passes, base from `target_branch`, `run_flow` checks the intent's base, both flags forward
to `repairs_base`, alias hidden from `--help`. Invariant entry `flow-refuses-red-base` lists the new tests. Full suite:
623 passed.
