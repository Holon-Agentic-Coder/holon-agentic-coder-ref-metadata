---
# holon-agentic-coder-ref-metadata-0677
title:
  "HAC: decompose review_loop, local_test_finding, resolver, review_report, and merged_head_gate CC hotspots to <= 15
  and remove complexity noqa"
status: completed
type: task
priority: high
tags:
  - holon-agentic-coder
  - ecosystem-audit
  - complexity
  - refactor
created_at: 2026-12-03T07:29:08Z
updated_at: 2026-12-03T21:19:19Z
---

## Problem

At `holon-agentic-coder@f009800b7`, Aspect 3 (`Complexity & Control Flow`) sits at `7.0 / 10` (`max_cc=51`,
`noqa_comments=29`). After `#494` cut `flow/review/loop.py` from `CC=222` to `19`, the remaining top complexity hotspots
outside `entrypoint/planner.py:main` (`0531`) and `flow/stages/review.py:_run_review_stage_body` (`0192` Slice 2) are
`entrypoint/review_loop.py` (`_run_resolver_mode` `CC=29`, `_run_main` `CC=29`, `_commit_resolution` `CC=25`,
`_load_resolver_findings` `CC=24`), `flow/review/local_test_finding.py:parked_record_from_ci_status` (`CC=27`),
`flow/review/resolver.py:_run_resolver_pass` (`CC=25`), `review_report.py:_disposition_from_mapping` (`CC=25`), and
`flow/review/merged_head_gate.py:_poll_head` (`CC=23`).

## Proposed Change

Decompose each listed hotspot into cohesive step helpers with cyclomatic complexity `<= 15` and nesting depth `<= 4`
without introducing shallow pass-through wrappers, remove the complexity `# noqa` suppressions on those functions, and
keep all unit tests green in small disjoint per-module slices via Holon flow.

## Acceptance Criteria

- [x] Each listed function in `entrypoint/review_loop.py`, `flow/review/local_test_finding.py`,
      `flow/review/resolver.py`, `review_report.py`, and `flow/review/merged_head_gate.py` is decomposed to `CC <= 15`
      and nesting `<= 4` without shallow pass-through wrappers.
- [x] Complexity `# noqa` escapes on those functions are removed.
- [x] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Notes

- Target repository: `holon-agentic-coder` (`origin/main@f009800b7`).
- Source: `/ecosystem-audit` Aspect 3 gap (`7.0 / 10 -> 9.5+ / 10`).

## Resolution

- **Slice 1 ([PR #507](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/507), merged into `main` as
  `73540f2ce053608a521bbfdf5c3686dec973d4df` at `2026-12-03T13:19:05Z`):** Decomposed `_run_resolver_mode`, `_run_main`,
  `_commit_resolution`, and `_load_resolver_findings` in `entrypoint/review_loop.py` to `CC <= 15` / nesting `<= 4` and
  dropped `# noqa: C901, PLR0915`. Worktree and branches pruned.
  - **Readiness (`pr_readiness.py 507 --record`)**: Head `553f97699b7cc63a2ce200e6e1387906c84ee8f9`, Consensus
    `APPROVED` (`df70bd9b`), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796298028-hac-decompose-entrypoint-review/P-1796298053-ANA-G4N-2_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Slice 2 ([PR #514](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/514), merged into `main` as
  `8c506ffbc4` at `2026-12-03T21:04:37Z`):** Completed all 5 stages (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-0677-hac-decompose-review-hotspots-s2.json`) decomposing `flow/review/local_test_finding.py`,
  `flow/review/resolver.py`, `review_report.py`, and `flow/review/merged_head_gate.py` to `CC <= 15` / nesting `<= 4`
  and removing `# noqa` escapes.
  - **Readiness (`pr_readiness.py 514 --record`):** Head `06d118d594b4b838fd2a0cf8d7efe51f1f59da94`, Consensus
    `APPROVED` (`ebc9ec26`, 3/3 reviewers), `18/18` CI `SUCCESS`, Stage 5 calibration at
    `plans/I-1796302011-hac-decompose-review-hotspots-s2/P-1796302043-ANA-G4N-2_calibration.md`,
    `gates: consensus=ok, calibration=ok, pipeline=ok`. Worktree `flow-hac-decompose-review-hotspots-s2`, local/remote
    branches, and state file pruned. Bean completed.
