---
# holon-agentic-coder-ref-metadata-0853
title:
  "Flow wrapper runs an intent against the default HAC target when --target-worktree is omitted, even if none of its
  scope files exist there"
status: completed
type: task
priority: normal
created_at: 2026-12-08T23:41:20Z
updated_at: 2026-12-13T14:37:25Z
---

## Notes

CF-0168: four Coherence intents (beans 0849-0852) were launched without --target-worktree. run_holon_flow.py defaulted
to apps/holon-agentic-coder/main and ran Stages 1-3 against HAC; every scope file was under src/holon_coherence/, which
does not exist in HAC. Neither the wrapper preflight nor holon intent-check refused. The 0849 run ended only at Stage 3
with "Execution produced no changes" after a planner and an executor turn. Stray worktrees and I-/P-/E- branches were
created in HAC during a solo ratchet flow's window.

- 2026-12-09T06:01:38Z: Delivered items 1-2: flow_target.py (new) + run_holon_flow.py print 'Resolved target repository:
  <repo> (<path>)' at launch and refuse (exit 2) before Stage 1 when no non-(new) scope file exists in the resolved
  target, naming it and --target-worktree; tests/test_flow_target.py (7). Replay: the 0849 intent is refused against
  apps/holon-agentic-coder/main and passes against apps/holon-coherence/main. Item 3 (remove the default target so
  --target-worktree is always explicit) is left open for the maintainer's decision: it would break every existing launch
  command and resume line that omits the flag, so it was not made unilaterally.
- 2026-12-09T11:01:30Z: Follow-up fix: the check refused intents that create all their files without a '(new)' marker
  (bean 0826 resume). A scope entry now fits when the file or its parent directory exists in the target. Replay: 0826
  and 0856 ok on HAC and refused on Coherence; 0849 refused on HAC and ok on Coherence.

## Acceptance

- [x] The wrapper refuses before Stage 1 when no existing (non-new) scope file of the intent is present in the target
      worktree, naming the target it resolved and the flag to set.
- [x] The wrapper prints the resolved target repository at launch; a test covers the refusal and a normal launch.
- [x] Decide whether the default target is removed so --target-worktree is always explicit.

## Resolution

Kept the `--target-worktree` default (`apps/holon-agentic-coder/main`) for backward compatibility with existing tests,
launch commands, and resume lines (per Compatibility Built In), while updating `run_holon_flow.py` to emit an explicit
warning when `--target-worktree` is omitted. Wrong-repository launches are already blocked before Stage 1 by
`flow_target.target_mismatch_refusal` (naming the resolved target and `--target-worktree`), and
`flow_target.target_description` prints the resolved target repository at launch. Added
`test_omitting_target_worktree_uses_default_with_explicit_warning` in `tests/test_flow_target.py`.
