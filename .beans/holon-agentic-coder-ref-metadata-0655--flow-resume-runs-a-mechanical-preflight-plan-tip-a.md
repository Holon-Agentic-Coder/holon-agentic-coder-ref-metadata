---
# holon-agentic-coder-ref-metadata-0655
title: "Flow resume runs a mechanical preflight: plan-tip ancestry and the target pre-push gates on flow artifacts"
status: todo
type: task
priority: high
tags:
  - harness
  - flow
created_at: 2026-12-01T04:01:12Z
updated_at: 2026-12-01T04:01:12Z
---

## Notes

### Evidence (fifth-merge audit, 2026-12-01; coordinator ledger repeats)

- Resume-checkpoint repeat: `CF-0061` (2026-11-27) and `CF-0086` (2026-12-01) are the same failure, a resume from a plan
  branch cut before a fix on `origin/main`; the rule was already recorded and was broken again. Bean `0619` had to be
  re-cut (14.9 min between the first launch and the re-cut, plus an 8 min executor hang), and bean `0519` was re-cut
  again today (`0519-old-checkpoint-20261201T035156Z.json`).
- Readiness-check repeat: `CF-0084`, `CF-0085` and `CF-0088` are the same failure three times, a resume or a PR declared
  ready without running the gate list the target runs. Cost on PR #96 alone: review iterations 2 to 11 today, 157 min of
  logged reviewer time on claude-fable-5-2, with no consensus.
- The rules exist only as ledger text and brief wording; nothing runs them. `.agents/scripts/pr_readiness.py` covers the
  harness PR, not a flow resume.

### Proposed Change

Add `.agents/scripts/resume_preflight.py` and call it from `run_holon_flow.py` before any `--checkpoint` resume:

1. `git merge-base --is-ancestor` of the recorded base against `origin/main`; when the plan predates `origin/main` and
   the resume enters Stage 3, the script stops and tells the caller to re-cut.
2. On the flow worktree, read-only: `uv run ruff format --check`, `uv run ruff check` and `npx prettier --check` over
   the files the branch changed. Each failing path is compared with the intent scope and the plan touch set; a failure
   outside both stops the resume and names the file.
3. The result is written next to the state file, and the wrapper refuses to launch on a failed preflight unless an
   override flag names the accepted failure.
4. Register the check in `.agents/invariants.yml`.

### Expected gain and cost

- Gain: the two most repeated coordinator failures of this session stop costing runs (about 32 + 75 + 75 min of Stage 4
  in `CF-0085`, `CF-0087`, `CF-0088`, and one re-cut each for `0519` and `0619`). Cost: one script of about 150 lines
  with tests; under one minute per resume.

## Acceptance Criteria

- [ ] A resume whose plan tip predates `origin/main` and enters Stage 3 is refused with a re-cut instruction.
- [ ] A resume whose branch holds a ruff or Prettier failure outside the scope and touch set is refused and the file is
      named.
- [ ] `run_holon_flow.py` calls the preflight on every checkpoint resume; tests cover both refusals under
      `uv run pytest`.
- [ ] The check has an entry in `.agents/invariants.yml`.

## Resolution
