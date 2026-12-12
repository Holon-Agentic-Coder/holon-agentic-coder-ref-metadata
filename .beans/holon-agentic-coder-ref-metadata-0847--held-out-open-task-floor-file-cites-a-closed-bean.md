---
# holon-agentic-coder-ref-metadata-0847
title: "Held-out open-task floor file cites a closed bean and the floor is not confirmed by the maintainer"
status: in-progress
type: task
priority: low
tags:
  - harness
  - audit
created_at: 2026-12-08T22:14:40Z
updated_at: 2026-12-09T18:38:14Z
---

## Notes

Found by the 2026-12-08T22:10:34Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`).

### Evidence

- `.agents/held_out_open_task_floors.json` records `{"holon-coherence": {"open_task_floor": 5, "bean": "0831"}}`. Bean
  `0831` is `completed` (`COH #159`, merged `c58132cf`).
- `.agents/skills/ecosystem_audit/scripts/held_out_benchmark.py` prints `see bean <floor_bean>` when a repository is
  below its floor (line `139`), so the next `SATURATED` line would send the reader to a closed bean. The loader checks
  only that the `bean` value is not empty (line `118`).
- The resolution of `0831` says the floor of `5` "is this bean's proposal and is not yet confirmed" by the maintainer.
- Current reading: coherence `origin/main@c58132cf` has `open_tasks 8` (`41/49`), `saturated: false`; the open defect
  beans are `0833`-`0837`, two of them with approved PRs (`COH #160`, `#161`). Once those five are fixed the count falls
  to `3` or lower, below the floor.
- HAC reports `open_tasks 8` as well and has no floor entry.

### Proposed change

1. Point the coherence entry at an open standing bean for refilling the held-out set (this bean, until a better owner
   exists), and record the maintainer's confirmation of the floor value with its date.
2. Extend `.agents/scripts/check_beans.py` (or a test in `tests/`) to fail when a floor entry names a bean that is
   `completed` or `scrapped`.
3. Decide with the maintainer whether HAC gets a floor entry.

### Expected gain and cost

- Gain: the saturation warning always names a bean someone can act on; the benchmark does not go quiet again when the
  open defects are fixed.
- Cost: one JSON edit, one check, one question to the maintainer.
- 2026-12-08T23:21:34Z: Floor file re-pointed from completed bean 0831 to this bean; check_beans.py
  (floor_bean_problems, run at commit and in CI) now fails when a floor entry names a missing, completed or scrapped
  bean, with tests in tests/test_check_beans.py. Left in-progress: the coherence floor value of 5 is still the proposal
  of 0831 and awaits a dated maintainer confirmation, and the maintainer has not yet decided whether HAC gets a floor
  entry. Do not close this bean while the floor file names it.
- 2026-12-09T03:48:57Z: Audit 2026-12-09T03:41:32Z (docs/ecosystem-audit-report-2026-12-09T03-41-32Z.md): coherence
  held-out benchmark at origin/main 95b68f27 is 0.897959 (44/49), open_tasks 5, exactly on the floor of 5 after COH #160
  and #161 fixed two open-defect tasks (and one more passed). The next coherence defect fix that closes a held-out task
  takes it below the floor (SATURATED); add new real open-defect tasks, reproduced on main, before launching more
  coherence fix flows. The floor value still awaits the maintainer's dated confirmation.
- 2026-12-09T18:38:14Z: New held-out open-defect tasks drafted in bean 0876 (five defects, beans 0877-0881) so the
  coherence floor of 5 holds once 0834-0836 are fixed.

## Acceptance

- [x] Every entry of `.agents/held_out_open_task_floors.json` names an open bean, and a check fails when one does not.
- [ ] The coherence floor value carries a dated maintainer confirmation (in this bean or in the file's owning document).
- [ ] The maintainer's decision on a HAC floor is recorded here.

## Resolution
