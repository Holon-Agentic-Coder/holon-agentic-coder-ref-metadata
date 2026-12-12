---
# holon-agentic-coder-ref-metadata-0770
title:
  "Engine formats flow plan markdown with prettier@latest while coherence CI pins prettier@3.8.4, and the Stage 4
  resolver still refuses plans/ as out of touch set"
status: completed
type: task
priority: high
created_at: 2026-12-05T14:00:03Z
updated_at: 2026-12-06T23:18:51Z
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
- 2026-12-06T21:18:19Z: Fifth-merge audit 2026-12-06: recurred on COH #140 (14.1m iter 1 halt, fixed by 52b803c4
  prettier@3.8.4) and COH #141 (9.6m iter 1 halt, fixed by f42107fd prettier@3.8.4) even after style(plan) ran; COH #135
  also closed 20-iter loop after 8f89d6d5.
- 2026-12-06T21:38:05Z: Launched flow hac-prettier-pinned-plan-format (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T23:09:20Z: PR #621 (hac-prettier-pinned-plan-format, head 411f62a4) verified READY: consensus APPROVED on
  46e61f5e, Stage 5 calibrated (P-1796593758-ANA-G4N_calibration.md, EV pred 71.51 / actual 74.92, delta +3.41), 18/18
  CI green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions, test files <=651L < 900L; awaiting maintainer
  merge (expanded 7-PR batch check queued).

## Acceptance

- The flow formats its own plan and execution markdown with the Prettier version the target repository's CI pins (read
  from the target's workflow or package.json), falling back to latest only when the target CI is unpinned. Test covers a
  target pinning prettier@3.8.4.
- The Stage 4 resolver formats the flow's own plans/ and executions/ markdown when a CI lint-md failure names them, in
  holon-coherence as well as holon-agentic-coder, instead of rejecting it as out of touch set. Test covers it.

## Resolution

Delivered via [PR #621](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/621)
(`hac-prettier-pinned-plan-format`) and merged into `main` (`f11e4da0`, full SHA
`f11e4da07e00d814674503da1564092ffca9736b`):

- **Merge-Time Readiness (`pr_readiness.py --record`)**:
  `READY: PR #621 (Holon-Agentic-Coder/holon-agentic-coder) — head 411f62a4 (gates: consensus=ok, calibration=ok, pipeline=ok)`;
  review `APPROVED` on `46e61f5e`; 18/18 CI checks `SUCCESS`; Stage 5 calibration `calibrate=success`
  (`plans/I-1796593139-hac-prettier-pinned-plan-format/P-1796593758-ANA-G4N_calibration.md`).
- **Key Architectural Deliverables**:
  - Updated `apps/sandbox-executor/src/sandbox_executor/calibration_format.py` to detect pinned Prettier versions from
    target repository `.github/workflows/*.yml`/`*.yaml` (`prettier@<version>`) and `package.json`
    dependencies/devDependencies, preferring the pinned Prettier version and falling back to unpinned/latest only when
    unpinned.
  - Updated `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_markdown_gate.py`,
    `entrypoint/review_loop_prompt.py`, `entrypoint/review_loop_commit.py`, and `plan_artifact_format.py` so the Stage 4
    resolver can edit and format the flow's own active `plans/` and `executions/` markdown using the target repository's
    Prettier check/write command while still rejecting edits to other intents' artifacts or unrelated out-of-touch-set
    files.
- **Verification & Tests**: Added hermetic tests in `apps/sandbox-executor/tests/test_calibration_format.py`,
  `apps/sandbox-executor/tests/test_review_markdown_gate.py`, and
  `apps/sandbox-executor/tests/flow/review/test_resolver_touch_set.py` covering `prettier@3.8.4` detection, unpinned
  fallback, and Stage 4 resolver repair of own `plans/`/`executions/` markdown; 18/18 PR CI checks (`unit`,
  `integration`, `hygiene`, `build`, `scan`, `CodeQL`, `self-doc-behavior`) passed.
- **Holon Flow Traversal**: All 5 stages (Intent `I-1796593139-hac-prettier-pinned-plan-format` -> Plan
  `P-1796593758-ANA-G4N` -> Execute `E-1796594058-ANA-G4N` -> Review Loop 2 iterations -> Calibration) completed
  successfully.
