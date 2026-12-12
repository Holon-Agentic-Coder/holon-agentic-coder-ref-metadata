---
# holon-agentic-coder-ref-metadata-0837
title: "Coherence: is_usable_host_address accepts an IPv4-mapped Docker bridge or CGNAT address"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - proxy
created_at: 2026-12-08T12:43:17Z
updated_at: 2026-12-09T03:27:02Z
---

## Notes

Found while probing coherence `origin/main` `3d05016` (throwaway detached worktree) for bean `0831` (floor of
open-defect tasks in the held-out benchmark). Reproduced with a one-line probe:

`is_usable_host_address(ipaddress.ip_address("::ffff:172.17.0.1"))` (`src/holon_coherence/host_addresses.py`) returns
`True`: the excluded networks are compared only when `parsed.version == net.version`, so an IPv4-mapped IPv6 form of the
Docker bridge (`172.17.0.0/16`) or CGNAT (`100.64.0.0/10`) range is offered as a host address, while the mapped loopback
`::ffff:127.0.0.1` is rejected (Python 3.13 resolves `is_loopback` through `ipv4_mapped`).

Bean `0831` adds the held-out benchmark task `defect_host_address_accepts_mapped_bridge`; this bean is the fix. Fixing
it lowers the benchmark's open-task count, so check the floor (bean `0831`) and log new defects first if it would drop
below it.

- 2026-12-08T13:52:42Z: Readiness: defect reproduced in a throwaway detached worktree of coherence origin/main c58132cf
  (mapped bridge and mapped CGNAT both True; plain forms False); benchmark there total 49, passed 41, open_tasks 8.
  Intent todo/intent-0837-coh-host-addr-mapped-v4-reject.json, scope host_addresses.py (45 lines) and
  tests/test_host_addresses.py (59 lines), neither a ratchet path, file-disjoint from bean 0833 (scrubbing.py,
  tests/test_scrubbing.py); holon intent-check: nothing missing; launch_readiness exit 0; no open coherence PRs.
  Launching flow coh-host-addr-mapped-v4-reject on claude-agent/claude-fable-5-2 (maintainer runner switch 2026-12-08),
  HOLON_TURN_STALL_SECONDS=600.
- 2026-12-08T14:15:33Z: Flow coh-host-addr-mapped-v4-reject completed all 5 stages in 17.6 min on
  claude-agent/claude-fable-5-2 with no halt (Stage 3 admitted alongside the bean 0833 flow): coherence PR #160
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/160), head 3faf5fd5, consensus APPROVED 3/3 at iteration
  1 (no stall-budget error in the checkpoint), calibration
  plans/I-1796738244-coh-host-addr-mapped-v4-reject/P-1796738272-CLA-CF5.2_calibration.md in the PR diff (EV predicted
  9.34, actual 9.84), CI 12/12 green, MERGEABLE/CLEAN. Diff: host_addresses.py and tests/test_host_addresses.py only;
  one '# why:' comment, no docstrings. Benchmark measured on the PR head in a throwaway detached worktree: total 49,
  passed 42, open_tasks 7 (pass_at_1 0.857143); 5 once bean 0833 (2 tasks) also merges, at the floor of 5. Awaiting
  maintainer merge.
- 2026-12-09T03:27:02Z: Post-merge: PR #160 merged into holon-coherence main at 0d66458 (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- IPv4-mapped bridge and CGNAT addresses are rejected like their IPv4 forms; a regression test covers both.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.
- Expected benchmark movement: on coherence `origin/main` `c58132cf` the held-out benchmark reports total 49, passed 41,
  `open_tasks` 8; with this fix alone it reports passed 42, `open_tasks` 7 (`pass_at_1` 0.857143), and 5 once bean
  `0833` (2 tasks) also merges, so it stays at or above the open-task floor of 5.

## Resolution

Delivered via [PR #160](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/160) and merged into `main`
(`0d66458`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: `is_usable_host_address` now compares the excluded Docker bridge and CGNAT
  networks against IPv4-mapped IPv6 addresses, so `::ffff:172.17.0.1` and the mapped CGNAT form are rejected like their
  IPv4 forms (`host_addresses.py`, `tests/test_host_addresses.py`).
- **Verification & Tests**: head `3faf5fd5` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-host-addr-mapped-v4-reject` on claude-agent/claude-fable-5-2.
