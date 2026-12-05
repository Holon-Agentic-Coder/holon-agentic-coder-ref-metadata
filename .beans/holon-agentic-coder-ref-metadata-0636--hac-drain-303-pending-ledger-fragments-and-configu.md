---
# holon-agentic-coder-ref-metadata-0636
title: "HAC: drain 303 pending ledger fragments and configure HOLON_LEDGER_BOT_TOKEN"
status: todo
type: task
priority: high
tags:
  - holon-agentic-coder
  - ci
  - ledger
created_at: 2026-11-27T15:53:29Z
updated_at: 2026-12-05T12:40:24Z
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
