---
# holon-agentic-coder-ref-metadata-0920
title:
  "Coherence: unit, hygiene and integration CI provision with setup-uv instead of Miniconda, and the 10 s unit test uses
  a fake clock"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - ci
created_at: 2026-12-10T10:48:28Z
updated_at: 2026-12-10T12:15:00Z
---

## Notes

Aspect 12 (Loop efficiency and economics, Coherence 8.4, its largest gap below 9.5). On Coherence main `a835388`
test-unit (ubuntu and macos), test-hygiene and test-integration install Miniconda, restore a conda cache and create the
holon env only to obtain uv, then run every step under `bash -el`. The slowest unit test,
`test_stop_host_proxy_waits_for_port_release_before_returning`, really sleeps 10.28 s of a 37.95 s run.

Fix: `astral-sh/setup-uv` pinned by SHA (v10.4.2) at environment.yml's uv version with the uv cache, plain `bash`; a
test keeps the three workflows on environment.yml's uv version; the pin joins VERIFIED_PINS; the README says how the
jobs are provisioned; the slow test gets a fake clock (10.28 s to 0.00 s). make.yml keeps Conda (it tests that path).
HAC home: HAC's own test workflows (same swap applies there).

- 2026-12-10T10:56:10Z: Intent drafted: todo/intent-0920-coh-ci-uv-provisioning.json (slug coh-ci-uv-provisioning,
  holon-coherence), coverage todo/intent-coverage-0920-coh-ci-uv-provisioning.json. Prototype on COH main a835388 (patch
  todo/prototype-coh-ci-uv-provisioning.patch): 7 files (1 new), +90 -66, 1 concern (unit-CI wall time: provisioning
  plus the slowest test). Full uv run task test 2692 passed, 9 deselected, 0 failed; ruff, mypy, budget check green;
  README passes prettier 3.8.4 --no-config. Workflow behaviour is verified only by the PR's own CI runs.
  launch_readiness --bean 0920 exit 0, No overlap; holon intent-check missing none. Predicted EV 0.5 (COH scale),
  P(clean) 0.7, 1.4 slot-hours incl. 0.35 queue; F3 0.22, F4 0.15. Disjoint from 0918, 0917, coh-ledger-promotion-pr,
  0919 and 0921. Not launched.
- 2026-12-10T11:55:32Z: PR #174 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/174), head
  e9bf430653cd9d575fcab6c01ef9ba815e34d2a5 (review head becc97320d91); review approved (3 reviewers, 0
  critical/important/nit); calibrated (plans/I-1796900276-coh-ci-uv-provisioning/P-1796900303-CLA-CO5.5_calibration.md,
  in PR diff); CI green all checks; MERGEABLE/CLEAN, not draft; model claude-opus-5-5 (claude-agent)

## Acceptance

- [ ] The unit, hygiene and integration workflows provision uv with a SHA-pinned setup-uv at the version environment.yml
      pins, with no Miniconda step, and a test enforces it.
- [ ] The 10 s port-release unit test runs in under 1 s with a fake clock and still asserts the full wait.
- [ ] The PR's own CI runs and the full local suite pass. Code is self-explaining: no docstrings and no comments except
      `# why:`.

## Resolution

Delivered via [PR #174](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/174) and merged into `main`
(`2925068`):

- **Key Deliverables**: test-unit, test-hygiene and test-integration provision uv with `astral-sh/setup-uv` pinned by
  SHA (v10.4.2) at environment.yml's uv version, with the uv cache and plain `bash`; Miniconda and the login-shell
  wrapper are gone from those three workflows. make.yml keeps Conda.
- **Verification**: `tests/test_ci_toolchain_pins.py` enforces the provisioning; the 10 s port-release test uses a fake
  clock (`clock.now >= PORT_RELEASE_TIMEOUT_SECONDS` still asserts the full wait); the PR's CI checks were green at
  review (Test - Unit, Test - Integration, Test - Hygiene, Docker Build, Run Make) and it was approved with 0 critical,
  important or nit findings.
- **Holon Flow Traversal**: intent, plan, execute, review loop and calibration
  (`plans/I-1796900276-coh-ci-uv-provisioning/P-1796900303-CLA-CO5.5_calibration.md`) completed on the PR.
- **Post-merge**: main CI on `2925068` at the post-merge check: Run Make and Test - Unit still queued (pending, not
  red), every other run succeeded.
