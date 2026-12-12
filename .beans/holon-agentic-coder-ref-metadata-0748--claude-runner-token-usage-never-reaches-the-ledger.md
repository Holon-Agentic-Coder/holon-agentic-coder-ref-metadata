---
# holon-agentic-coder-ref-metadata-0748
title: "Claude runner token usage never reaches the ledgers; tokens per verified merge stays NOT_MEASURED"
status: in-progress
type: feature
priority: normal
tags:
  - self-improvement
  - hac
  - observability
created_at: 2026-12-05T11:50:47Z
updated_at: 2026-12-06T21:04:42Z
---

## Notes

Found by the 2026-12-05T11:47:50Z fifth-merge self-improvement audit
([docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md](../docs/ecosystem-audit-report-2026-12-05T11-47-50Z.md)).

### Evidence

Bean 0682 (completed) made the Antigravity runner emit token usage, but flows have run on `claude-agent` since
2026-12-04 (runner switch until 2026-12-08), and `tokens_median` is still null in both repositories:
`agent_loop.knowledge.tokens_median = null` for HAC@9935ff189 and coherence@55c0576, so "tokens per verified merge" is
NOT_MEASURED. Loop efficiency and Observability cannot be scored on cost.

- 2026-12-05T14:16:10Z: Parked before launch (no flow started): the bean's unavoidable files overlap open HAC PRs
  awaiting maintainer merge: apps/sandbox-executor/src/sandbox_executor/agent_runner.py (PR #601, ClaudeAgentRunner argv
  lives only there) and apps/sandbox-executor/tests/test_agent_runner.py (PR #604; pins the exact claude argv).
  Outcome/outcome.py also overlaps #604. Both acceptance items are open and need no maintainer-only change.
  Ready-to-launch intent: todo/intent-0748-hac-claude-runner-token-usage.json (slug hac-claude-runner-token-usage, 9
  explicit files, Claude json output decoder + cache_write_tokens; Claude -p --output-format json shape recorded on
  host). Launch once #601 and #604 merge (re-check open PRs and flow-* touch sets first).
- 2026-12-05T15:08:19Z: Launched (unparked) on claude-agent/claude-opus-5-5: #601 and #604 merged (HAC main a1223b39,
  green); launch_readiness reports no overlap for the 9 files. Intent re-verified on origin/main: agent_runner.py
  666/782 after #601 (xdist cap constant only); goal now names
  test_claude_build_command_without_settings_equals_compose_cmd, which pins build_command == compose_cmd. Second
  acceptance item excluded in todo/intent-coverage-0748.json (measured by the audit after merge).
- 2026-12-06T13:44:43Z: parked 2026-12-06: blocked by red HAC main aac09d5f (test_calibrate_full_stage5.py 14-day TTL
  failure, repair bean 0778); resume from checkpoint on antigravity-agent/gemini-4-neon once 0778 merges and HAC main is
  green.
- 2026-12-06T20:23:49Z: Unparked and resumed from checkpoint on antigravity-agent/gemini-4-neon after HAC PR #613 merged
  (MAIN GREEN at f0381695, holon/agent-antigravity rebuilt to f0381695).
- 2026-12-06T20:56:54Z: READY: HAC PR #614 (hac-claude-runner-token-usage, head 61046fbe): 5/5 stages complete on
  antigravity-agent/gemini-4-neon; Consensus APPROVED (66f9640b); Stage 5 calibrate=success (EV predicted 48.35, actual
  61.96, delta +13.61, P-1796483387-CLA-CO5.5_calibration.md in diff); 18/18 CI SUCCESS; MERGEABLE/CLEAN. Awaiting human
  maintainer merge.
- 2026-12-06T21:04:42Z: PR #614 merged (d617f4b0; head 61046fbe, pr_readiness READY consensus=ok, calibration=ok,
  pipeline=ok); main_ci_check MAIN GREEN (d617f4b0); holon images/CLI rebuilt to d617f4b0; keeping in-progress for AC2
  (observe non-null tokens_median in an audit after a Claude runner flow).

## Acceptance

- The Claude runner reads token usage from the Claude Code result (input, output, cache read, cache write) and writes it
  into the execution and calibration ledger rows, as 0682 did for Antigravity.
- The audit reports a non-null `tokens_median` for a repository after one flow on the Claude runner.

## Gain and cost

Turns a NOT_MEASURED economics signal into a measured one for both repositories. One engine flow.

## Resolution
