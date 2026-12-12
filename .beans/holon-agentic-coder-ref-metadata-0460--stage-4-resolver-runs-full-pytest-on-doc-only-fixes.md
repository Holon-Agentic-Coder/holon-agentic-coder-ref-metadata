---
# holon-agentic-coder-ref-metadata-0460
title: "Stage 4 resolver runs full 7,800+ pytest suite twice and even on Markdown/bookkeeping-only fixes"
status: completed
type: feature
priority: high
tags:
  - flow
  - stage-4
  - resolver
  - performance
  - holon-agentic-coder
created_at: 2026-11-25T06:05:00Z
updated_at: 2026-12-09T14:35:52Z
---

# Stage 4 resolver runs full 7,800+ pytest suite twice and even on Markdown/bookkeeping-only fixes

## Problem

In `apps/holon-agentic-coder/main/apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py`, the Stage 4
resolver incurs unnecessary full test runs on two paths:

1. **Unconditional full test run on non-code diffs:** `_verify_before_push` (`review_loop.py:295-324`, line `315`)
   always invokes `uv run task test` even when the resolver only edited Markdown/bookkeeping files (such as formatting a
   plan file with Prettier, updating `executions/` or `plans/`, or fixing a docstring/YAML nit covered by
   `lint`/`run_markdown_gate`).
2. **Duplicate execution of the full suite on code fixes:** `_build_resolver_prompt` (`review_loop.py:389, 397`)
   instructs the resolver agent to run `uv run task lint` and `uv run task test` locally before marking findings
   `applied`, after which `_verify_before_push` (`review_loop.py:306-315`) immediately re-runs `uv run task lint`,
   `run_markdown_gate`, and the entire `uv run task test` suite again before committing and pushing.

## Evidence (2026-11-25T06:05Z audit, #300-#304 & #309)

- **`PR #309` (`0438`, `calibration-merge-adapted-file`):** After `3/3` reviewers `APPROVED (0/0/0)` at `05:40:16Z`,
  Stage 4 blocked solely on unformatted Markdown
  (`plans/I-1795584436-calibration-merge-adapted-file/P-1795584464-CLA-CO5.5.md`, `Test - Hygiene` run `45554742211`
  failed at `05:37:27Z`). Dispatching the resolver (`05:40:17Z`) to format one `.md` file (`89eae143`) took
  **`6.58 min`** before committing ledger rows at `05:47:06Z`
  (`checkpoint-calibration-merge-adapted-file.json:878-888`), triggering `26eca98f` / `4ded0b14` (`9.95 min` CI) and a
  `10.15 min` full Iter 2 re-review (`05:47:26Z..05:57:35Z`).
- **`PR #308` (`workspace-survival-job-parallel`):** Iter 3 doc-only fix (`ebb688d6`, `05:16:12Z`) likewise ran a
  multi-minute resolver pass, and Iter 4 resolver (`05:25:12Z..06:02Z+`, container `d7a5f5ec82a1`) stayed live `37+ min`
  inside `claude-opus-5-5` + pytest verification loops (related: Bean `0430`).

## Proposed Change

1. **Diff-scoped pre-push gate in `_verify_before_push` (`review_loop.py:295-324`):** Inspect
   `git diff --name-only <base>..HEAD` plus working-tree changes; when every file modified by the resolver is
   documentation/Markdown/bookkeeping (`*.md`, `plans/`, `executions/`, `holon-knowledge/`), run `run_markdown_gate`
   (Prettier) and `uv run task lint-docs` (or fast doc/hygiene checks) and skip `uv run task test`.
2. **Avoid redundant back-to-back full test runs:** Either delegate final test verification exclusively to
   `_verify_before_push` with targeted pytest guidance for the agent prompt (or reuse a clean verified-head marker
   written when the resolver ran `uv run task test` without subsequent edits), so the full `uv run task test` suite runs
   at most once per resolver turn on Python/workflow edits and zero times on doc-only edits.
3. Add unit tests covering `_verify_before_push` doc-only skipping vs Python/workflow full verification.

## Expected Gain

- Saves **`~3–6 min`** wall time on every doc/Markdown-only Stage 4 resolver pass (like `#309`'s `6.58 min` formatting
  pass) and **`~2–3 min`** on every code resolver pass that currently runs `uv run task test` twice.
- Combines cleanly with Bean `0407` (skip unneeded full re-review when only hygiene/bookkeeping changed).

## Cost

Small: scoped diff check in `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py` + unit tests via
`holon flow` (`holon-agentic-coder`).

