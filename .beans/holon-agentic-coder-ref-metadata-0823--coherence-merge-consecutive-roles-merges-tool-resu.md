---
# holon-agentic-coder-ref-metadata-0823
title: "Coherence: merge_consecutive_roles merges tool results that answer different tool calls"
status: completed
type: bug
priority: normal
tags:
  - coherence
  - providers
created_at: 2026-12-08T10:27:39Z
updated_at: 2026-12-08T11:42:00Z
---

## Notes

Found while auditing coherence `origin/main` `d64ba57` for bean `0790`. `merge_consecutive_roles`
(`src/holon_coherence/providers/_common.py`) merges any two consecutive messages with the same role. For two OpenAI tool
results
`[{"role": "tool", "tool_call_id": "t1", "content": "r1"}, {"role": "tool", "tool_call_id": "t2", "content": "r2"}]` it
returns one message `{"role": "tool", "tool_call_id": "t1", "content": "r1\n\nr2"}`: the reply to `t2` loses its id, so
the upstream request has a tool call with no result. Reachable through `providers/openai.py` (summarised history is
passed through `merge_consecutive_roles`). Bean `0790` adds the held-out benchmark task; this bean is the fix.

- 2026-12-08T10:56:34Z: Readiness on coherence origin/main df6a9c7 (PR #154 merged, no open coherence PRs): defect
  reproduced (benchmark 41/35, defect_merge_roles_merges_tool_results failing); prototype in a throwaway detached
  worktree (one condition in merge_consecutive_roles, _common.py 200 -> 199 lines, budget 200 untouched) gave 2550
  passed, lint and typecheck green, benchmark 36/41. intent-check: missing none; proposed companions gemini.py,
  openai.py, test_system_text_extraction.py not needed (prototype passes without them). launch_readiness exit 0;
  file-disjoint from the 0822 flow (scrubbing.py, tests/test_scrubbing.py). Launching flow
  coh-keep-tool-results-separate (antigravity-agent / gemini-4-neon), intent
  todo/intent-0823-coh-keep-tool-results-separate.json. Bean 0824 also edits providers/_common.py (at its 200-line
  budget), so it queues behind this flow's PR.
- 2026-12-08T11:01:17Z: parked 2026-12-08: Stage 3 admission refused at 10:59:56Z (Stage 1 and 2 done, plan branch
  I-1796727447-coh-keep-tool-results-separate/P-1796727478-ANA-G4N/_, no execution branch, no PR). Confirmed cause: not
  a file overlap; coherence holon-config/hygiene/whole_tree_ratchets.json has ratchet_files where the engine requires
  ratchet_paths, and admission loads that config only when another flow is in flight (flow coh-scrub-four-secret-shapes,
  bean 0822), so it refused with 'the whole-tree ratchets config could not be loaded' (beans 0826 engine/config, 0827
  launch_readiness gap, CF ledger row). Blocked by flow coh-scrub-four-secret-shapes being in flight; resume from
  checkpoint
  apps/holon-coherence/flow-coh-keep-tool-results-separate/.holon/flow/checkpoint-coh-keep-tool-results-separate.json
  (run_holon_flow.py --checkpoint, never a fresh launch, never --allow-overlap) when that flow's PR has merged and no
  other coherence flow or open PR is in flight, or when bean 0826 lands. Worktree, branches and checkpoint kept.
- 2026-12-08T11:23:26Z: Resume check: coherence origin/main 0f9b3b3 (PR #155 merged), no open coherence PR, only flow
  worktree is flow-coh-keep-tool-results-separate, tree clean. Resuming from checkpoint at Stage 3 with
  run_holon_flow.py --checkpoint (antigravity-agent / gemini-4-neon, --no-wait-on-overlap).
- 2026-12-08T11:35:09Z: Flow coh-keep-tool-results-separate resumed from checkpoint and completed all 5 stages:
  coherence PR #156 (head 6fd53b0e), Stage 4 consensus 3/3 APPROVED at iteration 1 (0/0/0), Stage 5 calibrated
  (plans/I-1796727447-coh-keep-tool-results-separate/P-1796727478-ANA-G4N_calibration.md in PR diff, EV predicted 0.90,
  actual 0.33), CI 12/12 green on final head, MERGEABLE/CLEAN. Diff touches only the two scope files; budget and ratchet
  files untouched. Awaiting maintainer merge.

## Acceptance

- Consecutive `tool` messages with different `tool_call_id` values stay separate; a regression test covers it.
- The matching held-out `defect_*` task passes, without editing the benchmark handler.
- `uv run pytest`, `uv run task lint` and `uv run task typecheck` pass.

## Resolution

Delivered via [PR #156](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/156) and merged into `main`
(`a105ef4`):

- **Key Architectural Deliverables**: `merge_consecutive_roles` in `src/holon_coherence/providers/_common.py` now merges
  two consecutive dict messages only when they share both the role and the `tool_call_id` value (missing on both counts
  as the same), so consecutive `tool` results answering different tool calls stay separate, each with its own id and
  content, in order. Every merge of user, assistant, system, model and id-less messages is unchanged (+5/-5 lines;
  module budget and ratchet files untouched).
- **Verification & Tests**: regression tests added to `tests/providers/test_merge_consecutive_roles.py` (+38 lines); the
  held-out task `defect_merge_roles_merges_tool_results` passes with the benchmark package untouched.
  `pr_readiness.py --record`: READY, head `6fd53b0e`, consensus `APPROVED`, Stage 5 calibration present
  (`plans/I-1796727447-coh-keep-tool-results-separate/P-1796727478-ANA-G4N_calibration.md`), merge-time CI 12/12 green.
- **Holon Flow Traversal**: all 5 stages completed (Intent -> Plan -> Execute -> Review Loop -> Calibration) in flow
  `coh-keep-tool-results-separate`, parked once at Stage 3 admission (bean `0826`) and resumed from checkpoint.
