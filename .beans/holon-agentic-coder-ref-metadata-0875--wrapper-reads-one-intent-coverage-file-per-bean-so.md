---
# holon-agentic-coder-ref-metadata-0875
title:
  "Wrapper reads one intent-coverage file per bean, so concurrent or resumed slices of one bean need hand swaps of
  todo/intent-coverage-<id>.json"
status: completed
type: task
priority: normal
created_at: 2026-12-09T18:14:05Z
updated_at: 2026-12-09T19:46:25Z
---

## Notes

2026-12-09: beans 0871 (three slices in flight at once) and 0424 (slice 4 waiting to resume while slice 5 launched)
share todo/intent-coverage-<bean>.json. The coordinator had to copy .sliceN.json files over it before each launch and
around each resume, and a resume that reads the wrong slice's coverage would refuse or check the wrong items. Fix: the
wrapper looks up todo/intent-coverage-<bean>-<slug>.json first (falling back to the per-bean file), and drafters write
the per-slug name.

- 2026-12-09T19:46:25Z: Resolution: intent_coverage.coverage_path prefers todo/intent-coverage-<bean>-<slug>.json
  (intent slug) and falls back to the per-bean file; the wrapper only checks coverage on fresh launch (resume skips it).
  Test and SKILL.md updated.

## Acceptance

- [x] run_holon_flow.py prefers todo/intent-coverage-<bean>-<slug>.json over the per-bean file, on launch and resume.
- [x] A test covers two slices of one bean with different coverage files.
- [x] Drafter briefs and the holon-flow skill name the per-slug file.

## Resolution
