---
# holon-agentic-coder-ref-metadata-0769
title: "harness_commit refuses commits over other agents untracked beans; add stamp.py status"
status: completed
type: bug
priority: high
tags:
  - harness
created_at: 2026-12-05T13:43:16Z
updated_at: 2026-12-05T13:47:38Z
---

## Notes

- Symptom: `harness_commit.py` refused commits while another agent's bean was still untracked (the 0768 agent was
  refused 4 times over ~10 min while 0767 was untracked; the redaction-bean and 0758 agents were blocked the same way).
- Cause: `staged_validation.staged_bean_problems` runs `check_beans.check_collection` over every indexed bean. A
  committer's new bean N is in the index while an in-flight agent's untracked N-1 is not, so the sequence check reports
  `bean id N-1 is missing`; every indexed bean is also content-checked, not just the ones being committed.
- Also missing: a `stamp.py` command to set a bean's status (agents hand-edited `status:` and `updated_at`).

## Acceptance

- Staged validation content-checks (fields, timestamps, layout from 0760) only the beans whose staged blob differs from
  HEAD.
- Id sequencing and duplicate checks still run over the indexed beans; ids held by untracked bean files in the working
  tree count as allocated, so another agent's untracked bean neither blocks nor fills a gap wrongly; a staged bean that
  reuses a working-tree bean's id is refused.
- An out-of-sequence staged id (gap with no file anywhere) is still refused.
- `stamp.py status <bean-id> <status>` sets `status` and a clock-read `updated_at`.
- Tests on tmp roots only; `uv run pytest` green; workflows.md, rules.md and AGENTS.md list the new command.

## Resolution

- `check_beans.check_collection` takes `changed` (names to content-check; `None` keeps the full CI check) and `reserved`
  (working-tree-only bean names). Reserved ids fill the sequence and count for `blocked_by`; a committed bean reusing a
  reserved id is reported as a duplicate.
- `staged_validation` passes the beans in `git diff --cached -- .beans` as `changed` and untracked bean files as
  `reserved`, so only the beans being committed get the field, timestamp and layout checks.
- `stamp.py status <bean-id> <status>` sets `status` and a clock-read `updated_at`.
- Tests in `tests/test_harness_commit.py` and `tests/test_stamp.py` (tmp roots); full `uv run pytest` green (714).
