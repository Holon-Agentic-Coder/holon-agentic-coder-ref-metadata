---
# holon-agentic-coder-ref-metadata-0721
title:
  "Role images bake prettier@3.8.4 so container markdown formatting and the resolver markdown gate disagree with CI's
  prettier"
status: completed
type: task
priority: normal
created_at: 2026-12-04T08:07:26Z
updated_at: 2026-12-07T10:27:01Z
---

## Notes

- 2026-12-07T07:24:41Z: Launched flow hac-align-prettier-version-parity (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green HAC main 7984828a: removes hardcoded prettier@3.8.4 pin from formatting.py and
  Dockerfile in favor of calibration_format CI-parity Prettier resolution (intent
  todo/intent-0721-hac-align-prettier-version-parity.json, coverage todo/intent-coverage-0721.json).
- 2026-12-07T08:14:40Z: READY: HAC PR #643 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/643, head
  88de7e02cca803579ba9f5166f6ae8e98b1d7e79, MERGEABLE/CLEAN) completed all 5 stages on antigravity-agent/gemini-4-neon
  (after Stage 2 hit config_env DEFAULTS=90 stall and resumed with HOLON_TURN_STALL_SECONDS=600). pr_readiness.py 643
  --record: consensus APPROVED on 8ec7bbc5 (3/3 iter 1), Stage 5 calibrated
  (plans/I-1796628310-hac-align-prettier-version/P-1796628774-ANA-G4N_calibration.md, Predicted EV 62.89 / Actual EV
  63.94, delta +1.05), 18/18 CI checks SUCCESS (gates: consensus=ok, calibration=ok, pipeline=ok); awaiting maintainer
  merge.

## Resolution

Delivered via [PR #643](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/643) and merged into `main`
(`92c171aa028c15691c4748351723360338a0dfb0`):

- **Key Deliverables**: Removed the hardcoded `prettier@3.8.4` pin from `formatting.py` and
  `apps/sandbox-executor/Dockerfile`, aligning container-side markdown formatting and the resolver markdown gate with CI
  Prettier resolution via `calibration_format` parity + pinning tests.
- **Readiness & Verification (`pr_readiness.py 643 --record`)**: Head SHA `88de7e02cca803579ba9f5166f6ae8e98b1d7e79`
  (MERGED), consensus `APPROVED` on `8ec7bbc5`, Stage 5 calibration `calibrate=success`
  (`plans/I-1796628310-hac-align-prettier-version/P-1796628774-ANA-G4N_calibration.md`), `18/18` PR CI checks `SUCCESS`
  (gates: `consensus=ok, calibration=ok, pipeline=ok`), `MAIN GREEN` on `98aa0409`, and role images rebuilt via
  `install-holon` (`org.holon.source-commit=98aa040906a7ccbf03ca8916bf5399be3935ddab`).
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed
  successfully.

## Problem

Found while drafting the hac-format-plan-markdown intent. `apps/sandbox-executor/Dockerfile` installs `prettier@3.8.4`
globally, so inside the role containers bare `npx prettier` / `npx --yes prettier` runs 3.8.4, while CI's unpinned
`npx prettier --check "**/*.md"` runs the registry latest (3.10.2 on 2026-12-04). Confirmed with
`docker run --rm --entrypoint sh holon/agent-claude:latest -c 'npx --yes prettier --version'` (3.8.4) vs
`npx --yes prettier@latest --version` (3.10.2). The hac-format-plan-markdown flow fixes the plan and calibration path
(calibration_format fallback) and adds a Stage 4 host repair for the flow's own plans/executions markdown, but these
stay on 3.8.4:

- `formatting.converge_prettier` pins `PRETTIER_SPEC = "prettier@3.8.4"` (Stage 3 formats touched markdown with it).
- `entrypoint/review_markdown_gate.py` runs bare `npx prettier` (the resolver's pre-push gate checks with 3.8.4).
- `execution_notes_format.py` runs `LINT_DOCS_PRETTIER` (bare `npx --yes prettier`) in the executor container.

## Acceptance Criteria

- [x] Container-side markdown formatting and the resolver markdown gate run the same Prettier as CI lint-md (no 3.8.4
      pin), with a test pinning the resolution.
