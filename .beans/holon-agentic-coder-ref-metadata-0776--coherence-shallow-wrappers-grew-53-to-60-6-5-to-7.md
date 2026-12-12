---
# holon-agentic-coder-ref-metadata-0776
title: "Coherence: shallow wrappers grew 53 to 60 (6.5 to 7.0 percent); ratchet them and make the audit name each one"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - audit
created_at: 2026-12-05T14:58:19Z
updated_at: 2026-12-07T07:19:30Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (report
`docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md`). `ecosystem_audit.py` counts shallow wrapper functions in
holon-coherence: 53 (6.5%) at `5b3e6ef`, 60 (7.0%) at `50f52d0` after #130-#134 and #136 (113 src files, 863 functions).
HAC has bean 0713 for its own 252; coherence has none, and the audit JSON gives only the count, so the 7 new wrappers
cannot be attributed to a PR without re-running the AST pass by hand. Modularity (aspect 2) is at 9.0 against 9.5.

- 2026-12-05T15:16:13Z: AC1 (audit JSON lists each wrapper) is harness-side: ecosystem_audit
  ast_metrics/measure_codebase, fixed directly in the harness, not in a flow. AC2 via flow coh-shallow-wrapper-ratchet
  (claude-agent/opus): remove 10 dead/single-use wrappers 60->50 on coherence main 62c5c14 plus symbol-keyed exact
  ratchet tests/test_shallow_wrapper_ratchet.py; intent todo/intent-0776-coh-shallow-wrapper-ratchet.json; images
  rebuilt from HAC aac09d5f9 before launch (CF-0143).
- 2026-12-06T13:43:05Z: Resumed flow coh-shallow-wrapper-ratchet from checkpoint on antigravity-agent/gemini-4-neon
  (maintainer-approved cross-runner switch after Claude monthly spend limit).
- 2026-12-06T14:00:13Z: Halted Stage 4 iter 1 on antigravity-agent/gemini-4-neon (PR #139 opened): origin/main 62c5c14
  actually has 61 shallow wrappers (not 60), so removing the 10 named wrappers left 51 > 50 cap; executor stopped before
  writing tests/test_shallow_wrapper_ratchet.py, and reviewers also flagged stale
  JSONContextCleaner._inject_anthropic_cache_control reference in out-of-scope
  docs/methods/prompt_cache_optimization.md:35. Ready to re-cut v2 (adding scripts/pre_commit_check.py to inline
  single-caller _is_in_ignored_dir to reach 50, plus docs/methods/prompt_cache_optimization.md) once maintainer approves
  closing PR #139 / pruning flow-coh-shallow-wrapper-ratchet.
- 2026-12-06T20:18:17Z: PR #139 closed (superseded); flow-coh-shallow-wrapper-ratchet worktree removed. Launched re-cut
  v2 (coh-shallow-wrapper-ratchet-v2, antigravity-agent/gemini-4-neon): added scripts/pre_commit_check.py (inline
  single-caller _is_in_ignored_dir to drop 61->50) and docs/methods/prompt_cache_optimization.md:35. intent-check: 0
  missing; 37 advisory companions excluded because edits only delete uncalled private methods, inline single-caller
  private helpers, and update 1 doc row with no external caller impact.
- 2026-12-06T20:40:38Z: PR #141 (coh-shallow-wrapper-ratchet-v2) reached 3/3 APPROVED (0/0/0) and 2513 tests passed in
  Stage 4 iter 1 on antigravity-agent/gemini-4-neon, halting solely on FIND-CI-001 prettier@3.8.4 check of generated
  plans/I-1796588534-coh-shallow-wrapper-ratchet-v2/P-1796588555-ANA-G4N.md:245 (same CF-0139 pattern as PR #135/#140).
  Awaiting maintainer authorization to format that plan file with prettier@3.8.4 --no-config and resume Stage 4.
- 2026-12-06T20:55:01Z: Maintainer authorized formatting
  plans/I-1796588534-coh-shallow-wrapper-ratchet-v2/P-1796588555-ANA-G4N.md with prettier@3.8.4 --no-config (commit
  f42107f, CF-0139); resuming Stage 4 on PR #141 (antigravity-agent/gemini-4-neon).
- 2026-12-06T21:04:05Z: PR #141 ready for maintainer merge: head 664e39cc, consensus APPROVED on f42107fd, Stage 5
  calibrated (P-1796588555-ANA-G4N_calibration.md, EV predicted -1.01, actual -0.03, delta +0.98), 12/12 CI green,
  MERGEABLE/CLEAN, zero docstring/comment regressions.
- 2026-12-06T21:27:18Z: Post-merge: coherence PR #141 (coh-shallow-wrapper-ratchet-v2, head 664e39cc, readiness gates:
  consensus=ok, calibration=ok, pipeline=ok) merged into main at 4ebb4eff, bringing shallow wrappers to <=50 with
  shrink-only ratchet tests/test_shallow_wrapper_ratchet.py; remaining work: AC1 harness ecosystem_audit.py JSON wrapper
  list.
- 2026-12-07T07:19:30Z: AC1 completed in harness: ast_metrics.analyze_python_file records per-function {path, name,
  line} shallow_wrapper_items and measure_codebase._aggregate_files emits sorted shallow_wrapper_list alongside
  shallow_wrappers; verified in tests/test_ecosystem_audit.py (14 passed).

## Acceptance

- `ecosystem_audit.py` JSON lists each shallow wrapper (path, name, line) so growth can be attributed per PR.
- holon-coherence: wrappers inlined or justified to at most 50 (about 6%), with a shrink-only ratchet test keyed by
  symbol, the same shape as the broad-except ratchet from #129.

## Resolution
