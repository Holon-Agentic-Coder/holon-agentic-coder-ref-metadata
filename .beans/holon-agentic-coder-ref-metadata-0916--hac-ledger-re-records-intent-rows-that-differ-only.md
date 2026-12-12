---
# holon-agentic-coder-ref-metadata-0916
title: "HAC ledger re-records intent rows that differ only in created_at, blocking lossless promotion"
status: in-progress
type: task
priority: normal
created_at: 2026-12-10T09:25:51Z
updated_at: 2026-12-11T00:21:40Z
---

## Notes

- 2026-12-10T09:25:57Z: Found 2026-12-10 while drafting the HAC ledger promotion PR: pending intents fragment for
  I-1796826886 holds two rows differing only in created_at. holon ledger promote dedupes by row identity and would drop
  one; the append-only check (Test - Ledger Invariants) rejects deleting a fragment whose rows are not all
  byte-identical in the canonical ledger, so pending stays at 1 instead of 0. HAC home: the ledger writer and holon
  ledger promote.
- 2026-12-10T11:57:18Z: Drafter: todo/intent-0916-hac-intent-rerun-single-row.json (slug hac-intent-rerun-single-row).
  Root cause confirmed from the flow log of hac-pr-body-lists-scope-files: the intent creator appended the row, then
  'git add' exited 128 on an existing index.lock (14:35:05Z); the resume re-dispatched the creator (origin had no intent
  branch), checkout -B kept the untracked fragment and the single 'intent: created' commit 1d53330a7 carried both rows.
  Fix: entrypoint/intent_creator.py drops this branch's uncommitted rows (bytes after the fragment's HEAD content)
  before appending; committed rows and other branches' rows kept. 2 files (1 src +32, 1 new test 82 lines), 1 concern.
  Acceptance 2 (doc text, docs/ledger_fragments.md held by open PR #781) and 3 (committed I-1796826886 fragment;
  append-only, #781 holds it) excluded in todo/intent-coverage-0916-hac-intent-rerun-single-row.json. Prototype on HAC
  main 1b54be0b8 (scratchpad prototype-hac-intent-rerun-single-row.patch): both new tests fail on main and pass with the
  fix; NPM_CONFIG_OFFLINE=true uv run task test 14952 passed, 10 skipped, 0 failed under the suite lock; lint green
  (wrappers 120/310, mypy clean). launch_readiness --bean 0916 exit 0, No overlap, no Refused; holon intent-check no
  missing, no warnings. Not in either sweep scope. Sizing: EV 30, P(clean) 0.88, 0.9 slot-h, F3 13.8, F4 9.1. Not
  launched.
- 2026-12-10T15:54:42Z: PR #782 head 827421f278942e544d1c340cf6e113ce6a82601c; review approved 3/3 reviewers 0 findings;
  calibrated (plans/I-1796904254-hac-intent-rerun-single-row/P-1796908526-CLA-CO5.5_calibration.md in PR diff);
  MERGEABLE/CLEAN; all checks pass; still draft; model claude-agent claude-opus-5-5
- 2026-12-10T15:56:01Z: Update: PR #782 no longer draft; head 827421f278942e544d1c340cf6e113ce6a82601c MERGEABLE/CLEAN,
  all checks pass; Ready to merge comment posted
  (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/782#issuecomment-7591890088)
- 2026-12-11T00:09:17Z: PR #782 merged into main (d4ee233b9d0e): intent creator drops interrupted-run rows before
  append, with tests (acceptance 1 and 4 delivered). Remains: acceptance 2 (docs text, held by PR #781) and 3 (promotion
  of committed I-1796826886 fragment, held by #781); bean stays open.
- 2026-12-11T00:21:40Z: Verified on HAC origin/main e8d27e31 after PR #781 merged (cfccf68a, 2026-12-10T13:08Z).
  Acceptance 1 and 4 delivered by #782. Acceptance 2 delivered by #781: docs/ledger_fragments.md documents the policy
  (readers keep the first row per identity, canonical wins; promotion holds, neither promoting nor deleting, a fragment
  with a row whose identity is already present with other bytes, e.g. one re-recorded with another created_at). Remains:
  acceptance 3 only. pending/intents/I-1796826886-hac-pr-body-lists-scope-files.jsonl is still on main with both rows
  (1347 pending files in total); the Promote Ledger schedule run of 2026-12-10T18:56Z skipped every promotion step (no
  HOLON_LEDGER_BOT_TOKEN), and no holon-ledger-promote PR exists. Under the #781 policy this fragment is held, so
  pending cannot reach 0 until a superseding-row or other lossless path exists for it and the bot token is set.

## Acceptance

- [x] Find which engine path re-records an intent row with a new `created_at` and stop it (or make it write an explicit
      superseding row).
- [x] Decide and document a canonical policy for identity-duplicate rows (keep first, or a superseding row type),
      consistent with the three append-only ledgers (`intents`, `plans`, `executions`).
- [ ] The held pending fragment for I-1796826886 is promoted losslessly and pending reaches 0.
- [x] A test covers the re-record path.

## Resolution
