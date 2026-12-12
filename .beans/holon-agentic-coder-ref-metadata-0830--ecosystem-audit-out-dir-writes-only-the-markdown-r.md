---
# holon-agentic-coder-ref-metadata-0830
title:
  "ecosystem_audit --out-dir writes only the Markdown report; the JSON snapshot needs a second run and the pass@1
  history shows one row"
status: completed
type: bug
priority: normal
tags:
  - harness
  - audit
  - observability
created_at: 2026-12-08T11:44:56Z
updated_at: 2026-12-08T23:20:10Z
---

## Notes

Logged by the fifth-merge self-improvement audit (`docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md`). Target:
harness skill scripts `.agents/skills/ecosystem_audit/scripts/ecosystem_audit.py` and `held_out_history.py`, and
`.agents/self-improvement-audit.md` (directly editable harness files).

- **Evidence:** this audit ran
  `ecosystem_audit.py --out-dir docs --history-dir docs --baseline todo/ecosystem-baseline-hac.json`. It wrote
  `docs/ecosystem-audit-report-2026-12-08T11-41-21Z.md` and no JSON: `ecosystem_audit.py:473-474` writes one file whose
  format follows `--json`. The snapshot `todo/ecosystem-audit-report-2026-12-08T11-41-21Z.json` needed a second full run
  with `--json --out`, so its `generated_at` is later than the name it carries. `self-improvement-audit.md` and the
  skill both describe one run producing the `.md` in `docs/` and the matching `.json` in `todo/`.
- **Evidence:** the `Held-out pass@1 per Audit` table of that run holds only the current audit's `3` rows, although
  `docs/` holds `12` earlier timestamped reports. `held_out_history.collect_history` reads `*.md` and `*.json` from one
  directory; the earlier `docs/*.md` files are the auditor's written reports, which `rows_from_markdown` does not parse,
  and the JSON snapshots are in `todo/`, which the run was not pointed at.
- **Proposed change:** `--out-dir` writes the Markdown report, and `--snapshot-dir <dir>` (default: the same directory)
  writes the JSON snapshot of the same run under the same timestamp; `--history-dir` accepts more than one directory (or
  defaults to the snapshot directory) so the trend is read from the JSON snapshots; update the command in
  `self-improvement-audit.md` and the skill.
- **Expected gain:** one `12 s` run per audit and a pass@1 trend that plots every audit, which is what the timestamped
  file names are for.
- **Cost:** small script change plus tests under `tests/`.
- **Related:** `0821` (the same script drops execution summary rows).
- 2026-12-08T12:45:12Z: Fifth-merge audit (docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md): unchanged. --out-dir
  docs wrote only the Markdown file, a second run with --json --out produced
  todo/ecosystem-audit-report-2026-12-08T12-40-36Z.json, and the pass@1 history table again held only the current rows.

## Acceptance

- [x] One invocation with `--out-dir docs --snapshot-dir todo` writes `ecosystem-audit-report-<ts>.md` and
      `ecosystem-audit-report-<ts>.json` with one shared timestamp equal to the report's `generated_at`.
- [x] With earlier JSON snapshots in the snapshot directory the `Held-out pass@1 per Audit` table lists one row per repo
      for every earlier audit; a directory of hand-written Markdown reports does not empty the table.
- [x] `.agents/self-improvement-audit.md` and the skill show the single command; `uv run pytest` passes.

## Resolution

`ecosystem_audit.py --out-dir <dir>` now writes the Markdown report and the JSON snapshot of the same run under one
timestamp (the report's `generated_at`); `--snapshot-dir <dir>` (default: the `--out-dir`) places the snapshot, and
`--json --out-dir` still writes the snapshot alone. `--history-dir` is repeatable and defaults to the snapshot and
report directories; `held_out_history.collect_history` and its CLI accept several directories and read JSON snapshots
last, so hand-written Markdown reports add no rows and remove none. `.agents/self-improvement-audit.md` and the skill
show the single command `--out-dir docs --snapshot-dir todo`. Tests in `tests/test_ecosystem_audit.py` and
`tests/test_ecosystem_audit_held_out.py`. A live run against the existing `todo/` snapshots listed `74` history rows.
