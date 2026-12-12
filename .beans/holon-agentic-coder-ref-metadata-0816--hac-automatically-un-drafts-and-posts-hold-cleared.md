---
# holon-agentic-coder-ref-metadata-0816
title: "HAC automatically un-drafts and posts hold-cleared comment when a previously held PR reaches approval"
status: completed
type: feature
priority: high
tags:
  - hac
  - flow
  - github
  - pr
created_at: 2026-12-07T21:08:53Z
updated_at: 2026-12-08T10:57:19Z
---

## Notes

Child execution slice of bean `0813`. Logged per maintainer directive (2026-12-08) after `PR #664` (`0802`) and
`PR #672` (`0747` Slice 5a) retained stale `"On hold"` comments from earlier `PENDING_CI` / capacity halts even after
resuming and reaching Stage 4 approval + calibration. `pipeline.py` already invokes `hold_halted_pr(self.context)` in
its `finally:` block on every run including approved runs.

- 2026-12-07T21:10:30Z: Launched holon flow hac-pr-hold-clear-on-approved (gemini-4-neon, agent 26afd78a) against main
  38b54c436.
- 2026-12-07T22:49:59Z: Halted during Stage 2 re-plan (attempt 1 of 2, P-1796683256, no open PR): Stage 3 E-1796678114
  hit touch_set_violation on flow/github/forge.py, tests/flow/github/fake_github.py, and
  tests/flow/github/test_forge_protocol.py (adding pr_set_draft_state to GitForge) plus
  test_formatting.py::test_pr_586_paragraph_reaches_a_fixed_point_under_the_resolved_prettier npm TLS error; Stage 2
  re-plan then failed repository Prettier check because container npx --yes prettier@latest hit
  UNABLE_TO_VERIFY_LEAF_SIGNATURE on https://registry.npmjs.org behind Fortinet TLS inspection (O=Fortinet,
  CN=FG200FT923912043). Parked with flow-hac-pr-hold-clear-on-approved checkpoint preserved until registry.npmjs.org TLS
  access is clear or 0817 pins Prettier offline (also clarify GitForge vs standalone helper or include
  forge.py/fake_github.py/test_forge_protocol.py in scope).
- 2026-12-08T02:47:15Z: Stale non-PR worktree bundled to
  todo/stale-worktree-backups/hac-pr-hold-clear-on-approved-20261208T024640Z.bundle and pruned after PRs
  #664/#672/#679/#680 merged into main f238db02; restart from current main once 0817/Prettier TLS allows.
- 2026-12-08T10:10:31Z: Re-cut as hac-pr-hold-clear-v2 from HAC main f238db02 (antigravity-agent/gemini-4-neon).
  Pre-launch: container npx --yes prettier@latest --version = 3.10.2 (TLS clear), runner image source-commit = f238db02,
  launch_readiness clear for 8 files. Scope fix for CF-0155: intent decides on a module-level adapter.py helper (no
  GitHubAdapter public method) and also lists forge.py, fake_github.py, test_forge_protocol.py plus new
  pr_hold_clear.py/test_pr_hold_clear.py for budget headroom. intent-check proposed companions (importers of adapter.py,
  pipeline.py etc.) not added: advisory, no signature of an existing symbol changes.
- 2026-12-08T10:32:02Z: hac-pr-hold-clear-v2: Stages 1-3 succeeded (plan P-1796724681, execute E-1796724930, no
  touch-set violation); Stage 4 review iteration 1 started.
- 2026-12-08T10:52:53Z: hac-pr-hold-clear-v2 completed all 5 stages: PR #682 (head 45261ded) OPEN non-draft, Stage 4
  consensus APPROVED 3/3 in 1 iteration (0/0/0 findings), Stage 5 calibration
  plans/I-1796724650-hac-pr-hold-clear-v2/P-1796724681-ANA-G4N_calibration.md in PR diff (EV predicted 68.34, actual
  65.75), CI 18/18 pass on final head, MERGEABLE/CLEAN. Design landed as module-level adapter.pr_set_draft_state plus
  new pr_hold_clear.clear_held_pr; forge.py, fake_github.py, test_forge_protocol.py untouched. Diff scan: no docstrings
  or non-why comments. Awaiting maintainer merge.

## Acceptance

- When `hold_halted_pr` runs at pipeline completion and `is_flow_approved(context)` is true, it inspects the open PR via
  `pr_lifecycle_view`: if the PR is draft or has an un-cleared `<!-- holon-pr-on-hold:... -->` comment (and is not
  marked `<!-- holon-pr-superseded-by:... -->`), it marks the PR ready (`gh pr ready`) if draft and posts an idempotent
  `"**Hold Cleared — Ready for Merge**"` comment with a `<!-- holon-pr-hold-cleared:... -->` marker.
- Approved PRs that are neither draft nor carrying an un-cleared on-hold marker (and superseded, closed, merged,
  `dry_run`, or `skip_push` PRs) trigger zero GitHub write calls; `gh` errors fail soft with secret redaction.
- Hermetic unit tests in `test_pr_halt.py` cover approved non-held PRs, previously held draft PRs, non-draft PRs with
  stale on-hold comments, idempotency across repeated hold/clear cycles, superseded PR protection, and error redaction;
  `uv run pytest` and `uv run task lint` pass.

## Resolution

Delivered via [PR #682](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/682) and merged into `main`
(`dc6692f9`):

- **Key Architectural Deliverables**: new `flow/github/pr_hold_clear.py` (`clear_held_pr`, 160 lines) marks a previously
  held PR ready and posts the idempotent "Hold Cleared — Ready for Merge" comment with a `holon-pr-hold-cleared` marker
  when the flow ends approved; `pr_halt.py` `hold_halted_pr` routes the approved exit to it; module-level
  `adapter.pr_set_draft_state` helper added (no `GitHubAdapter` public method; `forge.py`, `fake_github.py` and
  `test_forge_protocol.py` untouched); `lazy_exports.json` registers the new module.
- **Verification & Tests**: new hermetic `tests/flow/github/test_pr_hold_clear.py` (160 lines) and extended
  `test_pr_halt.py` (+153); `pr_readiness.py --record`: READY, head `45261ded`, consensus APPROVED 3/3, calibration ok,
  18/18 CI checks SUCCESS at merge; `main_ci_check.py`: MAIN GREEN on `dc6692f9`.
- **Holon Flow Traversal**: flow `hac-pr-hold-clear-v2` completed all 5 stages (Intent -> Plan `P-1796724681-ANA-G4N` ->
  Execute `E-1796724930-ANA-G4N` -> Review Loop, 1 iteration -> Calibration
  `plans/I-1796724650-hac-pr-hold-clear-v2/P-1796724681-ANA-G4N_calibration.md`, EV predicted 68.34, actual 65.75).
- **Parent**: bean `0813` stays in-progress; its acceptance item 1 (root-cause classification) is still open.
