---
# holon-agentic-coder-ref-metadata-0750
title:
  "Flow wrapper refuses audit beans: intent_coverage reads only '## ' headings while audit beans put Acceptance under
  '###'"
status: completed
type: task
priority: normal
created_at: 2026-12-05T12:00:23Z
updated_at: 2026-12-05T12:19:32Z
---

## Notes

`run_holon_flow.py --bean 0742` exited 2 with "bean has no acceptance section": `intent_coverage.py`
(`is_section_heading` callers, lines 76-88) only matches `^##\s+` headings, while the 2026-12-05T11:47:50Z audit wrote
every bean 0740-0749 with `### Acceptance` nested under `## Notes`. Every flow launched from those beans is refused at
pre-flight. Worked around for 0742 by promoting its heading to `## Acceptance`.

## Acceptance

- `intent_coverage.py` recognises Acceptance-family headings at any level from `##` to `####` (section ends at the next
  heading of the same or higher level), with a test on an h3-nested bean.
- The self-improvement audit brief/skill writes Acceptance as a `##` section, or new_bean output is checked for it.

## Resolution

`intent_coverage.py` now reads Acceptance-family headings at levels `##` to `####` (`SECTION_HEADING`); a section ends
at the next heading of the same or higher level, deeper headings stay inside it. `new_bean.py` skeleton now emits a
top-level `## Acceptance` between Notes and Resolution, and `.agents/self-improvement-audit.md` requires audit beans to
list acceptance items there (never a nested `###`); holon_flow SKILL.md documents the levels. Tests in
`tests/test_intent_coverage.py` (h3 audit bean, levels 2-4, section end, h1/h5 ignored) and
`tests/test_harness_commit.py` (skeleton order) failed before (7 failures) and pass after; full suite 612 passed.
