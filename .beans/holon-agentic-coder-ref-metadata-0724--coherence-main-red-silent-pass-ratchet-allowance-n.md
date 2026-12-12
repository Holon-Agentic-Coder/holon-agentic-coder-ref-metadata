---
# holon-agentic-coder-ref-metadata-0724
title: "Coherence main red: silent-pass ratchet allowance names host_local.py after the pass moved to host_addresses.py"
status: completed
type: bug
priority: critical
tags:
  - holon-coherence
  - pipeline
  - ratchet
created_at: 2026-12-05T09:58:57Z
updated_at: 2026-12-05T10:15:13Z
---

## Notes

holon-coherence `main` is red at `5f19bae` (#115) and `ad42272` (#116): Test - Unit fails
`tests/test_broad_except_ratchet.py::test_no_silent_except_pass_outside_allowance`
(`src/holon_coherence/host_addresses.py: silent except pass at lines [36], allowance is 0`). #111 moved
`hostname_addresses()` and its `except OSError: pass` from `host_local.py` into the new `host_addresses.py`; #115 pinned
`SILENT_PASS_ALLOWANCE = {"src/holon_coherence/host_local.py": 1}` on a base without #111. Each PR was green on its own
base; the combination is not. Reproduced on a fresh `flow-coh-host-addr-silent-pass` worktree off `origin/main` with
`uv run pytest tests/test_broad_except_ratchet.py` (1 failed, 10 passed).

Flow `coh-host-addr-silent-pass` (claude-agent/claude-opus-5-5): PR
https://github.com/Holon-Agentic-Coder/holon-coherence/pull/117, consensus 3/3 APPROVED (0/0/0), calibrated (EV
predicted -0.22, actual 0.21, delta +0.43), 12/12 CI green, MERGEABLE/CLEAN; merged 2026-12-05T10:11:29Z.

## Acceptance

- `hostname_addresses()` in `src/holon_coherence/host_addresses.py` no longer has a silent `except OSError: pass`; the
  failure is logged at debug and the function still returns the addresses gathered so far.
- `SILENT_PASS_ALLOWANCE` holds no stale entry (no allowance for a module whose real count is lower), and a test fails
  on a stale or missing-file allowance entry.
- `uv run pytest` green on holon-coherence `main` again.

## Resolution

Delivered via [PR #117](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/117) and merged into `main`
(`f7dff01`) at 2026-12-05T10:11:29Z:

- **Key Architectural Deliverables**: `hostname_addresses()` in `src/holon_coherence/host_addresses.py` logs its
  `OSError` at debug and returns the addresses gathered so far; `SILENT_PASS_ALLOWANCE` is now `{}`, and
  `tests/test_broad_except_ratchet.py` fails on a stale or missing-file allowance entry.
- **Verification & Tests**: new `tests/test_host_addresses.py`; `pr_readiness.py --record`: READY, head `84084ced`,
  consensus APPROVED, Stage 5 calibration present, 12/12 checks SUCCESS at merge time. Post-merge `main` CI on `f7dff01`
  (2026-12-05T10:15:13Z): Test - Unit success (ubuntu + macOS, red since #115), Hygiene, Integration, Make, Docker Build
  all success.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed on flow
  `coh-host-addr-silent-pass`.
- **Post-merge**: coherence `main` fast-forwarded to `f7dff01`, `install-coherence` rebuilt the image and CLI, flow
  worktree and `I-1796464797-coh-host-addr-silent-pass/` branches removed locally and on origin.
