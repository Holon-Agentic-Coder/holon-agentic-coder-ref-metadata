---
# holon-agentic-coder-ref-metadata-0646
title:
  "install_holon image build fails on agent-pi npm TLS certificate (UNABLE_TO_VERIFY_LEAF_SIGNATURE) after PR #459 merge"
status: todo
type: task
priority: normal
created_at: 2026-12-01T00:18:24Z
updated_at: 2026-12-01T00:18:24Z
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

## Acceptance Criteria

- [ ] `install_holon.py` completes on a host with a TLS-intercepting root CA and rebuilds all holon images.
- [ ] `holon --version` reports the post-merge version after the install.

## Resolution
