---
# holon-agentic-coder-ref-metadata-0743
title: "Coherence: 100 percent return typing and sys.exit only at the CLI entry point"
status: completed
type: task
priority: normal
tags:
  - self-improvement
  - coherence
  - clean-code
created_at: 2026-12-05T11:50:46Z
updated_at: 2026-12-07T00:11:59Z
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
- 2026-12-06T13:42:46Z: Maintainer authorized formatting
  plans/I-1796477117-coh-exit-boundary-ret-typing-v2/P-1796477147-CLA-CO5.5.md with prettier@3.8.4 (CF-0139) and
  switching runner to antigravity-agent/gemini-4-neon; resuming Stage 4 on PR #135.
- 2026-12-06T20:18:18Z: READY: Coherence PR #135 (coh-exit-boundary-ret-typing-v2, head 8a805fa5): 5/5 stages complete
  after resuming on antigravity-agent/gemini-4-neon; Consensus APPROVED (710ed6e7); Stage 5 calibrate=success (EV
  predicted -1.38, actual -0.36, delta +1.02, P-1796477147-CLA-CO5.5_calibration.md in diff); 12/12 CI SUCCESS;
  MERGEABLE/CLEAN. Awaiting human maintainer merge.
- 2026-12-06T20:22:08Z: Post-merge: coherence PR #135 merged into main (39d62330b); pr_readiness --record confirmed
  consensus=ok (APPROVED on 710ed6e7), calibration=ok, pipeline=ok (12/12 CI SUCCESS); main_ci_check verdict: MAIN GREEN
  (39d62330); holon-coherence reinstalled. Bean stays in-progress for slice 2 (commands/start.py sys.exit removal).
- 2026-12-06T21:13:54Z: Launched slice 2 flow coh-start-exit-boundary (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap); launch_readiness, holon intent-check (Missing: none), and intent_coverage green.
- 2026-12-06T21:31:51Z: parked 2026-12-06: PR #143 (coh-start-exit-boundary) passed Stages 1-3 and reached 3/3 APPROVED
  (0/0/0) in Stage 4 iter 1, halted solely on red Coherence main 12617509 (test_shallow_wrapper_ratchet.py, repair bean
  0783); merge origin/main and resume from checkpoint (--from-stage review) once 0783 merges.
- 2026-12-06T23:27:30Z: Unparked PR #143 (coh-start-exit-boundary) after Coherence PR #144 restored MAIN GREEN
  (94e7b768); merged origin/main into execution branch and resumed --from-stage review on
  antigravity-agent/gemini-4-neon.
- 2026-12-06T23:37:09Z: PR #143 (coh-start-exit-boundary, head 0dac3534) verified READY: consensus APPROVED (3/3) on
  3d8d871b, Stage 5 calibrated (P-1796591777-ANA-G4N_calibration.md, EV pred 0.47 / actual 0.09, delta -0.38), 12/12 CI
  green, MERGEABLE/CLEAN, zero docstring/non-# why comment regressions; awaiting maintainer merge.

## Acceptance

- Every function has a return annotation; a test fails on a new unannotated function.
- `sys.exit` appears only in the CLI entry point(s); commands return exit codes or raise a typed error the entry point
  maps; a shrink-only count test guards it.
- No behaviour change; `uv run pytest` and mypy green.

## Gain and cost

Moves coherence Clean code from 8.6 to about 9.5. One or two flows.

## Resolution

Delivered across two slices and merged into `holon-coherence` `main`:

- **Slice 1 ([PR #135](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/135), merge `39d62330`)**: Brought
  `src/` and `scripts/` to 100% return typing and moved `sys.exit` to `cli.main` via typed errors for `agent_flags`,
  `docker_ops`, `runner`, container image, and lifecycle with return-annotation and `sys.exit` ratchets (leaving only
  `commands/start.py` in the allowance). `pr_readiness --record` confirmed `consensus=ok` (`APPROVED` on `710ed6e7`),
  `calibration=ok` (`P-1796477147-CLA-CO5.5_calibration.md`), `pipeline=ok` (`12/12` CI `SUCCESS`); `main_ci_check`
  `MAIN GREEN` (`39d62330`).
- **Slice 2 ([PR #143](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/143), merge `f6a64636`, head
  `0dac3534`)**: Completed the `commands/start.py` `sys.exit` boundary migration (`coh-start-exit-boundary`).
  `pr_readiness.py 143 --repo Holon-Agentic-Coder/holon-coherence --record` reported `READY`
  (`gates: consensus=ok, calibration=ok, pipeline=ok`, `APPROVED` on `3d8d871b`, Stage 5 `calibrate=success` at
  `plans/I-1796591751-coh-start-exit-boundary/P-1796591777-ANA-G4N_calibration.md`, `12/12` CI checks `SUCCESS`).
- **Holon Flow Traversal**: Both slices completed all 5 stages (Intent -> Plan -> Execute -> Review Loop ->
  Calibration), and post-merge `main_ci_check.py` confirmed `MAIN GREEN` at `5cc09778`.
