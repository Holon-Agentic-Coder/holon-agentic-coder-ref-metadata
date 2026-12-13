---
name: prioritise-beans
description:
  Scans, triages, and prioritises beans across the Holon ecosystem, computing completion progress statistics, excluding
  all completed and scrapped beans, and generating/updating the standardized Active Beans Triage and Prioritisation
  Matrix in .beans/bean-triage-prioritisation.md. Activate this skill whenever the user asks to triage, prioritise,
  rank, or organize beans, or update the active beans matrix.
---

# Prioritise Beans Skill (`prioritise-beans`)

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill provides an automated workflow to audit, triage, and prioritise all beans in `.beans/`, calculate milestone
completion statistics, and generate a clean, Unix-standard Active Beans Triage and Prioritisation Matrix in
`.beans/bean-triage-prioritisation.md`.

---

## 🎯 Core Invariants & Rules

1. **Exclusion of Completed & Scrapped Beans**:
   - Beans with `status: completed` or `status: scrapped` are **strictly excluded** from the active triage matrix table.
   - They are accounted for exclusively in the Executive Summary statistics and Key Milestones Completed sections.

2. **Clean 4-Digit Bean Numbers**:
   - The matrix table MUST display clean 4-digit bean numbers (`0116`, `0113`, etc.) under the `Bean #` column.
   - Bulky `file:///.../holon-agentic-coder-ref-metadata-XXXX--*.md` links or full filenames are strictly prohibited in
     table cells.

3. **Standardized Column Layout**:
   - The table columns MUST follow this exact sequence:
     ```markdown
     | Priority | Status | Impact | Sizing | Bean # | Title | Domain | Dependencies / Notes |
     ```

4. **Zero Synthetic Benchmarks & Data**:
   - All statistics, metrics, and estimates derive directly from authentic filesystem state in `.beans/`.

5. **Ecosystem-Audit Self-Improvement Scope Only (maintainer, 2026-12-07)**:
   - Priority tiers (`P0`–`P2`) and execution scheduling are strictly reserved for beans directly tied to self-improving
     the Holon ecosystem as part of the 12-aspect ecosystem audit (`docs/ecosystem-audit-report-*.md`).
   - Non-audit / unrelated beans (e.g., local LLM tuning, GitHub Issues/Projects migration, `dev-env`, experimental
     flags, webhooks/dashboards, cosmetic nits) belong in `OUT_OF_AUDIT_SCOPE`, marked **`P3`**, and sorted strictly
     after all audit beans.

---

## 🧹 Pre-Triage Audit: Close Solved and Deprecated Beans (Required)

Before generating the matrix, audit every `todo`, `draft` and `in-progress` bean against the current `main` of its
target (holon-agentic-coder, holon-coherence, dev-env or this harness): merged PRs, `git log` and the code itself. The
audit is read-only and may fan out to lower-tier subagents; the closing edits are made after it.

- **Solved**: everything the bean's Action asks for is already on `main`. Set `status: completed` and add a
  `## Resolution` naming the PR or commit that solved it.
- **Deprecated or superseded**: a later decision, bean or change made it moot, or the code it describes no longer
  exists. Set `status: scrapped` and add a `## Resolution` naming what superseded it.
- **Partly solved**: keep it active and rewrite its Action to the part that remains.
- When the evidence is unclear, keep the bean active. Close a bean only with concrete evidence for every item.

Closed beans then count toward the Executive Summary and the milestones narrative of the same run.

## 🚀 Execution Workflow

To run the automated bean prioritisation script:

```bash
uv run python .agents/skills/prioritise_beans/scripts/prioritise_beans.py
```

### CLI Flags

| Flag          | Description                                                | Default                                |
| :------------ | :--------------------------------------------------------- | :------------------------------------- |
| `--beans-dir` | Directory containing bean markdown files                   | `.beans`                               |
| `--output`    | Explicit output file path                                  | `.beans/bean-triage-prioritisation.md` |
| `--dry-run`   | Print generated Markdown to stdout without writing to disk | `false`                                |

### Post-Generation Hygiene

After running the generator, always format markdown files with Prettier:

```bash
npx prettier --write ".beans/bean-triage-prioritisation.md"
```

### Generator Maintenance (Required, Not Optional)

`scripts/prioritise_beans_narrative.json` carries the Executive Summary lead-in and the **Key Milestones Completed**
narrative, and `scripts/prioritise_beans_overrides.json` carries the `OVERRIDES` and `OUT_OF_AUDIT_SCOPE` tables
(`scripts/prioritise_beans_data.py` loads both). The generator will happily emit that narrative verbatim, so a run that
only refreshes the statistics ships a stale history. Every run MUST therefore:

1. Add the newly completed beans to the milestones narrative (numbered items 1..N) and bump the
   `Key Milestones Completed (Beans AAAA – BBBB)` heading range.
2. Add or refresh an entry in the `OVERRIDES` map of `prioritise_beans_overrides.json` for each bean that stays active,
   so its Impact / Sizing / Domain / Notes cells read as a triage judgement rather than a truncated first paragraph.
3. Nest milestone sub-bullets under items 10 and above with **four** spaces of indent (the ordered-item content column
   is 4 characters wide from `10.` onwards); three spaces makes Prettier detach the bullets into a loose sibling list.
4. Format the data files and scripts with the repository's own configuration and run the harness tests:
   ```bash
   npx prettier --write .agents/skills/prioritise_beans/scripts/*.json
   uv run ruff format .agents/skills/prioritise_beans/scripts/
   uv run ruff check .agents/skills/prioritise_beans/scripts/
   uv run pytest -q
   ```

The `**Last Updated:**` date of the pre-existing document is read back and reported as the previous triage checkpoint,
so regenerate once per checkpoint — a second run on the same day reports that same day as the previous checkpoint.
