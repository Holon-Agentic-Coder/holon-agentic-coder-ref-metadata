---
# holon-agentic-coder-ref-metadata-0636
title: "HAC: drain 303 pending ledger fragments and configure HOLON_LEDGER_BOT_TOKEN"
status: in-progress
type: task
priority: high
tags:
  - holon-agentic-coder
  - ci
  - ledger
created_at: 2026-11-27T15:53:29Z
updated_at: 2026-12-13T13:41:56Z
---

## Notes

### Evidence (2026-11-27 fifth-merge audit, `holon-agentic-coder@1f3331637`)

- Bean `0611` closed via [PR #424](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/424) (`c03385aff`),
  which removed the `on.push` storm trigger from `.github/workflows/promote-ledger.yml` and added a `::warning::` step
  reporting the unpromoted fragment count when `HOLON_LEDGER_BOT_TOKEN` is unset.
- `HOLON_LEDGER_BOT_TOKEN` remains unconfigured on `Holon-Agentic-Coder/holon-agentic-coder`, so
  `holon-knowledge/ledger/pending/` grew `+12` fragments across `#415`, `#424`–`#426` to **303 `.jsonl` files** (**4,357
  rows** across `intents/`, `plans/`, `executions/` at `1f3331637`, up from 291 files at `2a83e4cc7`).
- **Audit update (`2026-11-28T00:01Z`, `27b4197e7`):** Pending fragments grew `+69` across `#428..#456` to **372
  `.jsonl` files** (**4,985 rows**: `124` files each under `intents/`, `plans/`, `executions/`) while
  `HOLON_LEDGER_BOT_TOKEN` remains unset.
- **Audit update (`2026-12-03`, `bb33b869c`):** `ecosystem_audit.py` flagged a baseline latch regression: pending
  fragments grew **`423 -> 438` files (`+15`)**, **`5,624 -> 5,752` rows (`+128`)** (`+5` flows `#475`, `#477`–`#480`).
- **Audit update (`2026-12-03`, `0c4f9a68d`):** Pending fragments regressed further to **`459` files (`+21` since
  `bb33b869c`, `+36` vs baseline `423`)** / **`5,973` rows (`+221`)** (`+7` flows `#483`–`#489`).
- **Audit update (`2026-12-03`, `f009800b7`):** Pending fragments regressed further to **`477` files (`+18` since
  `0c4f9a68d`, `+54` vs baseline `423`)** / **`6,128` rows (`+155`)** (`+6` flows `#490`–`#494`, `#497`).
- **Audit update (`2026-12-03`, `3fdece020`):** Pending fragments regressed further to **`495` files (`+18` since
  `f009800b7`, `+72` vs baseline `423`)** / **`6,689` rows (`+561`)** (`+6` flows `#482`, `#496`, `#498`–`#501`).
- **Audit update (`2026-12-03`, `ca57b27f07`):** Pending fragments regressed further to **`519` files (`+24` since
  `3fdece020`, `+96` vs baseline `423`)** / **`6,891` rows (`+202`)** (`+8` flows `#495`, `#502`, `#505`–`#509`,
  `#511`), while `HOLON_LEDGER_BOT_TOKEN` remains unconfigured.

### Proposed Change

1. Configure the `HOLON_LEDGER_BOT_TOKEN` repository secret on `Holon-Agentic-Coder/holon-agentic-coder` (maintainer
   action, mirroring Coherence Bean `0620`).
2. Dispatch `.github/workflows/promote-ledger.yml` (`workflow_dispatch` with `force=true` if needed) to promote and
   drain all `303` pending fragment files into canonical `holon-knowledge/ledger/{intents,plans,executions}.jsonl`.

### Expected Gain & Cost

- Drains 303 unpromoted fragment files (`4,357` rows) into canonical HAC ledgers and stops daily `::warning::` misses.
- Cost: repository secret configuration + one `workflow_dispatch` run.

Audit 2026-12-04T05:24:59Z: `pending_fragment_files` **690 -> 714** (`8,609` rows, `+291` vs baseline 423), still the
only latched-metric regression on HAC; coherence 132 -> 138 files / 1,424 rows.

- 2026-12-10T00:34:15Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): HAC pending
  ledger fragments 1,185 files / 12,575 rows (+9 / +46 since 21:53Z). Large increments per maintainer direction
  2026-12-10: drain to under 100 files in one turn and make the drain automatic at merge, then to 0.
- 2026-12-10T02:27:25Z: Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md): HAC pending
  fragments 1,185 -> 1,197 files (12,575 -> 12,633 rows) at c44abf491; baseline latch (todo/ecosystem-baseline-hac.json)
  flags pending_fragment_files 423 -> 1,197 as the one regression. Coherence unchanged at 312 / 2,775.
- 2026-12-10T04:12:25Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): pending
  fragments rose from 1,197 to 1,218 files (12,736 rows). All 75 new execution rows landed as fragments, and the
  canonical executions count is unchanged at 10,821. This is still the only latched-baseline regression (423 to 1,218).
- 2026-12-10T07:12:00Z: Audit 2026-12-10T07:06:42Z: HAC pending fragments rose from 1,218 to 1,254 files (13,025 rows);
  still the one regression against the latched baseline (423).
- 2026-12-10T07:32:17Z: Drafter 2026-12-10: same blockers as Coherence 0620 note of today: the engine never commits
  canonical ledgers or pending/ from a flow, and the main required-status-checks ruleset has no bypass actor, so
  promote-ledger.yml cannot push to main even with HOLON_LEDGER_BOT_TOKEN; a promotion PR path (or bypass) is a
  maintainer decision.
