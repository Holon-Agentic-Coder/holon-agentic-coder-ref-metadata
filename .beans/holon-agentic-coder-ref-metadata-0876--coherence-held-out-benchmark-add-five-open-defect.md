---
# holon-agentic-coder-ref-metadata-0876
title:
  "Coherence held-out benchmark: add five open-defect tasks so the open-task floor holds after the scrubbing and merge
  fixes"
status: completed
type: task
priority: normal
tags:
  - coherence
  - benchmark
created_at: 2026-12-09T18:35:51Z
updated_at: 2026-12-09T21:06:20Z
---

## Notes

The coherence held-out benchmark sits exactly on its open-task floor of 5 (bean `0847`): on `origin/main` `95b68f27` the
open tasks are the five that beans `0834`, `0835` and `0836` fix. Before those fixes merge, five more real defects
reproduced on `95b68f27` (beans `0877`-`0881`) are added as open held-out defect tasks, so the count stays at 5
afterwards.

Intent: `todo/intent-0876-coh-heldout-refill-five-defects.json` (3 files: `held_out_defect_tasks.py`,
`held_out_defect_handlers.py`, `tests/test_held_out_suite_tasks.py`). Prototype patch:
`todo/prototype-coh-heldout-refill-five-defects.patch`.

- 2026-12-09T18:38:14Z: Intent drafted: todo/intent-0876-coh-heldout-refill-five-defects.json (slug
  coh-heldout-refill-five-defects; 3 files). Prototype on 95b68f27: held-out suite 54 tasks, 10 open; full uv run pytest
  2658 passed, lint and typecheck green. All three prototypes (0876, 0834/0835, 0836) applied together: exactly the five
  new tasks stay open, full suite 2666 passed. Patch todo/prototype-coh-heldout-refill-five-defects.patch. Coverage
  todo/intent-coverage-0876.json.
- 2026-12-09T19:25:28Z: PR #169 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/169), head
  b90387e08e75cb40731ad99e0b453f99e46750e9, approved (3/3 reviewers APPROVED, consensus in review loop), calibrated
  (plans/I-1796841749-coh-heldout-refill-five-defects/P-1796841777-CLA-CO5.5_calibration.md), model claude-opus-5-5 on
  claude-agent

## Acceptance

- [x] Five new open defect tasks (`defect_scrub_string_json_aws_secret_access_key`,
      `defect_scrub_string_bearer_header_line`, `defect_scrub_payload_json_string_api_key`,
      `defect_scrub_string_private_key_query`, `defect_cache_scrub_header_pair_list`) with handlers; each fails on main.
- [x] After this and the fixes for beans `0834`-`0836` merge, the held-out benchmark has exactly 5 open tasks (on the
      floor).
- [x] `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #169](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/169) and merged into `main`
(`ec459ee`). Five open defect tasks are present on main in `held_out_defect_tasks.py`. With beans 0834 to 0836 merged in
PRs #166-#168 the open count is held at the floor by beans 0877 to 0881, which stay open. CI on the merged head is
checked separately by main_ci_check.
