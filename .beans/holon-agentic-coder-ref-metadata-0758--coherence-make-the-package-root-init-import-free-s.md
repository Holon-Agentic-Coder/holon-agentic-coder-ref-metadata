---
# holon-agentic-coder-ref-metadata-0758
title: "Coherence: make the package root __init__ import-free so submodule imports stop loading every subsystem"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - architecture
  - audit
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-05T14:50:45Z
---

## Notes

Self-improvement audit 2026-12-05T12:35:30Z (fifth merge, coherence #125-#129).

- **Evidence:** `src/holon_coherence/__init__.py` (coherence `5b3e6ef`) eagerly imports seven subsystems
  (`ca_generator`, `hybrid_cache`, `mitm_addon`, `openbrain_memory`, `payload_cleaner`, `rag_indexer`,
  `ringer_orchestrator`) and re-exports them with `__core__`/`__experimental__` lists. Every
  `import holon_coherence.<x>` runs that root first, so the root is the top hub (fan-in 136; next is
  `holon_coherence.proxy` at 36) and any CLI command pays for loading mitmproxy and the RAG indexer. Only 4 call sites
  (all tests: `test_ab_testing_domain.py`, `test_coherence.py`, `test_except_narrowing.py`, `test_hybrid_cache.py`)
  import from the root itself.
- This is what holds Aspect 1 (Architecture) at 9.3: 0 import cycles, 0 unimported modules, the hub is the remaining
  gap.
- **Proposed change:** make the root `__init__.py` hold no imports (or a lazy `__getattr__` if a public import path must
  stay), import from the defining modules at the 4 call sites, and add a test that importing `holon_coherence` loads no
  subsystem module.
- **Gain:** Architecture 9.3 -> 9.5; faster CLI start; smaller blast radius per import. **Cost:** small.
- 2026-12-05T13:10:30Z: launched holon flow coh-lazy-package-root (claude-agent/opus), worktree
  apps/holon-coherence/flow-coh-lazy-package-root off origin/main 5b3e6ef; lazy package root, four test call sites, new
  root-import test
- 2026-12-05T13:15:07Z: plan stage refused: planner added tests/providers/test_init_no_logic.py (forbids def in every
  **init**.py, so a PEP 562 lazy root needs a root-only allowance); recorded it as intent scope_expansion and resumed
  from checkpoint
- 2026-12-05T13:26:02Z: PR #134 https://github.com/Holon-Agentic-Coder/holon-coherence/pull/134: Stage 4 consensus 3/3
  APPROVED at iteration 1 (0 critical/important/nit), Stage 5 calibrated (EV pred -0.79, actual 0.01), report in diff,
  12/12 CI green, MERGEABLE/CLEAN; audit on PR head: 0 cycles, 0 unimported; awaiting maintainer merge

## Acceptance

- `src/holon_coherence/__init__.py` imports no subsystem module; a test asserts that `import holon_coherence` leaves
  `mitm_addon`, `rag_indexer` and the other five out of `sys.modules`.
- The 4 test call sites import from the defining modules.
- `ecosystem_audit.py` on the merged head reports 0 cycles and 0 unimported modules, as before.
- `uv run pytest` green.

## Resolution

Delivered via [PR #134](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/134), merged into `main` as
`2ff01b7` (2026-12-05T14:44:20Z):

- **Key Architectural Deliverables**: `src/holon_coherence/__init__.py` imports only `importlib` and resolves its public
  names lazily through PEP 562 `__getattr__`/`__dir__`; the 4 test call sites import from the defining modules;
  root-only allowance in `tests/providers/test_init_no_logic.py`; a test asserts `import holon_coherence` loads none of
  the seven subsystems.
- **Verification & Tests**: `ecosystem_audit.py` on main `50f52d0`: 0 import cycles, 0 unimported modules;
  `holon_coherence` no longer among the hubs (top hub `holon_coherence.settings`, fan-in 28; bean 0768 metric fix).
  Post-merge: push-to-main CI `MAIN GREEN` on sweep head `50f52d0d` (sweep #130 #131 #132 #133 #134 #136);
  `pr_readiness.py --record` merge-time CI all `SUCCESS`; holon-coherence image and CLI reinstalled from `50f52d0`.
- **Holon Flow Traversal**: all 5 stages completed (review 3/3 APPROVED at iteration 1, calibrated).