## Notes

- Target repo change through `holon flow` (`holon-agentic-coder`).
- Related: Bean `0407` (skip full re-review when nothing reviewable changed), Bean `0430` (resolver turn budget &
  test-loop watchdog), Bean `0442` (Stage 2/5 Prettier timeouts causing `#309` hygiene failure).
- 2026-12-09T11:04:40Z: Audit 2026-12-09T11:01:04Z, six HAC flows (#696-#700, #703): resolver turns took 45.3, 49.3,
  50.8, 52.3, 52.7, 58.1, 66.4 and 81.8 min (median 52.5 min, eight turns; all on claude-opus-5-5 except the 81.8 min
  one, which spent about 21 min on claude-fable-5-2 before the step-down), for findings that were mostly nits (1
  important). Each turn ends in a full host-side pre-push suite: 1,073 s for 14,335 tests on
  hac-ci-wait-queue-run-seconds (03:18:00Z), which failed 4 tests (test_sync_points) and cost a second 52.7 min resolver
  turn. With selective pre-push tests (affected tests first, the full suite left to CI) each resolver turn would be
  about 18 min shorter.
- 2026-12-09T12:13:50Z: Slice 1 drafted on HAC origin/main a5a8fb32: todo/intent-0460-hac-resolver-docs-skip-tests.json
  (touch set entrypoint/review_loop.py, entrypoint/resolver_doc_only.py new, tests/test_review_markdown_gate.py).
  _verify_before_push still runs lockfile, lint and the Markdown gate, then skips 'uv run task test' when every resolver
  change is a .md file outside src/tests/holon-config/scripts/.github directories. Prototyped in a throwaway detached
  worktree: full suite failed only test_test_failure_after_clean_markdown_keeps_its_message (doc-only edit, now skipped;
  intent adds a code change to it) plus Docker-image tests; 61 gate/resolver tests pass after the fix; task lint green.
  holon intent-check Missing none (exit 1 on advisory proposals only); launch_readiness exit 0; intent_coverage COVERED.
  Selective tests for code changes are a later slice. Not launched.
- 2026-12-09T14:07:02Z: PR #713 (HAC) head f92b45918417da2f006ab68b010f6de26fb48c75; Stage 4 consensus APPROVED 3/3
  (0/0/0); calibrated (plans/I-1796818542-hac-resolver-docs-skip-tests/P-1796818571-CLA-CO5.5_calibration.md,
  /calibrated branch); merged-head CI green; model claude-opus-5-5 via claude-agent; PR merged by maintainer thomashan
  2026-12-09T14:01:56Z
- 2026-12-09T14:35:52Z: PR #713 merged 2026-12-09T14:01:56Z (merge e66753a8); calibration
  plans/I-1796818542-hac-resolver-docs-skip-tests/P-1796818571-CLA-CO5.5_calibration.md is on origin/main; main CI green
  on e66753a8. The E-1796818760-CLA-CO5.5/calibrated branch is kept, so #713 is not pruned yet.

## Acceptance (slice 1: a documentation-only resolver turn skips the pre-push test suite)

- A Stage 4 resolver turn whose only changes are Markdown files outside src, tests, holon-config, scripts and .github
  directories runs the lockfile check, lint and the Markdown gate but not 'uv run task test', and logs that the test
  suite is left to CI.
- A resolver turn that changes any other file, a Markdown file under a src, tests, holon-config, scripts or .github
  directory, or nothing, runs the full pre-push test suite exactly as today.
- A lint or Markdown gate failure still blocks a documentation-only change.

## Resolution

Delivered via [PR #713](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/713) and merged into `main`
(`e66753a8`):

- **Key Architectural Deliverables**: the Stage 4 resolver skips the full `uv run task test` pre-push run on
  Markdown-only turns outside code, test, config, script and workflow directories; code turns run the full suite as
  before.
- **Verification & Tests**: merged-head CI green on `e66753a8`; `pr_readiness.py --record` shows consensus APPROVED 3/3
  and calibration present.
- **Holon Flow Traversal**: all 5 stages completed (calibration
  `plans/I-1796818542-hac-resolver-docs-skip-tests/P-1796818571-CLA-CO5.5_calibration.md` is on `origin/main`); the PR
  merged at 14:01:56Z, before the flow wrapper ended at 14:03:27Z.
- **Prune**: PR #713 is not pruned yet; its `E-1796818760-CLA-CO5.5/calibrated` branch is kept on purpose.
