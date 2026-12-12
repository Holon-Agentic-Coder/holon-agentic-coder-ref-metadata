---
# holon-agentic-coder-ref-metadata-0669
title: "Coherence: SHA-pin all 27 GitHub Actions uses references across .github/workflows"
status: completed
type: task
priority: normal
created_at: 2026-12-03T01:12:15Z
updated_at: 2026-12-04T05:45:36Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit)

- `ecosystem_audit.py` on `holon-coherence@3a23cfade` reports **`unpinned_github_actions_count = 27`** across
  `.github/workflows/*.yml` (using mutable tags such as `actions/checkout@v7`, `actions/cache@v4`,
  `actions/upload-artifact@v4`, `conda-incubator/setup-miniconda@v3`, `docker/setup-qemu-action@v3`,
  `docker/setup-buildx-action@v4`, `crazy-max/ghaction-github-runtime@v4`).
- Mirrors HAC Bean `0662` (`HAC: SHA-pin all 34 GitHub Actions uses references across .github/workflows`).

### Proposed Change

1. Resolve each third-party GitHub Action tag across `holon-coherence/.github/workflows/*.yml` to its full 40-character
   commit SHA with a `# vX.Y.Z` tag suffix.
2. Add or extend a CI/hygiene test asserting `0` unpinned third-party `uses:` references in `.github/workflows/*.yml`.

### Expected Gain & Cost

- Closes the supply-chain action-pinning gap in `holon-coherence` (Aspect 9 -> `9.5+ / 10`).
- Cost: small, workflow YAML updates plus a static workflow-pinning test, delivered via Holon flow.

Audit 2026-12-04T05:24:59Z: `unpinned_github_actions` is now **29** (was 27) at `holon-coherence@74d5864`; #106 added
uses in `make.yml`. Pin all 29.

## Acceptance Criteria

- [ ] Every external `uses:` reference across `holon-coherence/.github/workflows/*.yml` is pinned to a 40-hex commit SHA
      (`ecosystem_audit.py` reports `unpinned_github_actions_count = 0`).
- [ ] A workflow hygiene test fails on any newly added unpinned `uses:` reference, and `uv run pytest` +
      `uv run task lint` pass.

## Resolution

Delivered via [PR #108](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/108) (`coh-sha-pin-actions`, intent
`I-1796354517`) and merged into `main` (`19e9e5c9`); head `7b1d62d3`, review `APPROVED` on `5f11a536`, Stage 5
calibration `plans/I-1796354517-coh-sha-pin-actions/P-1796354540-CLA-CO5.5_calibration.md`, 12/12 CI checks `SUCCESS`:

- **Key Architectural Deliverables**: every third-party `uses:` in `.github/workflows/*.yml` and
  `.github/actions/docker-pull/action.yml` pinned to a 40-hex commit SHA with a trailing `# why: <tag>` comment.
- **Verification & Tests**: new `tests/test_workflow_action_pins.py` fails on any unpinned third-party `uses:`.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed.
