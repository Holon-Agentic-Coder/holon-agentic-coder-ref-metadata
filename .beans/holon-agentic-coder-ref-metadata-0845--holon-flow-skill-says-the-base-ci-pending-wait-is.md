---
# holon-agentic-coder-ref-metadata-0845
title: "holon_flow skill says the base-CI pending wait is 600 s while the wrapper and the engine wait 1200 s"
status: completed
type: task
priority: low
tags:
  - harness
  - docs
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-08T23:21:34Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`).

### Evidence

- `.agents/skills/holon_flow/SKILL.md` line `353`: "a base still pending after 600 s is refused too".
- `.agents/skills/holon_flow/scripts/flow_base_ci.py` line `20`: `DEFAULT_TIMEOUT_SECONDS = 1200` (override:
  `HOLON_BASE_CI_PENDING_SECONDS`). The engine agrees: `base_ci_gate.py` on HAC `origin/main@bc9eec7d` has
  `BASE_CI_WAIT_SECONDS = 1200`.
- The longer wait is what ran: `preflight:base-ci` took `964.3 s` on the resume of `hac-testing-preexisting-mark`
  (`2026-12-08T12:59:24Z -> 13:15:28Z`) and ended `ok`; under the documented `600 s` it would have been refused.

### Proposed change

Correct the sentence in the skill to `1200 s` and name the `HOLON_BASE_CI_PENDING_SECONDS` override. Add a test in
`tests/` that reads `DEFAULT_TIMEOUT_SECONDS` and fails when the skill text quotes a different number, so the two cannot
drift again.

### Expected gain and cost

- Gain: a driver that reads the skill no longer expects a refusal at `10 min` and stops a wait that is still in budget.
- Cost: one sentence and one small test.

## Acceptance

- [x] The skill states the same pending wait as `flow_base_ci.DEFAULT_TIMEOUT_SECONDS` and names the override variable.
- [x] A harness test fails when the number in the skill and the constant differ; `uv run pytest` passes.

## Resolution

`.agents/skills/holon_flow/SKILL.md` now says a base still pending after `1200 s` (override:
`HOLON_BASE_CI_PENDING_SECONDS`) is refused.
`tests/test_flow_base_ci.py::test_the_skill_quotes_the_pending_wait_of_the_code_and_names_its_override` reads
`flow_base_ci.DEFAULT_TIMEOUT_SECONDS` and `BASE_CI_PENDING_ENV` and fails when the skill sentence quotes another number
or variable.
