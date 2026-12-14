---
# holon-agentic-coder-ref-metadata-0934
title: "Promote the compatibility-plan check to the wrapper preflight and refuse same-slice add-and-remove"
status: completed
type: task
priority: normal
created_at: 2026-12-10T22:28:49Z
updated_at: 2026-12-13T14:19:26Z
---

## Notes

Maintainer, 2026-12-10: anything new lands side by side with what it replaces, backward and forward compatible, and the
old one retires only in a later slice (`.agents/instructions.md` mindset 7, AGENTS.md hard rule "Compatibility built
in", coordination.md §7a). The first check is `.agents/scripts/launch_readiness_compatibility.py`, run by
`launch_readiness.py --intent` (on demand, drafter side): it refuses an intent whose goal introduces a new tool, gate,
check, dependency, workflow, flag, schema, format, script or field, or whose scope adds a new workflow, `check_*` script
or hook, unless its assumptions or constraints state a compatibility plan and a retirement condition.

It stays out of `run_holon_flow.py` for now, by the principle itself: on 2026-12-10, 8 of 212 drafted intents under
`todo/` trip it and none carries a statement, so a wrapper gate landing at once would refuse intents already drafted.
Invariant `compatibility-built-in` in `.agents/invariants.yml` stays partial until this bean lands.

HAC home: the intent rules of `holon intent-check` (bean 0887).

- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z ran compatibility_refusal over all 385 todo/intent-_.json: 9 trigger,
  7 refused (all drafted before the principle). False positives: 0820 ('Add a measured tool call count': 'tool' as a
  modifier) and 0748 ('add an optional cache_write_tokens field ... default None, so positional construction keeps
  working': the compatibility is stated in the goal, which the check does not read for statements); 0714 x2 and 0831
  (additive optional fields) are refused only for a missing retirement sentence. False negatives since the principle
  (80e9410, 22:32Z): intent-0933-hac-ty-beside-mypy (pins ty==1.4.0, 'a new task typecheck-ty', a new hygiene workflow
  step; no compatibility or retirement statement in assumptions or constraints, yet passes) and
  intent-0935-hac-macos-group-head-only ('New scripts/merge_queue_head.py' is excluded by the (?![\w/-]) lookahead and
  the CI gate script does not match check__.py). Before this check moves into the wrapper pre-flight: detect
  introductions from the scope and prototype diff (new dependency pins in pyproject.toml, new [tool.*] sections, new
  taskipy tasks, new workflow jobs or steps, new scripts a workflow runs) instead of goal prose, read statements from
  the goal too, add 'task', 'step', 'pin' kinds, and a test replaying these 6 intents. HAC home: holon intent-check.

## Acceptance

- `run_holon_flow.py` runs the compatibility check as a `preflight:compatibility` step on new launches (resumes skip
  it), once the intents drafted before this bean have launched or carry a statement; `make_brief.py` describes the step.
- The check also refuses an intent that removes, in the same slice, the tool, gate or config it introduces a replacement
  for (for example a scope that adds ty and deletes the mypy configuration).
- Tests cover both, and the `compatibility-built-in` entry in `.agents/invariants.yml` moves to `enforced` with
  `flow-gate` in `runs_at`.

## Resolution

Updated `.agents/scripts/launch_readiness_compatibility.py` and promoted `compatibility_refusal` to
`.agents/skills/holon_flow/scripts/run_holon_flow.py` (`preflight:compatibility` on new launches, skipped on resumes)
and `.agents/scripts/make_brief.py`:

- Reads compatibility and retirement statements from `goal` alongside `assumptions` and `constraints`, adds `'task'`,
  `'step'`, `'pin'` kinds (with modifier guards so `"tool call"` and `"task ids"` do not false-positive and additive
  optional fields with compatibility guarantees pass), and inspects scope/prototype diffs for new `pyproject.toml`
  dependency pins, `[tool.*]` sections, `[tool.taskipy.tasks]` tasks, workflow jobs/steps, and workflow-invoked scripts.
- Refuses same-slice add-and-remove (e.g. adding `ty` while deleting `[tool.mypy]` or removing a workflow/gate in the
  same slice) even when a compatibility statement is present.
- Added unit and replay tests for all 6 audit intents (`0820`, `0748`, `0714`, `0831`, `0933`, `0935`), same-slice
  add-and-remove, `run_holon_flow.py`, and `make_brief.py` in `tests/test_launch_readiness_compatibility.py`, and
  promoted `compatibility-built-in` to `enforced` (`flow-gate`, `on-demand`) in `.agents/invariants.yml`.
