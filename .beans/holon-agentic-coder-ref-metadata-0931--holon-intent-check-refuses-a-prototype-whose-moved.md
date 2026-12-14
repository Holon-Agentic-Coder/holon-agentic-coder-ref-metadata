---
# holon-agentic-coder-ref-metadata-0931
title: "holon intent-check refuses a prototype whose moved or renamed symbols keep out-of-scope references"
status: completed
type: feature
priority: high
created_at: 2026-12-10T17:54:32Z
updated_at: 2026-12-13T14:03:23Z
---

Engine side of coordinator failure CF-0207 (HAC intent 0746). `holon intent-check` should refuse an intent whose
prototype moves, renames or removes a top-level symbol (function, class or constant) while a file outside the scope
still references it through the old module, the way the harness launch gate now does.

## Notes

- Target repository: holon-agentic-coder; HAC home is `holon intent-check` (bootstrapping hand-over of the harness
  gate).
- Harness reference implementation: `.agents/scripts/prototype_references.py` and the `caller_findings` /
  `waived_reference_warnings` changes in `launch_readiness_prototype.py` and `launch_readiness_prototype_report.py`;
  tests in `tests/test_launch_readiness_prototype.py` (the `cf_0746` cases).
- Root cause in 0746: the gate found `preflight.build_probe_docker_cmd` in
  `apps/sandbox-executor/tests/test_url_authority_and_delimiters.py`, but an assumption naming the file by full path
  with a false reason waived it; the reference survived only through preflight.py's incidental import, which every
  reviewer flagged and the resolver could not fix out of scope, so Stage 4 ran out of iterations.
- Self-explaining code (no docstrings or comments except `# why:`).
- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z replayed the 0746 v1 intent and prototype through the current
  launch_readiness (f5b1f87): the out-of-scope test_url_authority_and_delimiters.py:212 and :429 references to
  preflight.build_probe_docker_cmd are printed as a 'prototype waived references' WARNING, not a refusal, because
  assumption A6 names the file by full path. Acceptance item 2 as written keeps that waiver, so the gate alone would not
  have refused 0746 v1; it relies on the coordinator reading the warning (CF-0207). Proposed addition: a full-path
  waiver never waives a from-import or module-attribute reference through the old module to a moved or removed name (the
  claim 'reaches it only through helpers' is then mechanically false); a waiver is accepted only when the prototype
  keeps an explicit re-export of that name in the old module and the intent states it. Cost of the miss: 0746 v1 used
  0.98 slot-hours (two attempts, 4 review iterations) and the v2 re-cut 2.05 slot-hours. HAC home: holon intent-check
  --prototype.
- 2026-12-10T23:52:49Z: Drafted intent hac-intent-check-moved-refs (todo/intent-0931-hac-intent-check-moved-refs.json,
  prototype todo/prototype-hac-intent-check-moved-refs.patch, 6 files): new intent_prototype_moved.py moved-names check
  (from-import incl. alias, module attribute, setattr/getattr/patch.object literal, patch/monkeypatch dotted strings;
  classes and constants); removed names refused even with a full-path assumption, re-exported ones waivable by full path
  with a Waived warning. Suite 15109 passed on ef7281bb0, lint green, launch_readiness exit 0 no overlap. EV 40,
  P(clean) 0.82. Not launched.
- 2026-12-13T11:23:57Z: Stale draft PR #796 closed as superseded; new flow epoch I-1797160750 relaunched
  2026-12-13T11:26Z and running

## Acceptance

- [x] `holon intent-check` with a prototype lists every out-of-scope reference to a moved, renamed or removed top-level
      name: from-import (including aliases), module-attribute access (call or not), `setattr`/`getattr`/`patch.object`
      with a string literal on the old module, and `patch`/`monkeypatch.setattr` dotted target strings.
- [x] Each such reference refuses the intent unless the referencing file is in scope or named by full path in an
      assumption; naming only the old module and the symbol does not waive it.
- [x] A waived reference to a moved name is still printed as a warning naming file, line and symbol.
- [x] A test replays the 0746 shape (module-attribute call to a moved function in an out-of-scope test -> refused;
      full-path assumption -> waived with a warning) and covers each reference form plus same-named symbols in other
      modules (not refused).

## Resolution

Delivered via [HAC PR #801](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/801) and merged into `main`
(`08bafd21`, `2026-12-13T13:56:07Z`):

- **Key Deliverables**: Added `intent_prototype_moved.py` and wired moved/renamed/removed symbol reference detection
  into `intent_prototype_reach.py`, `intent_prototype_callers.py`, and `cli/commands/intent_check.py`, covering
  from-imports (with aliases), module-attribute access, `setattr`/`getattr`/`patch.object` literal calls, and
  `patch`/`monkeypatch.setattr` dotted strings, with full-path assumption waivers emitting explicit warnings.
- **Verification & Tests**: Added `tests/test_intent_prototype_moved.py` and updated
  `tests/test_intent_prototype_reach.py` replaying the 0746 shape and all reference forms. All 18 CI checks passed on
  head `c724d3df`, and `MAIN GREEN` verified on `08bafd21`.
- **Holon Flow Traversal**: All 5 stages completed on `pi-agent` / `Qwen4-35B-A3B-oQ4e-mtp` (consensus `APPROVED` on
  `eea21214`, Stage 5 calibration
  `plans/I-1797160750-hac-intent-check-moved-refs/P-1797160768-PIA-Q3AOM_calibration.md`).
