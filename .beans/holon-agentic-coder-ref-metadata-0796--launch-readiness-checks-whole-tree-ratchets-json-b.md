---
# holon-agentic-coder-ref-metadata-0796
title: "launch_readiness checks whole_tree_ratchets.json before Stage 1 launch"
status: completed
type: bug
priority: high
tags:
  - harness
  - launch-readiness
  - overlap
created_at: 2026-12-07T02:40:22Z
updated_at: 2026-12-07T17:46:33Z
---

## Notes

Found by the 2026-12-07T02:34:54Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-07T02-34-54Z.md`).

### Evidence

- `PR #630` (bean `0786`) added `holon-config/hygiene/whole_tree_ratchets.json` and Stage 3 whole-tree ratchet collision
  detection in `sandbox_executor/flow/whole_tree_ratchets.py`, and `COH #152` (`20a311a7`) registered the matching
  `holon-config/hygiene/whole_tree_ratchets.json` in `holon-coherence`.
- However, `.agents/scripts/launch_readiness.py` (`overlaps()` / `holders()`) still compares only exact paths and
  fnmatch globs without reading `whole_tree_ratchets.json`.
- As a result, at `01:54:55Z` both `0733` (`flow-hac-bounded-container-removal`) and `0705`
  (`flow-hac-pending-ci-consensus-verdict`) passed `preflight:overlap` (`7.0s` / `7.7s`) while open `PR #634` (opened
  `01:49:05Z`) held `apps/sandbox-executor/tests/test_complexity_gate.py` (a declared ratchet path). Both flows burned
  Stage 1 + Stage 2 (`322.0s` + `345.6s` = `11.1m`) and parked `34.7m` idle (`02:00Z–02:35Z`) before Stage 3 refused
  both on `PR #634`.

### Proposed Change

1. In `.agents/scripts/launch_readiness.py`, load `origin/main:holon-config/hygiene/whole_tree_ratchets.json` (when
   present in the target repository, falling back to worktree copy) and symmetrically check `scan_roots` vs
   `ratchet_paths` against open PR diffs and active `flow-*` worktrees alongside direct path overlap.
2. When a whole-tree ratchet collision exists, exit non-zero before Stage 1 launch with a message naming the blocker
   PR/flow, the ratchet file, and the colliding `scan_root` prefix.

### Expected Gain & Cost

- Prevents launching disjoint-filename flows (`~5.5m/flow` Stage 1–2 waste + slot churn) when an open PR or active flow
  holds a declared whole-tree ratchet in `holon-agentic-coder` or `holon-coherence`.
- Cost: small `.agents/scripts/launch_readiness.py` addition and hermetic tests in `tests/test_launch_readiness.py`.
- 2026-12-07T07:28:23Z: Fifth-merge audit (2026-12-07T07-21-49Z): window confirmed 0705 (#635) and 0733 (#636) (launched
  01:54Z before 0796 was filed) parked 34.7m idle after Stage 3 refused both on PR #634; post-02:35Z launches
  (#637-#640) had 0 overlap refusals.

## Acceptance

- `.agents/scripts/launch_readiness.py` reads `holon-config/hygiene/whole_tree_ratchets.json` from the target repo's
  `origin/main` (or worktree) and refuses launch symmetrically when an intent touches a guarded `scan_root` while an
  open PR or active `flow-*` worktree holds a `ratchet_path` (or `whole_tree_ratchets.json` itself), and vice versa.
- The refusal message names the blocking PR or flow, the held ratchet path, and the colliding scan root.
- Hermetic unit tests in `tests/test_launch_readiness.py` verify both directions of whole-tree ratchet refusal and clean
  pass when absent or `--allow-overlap`/`--skip-pr`; `uv run pytest` passes.

## Resolution

- Updated [.agents/scripts/launch_readiness.py](.agents/scripts/launch_readiness.py) (`load_whole_tree_ratchets`,
  `ratchet_collisions`, `launch_refusal`, `main`) to read `origin/main:holon-config/hygiene/whole_tree_ratchets.json`
  (with worktree fallback) and symmetrically detect whole-tree ratchet collisions (`scan_roots` vs `ratchet_paths` +
  `whole_tree_ratchets.json`) across open PRs and local `flow-*` worktrees before Stage 1 launch while honouring
  `--skip-pr`, `--exclude-slug`, and absent configs.
- Added hermetic tests in [tests/test_launch_readiness.py](tests/test_launch_readiness.py) verifying both refusal
  directions, `--skip-pr`, and local flow ratchet holdings (`18 passed in 6.36s`, `uvx ruff check` clean).
