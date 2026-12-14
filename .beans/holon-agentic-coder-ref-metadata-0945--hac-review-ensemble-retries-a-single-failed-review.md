---
# holon-agentic-coder-ref-metadata-0945
title:
  "HAC: review ensemble retries a single failed reviewer on transient provider or tool errors before halting Stage 4"
status: todo
type: bug
priority: high
tags:
  - holon-agentic-coder
  - review
  - reliability
created_at: 2026-12-13T13:41:26Z
updated_at: 2026-12-13T17:13:09Z
---

## Notes

- Evidence (`CF-0215`, `todo/flow-hac-plan-touch-set-dir.log`, `todo/flow-coh-ty-beside-mypy-v2.log`,
  `apps/sandbox-executor/src/sandbox_executor/review_ensemble.py`):
  - Bean `0938` (`hac-plan-touch-set-dir`, 2026-12-12) halted three times in Stage 4 on
    `pi-agent / Qwen4-35B-A3B-oQ4e-mtp`: Reviewer 1 request timeout (`12:50:31Z`, `2,025.2 s` run), Reviewers 2 & 3
    `Model "Qwen4-35B-A3B-oQ4e-mtp" not found` (`12:50:23Z` on concurrent `coh-ty-beside-mypy-v2` while Reviewer 1
    approved), and Reviewer 2 unrecoverable malformed tool call while Reviewers 1 & 3 approved (`13:44:20Z`, `537.5 s`
    run).
  - Cost: 3 Stage 4 halts and ~27 min of a 2-slot cap wasted on `0938` alone (plus `2,026.6 s` on
    `coh-ty-beside-mypy-v2`), inflating wrapper halt rate (`0.397` HAC / `0.308` COH).
  - In `review_ensemble.py:590,648`, per-reviewer in-place retry only runs on `retry_wait` (quota cooldown); any
    single-reviewer timeout, temporary model-not-found during local server reload, or malformed tool call immediately
    fails the entire ensemble iteration.
- Proposed change: classify transient local-LLM / provider errors in a single reviewer turn (request timeout, transient
  `Model ... not found`, unrecoverable malformed tool call / empty report without a deliberate refusal) and retry that
  single reviewer in place (up to 1–2 attempts with brief backoff) while preserving all completed reviewer verdicts in
  the iteration.
- Expected gain / cost: avoids full Stage 4 container teardown, keeper wait, and resume cycles (~9 min saved per
  transient reviewer blip); small isolated change in `review_ensemble.py` / `review_failure.py` + unit tests.
- 2026-12-13T17:13:09Z: Parked after 2 Stage 3 output-token truncation halts on 925L review_ensemble.py; waiting for
  0746 split of review_ensemble.py.

## Acceptance

- [ ] When a single reviewer fails on a transient provider or local-model error (request timeout, temporary
      model-not-found, malformed tool call) without writing a valid report, `review_ensemble.py` retries that reviewer
      in place (bounded, e.g. 1–2 retries with backoff) before marking the ensemble failed.
- [ ] Completed verdicts from sibling reviewers in the same iteration are preserved across the in-place retry and never
      re-run unnecessarily.
- [ ] Exhausting retries still halts Stage 4 cleanly with the failed reviewer detail and preserves finished reviewer
      results in the checkpoint for resume.
- [ ] Unit tests cover transient single-reviewer failure succeeding on retry and exhausting retries without losing
      sibling verdicts under `uv run pytest`.

## Resolution
