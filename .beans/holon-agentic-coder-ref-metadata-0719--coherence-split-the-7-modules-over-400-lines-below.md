---
# holon-agentic-coder-ref-metadata-0719
title: "Coherence: split the 7 modules over 400 lines below 350"
status: completed
type: task
priority: normal
created_at: 2026-12-04T07:42:39Z
updated_at: 2026-12-06T21:27:19Z
---

## Notes

The 2026-12-04T05:24:59Z audit: holon-coherence has 16 files > 200L, 10 > 350L and 7 > 400L, holding Modularity at 8.0
(target 9.5).

Audit (self-improvement audit 2026-12-05T12:40:21Z, fifth merge), coherence `5b3e6ef`: >350 is 5 and >400 is 2 after
#125. The largest remaining file is `scripts/ci_timing_gate.py` (486L), which the audit counts with the source tree;
then `commands/start.py` 428 (slice in flight), `container/lifecycle.py` 396, `providers/openai.py` 395,
`providers/gemini.py` 366. Five stale overrides remain (0637).

- 2026-12-05T14:50:53Z: Post-merge of coherence PR #130 (d41cd07, coh-split-start-command, merged 2026-12-05T14:43:43Z;
  sweep head 50f52d0 MAIN GREEN): commands/start.py 428L to 304L plus local_llm_route.py. All src/ modules are now <=
  400 lines (container/lifecycle.py 396, providers/openai.py 395, providers/gemini.py 366). Not closed:
  scripts/ci_timing_gate.py is 486 lines, a non-test module, and ecosystem_audit.py on 50f52d0 still reports
  files_over_400 = 1 (files_over_350 = 4); remaining slice: split scripts/ci_timing_gate.py below 400.
- 2026-12-05T14:55:50Z: Last slice (scripts/ci_timing_gate.py 486L) PARKED before launch: open coherence PR #135
  (coh-exit-boundary-ret-typing-v2, Stage 4, unit/hygiene CI red) edits scripts/ci_timing_gate.py (typing import,
  _NoRedirect.redirect_request and _get_json return annotations), the one file this slice cannot avoid. No budget-file
  change needed (CF-0137 clear): split into scripts/ci_timing_record.py and scripts/ci_timing_verdict.py (each <=200L)
  leaves ci_timing_gate.py ~300L under its 486 override (ratchet notice only); fetch layer and CLI stay put because
  tests monkeypatch _get_json, _download_zip and urllib on ci_timing_gate. Intent ready:
  todo/intent-0719-coh-split-ci-timing-gate.json (slug coh-split-ci-timing-gate). Launch once #135 merges (re-check open
  PRs and flow-* touch sets first).
- 2026-12-06T20:24:41Z: Launched last slice coh-split-ci-timing-gate on antigravity-agent/gemini-4-neon (unblocked after
  PR #135 merged, Coherence main 39d62330 green; launch_readiness clear). intent-check: 0 missing; advisory companion
  scripts/pre_commit_check.py excluded because split only refactors ci_timing_gate internals and pre_commit_check.py is
  held by live flow 0776 v2.
- 2026-12-06T20:55:01Z: READY: Coherence PR #142 (coh-split-ci-timing-gate, head 96f23f63): 5/5 stages complete on
  antigravity-agent/gemini-4-neon; Consensus APPROVED (46e2cd44); Stage 5 calibrate=success (EV predicted -0.69, actual
  -0.14, delta +0.55, P-1796588725-ANA-G4N_calibration.md in diff); 12/12 CI SUCCESS; MERGEABLE/CLEAN. Awaiting human
  maintainer merge.
- 2026-12-06T21:27:19Z: Post-merge: coherence PR #142 (coh-split-ci-timing-gate, head 96f23f63, readiness gates:
  consensus=ok, calibration=ok, pipeline=ok) merged into main at 12617509; scripts/ci_timing_gate.py split to 343L (+
  scripts/ci_timing_record.py 108L, scripts/ci_timing_verdict.py 128L), 0 non-test modules >400L remaining.

## Acceptance

- No holon-coherence non-test module exceeds 400 lines; each split module is cohesive and below 350 where natural.
- No behaviour change; `uv run pytest` green; module budgets not raised.

