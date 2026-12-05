---
# holon-agentic-coder-ref-metadata-0743
title: "Coherence: 100 percent return typing and sys.exit only at the CLI entry point"
status: in-progress
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - clean-code
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-05T14:57:31Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

coherence@55c0576: return typing **98.8%** (790 of 800 functions), **30** `sys.exit` calls in non-test code, 5 direct
env reads; mypy now covers all of `src` and `tests` with no ignore baseline (#121). Clean code stays at 8.6 (bar: 100%
typing, typed settings, exits only at the CLI boundary). HAC equivalents are 0534 (sys.exit) and 0223 (env).

- 2026-12-05T13:11:37Z: slice 1 launched: flow coh-exit-boundary-return-typing (claude-agent/opus). Scope: 100% return
  typing in src/ and scripts/ (10 functions) plus sys.exit moved to cli.main via a typed error for agent_flags,
  docker_ops, runner, container image and lifecycle, with return-annotation and sys.exit ratchets. Left for slice 2:
  commands/start.py's two sys.exit calls (held by PR #130), kept as the only ratchet allowance.
- 2026-12-05T13:15:52Z: parked 2026-12-05: Stage 3 admission refused on overlap with local flow coh-lazy-package-root
  (bean 0758, I-1796476268, no PR yet) on tests/test_coherence.py; intent and plan P-1796476362-CLA-CO5.5 done,
  checkpoint at
  apps/holon-coherence/flow-coh-exit-boundary-return-typing/.holon/flow/checkpoint-coh-exit-boundary-return-typing.json.
  Resume with run_holon_flow.py --checkpoint (agent claude-agent, model claude-opus-5-5, --no-wait-on-overlap) once
  0758's PR merges or releases tests/test_coherence.py. test_coherence.py only drives cli.main, so it was not actually
  needed in this slice's scope.
- 2026-12-05T13:17:20Z: resumed from plan after dropping tests/test_coherence.py from intent scope (CF-0133);
  claude-agent/opus, --no-wait-on-overlap
- 2026-12-05T13:23:07Z: parked: re-plan P-1796476690 re-added tests/test_coherence.py because the planner reads the
  stale I-branch intent row (scope still lists it); engine plan-scope check failed Stage 2. Old plan backed up at
  refs/backup/coh-exit-boundary-return-typing/P-1796476362 and deleted. Needs a Stage 1 re-cut (fresh I-branch) or wait
  for the 0758 flow (coh-lazy-package-root) to merge, then resume from checkpoint. CF-0135.
- 2026-12-05T13:25:05Z: re-cut from Stage 1 as flow coh-exit-boundary-ret-typing-v2 (slug shortened from the requested
  -return-typing-v2, which is 34 chars, over the 32-char limit), fresh I-branch, intent
  todo/intent-0743-coh-exit-boundary-ret-typing-v2.json: tests/test_coherence.py moved to out_of_scope plus a constraint
  that the Touch Set must not list it (CF-0135). claude-agent/opus, --no-wait-on-overlap. Pre-launch overlap check:
  coherence main 5b3e6ef green; open PRs #130-#134 (#134 is the coh-lazy-package-root flow) and local flow worktrees
  (flatten-flow-passive, heldout-benchmark, lazy-package-root, single-self-doc-gate, split-start-command;
  split-ab-test-command merged as #124) share no file with the scope. SUPERSEDED: old flow
  coh-exit-boundary-return-typing (worktree apps/holon-coherence/flow-coh-exit-boundary-return-typing, checkpoint
  .holon/flow/checkpoint-coh-exit-boundary-return-typing.json, I-1796476339, plan P-1796476690, backup
  refs/backup/coh-exit-boundary-return-typing/P-1796476362) is superseded and must not be resumed; left in place for
  post-merge pruning.
- 2026-12-05T14:00:13Z: Stage 1-3 done on the v2 flow (I-1796477117, plan P-1796477147 Touch Set excludes
  tests/test_coherence.py, Stage 3 admitted with no overlap, E-1796477396). PR
  https://github.com/Holon-Agentic-Coder/holon-coherence/pull/135. Stage 4 blocked: CI hygiene fails only on
  prettier@3.8.4 --check of the flow's own plan file (engine formatted it with prettier@latest); resolver rejects plans/
  as out of touch set; loop keeps iterating. Needs a maintainer-scoped unblock to format the plan file (the standing
  generated-artifact approval lapsed with HAC PR #596). Engine bean 0770; CF-0139.
- 2026-12-05T14:57:31Z: PR #135 unit failure diagnosed: CI tests the merge with coherence main 50f52d0, where #132 added
  src/holon_coherence/benchmark/**main**.py ending in 'raise SystemExit(main())' under a **main** guard;
  tests/test_sys_exit_ratchet.py::test_production_sys_exit_matches_exact_allowance exempts **main** guards only for
  scripts.*, so it reports 'holon_coherence.benchmark.**main**:<module>: 1 new sys.exit/SystemExit site(s)'. Reproduced
  locally on a throwaway merge (1 failed, 6 passed). Fix is in the touch set (exempt module-level **main** guards in src
  package **main** modules too, with a test), but the branch head lacks the benchmark package, so the resolver cannot
  reproduce it until origin/main is merged into the PR branch (PR MERGEABLE, UNSTABLE).

## Acceptance

- Every function has a return annotation; a test fails on a new unannotated function.
- `sys.exit` appears only in the CLI entry point(s); commands return exit codes or raise a typed error the entry point
  maps; a shrink-only count test guards it.
- No behaviour change; `uv run pytest` and mypy green.

## Gain and cost

Moves coherence Clean code from 8.6 to about 9.5. One or two flows.

## Resolution
