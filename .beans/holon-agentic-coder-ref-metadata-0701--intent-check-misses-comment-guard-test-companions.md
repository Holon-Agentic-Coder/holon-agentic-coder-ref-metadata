---
# holon-agentic-coder-ref-metadata-0701
title: "intent-check misses comment-guard test companions when an intent adds YAML/workflow comments"
status: completed
type: task
priority: normal
created_at: 2026-12-04T03:47:00Z
updated_at: 2026-12-07T02:19:37Z
---

## Notes

Seen on holon-coherence PR #108 (bean 0669): the intent added `# why: vN` comments to workflow `uses:` pins, and Stage 2
halted because `tests/test_repo_self_doc.py` (rejects inline YAML comments) was not in scope. `holon intent-check` did
not propose it as a companion. Coordinator rule CF-0106.

- 2026-12-07T01:25:03Z: Launched flow hac-intent-check-comment-guards (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off HAC main f8ac0a92; proposes target self-doc guard tests when YAML/workflow/build/script
  files appear in scope.

## Acceptance

- `holon intent-check` proposes the target's comment/self-doc guard tests as companions when the intent scope includes
  YAML, workflow or script files whose comments it changes.
- A pytest covers the holon-coherence `tests/test_repo_self_doc.py` case.

## Resolution

Delivered via [PR #633](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/633) and merged into `main`
(`3fba28d8`):

- **Key Architectural Deliverables**: Added `is_self_doc_guard_test` to
  `apps/sandbox-executor/src/sandbox_executor/intent_scope_graph.py` and `_triggers_comment_guard` /
  `_comment_guard_proposals` to `apps/sandbox-executor/src/sandbox_executor/intent_scope_check.py`, proposing repository
  self-doc/comment-guard tests when intent scope touches `.yml`/`.yaml`/`.sh`, `Makefile*`/`Dockerfile*`, or
  `scripts/*.py`.
- **Verification & Tests**: Added hermetic tests in `apps/sandbox-executor/tests/test_intent_scope_check.py` covering
  the `.github/workflows/*.yml` + `tests/test_repo_self_doc.py` case; 18/18 PR checks green on head `3a97a187`.
- **Holon Flow Traversal**: All 5 stages (`I-1796606774-hac-intent-check-comment-guards` -> `P-1796606801-ANA-G4N` ->
  `E-1796607076-ANA-G4N` -> consensus `APPROVED` on `ffecfed1` -> Stage 5 calibration
  `P-1796606801-ANA-G4N_calibration.md`) completed cleanly.