## Progress

- Progress (`2026-12-05T10:05:49Z`):
  [coherence PR #116](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/116) (`ad4227212f`)
  (`coh-split-large-modules`, READY) merged 2026-12-05: `providers/anthropic.py` 621L split into `anthropic_history.py`,
  `anthropic_cache_control.py`, `anthropic_cache_inject.py`; evaluation.py split by #111. Remaining > 400L on main
  `ad42272`: `container/lifecycle.py` 604, `commands/agents.py` 451, `providers/translation.py` 440, `commands/start.py`
  428, `commands/ab_test.py` 401.
- Progress (`2026-12-05T11:06:34Z`): translation slice launched as flow `coh-split-translation-provider`
  (claude-agent/opus, coherence base `a58dc6d`): `providers/translation.py` 440L into `translation_messages.py`,
  `translation_request.py`, `translation_response.py`, `translation_sse.py` with `translation.py` re-exporting the
  public API.
- Progress (`2026-12-05T11:17:29Z`):
  [coherence PR #119](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/119)
  (`coh-split-translation-provider`, READY): 5 stages in 11 min, review 3/3 APPROVED at iteration 1 (0 findings),
  calibrated (EV predicted -0.51, actual -0.42), CI 12/12 green, MERGEABLE/CLEAN. `translation.py` 440L to 11L facade;
  new modules 133/74/95/151L. Awaiting maintainer merge; summary line "Consensus: CHANGES_REQUESTED" with one CI check
  pending is already bean 0705.

- Progress (`2026-12-05T11:21:14Z`): lifecycle slice launched as flow `coh-split-container-lifecycle`
  (claude-agent/opus, coherence base `a58dc6d`): `container/lifecycle.py` 604L into `docker_probe.py` and
  `docker_run_args.py`, with readiness polling and `ProxyLifecycle` kept in `lifecycle.py` (every name tests patch on it
  stays bound there).

- Progress (`2026-12-05T11:34:51Z`):
  [coherence PR #122](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/122) (`coh-split-container-lifecycle`,
  READY): 5 stages in 13 min, review 3/3 APPROVED at iteration 1 (0 findings), calibrated (EV predicted -0.76, actual
  -0.12), CI 12/12 green, MERGEABLE/CLEAN. `lifecycle.py` 604L to 396L (below 400, not below 350: readiness polling and
  `ProxyLifecycle` stay because tests patch their globals); new `docker_probe.py` 149L, `docker_run_args.py` 139L; only
  `tests/test_settings.py` changed among tests. Awaiting maintainer merge. Remaining > 400L on main:
  `commands/agents.py` 451, `commands/start.py` 428, `commands/ab_test.py` 401 (`translation.py` in #119).

- Progress (`2026-12-05T11:39:02Z`): agents slice launched as flow `coh-split-agents-command` (claude-agent/opus,
  coherence base `a58dc6d`): `commands/agents.py` 451L into `agent_flags.py` (argv flag parsing) and `agent_help.py`
  (help text), run path and every test-patched name kept in `agents.py` with re-exports; `tests/test_settings.py`
  untouched (moved code reads no environment).

- Progress (`2026-12-05T11:39:22Z`): ab-test slice launched as flow `coh-split-ab-test-command` (claude-agent/opus,
  coherence base `a58dc6d`): `commands/ab_test.py` 401L, live proxy replay moved into `commands/ab_test_live_replay.py`;
  workload runner and dispatch stay in `ab_test.py` (tests patch their globals there), moved names re-exported.

- Progress (`2026-12-05T11:50:54Z`):
  [coherence PR #124](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/124) (`coh-split-ab-test-command`)
  merged by the maintainer at 11:47:04Z (`55c0576`): review 3/3 APPROVED at iteration 1 (0 findings), but Stage 5
  calibration had not run (it then refused on "CI unknown" for the post-merge head; engine bug bean 0739). Not
  calibrated; review ledger rows and calibration report absent from main. `ab_test.py` 401L to 298L, new
  `ab_test_live_replay.py` 129L; no test files changed. Remaining > 400L: `commands/agents.py`, `commands/start.py`.

- Progress (`2026-12-05T11:53:52Z`): merged 2026-12-05 (main CI green on the sweep head):
  [#119](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/119) (`609bd03`, `translation.py` 440L to 11L
  facade plus 4 modules, largest 151L), [#122](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/122)
  (`d8295c2`, `container/lifecycle.py` 604L to 396L plus `docker_probe.py` 149L, `docker_run_args.py` 139L),
  [#124](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/124) (`55c0576`, `commands/ab_test.py` 401L to 298L
  plus `ab_test_live_replay.py` 129L; merged before Stage 5, so no calibration report and the review ledger rows
  `261c7cb` never reached main, bean 0739), [#125](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/125)
  (`cff1cd0`, `commands/agents.py` 451L to 310L plus `agent_flags.py` 104L, `agent_help.py` 50L; calibration on main).
  Readiness `--record`: #119, #122, #125 READY (12/12 CI, APPROVED, calibrated); #124 not ready (calibration missing),
  CI 12/12 and APPROVED on `e4216b1`. Not closed: `commands/start.py` is still 428L (> 400) on main `cff1cd0`;
  `lifecycle.py` 396L is below 400 but above 350.

- Progress (`2026-12-05T11:54:47Z`):
  [coherence PR #125](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/125) (`coh-split-agents-command`): 5
  stages in 15 min, review 3/3 APPROVED at iteration 1 (0 findings), calibrated (EV predicted -0.57, actual -0.06, delta
  +0.51), calibration report in the PR and on main; merged by the maintainer at 11:52:50Z as `cff1cd0`. `agents.py` 451L
  to 310L; new `agent_flags.py` 104L, `agent_help.py` 50L; no test file changed. The wrapper exited 1 only because the
  end-of-flow sync read UNKNOWN mergeability on the already-merged PR (evidence added to bean 0716).

- Progress (`2026-12-05T12:30:31Z`): start slice launched as flow `coh-split-start-command` (claude-agent/opus,
  coherence base `5b3e6ef`): `commands/start.py` 428L, the gateway probe script, `LocalLlmRoute`,
  `probe_host_local_reachable` and `report_local_llm_route` move to `commands/local_llm_route.py`;
  `plan_local_llm_route` and the start path stay in `start.py` (tests patch `detect_host_addresses` and the web/port
  helpers there); `tests/test_settings.py` gains the new module in `MIGRATED_MODULES`. Disjoint from open PRs #128 and
  #129 (#126, #127 merged).

- Progress (`2026-12-05T12:42:46Z`):
  [coherence PR #130](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/130) (`coh-split-start-command`,
  READY, head `c9c5fc79`): 5 stages in 10 min, review 3/3 APPROVED at iteration 1 (0 findings), calibrated (EV predicted
  -0.45, actual -0.06), CI 12/12 green, MERGEABLE/CLEAN. `start.py` 428L to 304L; new `local_llm_route.py` 134L;
  `tests/test_settings.py` +1 line (`MIGRATED_MODULES`). Once merged, no holon-coherence non-test module exceeds 400
  lines. Awaiting maintainer merge.

## Resolution

Delivered across coherence PRs #116 (`ad422721`), #119 (`609bd03`), #122 (`d8295c2`), #124 (`55c0576`), #125
(`cff1cd0`), #130 (`d41cd07`), and finally [PR #142](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/142)
merged into `main` (`12617509`):

- **Key Architectural Deliverables**: Split `scripts/ci_timing_gate.py` (486L to 343L) into
  `scripts/ci_timing_record.py` (108L) and `scripts/ci_timing_verdict.py` (128L), following earlier splits of all
  `src/holon_coherence/` modules >400L (`0` non-test modules >400L remaining on `main` at `12617509`).
- **Verification & Tests**: `tests/test_ci_timing_gate.py` updated; 12/12 PR CI checks `SUCCESS`.
- **Holon Flow Traversal**: All 5 stages (Intent -> Plan -> Execute -> Review Loop `APPROVED` -> Stage 5 Calibration
  `calibrate=success`) completed for PR #142 (`P-1796588725-ANA-G4N_calibration.md`).
