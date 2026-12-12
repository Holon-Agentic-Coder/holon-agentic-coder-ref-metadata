---
# holon-agentic-coder-ref-metadata-0608
title: "Reason comments deleted by 0153 slices are never restored as why comments"
status: completed
type: bug
priority: high
tags:
  - self-explaining-code
  - holon-flow
created_at: 2026-11-27T04:43:38Z
updated_at: 2026-12-07T07:19:30Z
---

## Evidence (audit 2026-11-27T04:43Z, PRs #396, #393, #392, #390, #389, #385, #384, #382, #383, #380)

- Removed comment lines that read as reasons (keywords because, so that, otherwise, must, avoid, never, race, ensure) in
  the nine slice diffs: 10, 2, 4, 88, 16, 2, 19, 1, 6, about 148 lines. A heuristic; none of the PR bodies reports how
  many reasons were deleted, so the true count is **not measured**.
- `# why:` lines added: 37, 23, 37, 242, 62, 8, 98, 8, 40; no `# why:` line removed. Added counts include docstring
  reasons, so they do not show which deleted reasons survived.
- Bean 0153 already records deletions per slice (9 in one slice, "Lazy:" import reasons dropped in #401) but no restore
  slice or bean exists: grep of beans for restore finds nothing.

## Goal

1. Measure: a script compares removed comment text against added `# why:` text per merged slice and lists removed
   reasons with no counterpart (file, line, text).
2. Restore: one flow intent per package re-adds the lost reasons as `# why:` where the code cannot show them.
3. Prevent: the 0153 intent template tells the planner to keep each reason as `# why:` and the PR body to report reasons
   kept and deleted.

## Acceptance

- [x] The list of unmatched removed reasons exists for every merged 0153 slice.
- [x] Each entry is restored or marked as shown by the code, with the reason.
- [x] New slice PR bodies report reasons kept and deleted.

## Notes

- **Progress (2026-11-27)**: [PR #417](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/417) (`ea7a43fa`,
  `measure-deleted-why-comments`) merged into `main`: added `scripts/measure_deleted_why_comments.py` and unit tests in
  `apps/sandbox-executor/tests/test_measure_deleted_why_comments.py` scanning merged self-doc diffs for removed reason
  comments without matching `# why:` restorations. Keeping `status: in-progress` for the remaining restore and
  template-prevention slices.
- **Slice 2 (`hac-restore-why-tests`):** Merged into `main` via
  [PR #454](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/454) (`1f44db3eb6`), restoring 16 `# why:`
  comments across 8 test modules (`16/16` CI checks `SUCCESS`).
  - **Readiness (`pr_readiness.py --record`)**: Head `19864a6b`, Consensus `APPROVED` (`ac4308f6`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795817852-hac-restore-why-tests/P-1795817878-ANA-G4N_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
- **Slice 3 (`hac-restore-why-src-batch1`):** Merged into `main` via
  [PR #455](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/455) (`1d8cecca48`), restoring `# why:`
  comments across 6 source modules and updating `apps/sandbox-executor/tests/test_self_doc_modules.py` to
  `allow_why=True` — unblocking Slices 4 & 5 (`16/16` CI checks `SUCCESS`).
  - **Readiness (`pr_readiness.py --record`)**: Head `79ed5987`, Consensus `APPROVED` (`23ba28bc`), Stage 5 calibration
    `calibrate=success` (`plans/I-1795819107-hac-restore-why-src-batch1/P-1795819130-ANA-G4N_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok`.
  - Bean stays `in-progress` for Slices 4 & 5 and the `0153` template-prevention AC.
- **Slice 4 (`hac-restore-why-launcher-batch`):** Parked after Stage 3 halt (`CF-0081`, `a7a913e1`) because
  `apps/sandbox-executor/tests/test_self_doc_modules.py:221` on `main` calls `find_disallowed_comments()` with
  `allow_why=False`, failing tests on restored `# why:` comments in all 7 governed launcher modules (`empty_diff` after
  executor discarded edits). Worktree `apps/holon-agentic-coder/flow-hac-restore-why-launcher-batch` and checkpoint
  preserved for resume/re-sync once `allow_why=True` lands on `main` (`PR #455` / follow-up).
- **Slice 5 (`hac-restore-why-cli-entrypoint`):** Parked on
  [PR #457](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/457) (`1a8ce158`) after Stage 4 iter 1
  halted on `touch_set_violation` (`CF-0082`, `f975da1b`): the 8 restored `# why:` files hit the same
  `test_self_doc_modules.py:221` (`allow_why=False`) failure fixed by pending
  [PR #455](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/455), and the resolver added
  `test_self_doc_modules.py` outside scope (`82b32b211` / `a0fde65c2` unpushed local commits). Worktree
  `apps/holon-agentic-coder/flow-hac-restore-why-cli-entrypoint` and checkpoint preserved: once `PR #455` merges, reset
  local unpushed commits to `1a8ce158`, sync `origin/main`, and resume Stage 4.

- **Slice 4 progress (2026-12-01)**: [PR #458](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/458)
  (`ec6fa977`, `hac-restore-why-launcher-batch`) merged into `main`: restores `# why:` comments across the governed
  launcher modules (`apps/sandbox-executor/src/sandbox_executor/launcher/`) and adds
  `scripts/measure_deleted_why_comments.py` (`14` unmatched removed reasons). Readiness (`pr_readiness.py --record`):
  head `68e87ce1`, Consensus `APPROVED` (`3d1ac1b6`), Stage 5 calibration `calibrate=success`,
  `gates: consensus=ok, calibration=ok, pipeline=ok`; merge-time CI `SUCCESS`. Bean stays `in-progress` for Slice 5 (PR
  #457) and the `0153` template-prevention AC.

- **Slice 5 progress (2026-12-01T03:57:04Z)**:
  [PR #457](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/457) (`a6570aca`,
  `hac-restore-why-cli-entrypoint`) merged into `main`: restores 9 `# why:` comments across 8 CLI/entrypoint/config
  modules; the 10th entry (`entrypoint/taken_ids.py:34`, PR #286) is accounted for as obsolete (its `taken_plan_ids`
  code was removed in PR #341). Readiness (`pr_readiness.py --record`): head `8b551a7c`, Consensus `APPROVED`
  (`de8acf1c`), Stage 5 calibration `calibrate=success`
  (`plans/I-1795819225-hac-restore-why-cli-entrypoint/P-1795819248-ANA-G4N_calibration.md`),
  `gates: consensus=ok, calibration=ok, pipeline=ok`; merge-time CI `16/16 SUCCESS`. Flow worktree and `I-1795819225-*`
  branches removed.
- **Acceptance check (2026-12-01T03:57:04Z, `scripts/measure_deleted_why_comments.py --ref a6570aca`, read-only scratch
  worktree)**: 59 slices scanned, 101 unmatched entries (the script reads historical diffs, so the count does not fall
  as reasons are restored). 61 sit in files handled by PRs #454, #455, #458 and #457. Bean stays `in-progress`;
  remaining:
  - **AC 2**, 38 entries in 11 source modules no restore slice has touched (0 `# why:` lines at `a6570aca`):
    `local_llm.py` 14 (#295), `git_flow.py` 8 (#294), `launcher/containers.py` 4 (#280), `agent_defaults.py` 3 (#303),
    `budgets.py` 3 (#289), `flow/github/adapter.py` 1 (#307), `flow/github/pr.py` 1 (#306), `flow/git_refs.py` 1 (#305),
    `config_env_keys.py` 1 (#292), `git.py` 1 (#288), `launcher/antigravity_mounts.py` 1 (#280). Plus 1 entry to mark as
    not a reason: `tests/test_self_doc_src_g.py:29` (#428), a `# why: reason` fixture string in a file since deleted.
  - **AC 3**, not started: no intent template or PR-body rule yet reports reasons kept and deleted.

- **Slice 6 progress (2026-12-01T07:01:17Z, `hac-restore-why-llm-git-flow`)**:
  [PR #466](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/466) (`7bcdb3d3`) merged into `main`:
  restores all 22 lost reasons as `# why:` comments, 14 in `local_llm.py` (#295) and 8 in `git_flow.py` (#294), within
  their frozen line budgets (main now holds 14 and 8 `# why:` lines). Readiness (`pr_readiness.py --record`): head
  `d860088a` (gates: consensus=ok, calibration=ok, pipeline=ok); Stage 5 `calibrate=success`
  (`plans/I-1796098064-hac-restore-why-llm-git-flow/P-1796099210-CLA-CO5.5_calibration.md`); PR CI 16/16 `SUCCESS`. Flow
  worktree and `I-1796098064-*` branches removed. Remaining:
  - **AC 2**, 16 entries in 9 source modules: `launcher/containers.py` 4 (#280), `agent_defaults.py` 3 (#303),
    `budgets.py` 3 (#289), `flow/github/adapter.py` 1 (#307), `flow/github/pr.py` 1 (#306), `flow/git_refs.py` 1 (#305),
    `config_env_keys.py` 1 (#292), `git.py` 1 (#288), `launcher/antigravity_mounts.py` 1 (#280).
  - **AC 2, false positive**: `tests/test_self_doc_src_g.py:29` (#428), a `# why: reason` fixture string in a file since
    deleted, still to be marked as not a reason.
  - **AC 3**, not started: the 0153 intent template and PR-body rule reporting reasons kept and deleted.

- **Slice 7 (`hac-restore-why-src-batch2`):**
  [PR #470](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/470) (`c333bf41`) merged into `main`:
  restores 15 `# why:` comments across 8 source modules (`launcher/containers.py` 4, `agent_defaults.py` 3, `budgets.py`
  3, `launcher/antigravity_mounts.py` 1, `flow/github/adapter.py` 1, `flow/github/pr.py` 1, `config_env_keys.py` 1,
  `git.py` 1), AST-identical to `origin/main` (`uv run task lint` passed; `uv run task test` 11204 passed, 8 skipped).
  - **Readiness (`pr_readiness.py --record`)**: head `ff4ea3b7` (MERGED), Consensus `APPROVED` (`a3659753`), Stage 5
    calibration `calibrate=success`
    (`plans/I-1796129577-hac-restore-why-src-batch2/P-1796129600-CLA-CO5.5_calibration.md`),
    `gates: consensus=ok, calibration=ok, pipeline=ok` (`16/16` CI checks `SUCCESS`).
  - Bean stays `in-progress`. Remaining:
    - **AC 2**: `flow/git_refs.py` (1 entry, #305), plus false positive / deleted file `tests/test_self_doc_src_g.py:29`
      (#428) to mark as not a reason.
    - **AC 3**: the `0153` intent template and PR-body rule reporting reasons kept and deleted.

- **Slice 8 (`hac-restore-why-src-batch3`):** Merged into `holon-agentic-coder@main` via
  [PR #479](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/479)
  (`c4cf01b9ff70e6d9cc16934ecfb37582434fa93f` at `2026-12-03T00:39:49Z`), completing comment-only `# why:` restoration
  in `flow/git_refs.py` (`1` entry) and remaining governed test modules (`+3` live `# why:` comments in `main` at
  `c4cf01b9f`, accounting for already-obvious/obsolete `test_self_doc_src_g.py` entries in execution notes).
  - **Readiness (`pr_readiness.py --record`)**: Head `7cadc64c` (`MERGED`), Consensus `APPROVED` on `2d5521a9`, Stage 5
    calibration `calibrate=success`
    (`plans/I-1796253989-hac-restore-why-src-batch3/P-1796254012-CLA-CO5.5_calibration.md`), `16/16` CI checks
    `SUCCESS`.
- Bean stays `in-progress` only for AC 3 (the `0153` intent template / PR-body rule reporting reasons kept and deleted).

- Progress (`2026-12-05T10:05:49Z`): [HAC PR #593](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/593)
  (`f3ecb5fdb8`) (`hac-restore-why-comments`, READY) merged 2026-12-05: lost reason comments from earlier 0153 slices
  restored as `# why:` comments. Remaining: AC 3 (slice PR bodies report reasons kept and deleted).
- 2026-12-05T13:34:46Z: Slice 9 launch (coh-restore-why-src-batch1, holon-coherence, claude-agent/claude-opus-5-5):
  restores 13 reasons deleted by coherence self-doc commits 734e557/9c9310f/4469abc as '# why:' in ca_generator.py,
  host_local.py, commands/web_token.py, proxy/steps/{apply_cache,record_metrics}.py, proxy/timing.py; comment-only,
  inline on the zero-headroom ca_generator.py (203/203) and record_metrics.py (216/216). Deferred: metrics_math.py
  reasons deleted by coherence #46 (5f7d6bb; MIN_STREAMING_WINDOW_SEC 'cannot yield a credible tok/s value',
  positive_seconds None-not-0.0, decode non-streaming, tail-prefill fully cached) wait for coherence PR #133, which
  removes the why-less allowlist in tests/test_metrics_aggregation.py that would reject a '# why:' there (CF-0081
  pattern); launch that slice after #133 merges. Overlap check: disjoint from open PRs #130-#134 and every local flow-*
  plan touch set (incl. 0743-v2). intent-check: 0 missing; advisory companions (package **init** re-exports, test
  importers, co-changes) excluded because the edit is comment-only and AST-identical. A full coherence-wide measure of
  other lost reasons is not done yet (heuristic scan found more in tests/ and other src modules).
- 2026-12-05T13:49:37Z: Slice 9 READY: coherence PR #136
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/136, head b242dcab) coh-restore-why-src-batch1: 11
  reasons restored as 14 '# why:' lines across ca_generator.py, host_local.py, commands/web_token.py,
  proxy/steps/apply_cache.py, proxy/steps/record_metrics.py, proxy/timing.py; R4 (CA renewal window) and R12 (replayed
  first byte) recorded as shown by the code (table in executions/E-1796477952-CLA-CO5.5.md). Verified: all six modules
  AST-identical to origin/main 5b3e6ef, only '# why:' lines added, budgets held (ca_generator 203/203, record_metrics
  216/216, host_local 343/357). Stage 4 consensus APPROVED 3/3 in iteration 1 with 0 findings (no Nits); Stage 5
  calibrate=success (predicted EV -0.29, actual -0.03,
  plans/I-1796477739-coh-restore-why-src-batch1/P-1796477761-CLA-CO5.5_calibration.md in PR diff); CI 12/12 SUCCESS;
  MERGEABLE/CLEAN. Awaiting maintainer merge. Remaining: coherence metrics_math.py reasons (after coherence #133
  merges), a coherence-wide measure of other lost reasons (tests/ and other src modules), and AC 3 (harness template).
- 2026-12-05T14:50:53Z: Post-merge: coherence PR #136 (50f52d0, coh-restore-why-src-batch1, merged 2026-12-05T14:44:38Z;
  sweep head MAIN GREEN) restored 11 reasons as 14 '# why:' lines in six coherence modules. Coherence PR #133 (dcc149c)
  also merged, so the metrics_math.py restore slice (coherence #46 reasons) is now unblocked. Stays in-progress:
  metrics_math.py slice, coherence-wide measure of other lost reasons, AC 3 (template/PR-body rule).
- 2026-12-05T14:55:46Z: Slice 10 launch (coh-restore-why-metrics-math, holon-coherence, claude-agent/claude-opus-5-5):
  restores 6 reasons deleted by coherence #46 (5f7d6bb) as '# why:' in metrics_math.py (R1 MIN_STREAMING_WINDOW_SEC
  credible tok/s floor, R2 positive_seconds None-not-0.0, R3 decode non-streaming, R4 tail-prefill fully cached, R5
  alias back-compat) and metrics/aggregation.py (R6 _stored_rate stored-0.0 stays unmeasured, legacy records derive);
  unblocked by coherence #133. Comment-only, same-AST; metrics_math.py 195/200. Overlap: disjoint from open PR #135 and
  local flows (0764 test_repo_self_doc.py, 0719 ab_test, 0743 parked). intent-check: 0 missing; 17 advisory companions
  excluded (comment-only, AST-identical). Unchecked AC: AC1 (coherence-wide measure) and AC3 (harness template) need no
  maintainer-only change.
- 2026-12-05T15:10:46Z: Slice 10 READY: coherence PR #137
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/137, head fc3d13d) coh-restore-why-metrics-math: 6
  reasons from coherence #46 restored as 7 '# why:' lines (metrics_math.py R1 streaming-window floor, R2 None-not-0.0,
  R3 decode non-streaming, R4 fully cached tail prefill, R5 aliases; aggregation.py R6 _stored_rate x2 lines). Verified:
  both modules AST-identical to origin/main 50f52d0, budgets held (metrics_math 198/200, aggregation 154/222), coherence
  pinned prettier@3.8.4 passes on plan and execution md. Stage 4 consensus APPROVED 3/3 iteration 1, 0 findings (no
  Nits); Stage 5 calibrate=success (EV predicted 0.04, actual 0.07; calibration report in PR diff); final head CI 12/12
  SUCCESS; MERGEABLE/CLEAN. Awaiting maintainer merge. First launch aborted on stale holon/agent-claude image (CF
  ledger); install-holon --holon-only rebuilt. Remaining: coherence-wide measure of other lost reasons (tests/,
  ab_testing/evaluation.py), AC 3 (template).
- 2026-12-05T15:15:52Z: coherence PR #137 (slice 10, coh-restore-why-metrics-math) merged 2026-12-05T15:12:17Z as
  f5be0beb; main CI green on f5be0beb; holon-coherence reinstalled. Bean stays in-progress: coherence-wide lost-reason
  measure in tests/ and ab_testing/evaluation.py, and AC3 remain.
- 2026-12-05T15:19:30Z: Slice 11 launch (coh-restore-why-tests-batch1, holon-coherence, claude-agent/claude-opus-5-5):
  measured lost reasons in coherence tests/ by diffing every commit touching tests/ (self-doc commits 026b0a2, c38beea,
  dd8e731, 4469abc, 18084f3): 40 reason comments/docstrings in 8 modules restored here (test_makefile_prerequisites
  P1-P10, test_makefile M1-M14, test_host_local H1-H8, test_hybrid_cache C1-C8, test_complexity_baseline B1,
  test_pre_commit_check S1, test_repo_hygiene G1-G6, proxy/test_addon_pipeline_parity A1). ab_testing/evaluation.py:
  5f7d6bb removed only what-docstrings (no reason); module now 36 lines after #111 split, nothing to restore. Deferred
  (overlap with PR #135 / parked flow coh-exit-boundary-return-typing touch sets, or queued 0719 ci_timing_gate slice):
  tests/test_coherence.py, test_cli.py, test_agent_startup.py, test_ci_timing_gate.py,
  tests/commands/test_{agents,endpoints,metrics,runner,start,web_token}.py. launch_readiness: no overlap for 8 files;
  intent-check 0 missing (21 advisory companions excluded: comment-only, AST-identical). Image holon/agent-claude
  source-commit aac09d5 == HAC origin/main.
- 2026-12-06T13:43:05Z: Resumed flow coh-restore-why-tests-batch1 from checkpoint on antigravity-agent/gemini-4-neon
  (maintainer-approved cross-runner switch after Claude monthly spend limit).
- 2026-12-06T20:18:18Z: PR #140 (coh-restore-why-tests-batch1) halted Stage 4 iter 1 on antigravity-agent/gemini-4-neon:
  hygiene failed solely on prettier@3.8.4 formatting of generated
  plans/I-1796483982-coh-restore-why-tests-batch1/P-1796484007-CLA-CO5.5.md (FIND-CI-001, same CF-0139 pattern as PR
  #135). Awaiting maintainer authorization to format that plan file with prettier@3.8.4 --no-config and resume Stage 4.
- 2026-12-06T20:55:01Z: Maintainer authorized formatting
  plans/I-1796483982-coh-restore-why-tests-batch1/P-1796484007-CLA-CO5.5.md with prettier@3.8.4 --no-config (commit
  52b803c, CF-0139); resuming Stage 4 on PR #140 (antigravity-agent/gemini-4-neon).
- 2026-12-06T21:08:46Z: PR #140 ready for maintainer merge: head c0eb48be, consensus APPROVED on 2e4929f1, Stage 5
  calibrated (P-1796484007-CLA-CO5.5_calibration.md, EV predicted -0.85, actual 0.01, delta +0.86), 12/12 CI green,
  MERGEABLE/CLEAN, zero docstring/non-# why comment regressions.
- 2026-12-06T21:27:18Z: Post-merge: coherence PR #140 (coh-restore-why-tests-batch1, head c0eb48be, readiness gates:
  consensus=ok, calibration=ok, pipeline=ok) merged into main at 630ab413; remaining work: coherence tests batch 2 and
  AC3 template/PR-body rule.
- 2026-12-07T00:21:52Z: Launched Coherence Slice 12 flow coh-restore-why-tests-batch2 (antigravity-agent/gemini-4-neon,
  --no-wait-on-overlap) off green Coherence main 5cc09778; comment-only '# why: ' restoration across the 7 remaining
  test modules.
- 2026-12-07T00:40:03Z: PR #149 (coh-restore-why-tests-batch2) halted at Stage 4 iter 1 on missing
  tests/commands/test_start_web.py (container stdout web-token check moved from test_start.py); logged CF-0148 and
  preparing re-cut v2 (coh-why-tests-batch2-v2, --supersedes 149).
- 2026-12-07T01:45:10Z: Post-merge: COH PR #150 (coh-why-tests-batch2-v2, merge commit 97201a6e) merged
  2026-12-07T01:42:38Z: restored deleted rationale comments as strictly comment-only '# why: ' additions across the
  remaining 7 test modules (test_agent_startup.py, test_coherence.py, test_ci_timing_gate.py, commands/test_agents.py,
  commands/test_metrics.py, commands/test_start_web.py, commands/test_web_token.py). Readiness (pr_readiness.py
  --record): head 8e9d8a5d (MERGED), APPROVED on adebd226, Stage 5 calibrate=success
  (plans/I-1796604049-coh-why-tests-batch2-v2/P-1796604079-ANA-G4N_calibration.md), gates consensus=ok, calibration=ok,
  pipeline=ok, 12/12 CI SUCCESS. Bean stays in-progress: AC3 harness template/PR-body rule still remains.
- 2026-12-07T07:19:30Z: AC3 completed in harness templates/rules: .agents/skills/holon_flow/SKILL.md and
  .agents/engineering-rules.md now instruct planners/executors on self-doc/comment-removal intents to preserve
  non-obvious rationales as '# why:' and report counts of reasons kept vs deleted as shown by code in execution notes
  and PR bodies.

## Resolution

## Flow status

- PR #470 merged (`c333bf41`); `flow-hac-restore-why-src-batch2` worktree and `I-1796129577-*` branches removed.
  Remaining: `flow/git_refs.py`, `tests/test_self_doc_src_g.py` false positive, and AC 3 template prevention.
- **Intent-check companions (`hac-restore-why-src-batch2`):** `holon intent-check` reported 0 missing companions and 97
  advisory proposed companions (test importers, `__init__.py`, historical co-changes); all excluded because edits are
  comment-only `# why:` additions with zero AST/behaviour changes and adding them would overlap sibling lanes.
