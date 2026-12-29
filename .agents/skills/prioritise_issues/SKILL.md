---
name: prioritise-issues
description: >-
  Scans, triages and prioritises open GitHub Issues across holon-agentic-coder, holon-coherence and
  holon-agentic-coder-ref-metadata with their Project #2 cards, closes solved or superseded issues only with concrete
  evidence, and generates the standardised Active Issues Triage and Prioritisation Matrix. It can also write the
  Priority field and card order to Project #2. Activate this skill whenever the user asks to triage, prioritise, rank or
  organise issues, or to update the active issues matrix.
---

# Prioritise Issues Skill (`prioritise-issues`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill audits, triages and prioritises every open GitHub Issue in the three managed repositories, reads their
Project #2 cards (Status, Priority, Host, Lease Until) through `gh`, and generates the matrix at
`todo/issue-triage-prioritisation.md` (git-ignored). Issue refs are always written `<repo>#<N>`.

---

## Core Invariants and Rules

1. **Exclusion of Done and closed issues**: only open issues whose card is not in `Done` enter the matrix. Closed and
   Done issues are accounted for only in the Executive Summary counts.

2. **Standardised column layout**, in this exact sequence:

   ```markdown
   | Priority | Status | Impact | Sizing | Issue | Title | Domain | Dependencies / Notes |
   ```

   The Issue column holds the `<repo>#<N>` ref, never a URL.

3. **Zero synthetic data**: every statistic derives from live `gh` state of the issues and Project #2.

4. **Ecosystem-audit self-improvement scope only (maintainer, 2026-12-07)**: priority tiers `P0` to `P2` and execution
   scheduling are reserved for issues directly tied to self-improving the Holon ecosystem under the 12-aspect ecosystem
   audit (`docs/ecosystem-audit-report-*.md`). Out-of-audit work (local LLM tuning, `dev-env`, experimental flags,
   webhooks, dashboards, cosmetic nits) is listed in `out_of_audit_scope`, marked **`P3`** and sorted strictly after all
   audit issues.

5. **Unmet-acceptance cards first**: any issue labelled `unmet-acceptance` sorts at the very top, ahead of every other
   issue, queued, resumed or new. A parent card with undelivered acceptance criteria (sub-issues, never launched itself)
   ranks beside it: the next child is drafted from it, ahead of untouched cards.

6. **Dependencies**: a `Blocked by: <repo>#<N>` line in an issue body marks a dependency. An issue is ordered after its
   open blockers and its notes cell names them.

7. **Overlap lanes**: issues whose bodies name a common file path (in backticks) share a lane (`L1`, `L2`, ...), shown
   in the notes cell. Issues in one lane run sequentially; issues in different lanes may run concurrently.

---

## Pre-Triage Audit: Close Solved and Superseded Issues (Required)

Before generating the matrix, audit every open issue against the current `main` of its target (merged PRs, `git log` and
the code itself). The audit is read-only and may fan out to lower-tier subagents; the closing edits are made after it.

- **Solved**: everything the issue asks for is already on `main`.
- **Deprecated or superseded**: a later decision, issue or change made it moot, or the code it describes no longer
  exists.
- **Partly solved**: keep it open and rewrite its remaining scope in a comment.
- When the evidence is unclear, keep the issue open. Close an issue only with concrete evidence for every item, and
  **never while any acceptance criterion is unticked** in the body or in any comment (audit and verification comments
  carry criteria too; verify and tick them or mark them superseded first); the script refuses in that case.

Close a solved or superseded issue (dry-run unless `--apply` is given; it also moves the card to `Done`):

```bash
uv run python .agents/skills/prioritise_issues/scripts/prioritise_issues.py \
  --close holon-agentic-coder#123 --evidence "Delivered by PR #456 (merge commit abc1234)" --apply
```

---

## Execution Workflow

```bash
uv run python .agents/skills/prioritise_issues/scripts/prioritise_issues.py
```

### CLI Flags

| Flag         | Description                                                                               | Default                               |
| :----------- | :---------------------------------------------------------------------------------------- | :------------------------------------ |
| `--output`   | Explicit matrix output path                                                               | `todo/issue-triage-prioritisation.md` |
| `--dry-run`  | Print the matrix to stdout without writing it                                             | `false`                               |
| `--apply`    | Write the Priority field and card order to Project #2 (else only list them)               | `false`                               |
| `--close`    | Close the named `<repo>#<N>` issue when `--evidence` is concrete and acceptance is ticked | unset                                 |
| `--evidence` | Concrete evidence text recorded in the closing comment                                    | empty                                 |

Without `--apply` the run only prints the planned Priority and order changes. With it, the Priority field is set on each
card whose value differs and each Status column is reordered to match the matrix.

### Generator Maintenance (Required)

`scripts/prioritise_issues_overrides.json` carries the `overrides` and `out_of_audit_scope` tables keyed by issue ref
(insertion order is rank order); `scripts/prioritise_issues_narrative.json` carries the Executive Summary lead-in and
the next execution sequence. Every run MUST:

1. Add or refresh an `overrides` entry for each open issue that stays active so its Impact, Sizing, Domain and Notes
   cells read as a triage judgement rather than a bare title.
2. Drop entries whose issue is closed.
3. Format and test:
   ```bash
   npx prettier --write .agents/skills/prioritise_issues/scripts/*.json
   uv run ruff format .agents/skills/prioritise_issues/scripts/
   uv run ruff check .
   uv run pytest
   ```
