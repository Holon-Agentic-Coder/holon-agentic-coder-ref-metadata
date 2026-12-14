---
# holon-agentic-coder-ref-metadata-0411
title: "Harness instructions contradict each other on runner switching, model ladders and file size"
status: completed
type: bug
priority: high
tags:
  - harness
  - instructions
  - agents
created_at: 2026-11-24T11:00:00Z
updated_at: 2026-12-13T14:34:32Z
---

## Why

Subagents read different files and get different answers. The audit protocol asks for instructions that contradict each
other.

## Evidence

Logged by the self-improvement audit of 2026-11-24 (first audit, period 2026-11-21 to 2026-11-24T11:00Z). The scripts
and their output are in the git-ignored audit folder `todo/self-improvement-audit-2026-11-24/`.

1. **Switching runner on a quota limit.** `.agents/holon-flow.md` ("Cross-Runner Fallback ... automatically switch
   `--agent`"), `.agents/instructions.md` ("Cross-Runner Continuation") and `.agents/workflows.md` (same) say switch
   automatically; `.agents/skills/holon_flow/SKILL.md` ("No Cross-Runner Switch: never switch `--agent` ... on your
   own") says never. The maintainer's word is the skill's: stay on the Claude ladder and ask before switching runner.
2. **Model ladders written out in eight places** (`AGENTS.md`, `.agents/holon-flow.md`, `.agents/instructions.md`,
   `.agents/workflows.md`, `.agents/coordination.md`, `.agents/subagents.md`, `.agents/skills/holon_flow/SKILL.md`,
   `.agents/skills/pr_review_loop/SKILL.md`). The Antigravity default changed from `gemini-4-argon` to `gemini-4-neon`
   on 2026-11-24 and had to be edited in each; the next change will miss one.
3. **Which runner a flow uses by default.** `AGENTS.md` says `antigravity-agent` for all Holon coding tasks; the Claude
   ladder in `.agents/holon-flow.md` and the flow practice of 2026-11-23/24 put `claude-fable-5-2` first. A subagent
   cannot tell which applies.
4. **File size.** `.agents/engineering-rules.md` rule 15 calls 200 lines "a recommended guideline ... rather than a
   rigid hard rule"; the module budgets are enforced and force splits, and the target's review prompt flags any growth
   of a file over 1,000 lines as Important (25 findings in the period). Three different limits.

## Proposed change

- One canonical section per rule (runner and model ladder in `.agents/model-tiers.md` or `.agents/holon-flow.md`, file
  size in `.agents/engineering-rules.md`); every other file links to it and states nothing of its own.
- Runner switching: write the maintainer's rule (ask first) in the canonical place and delete the automatic-switch text.
- File size: state the three limits as they are enforced (200-line guideline, enforced module budgets, no growth over
  1,000 lines) in rule 15.

## Expected gain

Fewer wrong launches and wrong fallbacks by subagents; one edit per future change instead of eight.

## Cost

Small harness-only edit.

## Notes

- 2026-12-09T12:02:29Z: Audit 2026-12-09T11:58:40Z: a haiku flow driver halted after the sleep on two session memory
  notes: flow-model-fable.md still says every flow runs claude-fable-5-2 (superseded only in the MEMORY.md index line,
  not in the note), and claude-agent-oauth-route.md named ~/.holon/secrets/claude-oauth-token, which is absent while
  every claude-agent launch authenticates through the environment or keychain (preflight:auth-env ok, 0.1 s). Runner,
  model and auth policy now live in four layers (AGENTS.md, .agents/*.md, skills, session memory). Add: one checked-in
  runner policy (agent, model, ladder, valid-until, approval reference) that run_holon_flow.py reads as its default, so
  briefs pass no model and drivers never decide model or auth from notes; the wrapper's auth-env pre-flight is the only
  auth check a driver relies on.

## Audit evidence, 2026-11-25T05:45Z (self-improvement audit, fifth merge #288 to #299)

- Item 2 happened. `AGENTS.md` (hard rule, committed) still says "`antigravity-agent` with `gemini-4-argon` ... then
  `gemini-4-hydrogen` → `gemini-3.8-flash`" (maintainer, 2026-11-22). `.agents/holon-flow.md` lines 67 to 68 say
  `gemini-4-neon` first, then `gemini-4-argon`. Every Antigravity flow in the period ran `gemini-4-neon` (ledger `model`
  and `review_model` fields on #288 to #307).
- The same split shows up across sessions: rules held only in Claude Code's private memory never reach the Antigravity
  session (Bean 0459).

- Progress (2026-11-25): aligned with the skill's "No Cross-Runner Switch" and the maintainer's rule of 2026-11-23 (stay
  on the runner's ladder, ask before switching): `.agents/holon-flow.md`, `.agents/instructions.md`,
  `.agents/workflows.md`, `.agents/coordination.md` section 5 and the PR driver note in the review-loop skill.

- Item 3 follow-up (2026-11-26): Bean 0483 measures runner and model wall time on comparable flows to choose the
  default.

## Resolution

Consolidated runner switching, default runner/model ladder, and file-size rules into single canonical sections with
links across all harness docs and skills:

- **Canonical runner, model ladder & No Cross-Runner Switch**: added `Default Runner, Model Ladder & Quota Fallback` in
  `.agents/holon-flow.md` (`antigravity-agent` default matching `AGENTS.md` and `run_holon_flow.py`; active-runner
  ladder fallback; ask maintainer before switching `--agent`).
- **Contradictions & duplicates fixed**:
  - `.agents/skills/run_247/SKILL.md`: removed `or switch runner` on exit 1; now points to `.agents/holon-flow.md`
    (never switch runner without maintainer approval).
  - `.agents/skills/holon_flow/SKILL.md`: removed `(or claude-agent)` from `Default agent`, replaced
    `--agent <new_agent>` with `--agent <agent>`, and linked duplicated ladder/switch sections to
    `.agents/holon-flow.md`.
  - `.agents/instructions.md`, `.agents/workflows.md`, `.agents/coordination.md`, `.agents/subagents.md`,
    `.agents/model-tiers.md`, `.agents/skills/pr_review_loop/SKILL.md`, and
    `.agents/skills/pr_review_loop/FLOW_PR_DRIVER.md`: replaced duplicated ladder/switch prose with links to
    `.agents/holon-flow.md` and `.agents/model-tiers.md`.
- **Canonical file-size limits**: updated `.agents/engineering-rules.md` Rule 15 to state all three tiers cleanly
  (200-line decomposition guideline and `holon-coherence` default, enforced `module_budgets.json` and harness
  `check_code_shape.py` 350/900-line limits, and no growth over 1,000 lines in target reviews); turned
  `.agents/rules.md` Rule 7 into a link to Rules 15 & 16.
- **Regression test & verification**: added `tests/test_harness_doc_consistency.py`; verified with Prettier,
  `node .agents/scripts/validate-links.js`, `check_code_shape.py`, `check_self_explaining.py`, `ruff`, `mypy`, `ty`, and
  `uv run pytest`.
