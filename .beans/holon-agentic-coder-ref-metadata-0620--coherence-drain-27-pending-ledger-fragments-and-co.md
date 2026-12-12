---
# holon-agentic-coder-ref-metadata-0620
title: "Coherence: drain 27 pending ledger fragments and configure HOLON_LEDGER_BOT_TOKEN"
status: in-progress
type: task
priority: high
tags:
  - holon-coherence
  - ci
  - ledger
created_at: 2026-11-27T08:03:26Z
updated_at: 2026-12-10T11:53:02Z
---

## Notes

- **Problem**: Bean `0614` was closed after PR `#65` (`ce39bf34d`) added `.github/workflows/promote-ledger.yml`, yet
  `holon-knowledge/ledger/pending/` in `holon-coherence@ce39bf34d` still contains **27 unpromoted `.jsonl` fragments**
  (`9` flows across `intents/`, `plans/`, and `executions/`, up from `3` at `c26a0c1`), because `HOLON_LEDGER_BOT_TOKEN`
  is unconfigured on `Holon-Agentic-Coder/holon-coherence` so `promote-ledger.yml` emits `::warning::` and skips
  promotion.
- **Audit update (`2026-11-27T10:55Z`, `52019174f`):** Pending fragments grew `+21` to **48 `.jsonl` files** across
  `#68`, `#69`, `#71`–`#75` while `HOLON_LEDGER_BOT_TOKEN` remains unconfigured.
- **Audit update (`2026-11-27`, `4a02926b`):** Pending fragments grew another `+21` to **69 `.jsonl` files** (`23` flows
  across `intents/`, `plans/`, and `executions/`) across `#76`–`#82` while `HOLON_LEDGER_BOT_TOKEN` remains
  unconfigured.
- **Audit update (`2026-11-27T15:46Z`, `4d2cfcf8`):** Pending fragments grew another `+12` (`#83`, `#67`, `#84`, `#85`)
  to **81 `.jsonl` files** (`737` rows across `intents/`, `plans/`, and `executions/`) while `HOLON_LEDGER_BOT_TOKEN`
  remains unconfigured.
- **Audit update (`2026-11-28T00:01Z`, `bcad21c86e`):** Pending fragments grew another `+24` (`#86..#88, #90..#94`) to
  **105 `.jsonl` files** (**881 rows**: `35` files each under `intents/`, `plans/`, `executions/`) while
  `HOLON_LEDGER_BOT_TOKEN` remains unset (recent `promote-ledger.yml` runs on `bcad21c86` emit the warning and no-op).
- **Audit update (`2026-12-03`, `3a23cfade`):** `ecosystem_audit.py` reports **`129` pending fragment files (`1,372`
  rows)** and **`19` historical chronological violations** (`2026-10-30..31` rows at lines `51..68`) in
  `holon-knowledge/ledger/executions.jsonl` (`ecosystem_audit.py` reports `chrono_bad=16` under its comparison). Also
  normalise those historical `executions.jsonl` rows when draining.
- **Audit update (`2026-12-03`, `28507d433`, `COH #104`):** Pending fragments grew to **`132` files (`1,389` rows)**
  while `chrono_bad=16` remains in `holon-knowledge/ledger/executions.jsonl`.
- **Proposed Change**: Configure `HOLON_LEDGER_BOT_TOKEN` on `Holon-Agentic-Coder/holon-coherence` (or run
  `promote-ledger.yml` via `workflow_dispatch` once configured) and drain all 27 pending fragments into canonical
  `holon-knowledge/ledger/{intents,plans,executions}.jsonl`.
- **Expected Gain & Cost**: Keeps canonical Coherence ledgers current without manual fragment promotion; tiny secret +
  workflow dispatch cost.
- **Reference**: Source: 2026-11-27 architecture & code-quality refresh (`docs/ecosystem-audit-report-2026-11.md`);
  follows Bean `0614` and mirrors HAC Bean `0611`.

- **Audit update (self-improvement audit 2026-12-05T12:40:21Z, fifth merge), coherence `5b3e6ef`:** 204 pending fragment
  files (1,913 rows), up from 189; `chrono_bad=16` unchanged. Observability (Aspect 10) is coherence's lowest aspect at
  7.8.
