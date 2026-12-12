---
# holon-agentic-coder-ref-metadata-0646
title:
  "install_holon image build fails on agent-pi npm TLS certificate (UNABLE_TO_VERIFY_LEAF_SIGNATURE) after PR #459 merge"
status: in-progress
type: task
priority: normal
created_at: 2026-12-01T00:18:24Z
updated_at: 2026-12-09T11:04:41Z
---

## Notes

### Evidence (2026-12-01, post-merge of PR #459, `holon-agentic-coder@148b0c90c`)

- `python3 .agents/skills/install_holon/scripts/install_holon.py` synced both main worktrees, then Buildx Bake failed at
  `Dockerfile:80` target `agent-pi`: `npm install --prefix /home/holon/.local @earendil-works/pi-coding-agent@1.3.0`
  (and the same npm install for `@anthropic-ai/claude-code`) returned `UNABLE_TO_VERIFY_LEAF_SIGNATURE` against
  `registry.npmjs.org`. The container's Node does not trust the host's TLS interception root CA.
- Consequence: no holon images were rebuilt and `holon` was not reinstalled after the merge; `holon-coherence`
  untouched.
- Repro: rerun `install_holon.py` on the same head; the failure is deterministic, not a flaky download.

### Proposed Change

1. Make the image build trust the host CA bundle (for example a build secret or `NODE_EXTRA_CA_CERTS` passed through
   `build_all_images.sh`), or a documented offline/mirror path for npm inside the Bake build.
2. Add a preflight in `install_holon.py` that probes `registry.npmjs.org` from inside a container and fails early with
   the TLS cause.

- 2026-12-09T11:04:41Z: Audit 2026-12-09T11:01:04Z: still open. On 2026-12-09 the role images had to be rebuilt over a
  tethered phone network, because the Fortinet TLS interception on the LAN still re-signs registry.npmjs.org. The same
  interception breaks host-side npx prettier in tests (bean 0856 sets NPM_CONFIG_OFFLINE) and probably the 70 min batch
  combined check (bean 0864). Proposed change 1 (trust a supplied CA bundle in the Bake build), or a pinned local npm
  cache baked into the images, would remove the need for a tethered network.

## Acceptance Criteria

- [ ] `install_holon.py` completes on a host with a TLS-intercepting root CA and rebuilds all holon images.
- [ ] `holon --version` reports the post-merge version after the install.

## Resolution

### Diagnosis (2026-12-01T00:27:49Z)

- Root cause (confirmed): a FortiGate firewall on the LAN (default route 192.168.189.1) re-signs TLS for
  registry.npmjs.org only, with its own CA (issuer O=Fortinet, CN=FG200FT923912043). github.com, pypi.org,
  registry-1.docker.io and example.com present their real public chains.
- The host fails the same way (`curl https://registry.npmjs.org/` gives curl error 60 on this host, three tries over 15
  s), so the interception is not transient and not a holon-coherence proxy. No HTTPS_PROXY or NODE_EXTRA_CA_CERTS
  reaches the build. Docker Desktop's own proxy (http.docker.internal:3128) is unrelated.
- A plain `docker run node:22-slim npm view @anthropic-ai/claude-code version` fails with
  UNABLE_TO_VERIFY_LEAF_SIGNATURE and reproduces without Bake. Any container npm install, with the Dockerfile unchanged,
  hits it.
- The "stale holon" suspicion is wrong. `holon models` marks antigravity models "Detected (session directory)"
  (agent_defaults.py), so it reflects the local antigravity session. The string gemini-4 does not appear in HAC source
  (only in ledgers), so gemini-4-neon was never going to be listed by the install.

### Resolution

- Harness/environment issue (network policy), no harness code defect. Reran `install_holon.py --skip-images`: holon
  v0.1.0 and holon-coherence v0.1.0 reinstalled editable from the main worktrees at 148b0c90c, executables resolved,
  images present. holon/base and holon/orchestrator were rebuilt earlier; agent-pi, agent-claude, agent-opencode,
  agent-codex stay on the 3-day-old images until npm is reachable.
- Remaining to unblock image rebuilds (needs the maintainer or network owner): have the Fortinet npmjs.org inspection
  exemption lifted, or supply the Fortinet root CA to the build. The Proposed Change above stays the target-repo
  follow-up (CA build secret and in-container preflight).

### Update (2026-12-01T07:11:18Z)

- At 2026-12-01T07:04Z `curl https://registry.npmjs.org/` returned 200 with `ssl_verify_result` 0; the npmjs.org TLS
  interception stopped without any repo change (presumably on the network side; unconfirmed).
- `install-holon` rebuilt all images (agent-claude, agent-codex, agent-opencode, agent-pi, agent-antigravity, base,
  orchestrator) at about 07:00Z from HAC `main` `3e9960ad` (post-merge of HAC PR #469 and PRs #465-#467).
- Not closed: acceptance item 1 requires `install_holon.py` to complete on a host with a TLS-intercepting root CA, which
  only the proposed CA-bundle build change delivers; today's rebuild ran on a host without interception, so it does not
  meet that item. The bean stays `in-progress` for that change (or for a maintainer decision to drop item 1).
