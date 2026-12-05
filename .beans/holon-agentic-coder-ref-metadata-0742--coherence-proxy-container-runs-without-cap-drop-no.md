---
# holon-agentic-coder-ref-metadata-0742
title:
  "Coherence: proxy container runs without cap-drop, no-new-privileges or resource limits while it holds the CA private
  key"
status: completed
type: task
priority: high
tags:
  - self-improvement
  - coherence
  - security
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T12:33:39Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

`src/holon_coherence/container/docker_run_args.py` `_build_docker_run_args` (coherence@55c0576) starts the proxy with
`docker run --init`, `--add-host`, a `--user` on Linux only, ports bound to 127.0.0.1 and three mounts, one of them the
mitmproxy CA directory that holds the private CA key. There is no `--cap-drop=ALL`, no
`--security-opt=no-new-privileges`, no `--memory`/`--pids-limit` and no `--read-only` root; `git grep` finds none in
`src/`. HAC role containers carry all of these
(`--cap-drop=ALL --security-opt=no-new-privileges --memory=12g --pids-limit=4096`, visible in every flow log). Security
stays at 9.3 against HAC's 9.5.

## Acceptance

- The proxy container runs with `--cap-drop=ALL` (adding back only what mitmproxy needs, if anything),
  `--security-opt=no-new-privileges`, a memory and pids limit, and a read-only root with explicit writable mounts where
  that works.
- A unit test pins the hardening flags in the built argument list; the integration suite still starts the proxy.

### Gain and cost

Moves coherence Security to about 9.5 and narrows the blast radius of a compromised proxy holding the CA key. One small
flow.

## Progress

- Flow `coh-proxy-container-hardening` launched on claude-agent/opus from coherence origin/main cff1cd0 (main green).
  Intent: `todo/intent-0742-coh-proxy-container-hardening.json`. Pre-launch probe: holon-coherence:latest started
  healthy and proxied traffic with
  `--cap-drop=ALL --security-opt=no-new-privileges --memory=1g --pids-limit=256 --read-only --tmpfs /tmp`, so no
  capability is added back. `tests/test_proxy_lifecycle.py` is held by the 0706 b3-final flow, so the pinning test is a
  new file. intent-check companions not added: `container/lifecycle.py` (call signature unchanged) and `cli.py`
  (integration test only drives it).

- 2026-12-05T12:26:23Z: all 5 stages done. PR https://github.com/Holon-Agentic-Coder/holon-coherence/pull/126
  (MERGEABLE/CLEAN, all 12 checks green incl. integration). Review: consensus 3/3 at iteration 3 (iteration 1 critical
  R3-F1: `start --web` writes `~/.holon/web-token` under the read-only root; resolver added a second tmpfs at
  `/home/mitmproxy/.holon` with the cache bind mount layered over it, plus a web-mode integration test). No Nits.
  Calibration in PR diff (EV predicted -0.34, actual 0.15). Awaiting maintainer merge.

## Resolution

Delivered via [coherence PR #126](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/126) and merged into
`main` (`b41971a`, 2026-12-05T12:28:37Z; head `37b2881e`, review `APPROVED` on `8adde3fb`, 12/12 CI `SUCCESS`):

- **Key Architectural Deliverables**: `container/docker_run_args.py` now starts the proxy with `--cap-drop=ALL` (no
  capability added back), `--security-opt=no-new-privileges`, `--memory=1g`, `--pids-limit=512`, `--read-only` root,
  plus tmpfs mounts at `/tmp` and `/home/mitmproxy/.holon` (each with a `# why:`) under the existing bind mounts.
- **Verification & Tests**: a new unit test pins the hardening flags in the built argument list; a web-mode integration
  test (added for review finding R3-F1) and the integration suite start the proxy green.
- **Holon Flow Traversal**: all 5 stages done (consensus 3/3 at iteration 3; Stage 5 calibration
  `plans/I-1796472129-coh-proxy-container-hardening/P-1796472150-CLA-CO5.5_calibration.md`). Main CI green on sweep head
  `5b3e6efd` (#126-#129); flow branches pruned (`post_merge_prune.py` PRUNED CLEAN).
