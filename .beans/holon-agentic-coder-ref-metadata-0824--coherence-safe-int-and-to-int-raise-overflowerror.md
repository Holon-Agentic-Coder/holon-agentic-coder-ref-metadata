---
# holon-agentic-coder-ref-metadata-0824
title: "Coherence: safe_int and to_int raise OverflowError on an infinite token count"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - providers
created_at: 2026-12-08T10:27:39Z
updated_at: 2026-12-08T12:41:33Z
---

## Notes

Found while auditing coherence `origin/main` `d64ba57` for bean `0790`. `safe_int(float("inf"))`
(`src/holon_coherence/providers/_common.py`) and `to_int(float("inf"))` (`src/holon_coherence/metrics_math.py`) raise
`OverflowError`: both catch only `ValueError` and `TypeError`. Python's `json.loads` accepts `Infinity`, so a provider
usage block such as `{"prompt_tokens": Infinity}` raises out of token accounting instead of falling back to the default.
Bean `0790` adds the held-out benchmark task for `safe_int`; this bean is the fix for both helpers.

- 2026-12-08T11:01:18Z: Readiness check 2026-12-08 (not launched): blocked by bean 0823 (parked flow
  coh-keep-tool-results-separate holds src/holon_coherence/providers/_common.py, which this bean must edit and which
  sits at its 200-line module budget) and by bean 0826 (any coherence flow reaching Stage 3 while another is in flight
  is refused). Launch after the 0823 PR merges; the safe_int fix must not grow _common.py.
- 2026-12-08T12:13:27Z: Readiness 2026-12-08 (launching): coherence origin/main d14692cc, main CI green, no open PRs, no
  flow worktrees; whole_tree_ratchets.json has list scan_roots and ratchet_paths (CF-0160) and none of the 4 scope files
  is a ratchet path (CF-0157). Throwaway detached probe on d14692cc: safe_int(inf,7), safe_int(-inf,7), to_int(inf)
  raise OverflowError; benchmark 41 total, 40 passed, only defect_safe_int_overflows_on_infinity failing. Prototype
  (OverflowError added to both except tuples, discarded): _common.py stays 200 lines, metrics_math.py 198, pytest 2579
  passed, lint and typecheck pass, benchmark 41/41. intent-check: no missing companions; launch_readiness exit 0. Intent
  todo/intent-0824-coh-safe-int-infinite-count.json, flow coh-safe-int-infinite-count.
- 2026-12-08T12:26:34Z: Flow coh-safe-int-infinite-count completed all 5 stages on antigravity-agent/gemini-4-neon in
  12.5 min: coherence PR #158 (head 525a9c84), Stage 4 consensus APPROVED 3/3 at iteration 1 (0 critical, 0 important, 0
  nit), Stage 5 calibration plans/I-1796732030-coh-safe-int-infinite-count/P-1796732057-ANA-G4N_calibration.md in the PR
  diff (EV predicted 10.2, actual 10.8), all 12 CI checks pass, MERGEABLE/CLEAN. Code diff is OverflowError added to
  both except tuples (_common.py stays 200 lines) plus parametrised tests; no docstrings or comments; identical to the
  pre-launch prototype that scored benchmark 41/41. Awaiting maintainer merge; bean stays in-progress until post-merge.

## Acceptance

- `safe_int(float("inf"), default=7)` returns `7` and `to_int(float("inf"))` returns `0`; regression tests cover both.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #158](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/158) and merged into `main`
(`3d050163`) by the maintainer:

- **Key Architectural Deliverables**: `OverflowError` added to the except tuples of `safe_int`
  (`src/holon_coherence/providers/_common.py`, still at its 200-line module budget) and `to_int`
  (`src/holon_coherence/metrics_math.py`), so an infinite token count falls back to the default instead of raising out
  of token accounting. No docstrings or comments added.
- **Verification & Tests**: parametrised regression tests cover both helpers. `pr_readiness.py --record`: READY, head
  `525a9c84`, consensus `APPROVED`, Stage 5 calibration present
  (`plans/I-1796732030-coh-safe-int-infinite-count/P-1796732057-ANA-G4N_calibration.md`), all 12 merge-time CI checks
  `SUCCESS`. Push-to-main CI on the merged head: `MAIN GREEN` (`3d050163`).
- **Held-out benchmark**: run after the sync in a throwaway detached worktree on `3d050163`
  (`uv run --frozen python -m holon_coherence.benchmark`): pass@1 1.0 (41/41, no failing task), up from 40/41 on
  `d14692cc`; `defect_safe_int_overflows_on_infinity` now passes with the benchmark package untouched. The held-out set
  is saturated again (bean `0831`).
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-safe-int-infinite-count`; worktree and intent branches pruned locally and on origin (`PRUNED CLEAN`).
