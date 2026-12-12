---
# holon-agentic-coder-ref-metadata-0871
title:
  "Flow says the PR is ready to merge at Stage 4 end and opens it non-draft, so #713 was queued and merged before Stage
  5 finished"
status: completed
type: bug
priority: high
tags:
  - flow
  - stage-5
  - holon-agentic-coder
  - merge
created_at: 2026-12-09T14:41:48Z
updated_at: 2026-12-10T03:23:20Z
---

## Notes

Found by the 2026-12-09T14:37:43Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-09T14-37-43Z.md`). Target repository: `holon-agentic-coder` (Stage 4 and Stage 5
of the flow engine), through the Holon flow.

### Evidence

- Flow `hac-resolver-docs-skip-tests` (PR `#713`, `todo/flow-hac-resolver-docs-skip-tests.log`): Stage 4 logged
  `Stage 4 approved: ... The PR is ready for the maintainer to merge` at `13:48:53Z`. Stage 5 then pushed the
  calibration (final head `f92b459`) and logged `Stage 5 waits once for CI on final head` at `13:49:45Z`.
- The maintainer added `#713` to the merge queue at `14:01:47Z`; the queue merged it at `14:01:56Z` (9 s, no required
  checks; bean `0866`). Stage 5 logged `final head CI: success` at `14:03:17Z` and ended at `14:03:27Z`: the merge came
  `81 s` before the final-head verdict and `91 s` before the flow ended.
- Every flow PR in the window was opened ready for review (no `ready_for_review` or `convert_to_draft` event on
  `#712`-`#717`), so a PR in Stage 5 looks the same on GitHub as a finished one.
- The same race happened with `#707` in the previous window (`0866` evidence). Both final heads were green, so `main`
  stayed green by luck.

### Proposed change

1. The engine opens the flow PR as a draft and runs `gh pr ready` only after Stage 5 records `final head CI: success`
   and the calibration is pushed.
2. The Stage 4 approval line says the PR is approved and calibrating, not ready to merge; the ready wording moves to the
   end of Stage 5.
3. A halted or failed Stage 5 leaves the PR in draft (it matches the halted-PR rule).

### Expected gain and cost

- Gain: no merge of a head whose final CI is still pending or whose calibration has not landed, independent of the
  required-checks work in `0866`/`0869`.
- Cost: one engine change in the PR create path and the Stage 5 end, with hermetic tests around a fake `gh`.
- Related: `0866`, `0869`, `0420` (merge during a run is handled), `0838`.
- 2026-12-09T16:08:29Z: Slices drafted on HAC origin/main e66753a8 (prototypes full-suite green, CF-0175). Slice 1
  todo/intent-0871-hac-pr-draft-until-calibrated.json (touch set flow/github/adapter.py one token: gh pr create --draft;
  tests/flow/github/test_adapter.py one forced argv line; tests/flow/github/test_flow_pr_draft_until_calibrated.py new).
  The end-of-flow hold logic already marks the draft ready (gh pr ready + Hold Cleared comment) when no stage failed and
  keeps it draft on a failed Stage 5, so creation as draft is the only missing piece; a pending (not red) final-head
  verdict still counts as Stage 5 success. FULL suite 14686 passed, 10 skipped, 0 failed; lint green; coverage
  todo/intent-coverage-0871.json. Slice 2 todo/intent-0871-hac-stage4-line-not-merge-ready.json
  (flow/stages/review_outcome.py second sentence of the Stage 4 approved line; tests/flow/stages/test_review.py appended
  assertions, matched with 'in' because log lines carry a prefix). FULL suite 14682 passed, 10 skipped, 0 failed; lint
  green; coverage todo/intent-coverage-0871.slice2.json (copy over intent-coverage-0871.json before launching slice 2).
  Both: intent-check Missing none (advisory only); launch_readiness exit 0; disjoint from each other and open PRs.
  Patches todo/prototype-hac-pr-draft-until-calibrated.patch, todo/prototype-hac-stage4-line-not-merge-ready.patch. Not
  launched.
- 2026-12-09T16:39:18Z: Slice 3 drafted on HAC origin/main e66753a8 (CF-0175):
  todo/intent-0871-hac-pr-held-on-unverified-ci.json (touch set flow/github/pr_halt.py,
  tests/flow/github/test_pr_hold_unverified_final_head.py new). An approved flow whose Stage 5 ci_verdict is
  'unverified' (pending or unregistered final head) now keeps the PR draft with an on-hold comment (marker
  final-head-ci-unverified) instead of gh pr ready; green, skipped or absent verdicts mark ready as today, and the
  halted on-hold comment is byte-identical. No forced test edits. FULL suite 14688 passed, 10 skipped, 0 failed; lint
  green; intent-check Missing none (advisory only); launch_readiness exit 0; coverage
  todo/intent-coverage-0871.slice3.json (copy over intent-coverage-0871.json before launching slice 3). Disjoint from
  slices 1 and 2 in flight. Patch todo/prototype-hac-pr-held-on-unverified-ci.patch. Not launched.
