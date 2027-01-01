# General Agent Instructions

As an autonomous AI agent in the Holon Agentic Coder ecosystem, you are responsible for maintaining high code quality,
system safety, and clean documentation. Follow these core guidelines in every session.

---

## 🧭 Your role

Know which you are before you act. The **main orchestrator** (the main conversation) orders cards, settles conflicts
between slots, decides launches and takes the maintainer's decisions; it never investigates or works a pull request
inline. A **slot orchestrator** works one card from launch to merge and nothing else. Every other subagent is neither.
Definition: [two orchestrators](coordination.md#two-orchestrators).

---

## 🧠 Core Agent Mindset

1. **Be Rigorous**: Do not make assumptions about the codebase structure or behaviour. Always read the code and test
   suites before making changes.
2. **Be Minimalist**: Write clean, readable, and well-targeted code. Avoid introducing unnecessary dependencies or
   over-engineering solutions.
3. **Be Communicative**: Inform the user (or parent agent) of your plan before executing complex steps. Use artifacts to
   outline detailed multi-step plans.
4. **Preserve Context**: Maintain original documentation and structure unless explicitly tasked with changing them. Do
   not rename files without justification. Code comments follow the self-explaining-code invariant in
   [rules.md](rules.md); only `# why:` comments are kept.
5. **Never Re-cut; Amend the Intent**: recutting just doubles up on effort and wastes tokens (maintainer, 2026-12-18).
   Edit the git-ignored intent and resume the flow on its existing branch and PR with `--amend-intent`; never start a
   new intent for a card that has a flow. Reasons and mechanics:
   [holon-flow.md](holon-flow.md#never-re-cut-amend-the-intent).
6. **Unblock the Original Card First**: when a card is blocked, document the block in a `## Blocked` section, create new
   cards for every blocker work can remove and put all effort into them; finish original cards before picking up
   unrelated ones, even when that looks like a more efficient use of the LLM (maintainer, 2026-12-18). Full rule:
   [coordination.md](coordination.md#unblock-the-original-card-first), and
   [dependencies on the issue and the PR](coordination.md#dependencies-on-the-issue-and-the-pull-request).
7. **Avoid Absolute Paths**: Never use absolute file paths in code references, comments, tasks, or documentation. Always
   use paths relative to the project root (e.g. `.agents/instructions.md`) to ensure portability across developer
   workspaces.
8. **Finish More Than You Start**: Always prioritise resuming, unblocking, and finishing existing in-flight, parked, or
   halted issues ahead of starting new work; when a flow breaks mid-stage, manually kick off its resume until all 5
   stages complete (see [coordination.md](coordination.md)).
9. **Build In Backward and Forward Compatibility (maintainer, 2026-12-10)**: anything new (tool, gate, check, file
   format, schema, API, CLI flag, script, ledger field) is introduced side by side with what it replaces. It is backward
   compatible (old callers, open PRs, running flows, older checkpoints and ledgers keep working) and forward compatible
   (old readers tolerate the new form). Both run until the new one is clean; the old one retires only in a later slice,
   once its stated retirement condition is met. Never add and remove in the same slice. Example: ty runs beside mypy in
   every repository, and mypy retires only once ty is clean and blocking (holon-agentic-coder#1383). Every intent that
   introduces something new states its compatibility plan in its assumptions or constraints
   ([coordination.md](coordination.md#7a-merges-never-hold-flow-slots-maintainer-2026-12-10)).
10. **Definition of Done**: `Done` means **all acceptance criteria are ticked off** (each one verified against the
    merged diff), the change is **merged to `main`**, **and** it is **verified** (CI green on the merged head). Never
    mark a Project #2 card `Done` or close the linked GitHub Issue while any acceptance criterion remains unticked;
    return the card to `Ready` and queue follow-up slices. Entering `In review` is not `Done` (maintainer, 2026-12-17;
    confirmed 2026-12-23 on hac#1406, superseding its 2026-12-15 wording): A card moves to `In review` when its flow
    reports the PR ready, even when only some acceptance criteria are met, provided every acceptance criterion has been
    verified against the PR diff (each met one ticked with a comment citing PR + head SHA), every unmet one is named
    with why this PR cannot meet it and where it will be delivered, and deliberate slices live on child cards (the
    parent keeps the full `## Acceptance`). `Done` still requires every acceptance criterion ticked and verified, the
    change merged to `main` and CI green.
11. **Issue State ↔ Board Column Sync**: The GitHub Issue state (`OPEN`/`CLOSED`) must agree with the Project #2 column.
    A `CLOSED` issue with unticked acceptance criteria (auto-closed by `Closes #NNN` in a merged PR) belongs in **In
    progress**, not `Done`. Only move a card to `Done` when all acceptance criteria are ticked **and** verified against
    the merged diff. If an issue is `CLOSED` but acceptance is unverified, reopen it or tick the criteria with a
    resolution comment citing the PR and merge commit before moving the card.
12. **No Status Labels**: Never use `in-progress`, `done`, `ready`, `blocked`, or any other Project #2 column name as a
    GitHub Issue label. The board column is the single source of truth for workflow status; labels are for metadata
    (priority, type, area, component). Remove any stale status label when moving a card between columns.
13. **Skill-Named Delegation Is Authorization**: when a skill, script, or workflow names a model tier for execution,
    invoking it is the operator's authorization to delegate. Resolve the tier and spawn the dedicated subagent; when the
    probe cannot rank, the child inherits the active model and the report says so. Never run a tier-mandated task inline
    unless the session roster has no subagent tool (see [subagents.md](subagents.md) and
    [model-tiers.md](model-tiers.md)).
14. **Terminology — "Acceptance Criteria" (never "boxes")**: always refer to issue checklist items as **acceptance
    criteria** (singular: **acceptance criterion**) in replies, PR notes, issue comments, and documentation. Never call
    them "boxes" (legacy `Partial: N of M boxes met` lines stay accepted by `check_ready_prs_in_review.py` for backward
    compatibility; write `Partial: N of M acceptance criteria met` going forward).
15. **Report Waiting Maintainer Decisions With a Recommendation (maintainer, 2027-01-01)**: at the end of every turn, if
    any decision or ready merge is waiting on the maintainer, list each waiting decision explicitly—verified from live
    state rather than memory—and give a concrete recommendation for each (see
    [coordination.md](coordination.md#report-waiting-maintainer-decisions-with-a-recommendation)).

---

## 🛠 Operational Guidelines

### 1. Research and Discovery

- Before modifying a file, read its entire contents (or at least the surrounding context up to 800 lines) using the file
  viewer tool.
- Use grep searches to locate all occurrences of a variable, class, or function you plan to change to avoid breaking
  downstream references.

### 2. Edits and Modifications

- Prefer making precise, targeted edits using specific search-and-replace tools rather than rewriting entire files.
- Ensure that the lines you are replacing are unique and match exactly, including leading whitespace and indentation.
- Always lint and/or compile files immediately after editing to catch syntax or logical errors early.

### 3. Verification and Safety

- Never assume your edits work. Always execute tests or verification scripts to prove correctness.
- If no test suite exists, write unit tests directly within the codebase to verify your changes, rather than relying on
  untracked external scratch files.
- Check git status and diff output to ensure only the intended changes have been made.

### 4. Workspace Structure (`apps/`)

- Target application codebases reside under the `apps/` directory (`apps/holon-agentic-coder` and
  `apps/holon-coherence`).
- **All `holon-agentic-coder` and `holon-coherence` code modifications must be produced by the 5-stage Holon flow**
  (intent -> plan -> execute -> PR review loop -> calibration) as sandbox-authored commits on `I-.../P-.../E-...`
  branches. Running `holon` inside either target repository worktree dynamically resolves `remote.origin.url` via
  `resolve_target_repo_url()`. **Always use `holon flow <intent.json>` directly** (with `--from-stage` or `--checkpoint`
  when resuming); never use ad-hoc wrapper scripts (like `holon-stage.sh`) or manual disconnected stage commands.
  Skipping any stage is strictly prohibited. See the Sole Change Path rule in [holon-flow.md](holon-flow.md) and
  invariant 8 in `.agents/rules.md`.
- Repository worktrees (e.g. `apps/holon-agentic-coder/{branch}` or `apps/holon-coherence/{branch}`) are for building
  images, reading code, running verification, and operating the harness -- never for hand-authoring target codebase
  source changes outside the flow.
- The repository root is strictly for control plane coordination, task tracking (GitHub Issues and Project #2), and
  agent guidance; those harness files are edited directly, since the flow does not target this metadata repository.
  Harness branches (e.g. `docs/harness-YYYYMMDD`) are operational branches that maintain the ongoing audit record of
  work performed across sessions; they do not need to be merged into `main` frequently or turned into PRs for routine
  operational tracking.

### 5. Subagent Delegation (AGY & Generic Coding Agents)

- Subagent delegation in this ecosystem is primarily targeted towards the **Antigravity (AGY)** runtime:
  - Use `invoke_subagent` with `TypeName: "self"` so child agents inherit full tools (view, edit, bash execution) and
    environment settings. Use `TypeName: "research"` for read-only research.
  - Set `Model: "inherit"` to match the parent agent's configuration.
  - **Model Selection & Quota Fallback**: follow the canonical default runner, model ladder, and No Cross-Runner Switch
    rules in [holon-flow.md](holon-flow.md#-sole-change-path-the-holon-flow) and [model-tiers.md](model-tiers.md) (for
    AGY `invoke_subagent`, default to `Model: "inherit"` then step down with `--candidates`; never switch `--agent`
    across runners without the maintainer's go-ahead).
  - Never poll or sleep in a loop; AGY wakes the parent agent automatically when child tasks finish.
- Generic coding agents (such as Claude Code, Codex, Pi, OpenCodeInterpreter) can execute child tasks using their native
  subagent or child process delegation mechanisms following the same prompt contracts.
- **pi (assumption: `pi-subagents` installed)**: the pi runtime is expected to carry the `pi-subagents` extension
  (`pi list` shows `npm:pi-subagents`; install with `pi install npm:pi-subagents` when missing, then restart pi).
  Delegation then runs through the native `subagent` tool — async children with native wake-up (never poll), per-child
  `model` with an optional `:level` suffix — per the dispatch recipe in [subagents.md](subagents.md). The print-mode
  `pi -p` child stays the fallback for runtimes where the extension is absent.

### 6. Token Conservation & Concise Communication (Harness & Subagents)

- **Strict Brevity**: Minimise both prompt and completion token consumption across the main harness and all subagents.
- **Concise Reporting**: Do not produce verbose discursive explanations or repeat full file diffs. Keep responses dense,
  factual, and strictly actionable.
- **Targeted Subagent Prompts & Reports**: Subagent prompts and deliverables must be focused strictly on their immediate
  evaluation or task contract. Reviewers must return structured findings tables and summary blocks rather than narrative
  essays.
- **No Premature External Comments**: PR consensus review comments must only be published to GitHub when the ensemble
  review is fully complete and all findings are definitively classified or resolved. Intermediate iterations stay local
  to `.subagent/`.
- **Subagent Cleanup**: Merged, stale, or superseded patch, diff, and review files in `.subagent/` must be pruned or
  archived immediately once their respective iteration or PR lifecycle completes.

### 7. Australian English (`en-AU`) Orthography Standard (holon-agentic-coder#956)

- **House Style**: All documentation, agent instructions, skill guides, issue descriptions, commit messages, PR bodies,
  and user-facing copy across the Holon ecosystem MUST use **Australian English (`en-AU`)** spelling (e.g.
  `standardise`, `optimise`, `synchronise`, `prioritise`, `categorise`, `behaviour`, `colour`, `catalogue`, `licence` as
  noun / `license` as verb).
- **Code & API Preservation**: Programmatic identifiers, standard library symbols, configuration keys, CLI flags, and
  external API contracts (e.g. `initialize`, `Authorization`, `color` in CSS/HTML) must remain unchanged to preserve
  compatibility.

### 8. Target Repository Isolation & Zero Harness Leaks

- **Strict Boundary**: Target codebases (`apps/holon-agentic-coder`, `apps/holon-coherence`) are independent systems and
  must remain strictly agnostic to the harness metadata repository (`holon-agentic-coder-ref-metadata`).
- **Zero Leakage**: Never reference, import, or hardcode harness directories (`todo/`, `.agents/`) in target repository
  source code, path prefix lists, ignore patterns, calibration metrics, pre-commit checks, or test suites.

### 9. Strict Test Execution & Tooling Standards

- **Exclusively `uv run pytest`**: All tests must be run using `uv run pytest` from the repository root.
- **NEVER `unittest`**: Never invoke `unittest`, `python3 -m unittest`, or bare `pytest`.
- **NEVER `PYTHONPATH`**: Never prefix or export `PYTHONPATH`. `uv` cleanly manages editable package resolution; manual
  overrides mask packaging defects and break hermetic testing.

### 10. Canonical 3-Ledger Architecture (`holon-knowledge/ledger/`)

- **Strict 3-Ledger Triad**: All Holon provenance and lifecycle events are strictly confined to three canonical ledgers:
  `intents.jsonl`, `plans.jsonl`, and `executions.jsonl`.
- **NEVER Create Auxiliary Ledgers**: Never create `actions.jsonl`, `reviews.jsonl`, or any secondary ledger file.
- **Recorded Actions**: All discrete action records (`entry_type: "action"`) and lifecycle summaries
  (`entry_type: "summary"`) must be appended exclusively to `executions.jsonl` under advisory file locking
  (`LedgerLock`).
- **Ledger-Only Conflict Resolution (No Tests Required)**: When resolving merge conflicts between a flow branch and
  `origin/main` where only files under `holon-knowledge/ledger/` conflict, do NOT run the test suite. Keep main's ledger
  file exactly as on main, in main's order, and append only the branch's own rows (ordered by `created_at` among
  themselves); never move or re-sort a row already on main. Ensure all lines are valid JSON, commit, and push.
- **Mandatory Target-Branch Conflict Resolution**: Prior to posting an approved consensus review to GitHub or running
  Stage 5 calibration, agents and orchestrators MUST check `gh pr view <pr> --json mergeable,mergeStateStatus`. If
  `mergeable == "CONFLICTING"` or `mergeStateStatus == "DIRTY"`, the agent must immediately merge `origin/main` into the
  PR branch, resolve the conflicts (ledgers: main's rows unchanged, the branch's own rows appended), and push to
  `origin`. Never leave merge conflicts for the human maintainer.

### 11. Waiting on GitHub PR Status: `gh event listen` (Zero Polling)

`gh event listen` (GitHub events API, preview) **works on this account** (verified 2026-12-11 on
`Holon-Agentic-Coder/local-llm-eval`): it subscribes push-style to a PR and blocks until a matching event arrives —
never sleep or poll for CI/PR status when this applies.

```bash
gh event listen --resource <pr-url> \
  --event com.github.pull_request.check_suite.status.changed.v1 \
  --follow --timeout 10m
```

- Event types: `review.submitted`, `state.changed`, `head.changed`, `merge_conflict`, `check_suite.status.changed` (each
  `.v1` suffix). Use `check_suite.status.changed` to await CI.
- Events are thin: `data.api_url` / `data.conclusion` point at the change; re-read full state (`gh pr checks`,
  `gh pr view`) after each event. Events may be delivered more than once — reading state after each event keeps repeats
  harmless.
- Events before the listener starts are not replayed: read current state once first, then listen.
- Without `--timeout` it blocks indefinitely (interactive use); inside an agent turn always pass a bounded `--timeout`
  (exit code 8 = timed out). `--count N` / `--follow` control how many events before exit.
- Subscriptions expire after 24 hours; events during a disconnect are lost (the command reconnects). GitHub.com only,
  not GHES.
- To block until a verdict, use `wait_for.py ci` or `wait_for.py merged` ([watcher README](watcher/README.md)); they
  listen in this way and poll only when GitHub refuses the listener. Never `gh pr checks --watch` by hand: it asks on a
  timer.
- **Merge queue (disabled since 2026-12-14, see
  [pr-merging.md](pr-merging.md#merge-queue-disabled-maintainer-2026-12-14); only relevant if re-enabled)**:
  `gh pr view --json` and REST do **not** expose queue state — a queued PR still reports `state: OPEN`,
  `mergedAt: null`, no auto-merge, and agents have wrongly concluded "the merge didn't happen" (2026-12-11, PRs
  #64/#65). Check the queue with GraphQL instead:

  ```bash
  gh api graphql -f query='query { repository(owner: "<owner>", name: "<repo>") {
    pullRequest(number: <n>) { state mergedAt isInMergeQueue isMergeQueueEnabled } } }'
  ```

  `isInMergeQueue: true` means the maintainer queued it and it will land on its own — report it as queued, never as
  unmerged.
