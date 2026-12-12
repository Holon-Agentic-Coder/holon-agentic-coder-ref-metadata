---
# holon-agentic-coder-ref-metadata-0918
title:
  "Coherence: every shared constant has one owning module (14 duplicated literals, 2 name collisions) with a guard test"
status: completed
type: task
priority: normal
created_at: 2026-12-10T09:31:38Z
updated_at: 2026-12-10T12:56:47Z
---

## Notes

Aspect 4 (Clean code, Coherence 9.4 in `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`; the rubric asks for zero
DRY drift). On Coherence main `a835388` the same fact is defined in several modules: `DEFAULT_CONTAINER_NAME` (3),
`DOCKER_CMD_TIMEOUT_SECONDS` (2), `WEB_PASSWORD_ENV_VAR` (2), the container proxy port 8080 (2 names),
`DEFAULT_PROXY_PORT` (2), `CHARS_PER_ESTIMATED_TOKEN` (3), `DEFAULT_MAX_TURNS` (3), `DEFAULT_RECENT_TURNS_TO_KEEP` (4),
`RECENT_UNTOUCHED_TURNS` (3), `SSE_DATA_PREFIX` (2), owner-only dir and file modes (4 each, under 4 names), and the
mitmproxy and holon root CA file names as bare literals in 4 modules. `commands/endpoints.py` keeps its own copy of
`is_container_running` and the container-name resolver. Two names mean different things in different modules:
`DEFAULT_WIRE_LOG_DIR` (`~/.holon/logs` in settings, `.holon/mitm_wire_logs` in metrics_math) and `CA_CERT_FILENAME`
(mitmproxy cert vs holon root cert). `tests/test_settings.py` only asserts that the copies stay equal.

Fix: one owning module per constant (settings, container/docker_probe, container/web_token, providers/_common,
ca_generator, a new file_modes module), the endpoints probe reuses docker_probe, the two collisions are renamed
(`MITM_WIRE_LOG_DIR`, `HOLON_ROOT_CA_CERT_FILENAME`), and a guard test fails when one constant name is assigned a
literal in two modules. Held-out benchmark handlers and the scrubbing paths stay unchanged (`REDACTED` is the one listed
exemption). HAC home: Coherence's own test suite (no harness port).

- 2026-12-10T09:36:24Z: Intent drafted: todo/intent-0918-coh-single-owner-constants.json (slug
  coh-single-owner-constants, holon-coherence), coverage todo/intent-coverage-0918-coh-single-owner-constants.json.
  Prototype on COH main a835388 (patch todo/prototype-coh-single-owner-constants.patch): 34 changed files (2 new) of 36
  in scope, 34 files changed, 182 insertions(+), 153 deletions(-), 1 concern (one owner per constant, uniform
  mechanical). Full uv run task test 2692 passed, 9 deselected, 0 failed; ruff, ruff format, mypy, budget check green;
  doc passes prettier 3.8.4 --no-config. launch_readiness --bean 0918 exit 0, No overlap; holon intent-check Missing
  none. Predicted EV 0.6 (COH scale), P(clean) 0.75, 1.65 slot-hours incl. 0.35 queue; F3 0.18, F4 0.17. Disjoint from
  0917 and from coh-ledger-promotion-pr. Not launched.
- 2026-12-10T12:16:00Z: PR #173 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/173), head hint: if you
  need to wait for this pull request to be reviewed, merged, or closed before continuing, use this instead of polling:
  gh event listen --resource https://github.com/Holon-Agentic-Coder/holon-coherence/pull/173 --event
  com.github.pull_request.review.submitted.v1,com.github.pull_request.state.changed.v1 - It prints the first event as a
  JSON line on stdout and exits; run it again to wait for the next one. - Add `--timeout` to stop waiting after a while,
  for example `--timeout 30m`; it then exits with status 8. - Events carry no details; read the pull request to see what
  changed. - It misses changes made before it starts, so read the pull request once it is running. - See
  `gh event listen --help` for other event types. 3df11ba00e31bc665881244735ccfc2738940f68, review approved (3/3
  reviewers, 0 findings), calibrated
  (plans/I-1796900026-coh-single-owner-constants/P-1796900053-CLA-CO5.5_calibration.md), model claude-opus-5-5,
  MERGEABLE/CLEAN, not draft, CI all pass

## Acceptance

- [ ] Every module-level literal constant under src/holon_coherence has one owning module, and a guard test fails when
      one constant name is assigned a literal in two modules (one listed exemption with its reason).
- [ ] The duplicated container, provider-turn, SSE, token-estimate, file-mode and CA file-name constants and the
      duplicate container-running probe are imported from their owner; the two same-name, different-meaning constants
      are renamed.
- [ ] No behaviour change; the full suite, ruff, mypy and the module budget check pass. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #173](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/173) and merged into `main`
(`52149d8`):

- **Key Architectural Deliverables**: one owning module per shared constant (settings, container/docker_probe,
  container/web_token, providers/_common, ca_generator, metrics_math, and a new file_modes module); the endpoints
  container probe reuses docker_probe; the two same-name, different-meaning constants are renamed (`MITM_WIRE_LOG_DIR`,
  `HOLON_ROOT_CA_CERT_FILENAME`).
- **Verification & Tests**: `tests/test_single_owner_constants.py` guard fails when one constant name is assigned a
  literal in two modules (exemption: `REDACTED`, held-out benchmark handlers are self-contained). PR head `3df11ba`
  passed the full suite, ruff, mypy and the budget check.
- **Holon Flow Traversal**: Intent, plan, execute, review loop (3/3 reviewers approved, 0 findings) and calibration
  (`plans/I-1796900026-coh-single-owner-constants/P-1796900053-CLA-CO5.5_calibration.md`) completed.
