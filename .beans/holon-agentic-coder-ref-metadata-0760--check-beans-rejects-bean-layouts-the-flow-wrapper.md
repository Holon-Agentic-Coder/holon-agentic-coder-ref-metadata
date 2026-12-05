---
# holon-agentic-coder-ref-metadata-0760
title: "check_beans rejects bean layouts the flow wrapper refuses; stamp.py appends bean notes under Notes"
status: todo
type: bug
priority: high
tags:
  - harness
  - beans
  - coordinator-failures
created_at: 2026-12-05T12:39:28Z
updated_at: 2026-12-05T12:39:28Z
---

## Notes

Self-improvement audit 2026-12-05T12:35:30Z (fifth merge). Repeat class from the coordinator failure ledger.

- **Evidence:** CF-0128 (12:26Z): beans 0740-0749 written by the previous audit had `### Acceptance` under `## Notes`,
  so `intent_coverage.py` refused the 0742 launch ("bean has no acceptance section"). CF-0129 (12:35Z): a launch note
  for 0737 was inserted with an edit anchored on `## Resolution`, landing it inside `## Acceptance`, so the 0737 launch
  was refused as a second acceptance item. Both were caught only at flow launch. 0750 fixed the reader and the skeleton;
  nothing checks a bean's layout at commit time, and there is no helper for adding a note.
- **Proposed change:** (1) `check_beans.py` (run by `harness_commit.py` and CI) fails a non-completed bean whose
  acceptance is not a top-level `## Acceptance` (or a heading `intent_coverage.py` reads) or whose acceptance body holds
  anything but bullet items; (2) `stamp.py note <bean-id> "<text>"` appends a clock-stamped bullet at the end of
  `## Notes` and touches `updated_at`.
- **Gain:** the two refused-launch classes are caught at commit, not at launch. **Cost:** small script change plus
  tests.

## Acceptance

- `check_beans.py` rejects a todo or in-progress bean with nested or missing acceptance, or with non-bullet lines in its
  acceptance section; a test reproduces CF-0128 and CF-0129 layouts and both fail.
- `stamp.py note <bean-id> "<text>"` appends under `## Notes` with a clock-read UTC stamp and updates `updated_at`; a
  test covers a bean whose Notes section is empty and one where Notes is followed by Acceptance.
- `.agents/workflows.md` names `stamp.py note` as the way to add bean notes.

## Resolution
