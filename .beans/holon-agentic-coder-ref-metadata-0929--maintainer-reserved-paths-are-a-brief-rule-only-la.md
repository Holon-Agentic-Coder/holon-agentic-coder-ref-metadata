---
# holon-agentic-coder-ref-metadata-0929
title: "Maintainer-reserved paths are a brief rule only: launch readiness has no reserved-path refusal"
status: completed
type: bug
priority: high
tags:
  - harness
  - launch-readiness
  - holon-coherence
created_at: 2026-12-10T15:34:20Z
updated_at: 2026-12-10T15:48:04Z
---

## Notes

Found by the self-improvement audit of 2026-12-10T15:28:42Z (`docs/ecosystem-audit-report-2026-12-10T15-28-42Z.md`).
Target: the harness (`.agents/scripts/launch_readiness.py` and its siblings). HAC home: `holon intent-check` (the port
of the drafter gates under 0884 and 0887) reading a reserved-paths list kept in each target repository's own
configuration, with the list itself owned by the maintainer.

### Evidence

- CF-0206 (13:16:30Z): the Coherence mypy turn-2 drafter put `src/holon_coherence/hybrid_cache.py` and
  `tests/test_hybrid_cache.py` in scope. Those paths are reserved by the maintainer for the work of beans 0877-0881
  (with `scrubbing.py` and the benchmark modules and their tests). The coordinator caught it by hand before launch; the
  intent was re-cut (`87ee38c`).
- The rule written for it lives only in briefs: "every Coherence drafter brief lists the reserved paths ... as
  never-touch". `launch_readiness.py`, `launch_readiness_prototype.py` and `slot_keeper*.py` have no reserved-path check
  (no match for `reserved`, `hybrid_cache` or `scrubbing` in a path sense), and `.agents/invariants.yml` has no entry. A
  brief that omits the list (as here) lets the intent through every automatic gate.
- The other launch gates landed today are automatic and held: since 13:00Z five launches passed the prototype-patch gate
  (`c2b47a0`) and none halted on scope (four Stage 4 out-of-touch-set halts in the previous window).

### Proposed change

1. A maintainer-owned list of reserved paths per target repository (for example a `reserved_paths` block in the harness
   config, globs allowed, each entry naming the bean that holds it).
2. `launch_readiness.py --bean` refuses (exit 1, `Refused: reserved path`) when the intent scope or the prototype patch
   touches a reserved path, and the wrapper pre-flight (`launch_refusal`) applies the same check.
3. An entry in `.agents/invariants.yml` pointing at the check, so `tests/test_invariant_registry.py` keeps it.

### Expected gain and cost

- Gain: removes the one launch failure class of the window that still depends on brief text; each miss costs a re-cut
  round and risks changing maintainer-reserved work.
- Cost: a small harness change (one config block, one check, tests); no target change until the 0887 port.

## Acceptance

- `launch_readiness.py --bean <id>` refuses an intent whose scope or prototype patch touches a reserved path, naming the
  path and the bean that holds it; a test covers scope and patch.
- The wrapper pre-flight refuses the same intent.
- `.agents/invariants.yml` has an entry for the reserved-paths rule with this check, and the brief-only wording in the
  coordination docs points to the check.

## Resolution

Delivered in the harness. `.agents/reserved_paths.json` holds the maintainer-reserved paths per `owner/name` repository
with the beans that hold them (Coherence: `scrubbing.py`, `hybrid_cache.py`, `benchmark/*.py` and their tests, beans
0877-0881). `.agents/scripts/launch_readiness_reserved.py` checks an intent scope and the prototype patch (old and new
paths) against it and fails closed on an unreadable list; `launch_readiness.py` prints
`Refused (reserved path): <path> ... bean(s) <ids>` and exits 1, and `run_holon_flow.py` refuses in a new
`preflight:reserved-paths` step (exit 2, not lifted by `--allow-overlap`). Invariant `maintainer-reserved-paths` in
`.agents/invariants.yml` names the check and seven tests in `tests/test_launch_readiness.py`; `make_brief.py` lists the
check; `.agents/coordination.md` drafter rules point at the file. Full harness suite 1113 passed.
