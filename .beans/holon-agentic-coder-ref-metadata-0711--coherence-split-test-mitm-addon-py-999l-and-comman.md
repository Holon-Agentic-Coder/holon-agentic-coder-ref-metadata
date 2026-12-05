---
# holon-agentic-coder-ref-metadata-0711
title: "Coherence: split test_mitm_addon.py (999L) and commands/test_start.py (974L) below 900 lines"
status: completed
type: task
priority: normal
created_at: 2026-12-04T05:24:33Z
updated_at: 2026-12-05T12:33:39Z
---

## Notes

Measured 2026-12-04T05:24:59Z (`docs/ecosystem-audit-report-2026-12-04T05-24-59Z.md`, `holon-coherence@74d5864`):
`tests.files_over_900` is 2 after `#107` split `test_mitm_addon_sse.py`: `tests/test_mitm_addon.py` 999L and
`tests/commands/test_start.py` 974L. HAC is at 0 (largest 899L). Gap to 9.5 on coherence Aspect 7 (Verification, 8.8).

## Acceptance

- Both files are split into focused pure-pytest modules, each below 650 lines, with no test lost (collected count equal
  before and after).
- `uv run pytest` green.

## Progress

Flow `coh-split-mitm-start-tests` (claude-agent/opus) finished all 5 stages at 2026-12-05T10:22:08Z: holon-coherence PR
#118, 3/3 APPROVED at review iteration 1 (0/0/0), calibrated (EV predicted -0.93, actual -0.79), CI green,
MERGEABLE/CLEAN; awaiting maintainer merge. Split into 7 test modules plus `tests/mitm_addon_doubles.py` (largest 405L),
114 tests collected before and after; both originals left the mypy ignore_errors list; the three new start modules
inherit `tests/commands/test_start.py`'s unittest-allowlist entry (CF-0118).

- Progress (`2026-12-05T10:27:50Z`):
  [coherence PR #118](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/118) merged 2026-12-05T10:22:42Z as
  `a58dc6dd` (head `dc4c8887`, review `APPROVED` on `33eddb5f`, Stage 5 calibration
  `plans/I-1796465081-coh-split-mitm-start-tests/P-1796465101-CLA-CO5.5_calibration.md`, 12/12 CI `SUCCESS`; main CI
  green on `a58dc6dd`). On main: `tests/test_mitm_addon.py` 405L plus `test_mitm_addon_gemini_bridge.py` 246L,
  `test_mitm_addon_telemetry.py` 282L, `tests/mitm_addon_doubles.py` 100L, all unittest-free;
  `tests/commands/test_start.py` 139L plus `test_start_docker_diagnostics.py` 281L, `test_start_host_wiring.py` 365L,
  `test_start_proxy_ready.py` 218L. Line-count and no-test-lost criteria met. Not closed: the "pure-pytest" criterion is
  not met, because the four start modules keep `unittest.mock` and the guard allowlist grew 5 to 8. That remainder is
  the scope of bean 0706 batch b3; close 0711 when b3 lands. Flow branches and worktree pruned by `post_merge_prune.py`
  (PRUNED CLEAN).

- Progress (`2026-12-05T11:53:52Z`): b3-start ([#120](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/120),
  `eb322c1`) moved the four start modules and `test_docker_ops.py` off unittest; still open until 0706 b3-final lands
  (allowlist 3).

## Resolution

Delivered via [coherence PR #118](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/118) (`a58dc6dd`: split to
modules of at most 405 lines, 114 tests before and after) and completed by bean 0706's
[coherence PR #120](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/120) (`eb322c1`) and
[coherence PR #127](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/127) (`2695b18`, merged
2026-12-05T12:28:37Z), which moved the split modules off `unittest.mock`:

- **Key Architectural Deliverables**: `tests/test_mitm_addon.py` and `tests/commands/test_start.py` split into focused
  modules (all below 650 lines); the unittest allowlist on main is empty, so every split module is pure pytest.
- **Verification & Tests**: collected counts equal before and after each step; main CI green on `5b3e6efd`.
- **Holon Flow Traversal**: all 5 stages done for #118, #120 and #127, each calibrated in its PR diff.
