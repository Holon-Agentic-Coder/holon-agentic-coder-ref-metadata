---
# holon-agentic-coder-ref-metadata-0580
title: "Brief builder: resolve slug, PR state and time from live state, embed the standing preamble"
status: completed
type: task
priority: high
tags:
  - harness
  - coordination
  - subagents
created_at: 2026-11-26T23:51:36Z
updated_at: 2026-12-09T23:12:56Z
---

## Evidence (coordinator failure ledger, repeated categories)

- `brief` is the most repeated category: CF-0012, 0013, 0014, 0015, 0018, 0019 (6 of 22). `verification` x4 (CF-0008,
  0011, 0017, 0022), `readiness-check` x3, `bookkeeping` x3.
- CF-0019: post-merge brief carried a slug from memory (`main-push-tree-gate`; real head `main-push-superseded-skip`).
  CF-0007: figures copied from a previous brief. CF-0018: wrapper run inline despite the skills rule. This audit's own
  brief had to be told timestamps and git safety again; bean 0556 put the preamble in text but each brief still re-types
  it.

## Change

- `.agents/scripts/make_brief.py <kind> <pr-number>` for post-merge, resume, audit and review briefs: reads
  `gh pr view --json headRefName,state,mergedAt`, derives slug and worktree, checks the PR is not queued or merged
  before a resume brief (CF-0021), embeds the git-safety and clock preamble verbatim, and prints the clock-read time.
- Coordinator uses it instead of free text; the skill names it.
- Test: a merged PR yields a post-merge brief with the head-branch slug and refuses a resume brief.

## Expected gain

Removes the largest recurring failure category by construction. Cost: one script, tests, skill text.

## Superseded in part by holon-agentic-coder-ref-metadata-0590

The intent half of this bean (the brief must carry intent state) is covered by bean 0590: the slot keeper and launchers
call `--bean` only. The brief-state half stays here.

## Notes

- 2026-12-09T14:42:37Z: Audit 2026-12-09T14:37:43Z (docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md): CF-0176: two
  flow drivers (0424 slice 4, 0603 slice 2) stopped before launch because the launch brief still required main green,
  named a stale base sha (bd506a63) and told them to stop on an image mismatch after the wrapper had gained
  preflight:base-ci waiting and preflight:runner-image rebuilds (~30 min of slot time on two slots). The brief builder
  should derive its preconditions from the wrapper (list only checks the wrapper does not do) and resolve the base sha
  at launch time.
- 2026-12-09T21:58:57Z: Fifth-merge audit 2026-12-09T21:53:21Z (docs/ecosystem-audit-report-2026-12-09T21-53-21Z.md):
  CF-0179 (18:18Z) repeats CF-0176 (14:32Z) in the same category (brief) within 4 hours. A launch brief again blocked on
  a main CI job that was runner capacity (cancelled with no runner), after CF-0176 had recorded that briefs must not
  carry preconditions the wrapper handles. A ledger rule broken twice in one day needs this bean (preconditions derived
  from the wrapper, never hand-written). The audit recommends it go ahead of new feature beans.

## Resolution

Delivered `.agents/scripts/make_brief.py <post-merge|resume|review|launch|audit>` (tests `tests/test_make_brief.py`,
invariant `brief-builder-live-state`). PR kinds read `gh pr view --json headRefName,state,mergedAt,autoMergeRequest`,
derive the flow slug from the `I-<n>-<slug>/` head and the worktree `apps/<repo>/flow-<slug>`, refuse a resume of a
merged or queued PR and a post-merge brief for an unmerged one (exit 1), and fail closed on a `gh` failure (exit 2).
Every brief prints a clock-read UTC time and embeds the `.agents/subagents.md` standing preamble verbatim (read at build
time, refused when the section is missing). Launch and resume briefs list the checks `run_holon_flow.py` runs itself,
derived from its `*_refusal(` calls (a test fails when the wrapper gains a check with no description), state the
runner-capacity rule (CF-0176, CF-0179) and the awaited-launch rule (CF-0177, CF-0181), and name no base sha (the
wrapper resolves it at launch). coordination.md, subagents.md and the holon_flow SKILL.md name the builder.
