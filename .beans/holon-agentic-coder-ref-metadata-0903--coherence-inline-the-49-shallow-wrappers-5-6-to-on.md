---
# holon-agentic-coder-ref-metadata-0903
title: "Coherence: inline the 49 shallow wrappers (5.6%) to only justified seams and lower the ratchet cap"
status: completed
type: task
priority: normal
created_at: 2026-12-10T04:44:51Z
updated_at: 2026-12-10T07:38:57Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T04:08:38Z (`docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md`):
Coherence holds 49 shallow wrappers (5.6% of functions, audit AST; the ratchet test counts 50), the highest wrapper
share across both targets. `tests/test_shallow_wrapper_ratchet.py` keeps them in a plain frozenset with no reason per
entry.

Prototype on Coherence main `ec459ee17`: six wrappers are single-module pass-throughs and are inlined
(`escape_annotation`, `has_budget_instruction`, `count_lines`, `_harden_key_permissions`, `_local_protocol_key`, and
`positive_rate` as an alias). The other 44 are seams (CLI `handle` entry points, protocol and registry methods, hooks,
test seams, named domain operations, held-out benchmark handlers and the `hybrid_cache` scrubbing module, which must
stay unchanged). The allowance becomes a dict of named seam reasons with a test that rejects an unlisted reason. HAC
home: Coherence's own ratchet test (no harness port).

- 2026-12-10T04:50:41Z: Intent drafted: todo/intent-0903-coh-shallow-wrappers-justified.json (slug
  coh-shallow-wrappers-justified, holon-coherence). Prototype on COH main ec459ee17: 6 single-module pass-through
  wrappers inlined, ratchet 50 -> 44, allowance becomes a dict of named seam reasons with a closed-set test; 7 files.
  Full uv run task test 2686 passed, 9 deselected, 0 failed; ruff, mypy, budget check green; patch
  todo/prototype-coh-inline-shallow-wrappers.patch. launch_readiness --bean 0903 exit 0, no overlap (no open COH PRs, no
  COH flow worktrees); holon intent-check Missing none. Not launched.
- 2026-12-10T05:21:41Z: PR #170 (head add82f76f822a26868912361cecfc0c913ea56db), approved (3/3 APPROVED), calibrated
  (plans/I-1796878419-coh-shallow-wrappers-justified/P-1796878470-CLA-CO5.5_calibration.md in PR diff), model
  claude-opus-5-5, CI green, MERGEABLE/CLEAN
- 2026-12-10T07:34:59Z: COH #170 merged (coh-shallow-wrappers-justified).
- 2026-12-10T07:38:56Z: 2026-12-10: Delivered on main by holon-coherence PR #170 (merged 07:07Z). Ratchet is 50 to 44
  (SHALLOW_WRAPPER_TOTAL_CAP = 44); the six pass-through wrappers are gone from scripts/ and src/ (ANNOTATION_ESCAPES
  translate table, positive_rate alias); SHALLOW_WRAPPER_ALLOWANCE is a dict of reasons from SEAM_REASONS, with a test
  rejecting unlisted reasons. Closed.

## Acceptance

- [x] The shallow-wrapper ratchet drops from 50 to 44, and the six single-module pass-through wrappers are inlined.
- [x] Every kept wrapper in SHALLOW_WRAPPER_ALLOWANCE names a seam reason from a closed set, and a test fails on an
      entry with no listed reason.
- [x] No behaviour change; the full suite, ruff, mypy and the module budget check pass. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution
