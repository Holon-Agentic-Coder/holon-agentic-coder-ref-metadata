---
# holon-agentic-coder-ref-metadata-0817
title: "Pin Prettier version across HAC workflows and role images so flows never fetch prettier@latest at runtime"
status: completed
type: bug
priority: high
tags:
  - hac
  - ci
  - docker
  - resilience
created_at: 2026-12-07T22:25:42Z
updated_at: 2026-12-08T12:38:04Z
---

## Notes

Triggered by bean `0810` (`hac-s4-diffgate-reuse`) halting during Stage 2 re-plan (`P-1796681602`):

- `calibration_format.py:16-22,182-193` currently falls back to
  `CI_MATCHING_PRETTIER = ("npx", "--yes", "prettier@latest")` whenever workflows and `package.json` do not pin a
  Prettier version, specifically because role images bake `prettier@3.8.4` while CI runs unpinned `npx prettier`
  (`lint-docs`/`lint-md`).
- When the network hits TLS interception (e.g., Fortinet `O=Fortinet, CN=FG200FT923912043`), `npx --yes prettier@latest`
  inside containers fails with `UNABLE_TO_VERIFY_LEAF_SIGNATURE` on `https://registry.npmjs.org/prettier`, breaking
  Stage 2 plan formatting (`format_plan_artifact` / `repository_prettier_failure`), Stage 4 markdown repair, and Stage 5
  calibration even though Prettier should be completely offline and deterministic.
- Follow-on impact: bean `0816` (`P-1796683256` +
  `test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier`) also halted on
  `UNABLE_TO_VERIFY_LEAF_SIGNATURE`; bean `0814` (`PR #681`, `2/3 APPROVED`, `1` nit resolved, `uv run task lint`
  passed, `13,942` pytest passed) likewise halted in Stage 4 resolver pre-push `uv run task test` solely on
  `test_formatting.py::test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier`; and host combined-check
  pytest workers running with `HOME=tmp_path` (`npm exec prettier --write executions/...`) likewise hit
  `registry.npmjs.org` live, slowing or failing tests under TLS-intercepting proxies.
- 2026-12-08T10:13:51Z: Session-start audit (docs/ecosystem-audit-report-2026-12-08T10-08-58Z.md):
  `apps/sandbox-executor/tests/test_formatting.py:452` `_REGISTRY_UNREACHABLE_MARKERS` (`ENOTFOUND`, `EAI_AGAIN`,
  `ECONNREFUSED`, `ETIMEDOUT`, `network`, `could not run`) has no TLS marker, so
  `test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier` fails instead of skipping on
  `UNABLE_TO_VERIFY_LEAF_SIGNATURE`; it was the only red test in 3 Stage 3 runs (`0814`, `0815`, `0816`) and the `#681`
  resolver pre-push run, and it parked 3 of 5 window flows (`0810`, `0816` in Stage 2 re-plan, `0814` in Stage 4). The
  pinned offline Prettier must make this test hermetic (no registry call), not merely add the marker. The
  halt-on-pre-existing half is bean `0819`.
- 2026-12-08T10:27:29Z: Launch hac-prettier-pin-offline (antigravity-agent/gemini-4-neon) from HAC main f238db02.
  Readiness: all 3 acceptance items undelivered on main (no pin in workflows/Dockerfile; resolver still falls back to
  prettier@latest); intent-check missing = only the new test file (in scope); launch_readiness exit 0 for 9 files. Scope
  avoids Makefile/pyproject/test_calibration_commit.py (the latter is held by the calibration tool-call flow and pins
  the bare 'npx prettier' text): pin is carried by an 'npm install -g prettier@3.10.2' step in test-hygiene.yml plus the
  Dockerfile, and the resolver trusts a PATH prettier whose version equals the pin. Measured on npm 11.20: bare npx and
  npx prettier@<exact> use a global install offline. Residual: dev hosts without the global install still float to
  latest via the Makefile/pyproject tasks.
- 2026-12-08T11:19:47Z: Flow hac-prettier-pin-offline finished all 5 stages: PR #685 head 0063cc24, Stage 4 3/3 APPROVED
  at iteration 1 (0 findings), Stage 5 calibrated
  (plans/I-1796725667-hac-prettier-pin-offline/P-1796725694-ANA-G4N_calibration.md, EV predicted 76.22, actual 79.14),
  18/18 checks pass, MERGEABLE/CLEAN. Diff = the 9 scope files plus flow artifacts; only '# why:' comments added.
  Awaiting maintainer merge; after merge the role images must be rebuilt for the pinned global install.

## Acceptance

- HAC CI workflows (`lint-docs` / `lint-md`) and role Docker images pin the exact same Prettier semver (matching
  `detect_pinned_prettier_version`) and pre-install/cache that exact version inside the image so
  `calibration_format._resolve_prettier_cmd` resolves locally offline without contacting `registry.npmjs.org`.
- Stage 2 plan formatting, Stage 4 markdown repair, and Stage 5 calibration succeed cleanly inside role containers with
  no network access to `registry.npmjs.org` (including under TLS-intercepting proxies).
- Hermetic unit tests verify offline pinned Prettier resolution, and `uv run pytest` plus `uv run task lint` pass
  cleanly.

## Resolution

Delivered via [PR #685](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/685) and merged into `main`
(`3f7b22ee`, merged `2026-12-08T12:24:26Z`):

- **Key Architectural Deliverables**: `apps/sandbox-executor/Dockerfile` and `.github/workflows/test-hygiene.yml` both
  run `npm install -g --no-audit --no-fund prettier@3.10.2`; `calibration_format._resolve_prettier_cmd` now trusts a
  `PATH` `prettier` whose owning `package.json` version equals the repository pin (`_path_prettier_matches`), so a
  pinned repository resolves offline before any `npx` fallback, while unpinned target repositories keep
  `prettier@latest`.
- **Verification & Tests**: new `tests/test_prettier_pin_consistency.py` (workflow pin equals Dockerfile pin) and
  offline-resolution cases in `tests/test_calibration_format.py`; `test_formatting.py`'s PR-586 fixed-point test no
  longer calls the registry (it skips only when no offline pinned binary is installed). `pr_readiness.py --record`: head
  `0063cc2409e815c6174f6de29f5800893f936d29`, `APPROVED` on `e55557d3`, Stage 5 calibration
  `plans/I-1796725667-hac-prettier-pin-offline/P-1796725694-ANA-G4N_calibration.md`, 18/18 merge-time checks `SUCCESS`,
  no outstanding gates. Push-to-main CI on the sweep head `4aa9dc52`: `MAIN GREEN`.
- **Offline check in the rebuilt role image** (`install_holon.py` exit 0 from `main@4aa9dc52`;
  `holon/agent-antigravity:latest` `sha256:89af9089787a`), all with `docker run --rm --network none`:
  - `prettier --version` prints `3.10.2` (exit 0; `/usr/local/bin/prettier`);
  - bare `npx prettier --version` prints `3.10.2` (exit 0);
  - `_resolve_prettier_cmd` on a worktree whose `test-hygiene.yml` carries the pin returns
    `('/usr/local/bin/prettier',)`, and that command prints `3.10.2`;
  - `npx --yes prettier@3.10.2 --version` fails with `EAI_AGAIN registry.npmjs.org` (exit 1): the explicit-spec `npx`
    form does not use the global install in the image, contrary to the host measurement in the launch note. The flow
    path does not reach it, because the resolver returns the `PATH` binary first; the residual is tracked in bean
    `0832`.
- **Holon Flow Traversal**: flow `hac-prettier-pin-offline` completed all 5 stages on
  `antigravity-agent`/`gemini-4-neon` (3/3 approved at iteration 1, 0 findings).
- **Follow-up**: dev hosts without the global install still float to the registry's latest through the `Makefile` and
  `pyproject.toml` tasks and `LINT_DOCS_PRETTIER`; bean `0832`.
- **Post-merge**: `post_merge_prune.py` `PRUNED CLEAN`.