- 2026-12-10T00:34:15Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md): Coherence
  pending ledger fragments 312 files / 2,775 rows and 16 chronological violations (unchanged). Large increments: 312 to
  0 and 16 to 0 in one turn with an automatic drain.
- 2026-12-10T07:32:17Z: Drafter 2026-12-10 (Coherence Aspect 10): no flow intent is launchable for the drain. (1) The
  engine never commits holon-knowledge/ledger/{intents,plans,executions}.jsonl or ledger/pending/ from an executor turn
  (ENGINE_OWNED_LEDGER_PATHS/DIRS in HAC entrypoint/execution_workspace.py; executor/outcome.py pathspec), so a flow
  cannot append promoted rows or delete fragments. (2) Coherence scripts/check_ledger_rows_append_only.py fails on any
  deleted base ledger .jsonl, pending fragments included. (3) Even with HOLON_LEDGER_BOT_TOKEN set, promote-ledger.yml
  pushes straight to main, and the 'main required status checks' ruleset has no bypass actor (both repos), so the bot
  commit would be rejected; the token alone does not drain. Needed: maintainer decision on a promotion path (bot opens a
  promotion PR through the queue, or a bypass actor), then a slice letting the append-only check accept a fragment
  deletion whose rows are on head. chrono_bad 16 cannot be fixed under the append-only rule.
- 2026-12-10T09:07:24Z: Maintainer decision 2026-12-10: ledger promotion goes through a promotion PR (the bot opens a PR
  with promoted rows and fragment deletions, checked by CI and merged through the normal path; no ruleset bypass actor).
  Merge queue: unchanged for now (maintainer undecided).
- 2026-12-10T09:20:24Z: Drafter: intent todo/intent-0620-coh-ledger-promotion-pr.json (slug coh-ledger-promotion-pr)
  READY, not launched. 4 files (promote-ledger.yml, scripts/check_ledger_rows_append_only.py, 2 tests), +259/-66, 1
  concern. promote-ledger.yml opens a PR from holon-ledger-promote/run-<id> (never pushes to main, never merges or
  auto-merges, one open promotion PR at a time, rows appended verbatim, schedule+dispatch only, job-level token env);
  the append-only check accepts a deleted pending fragment only when every row is byte-identical on its canonical ledger
  on head. Full suite 2696 passed on a83538831, lint+mypy green; real-data prototype: all 315 fragments / 2,789 rows
  promoted and the new check exits 0 (old check: 315 violations). launch_readiness exit 0, no overlap. Workflows are
  flow-editable (token has workflow scope; COH #166 precedent); engine-owned ledger paths are not touched. EV 36,
  P(clean) 0.8, 1.3 slot-h, F3 7.0, F4 8.7. After merge the maintainer sets HOLON_LEDGER_BOT_TOKEN (Contents + Pull
  requests read/write) and merges the first promotion PR.
- 2026-12-10T10:41:58Z: PR #171 (Holon-Agentic-Coder/holon-coherence) head cdf0fcf338040b21447e018e300a26d8c2d13a0c;
  review consensus APPROVED (3 of 3 reviewers, 0 open findings); calibrated (calibration report included in PR diff,
  execution head 6e812e411431); model claude-opus-5-5 via claude-agent; final head CI success; MERGEABLE/CLEAN, not
  draft
- 2026-12-10T11:53:02Z: PR #171 merged into holon-coherence main as e16dd73 (promotion workflow and append-only check
  fixed; no fragments promoted yet). Acceptance still open: HOLON_LEDGER_BOT_TOKEN not verified configured and pending/
  still holds fragments on main; the first promotion PR is not yet run. Remaining: maintainer sets the token, then
  promote-ledger workflow_dispatch drains pending/ to 0.

## Acceptance

- `HOLON_LEDGER_BOT_TOKEN` is configured (or promotion executed) and `holon-knowledge/ledger/pending/` contains `0`
  unpromoted `.jsonl` files on `holon-coherence/main`.

## Resolution