- 2026-12-10T09:07:24Z: Maintainer decision 2026-12-10: ledger promotion goes through a promotion PR (the bot opens a PR
  with promoted rows and fragment deletions, checked by CI and merged through the normal path; no ruleset bypass actor).
  Merge queue: unchanged for now (maintainer undecided).
- 2026-12-10T09:23:58Z: Drafter: intent todo/intent-0636-hac-ledger-promotion-pr.json (slug hac-ledger-promotion-pr)
  READY, not launched. 12 files, +233/-63, 1 concern (lossless PR-based promotion). promote-ledger.yml opens a PR from
  holon-ledger-promote/run-<id> (never pushes to main, never merges or auto-merges, one open promotion PR at a time,
  push retry and rebase removed); the append-only check already accepted only fully byte-identical promoted fragments,
  but holon ledger promote dedupes by row identity and would delete a fragment whose re-recorded row it dropped. Real
  data on c9cad497a: 1 of 1,266 fragments (an intents fragment whose two rows differ only in created_at), so the check
  failed. The intent holds such fragments in ledger/promote.py; with that, promote --force deletes 1,265, holds 1, and
  the check exits 0. README, env registry, environment_variables.md and ledger_fragments.md updated for the PR path and
  the Pull requests permission. Full suite 14,937 passed, lint and lint-docs green; launch_readiness exit 0, no overlap
  (open PRs #767-#776 hand-checked). EV 40, P(clean) 0.65, 2.0 slot-h, F3 1.9, F4 6.5. After merge the maintainer sets
  HOLON_LEDGER_BOT_TOKEN (Contents + Pull requests read/write) and merges the first promotion PR; the held
  identity-duplicate fragment needs a separate decision before pending reaches 0.
- 2026-12-10T11:36:15Z: PR #781 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/781), head
  0c3eaac50169d3bf124b48be8185bf2452ef9e16, approved (3/3 reviewers APPROVED), calibrated (todo calibration
  plans/I-1796894847-hac-ledger-promotion-pr/P-1796894934-CLA-CO5.5_calibration.md, execution head f0eec533bc71), model
  claude-opus-5-5, MERGEABLE/CLEAN, not draft, 18/18 checks pass
- 2026-12-10T13:16:13Z: Post-merge 2026-12-10: PR #781 (promote-ledger opens a promotion PR; head 0c3eaac5, merge
  cfccf68a) on origin/main 3a834409. Not closed: acceptance still open - HOLON_LEDGER_BOT_TOKEN is unset (maintainer
  action) and pending/ still holds fragments; the first promotion PR needs the maintainer merge. Stays in-progress.
- 2026-12-10T15:35:00Z: Audit 2026-12-10T15:28:42Z: pending fragments still grow after #781 (ledger promotion PR) merged
  at 13:08Z: HAC 1,293 to 1,311 files (13,408 rows), Coherence 321 to 336 files (2,943 rows). This is the only
  regression against the latched baseline (423 files).
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z: HAC pending fragments rose from 1,329 to 1,359 files (13,796 rows);
  Coherence from 345 to 351 files (3,036 rows). Still the sole baseline-latch regression (423 -> 1,359).

## Acceptance Criteria

- [ ] `HOLON_LEDGER_BOT_TOKEN` is configured on `Holon-Agentic-Coder/holon-agentic-coder` and `promote-ledger.yml`
      succeeds without emitting the missing-token warning.
- [ ] `holon-knowledge/ledger/pending/` contains `0` unpromoted `.jsonl` files on `holon-agentic-coder/main`.

## Audit update (`2026-12-03T21:50:23Z`, `holon-agentic-coder@37380da37`)

- Pending fragments climbed further to **`591` files / `7,641` rows** (`+72` files / `+750` rows vs `ca57b27f07`,
  **`+168` files vs latched baseline `423`**) — now the **sole remaining baseline latch regression** across all 16
  latched metrics in `ecosystem_audit.py` (`10` improved, `5` unchanged, `1` regressed).
- **Audit update (`holon-agentic-coder@063d0f67d`, `#518`–`#548` wave):** Pending fragments grew **`591 -> 627` files**
  (`+36`) / **`7,641 -> 7,928` rows** (`+287`), **`+204` files vs latched baseline `423`** — still the sole baseline
  latch regression (`11` improved, `4` unchanged, `1` regressed).
- **Audit update (`holon-agentic-coder@693f81789`, `#542`–`#567` wave):** Pending fragments grew **`627 -> 690` files**
  (`+63`) / **`7,928 -> 8,335` rows** (`+407`), **`+267` files vs latched baseline `423`** — still the **sole** baseline
  latch regression (`11` improved, `4` unchanged, `1` regressed).

### Evidence (2026-12-05 fifth-merge audit)

- HAC `pending_fragment_files` 714 to 774 (9,325 rows) at `9935ff189`; coherence 138 to 165 (1,652 rows) at `ad42272`.
  Still the only latched HAC metric that regressed.

### Evidence (self-improvement audit 2026-12-05T12:40:21Z, fifth merge)

- HAC `pending_fragment_files` 774 -> 780 (9,398 rows) at `d2c8d6a52`; still the only latched HAC regression (baseline
  423). Coherence 189 -> 204 (1,913 rows). Aspect 10 is the furthest from 9.5 in both repos and both beans wait on the
  maintainer setting `HOLON_LEDGER_BOT_TOKEN`.

## Resolution
