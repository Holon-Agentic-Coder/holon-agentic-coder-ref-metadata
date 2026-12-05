---
# holon-agentic-coder-ref-metadata-0770
title:
  "Engine formats flow plan markdown with prettier@latest while coherence CI pins prettier@3.8.4, and the Stage 4
  resolver still refuses plans/ as out of touch set"
status: todo
type: task
priority: normal
created_at: 2026-12-05T14:00:03Z
updated_at: 2026-12-05T14:00:03Z
---

## Notes

Engine bug (holon-agentic-coder sandbox_executor, Stage 3/4 artifact formatting and resolver scope), seen on
holon-coherence PR #135 (flow coh-exit-boundary-ret-typing-v2). The fix delivered by HAC PR #596 (bean 0720) does not
hold for holon-coherence.

### Evidence

- Engine commit 08bb59f "style(plan): format the flow's own plan and execution notes for lint-md" formatted
  plans/I-1796477117-coh-exit-boundary-ret-typing-v2/P-1796477147-CLA-CO5.5.md with
  `calibration_format.CI_MATCHING_PRETTIER = ("npx", "--yes", "prettier@latest")` (3.10.2 passes the file), but
  holon-coherence `.github/workflows/test-hygiene.yml` pins `npx --yes prettier@3.8.4 --check "**/*.md"`, which wants
  `P(success) \* Impact` (line 53) and blank lines after nested lists (lines 219/285/358/430/614). The two versions
  disagree, so the hygiene job fails on every head.
- The Stage 4 resolver answered FIND-CI-001..003 in iterations 1-3 with "requires out-of-touch-set edit: plans/..." and
  did not format the file, although PR #596 was meant to let it repair the flow's own plans/ and executions/ markdown.
  Consensus stays blocked ("finding(s) without a resolver outcome"), so the loop runs toward iteration 25. Every other
  hygiene step and the full test suite (2352 passed) are green. Log: todo/flow-coh-exit-boundary-ret-typing-v2.log,
  13:43:57Z-13:58:09Z.

## Acceptance

- The flow formats its own plan and execution markdown with the Prettier version the target repository's CI pins (read
  from the target's workflow or package.json), falling back to latest only when the target CI is unpinned. Test covers a
  target pinning prettier@3.8.4.
- The Stage 4 resolver formats the flow's own plans/ and executions/ markdown when a CI lint-md failure names them, in
  holon-coherence as well as holon-agentic-coder, instead of rejecting it as out of touch set. Test covers it.

## Resolution
