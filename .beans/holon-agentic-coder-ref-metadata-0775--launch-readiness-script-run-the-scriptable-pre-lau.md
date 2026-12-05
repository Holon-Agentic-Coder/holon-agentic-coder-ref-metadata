---
# holon-agentic-coder-ref-metadata-0775
title:
  "Launch-readiness script: run the scriptable pre-launch and pre-resume checks from CF-0133..CF-0141 instead of prose
  rules"
status: in-progress
type: task
priority: high
tags:
  - harness
  - coordination
created_at: 2026-12-05T14:58:19Z
updated_at: 2026-12-05T15:15:15Z
---

## Notes

Found by the 2026-12-05 fifth-merge self-improvement audit (report
`docs/ecosystem-audit-report-2026-12-05T14-54-27Z.md`). The coordinator failure ledger now has 142 rows and a 92.3%
repeat rate (intent-scope 48, brief 32, overlap-scheduling 22, readiness-check 13, resume-checkpoint 10). Today's
CF-0133..CF-0141 each added a prose rule; most can be checked by a script before `holon flow` starts. Proposed split:

| CF               | Check a script can run before launch or resume                                                                                                                                    | Existing bean to fold in                       |
| ---------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------- |
| CF-0133, CF-0140 | Intersect intent scope (and the bean's unavoidable files) with every `flow-*` worktree's plan Touch Set, every parked checkpoint and every open PR's file list; refuse on overlap | 0628, 0545 (reuse `slot_keeper.first_overlap`) |
| CF-0137          | List unchecked acceptance items; refuse when one names a maintainer-only path (module budget file) with no recorded maintainer instruction                                        | 0685                                           |
| CF-0134          | On `--from-stage plan`, print which plan branch Stage 2 will adopt (newest complete) and require `--retire-plan` or confirmation                                                  | 0655                                           |
| CF-0135          | On `--from-stage plan` after an intent JSON edit, compare the I-branch intents row scope with the JSON scope; refuse and say "re-cut from intent" on mismatch                     | 0490                                           |
| CF-0139          | After Stage 2 and Stage 3, run the target's pinned Prettier (version read from its hygiene workflow) on the flow's own plans/ and executions/                                     | 0770, 0655                                     |
| CF-0138          | Intent adds a public name under the HAC `flow` package: require the lazy_exports.json regeneration line in the intent                                                             | 0648                                           |
| CF-0136          | Scope adds defs to an `__init__.py` (or a new file kind): list target tests that rglob or AST-walk that file kind                                                                 | 0648                                           |
| CF-0141          | Goal adds a network read to a PipelineEngine path: list `_FEATURE_WORKTREE_CWD_TESTS` from tests/conftest.py                                                                      | 0648                                           |

Stays prose (judgement): whether a test file really exercises a changed function (CF-0133 first half), and the wording
of a brief. Each of the 8 rows cost between one driver run (~5 min) and one 29.9-min executor turn today.

- 2026-12-05T15:03:52Z: slice 1 (overlap, CF-0133/CF-0140/CF-0142) delivered: .agents/scripts/launch_readiness.py --repo
  apps/<repo>|owner/name --files ...|--intent <json> [--exclude-slug] [--skip-pr] lists files held by open PRs (gh pr
  diff --name-only) and local flow-* worktrees (latest plan Touch Set, else diff vs origin/main), ignoring
  ledger/plans/executions/holon-knowledge; exit 1 overlap, 0 clear, 2 gh failure. run_holon_flow.py runs it as
  preflight:overlap on new launches only (not resumes; skipped with authorised --allow-overlap; --supersedes PRs
  exempt). Tests tests/test_launch_readiness.py; invariants.yml launch-readiness-overlap; documented in holon_flow
  SKILL.md and coordination.md. Bean 0773 scrapped as duplicate. Remaining: parked-checkpoint touch sets in the overlap
  check, run on resumes too, CF-0137 maintainer-only acceptance, CF-0134 resume plan-branch pick, CF-0135 I-branch scope
  freshness, CF-0139 pinned prettier after Stage 2/3, CF-0136/0138/0141 advisories, fold 0628/0545/0648/0655/0490/0685.
- 2026-12-05T15:06:22Z: launch_readiness counts superseded parked flows (e.g. coh-exit-boundary-return-typing,
  superseded by -ret-typing-v2) as holding files; needs a superseded marker (bean note or checkpoint field) so
  superseded flows are skipped, else they block until post-merge prune.
- 2026-12-05T15:15:15Z: Add an image-freshness check: compare holon/agent-* image label org.holon.source-commit with the
  installed host engine commit before any launch or resume (CF-0143, CF-0144: two launches refused today right after HAC
  merges).

## Acceptance

- One entry point (for example `uv run python .agents/scripts/launch_readiness.py --intent <json> [--from-stage <s>]`)
  runs the checks in the table and exits non-zero with a named reason on the refusing ones (CF-0133/0140, 0137,
  0134, 0135) and prints advisories for the listing ones (CF-0136, 0138, 0141); the Prettier check (CF-0139) runs after
  Stage 2 and 3.
- `run_holon_flow.py` (holon-flow skill) calls it before every launch and resume; a test per CF row replays the recorded
  failure and expects the refusal or advisory.
- The overlapping beans in the table are linked or closed into this one; the CF rows' rules point to the script.

## Resolution
