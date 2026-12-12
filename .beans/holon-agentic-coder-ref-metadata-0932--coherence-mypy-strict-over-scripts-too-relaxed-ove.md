---
# holon-agentic-coder-ref-metadata-0932
title:
  "Coherence: mypy strict over scripts too, relaxed override down to the reserved hybrid cache and two re-export modules"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - typing
created_at: 2026-12-10T22:05:38Z
updated_at: 2026-12-10T23:11:18Z
---

## Notes

Final turn of the Coherence strict-mypy improvement (follows bean 0919, PRs #177 and #180). On Coherence main `9ec514a`
the relaxed override still lists 11 modules and `scripts` is not in the mypy files. With the override cut to 4 and
`scripts` added, mypy reports 4 errors in the three ratchet tests (Any returns, an Any-typed capsys, a bare dict); the
other four held modules and all 15 scripts are already strict-clean. `commands.endpoints` and
`container.docker_run_args` stay relaxed because nine files read their implicit re-exports and those files belong to the
0922 turn-2 import-path work (agreed with its drafter); the reserved `hybrid_cache` and its test stay relaxed. Three of
the six files are whole-tree ratchet tests, so this slice is solo against work editing src/ or scripts/. HAC home:
Coherence's own typecheck gate (HAC 0533 is the HAC counterpart).

- 2026-12-10T22:07:48Z: Intent drafted: todo/intent-0919-coh-mypy-relaxed-final.json (slug coh-mypy-relaxed-final,
  holon-coherence), coverage todo/intent-coverage-0932-coh-mypy-relaxed-final.json, patch
  todo/prototype-coh-mypy-relaxed-final.patch. Prototype on COH main 9ec514a: 6 files (README.md, pyproject.toml,
  tests/test_complexity_baseline.py, tests/test_module_budgets.py, tests/test_mypy_strict.py,
  tests/test_typecheck_gate.py), +20 -31, one concern (strict typing). files = src, tests, scripts; relaxed 11 -> 4
  (endpoints, docker_run_args, hybrid_cache, test_hybrid_cache); no src/scripts edits, no cast/vars/type: ignore. mypy
  strict no issues in 238 files, ruff/format/task lint green, full suite via suite_lock 2775 passed, 9 deselected, 0
  failed. launch_readiness --bean 0932 exit 0, No overlap, no Refused, no waiver warning. Disjoint from 0922 turn 2 (its
  drafter holds the 9 readers of the two re-export modules; agreed). Three ratchet tests in scope: solo vs work editing
  src/ or scripts/, so 0922 turn 2 and this slice run one after the other. EV 0.4 (COH scale), P(clean) 0.85, 0.9
  slot-hours incl. 0.35 queue; F3 ~0.30, F4 ~0.18. Not launched.
- 2026-12-10T22:21:30Z: PR #181 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/181), head
  6f1a8dc2eba0e903339636afacc7d7baec355a3a, approved (3/3 reviewers, consensus), calibrated (report in PR diff), model
  claude-opus-5-5 via claude-agent

## Acceptance

- [x] mypy runs with strict = true over src, tests and scripts and reports no issues.
- [x] Only the reserved hybrid cache module and its test, plus the two modules whose implicit re-exports open
      import-path work still reads (commands.endpoints, container.docker_run_args), stay relaxed, in one override block
      whose module list a test freezes so it can only shrink.
- [x] No runtime behaviour change; ruff, the module budget check and the full suite pass. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution

Delivered via [PR #181](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/181) and merged into `main`
(`4e0ee51`, mergedAt 2026-12-10T23:06:39Z):

- **Key Deliverables**: `scripts` added to the mypy files list (`["src", "tests", "scripts"]`); `strict = true` runs
  over all three with no issues; the relaxed override cut from 11 modules to the four held ones (`commands.endpoints`,
  `container.docker_run_args`, `hybrid_cache`, `tests.test_hybrid_cache`) with a `# why:` comment;
  `tests/test_mypy_strict.py` frozen allowance shrunk to the same four; the three ratchet tests typed (typed locals,
  `pytest.CaptureFixture[str]`, `dict[str, Any]`).
- **Verification & Tests**: `pr_readiness.py 181 --record` READY (review APPROVED on 568e8a1e, Stage 5
  calibrate=success). Main CI on `4e0ee51` green (`MAIN GREEN`): unit, make, hygiene, integration, ledger-invariants,
  no-harness-references, commit-trailers, docker-build, macOS gates all success. Static check of
  `origin/main:pyproject.toml` matches the acceptance criteria.
- **Holon Flow Traversal**: Intent -> Plan -> Execute -> Review -> Calibrate completed (plan `P-1796940643-CLA-CO5.5`,
  model claude-opus-5-5 via claude-agent).
- **Post-merge**: coherence image `holon-coherence:latest` rebuilt and CLI reinstalled from `4e0ee51` (image
  `sha256:fcf9d47b237b`).