- 2026-12-09T17:26:44Z: Slice 1 v2 intent drafted (todo/intent-0871-hac-pr-draft-until-calibrated-v2.json, slug
  hac-pr-draft-until-calibrated-v2) after v1 PR #727 halted twice in Stage 4 on out-of-scope findings (R2-F1/R3-F1
  follow-up PRs became drafts; R1-F1 adapter keyed draft on branch name). v2: explicit keyword-only draft=False on
  GitForge/GitHubAdapter.open_or_update and _build_pr_create_args, pr.py passes draft=True, calibration_follow_up passes
  draft=False; forced fix: FakeGitHub and StandaloneForge stand-ins gain the keyword (8 tests failed without it). Touch
  set 7 files. Prototype on HAC main e66753a8: full suite 14688 passed, 10 skipped, 0 failed; task lint green;
  intent-check missing none; launch_readiness no overlap (excluding v1 slug and PR #727). Coverage:
  todo/intent-coverage-0871.slice1v2.json (slice3 already saved). Patch:
  /private/tmp/claude-501/s/413793563134/scratchpad/hac-pr-draft-until-calibrated-v2.patch. v1 PR #727 is superseded
  once v2 opens.
- 2026-12-09T18:21:34Z: PR #728 head 4f4b2af269e8758e8da64172381c4c9fcd5f87c3; review approved (3 reviewers, consensus);
  calibrated (calibration report in PR diff, covers execution head 506747303081); CI all 19 checks pass;
  MERGEABLE/CLEAN; not draft; model claude-opus-5-5 via claude-agent
- 2026-12-09T19:30:47Z: PR https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/729 head
  b198ddcac1a05da2f5a0f235ef117fb5d090b49f; review approved (3 reviewers, consensus); calibrated (execution head
  f56e781d4204, calibrate ok); CI green on head (18/18 checks); MERGEABLE/CLEAN; not draft; model claude-opus-5-5 via
  claude-agent
- 2026-12-09T20:56:24Z: Post-merge 2026-12-09: slice 2 merged as PR #728 and slice 3 as PR #729. Slice 1 (draft until
  calibrated) is still open in PR #727, re-cut to todo/intent-0871-hac-pr-draft-until-calibrated-v2.json and not
  launched. Stays open.
- 2026-12-10T01:31:54Z: PR #740 https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/740, head
  98c3f0435b1c2da97bda391268d5e6236ca1457e (approved at e36bc03), approved 3/3 consensus at iteration 1, calibrated
  (plans/I-1796861641-hac-pr-draft-until-calibrated-v2/P-1796861670-CLA-CO5.5_calibration.md on E-1796862488-CLA-CO5.5
  calibrated), model claude-opus-5-5 via claude-agent; MERGEABLE/CLEAN; PR open ready (engine on origin/main predates
  the explicit draft flag, so it was not opened as draft); superseded #727

## Acceptance

- A flow PR is a draft from creation until Stage 5 records a green final-head CI and pushes the calibration; then it is
  marked ready.
- The Stage 4 approval line no longer says the PR is ready to merge.
- A Stage 5 failure leaves the PR in draft.
- Tests cover the draft-then-ready sequence and the failure path under `uv run pytest`.

## Acceptance (slice 3: the PR stays draft while the final-head CI is unverified)

- An approved flow whose Stage 5 final-head CI verdict is unverified (pending or unregistered) leaves the PR in draft
  with an on-hold comment naming the Stage 5 report; no `gh pr ready` call is made.
- With a green, skipped or absent final-head verdict the draft is marked ready with the hold-cleared comment as today,
  and a later approved run with a green final head clears the unverified hold.
- The on-hold comment of a halted, unapproved flow is byte-identical to today.

## Resolution

Delivered via [PR #740](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/740) ("pr draft until calibrated
v2") and merged into `main` (`5380a6cb`, 2026-12-10T01:41:52Z). Head `98c3f043`: review verdict APPROVED, Stage 5
calibration succeeded, `pr_readiness.py` gates consensus, calibration and pipeline all ok. Main CI green on the merged
head (`c44abf49`, which includes #741).
