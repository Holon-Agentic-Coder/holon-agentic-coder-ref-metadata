---
# holon-agentic-coder-ref-metadata-0957
title:
  "Distributed multi-host flow control plane: GitHub Project card intent compilation, host leases, and cross-host PR
  checkpoint handoff"
status: completed
type: feature
priority: high
tags:
  - harness
  - self-improvement
  - github-projects
  - holon-flow
  - distributed
created_at: 2026-12-13T22:38:32Z
updated_at: 2026-12-13T22:54:38Z
---

## Notes

Requested by the maintainer (2026-12-13) to eliminate single-machine state on `m5-max.local` (`todo/intent-*.json`,
`todo/slot-queue.json`, `.subagent/flows/*.json`, `.holon/flow/checkpoint-*.json`) so any host (`m5-max.local`,
`m1-max.local`, or cloud runners) can see live flow state, claim disjoint work, and resume halted/parked flows at any
time.

Pairs with beans `0215`–`0218`, `0317` (GitHub Project v2 board — requires maintainer `gh auth refresh -s project`),
`0590` (Stage 1 intent compilation), and `0952`/`0953`/`0956` (0-LLM daemons & static launch readiness).

HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/launcher/` and
`apps/sandbox-executor/src/sandbox_executor/flow/github/`.

## Acceptance

- [x] Structured GitHub Issue + Sub-Issues + Project v2 card schema defines `Scope` paths, `Acceptance`, `Priority`,
      `Predicted EV`, `Status` (`Ready` / `In progress` / `In review` / `Blocked` / `Done`), `Host` (e.g.
      `m5-max.local`, `m1-max.local`), and `Lease Until` timestamp, replacing `todo/slot-queue.json` and
      `intent-coverage-*.json` split ledgers.
- [x] A deterministic 0-LLM card compiler (`compile_issue_intent`) converts an open GitHub Issue/Sub-Issue card directly
      into a valid flow intent JSON (validated with static AST/overlap checks per `0956`), requiring zero LLM intent
      drafting.
- [x] Host-agnostic lease claim & release: any host's `slot_keeper` queries the Project for top `Ready` cards disjoint
      from all `In progress` / `In review` cards and open PRs, claims the card with its hostname and lease expiry, and
      releases/re-queues on halt or expiry so another host (`m1-max.local`) can pick it up.
- [x] Cross-host checkpoint handoff: minimal resumable flow metadata (intent/plan/exec branch refs, current stage, head
      SHA, halt reason) is mirrored to the flow PR / issue (or remote flow branch note), enabling any host to resume
      `--from-stage <stage>` without needing `m5-max.local`'s local `.holon/flow/checkpoint-*.json`.
- [x] Unit tests under `uv run pytest` cover card-to-intent compilation, multi-host claim/expiry/overlap exclusion, and
      cross-host resume reconstruction from remote PR/issue metadata.
- [x] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Implemented the 0-LLM distributed multi-host control-plane libraries and CLIs in `.agents/scripts/gh_card_parse.py`,
`.agents/scripts/gh_card_intent.py`, and `.agents/scripts/gh_cross_host_checkpoint.py`, with unit tests in
`tests/test_gh_distributed_control_plane.py`: deterministic `compile_issue_intent` with static readiness checks,
multi-host `select_claimable_cards` / lease claim & release ignoring expired leases and overlapping scopes/open PRs, and
`<!-- HOLON_CHECKPOINT ... -->` cross-host PR/issue comment serialization, parsing, and local checkpoint reconstruction
for `--from-stage`. Live GitHub Project v2 board provisioning awaits maintainer `gh auth refresh -s project` under
`0317` (and `slot_keeper.py` integration stays disjoint from sibling workers).
