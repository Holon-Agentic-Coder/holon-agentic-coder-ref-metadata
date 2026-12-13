---
# holon-agentic-coder-ref-metadata-0942
title: "Harness: generic runtime-agnostic subagent dispatch recipes so review skills do not depend on Antigravity"
status: completed
type: task
priority: normal
created_at: 2026-12-12T03:52:09Z
updated_at: 2026-12-13T14:09:32Z
---

## Notes

## Acceptance

- `.agents/subagents.md` carries a per-runtime dispatch recipe table with a concrete, copy-pastable spawn command for
  AGY, Claude Code, Codex, and pi/CLI-only agents (print-mode one-shot child, fresh context, isolated session dir,
  timeout wrapper, serial dispatch on local runtimes, completion by process exit plus on-disk artifact).
- `.agents/skills/pr_review_loop/SKILL.md` Step 0 orchestrator spawn and `.agents/skills/pr_reviewer/SKILL.md`
  reviewer-ensemble spawn name the runtime-agnostic mechanism (recipes from `.agents/subagents.md`) instead of
  hardcoding `invoke_subagent`, keeping the AGY parameters as the AGY recipe only.
- `.agents/skills/pr_review_loop/LOCAL_RUNTIME.md` §2 includes the concrete pi child-session launch command so a local
  orchestrator never has to improvise the spawn.
- No skill or doc regresses an existing AGY instruction; the AGY path stays byte-equivalent in behaviour.

## Detail

The review skill chain (`pr-review-loop` → `pr-reviewer` → `pr-review-resolver`) and `.agents/subagents.md` document AGY
`invoke_subagent` as the concrete spawn mechanism; every other runtime gets only a generic sentence ("spawn 3 isolated
child sessions or task threads") with no actionable recipe. On a pi/local-LLM session with no Antigravity quota, the
skills cannot be executed as written — PR #796 stalled for exactly this reason.

`pi` offers everything a child session needs natively: `pi -p` (non-interactive print mode, fresh context per
invocation, write-capable tool suite), `--model`/`--provider` pinning, `--session-dir` isolation, and process exit as an
unambiguous completion signal paired with the existing report-first discipline in `pr_review_loop/LOCAL_RUNTIME.md`.

## Resolution

- Completed the runtime-agnostic subagent dispatch recipes in `.agents/subagents.md`, adding
  `--session-dir <session_dir>` isolation to the `pi -p` child-session recipe alongside fresh context,
  `timeout <budget_s>`, `</dev/null`, serial dispatch on local backends, and completion by process exit plus on-disk
  report.
- Aligned `.agents/skills/pr_review_loop/SKILL.md` (Principle 13, Step 0, Phase A0),
  `.agents/skills/pr_review_loop/LOCAL_RUNTIME.md` §2, and `.agents/skills/pr_reviewer/SKILL.md` (Step 3) with the
  `.agents/subagents.md` dispatch recipes and `--session-dir <session_dir>` `pi` command while keeping all AGY
  `invoke_subagent` instructions unchanged.
- Added `test_runtime_agnostic_dispatch_recipes_cover_all_runtimes_without_regressing_agy` in
  `tests/test_pr_review_loop_convergence.py`.
