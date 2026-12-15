---
name: pr-reviewer
description:
  Automates Pull Request reviews using a multi-agent ensemble consensus model. It fetches the PR description and diff
  using the `gh` CLI, executes 3 independent subagent reviews, synthesizes a consolidated consensus report, and posts
  the compiled feedback to the PR. Activate this skill whenever the user provides a Pull Request URL or number and asks
  for a review.
---

# Pull Request Reviewer Skill

This skill allows any coding agent to automatically review a Pull Request using the `gh` CLI, a multi-role review
prompt, and an **Ensemble Consensus Model (3 Independent Reviewer Subagents)** to eliminate non-deterministic flakiness
and maximize detection of genuine code issues.

## 🛠️ Step-by-Step Execution Guide

Follow these steps when tasked with reviewing a Pull Request:

### Step 1: Verify GitHub CLI Authentication

Ensure the host shell is logged into GitHub by running:

```bash
gh auth status
```

_If authentication fails, instruct the user to run `gh auth login` in their terminal before proceeding._

### Step 2: Fetch Pull Request Metadata & Code Diff

Fetch the PR description and diff using the following commands:

```bash
# Fetch the title and description
gh pr view <pr_url_or_number> --json title,body

# Fetch the raw code diff
gh pr diff <pr_url_or_number>
```

> [!IMPORTANT] **Every artifact this skill writes is namespaced by repository and pull request.** `.subagent/` is shared
> by every session and PR worked in the same checkout, so any unscoped name collides. Use
> `.subagent/<repo>_pr<N>_<purpose>_iter_<iteration>_{short_git_commit}.<ext>` for per-pass files and
> `.subagent/<repo>_pr<N>_<purpose>.<ext>` for per-PR singletons, where `<repo>` is the repository name (for example
> `holon-agentic-coder-ref-metadata`) and `<N>` is the bare PR number: `holon-agentic-coder-ref-metadata_pr47_diff.txt`,
> `holon-agentic-coder-ref-metadata_pr47_meta.json`, `holon-agentic-coder-ref-metadata_pr47_review_body.md`. Write
> nowhere else -- not `scratch/`, not the repository root, not an unscoped name. Legacy unscoped files may be read for
> continuity but are never written to.
>
> [!IMPORTANT] **`<artifacts_dir>` is the `.subagent/` of the `holon-agentic-coder-ref-metadata` harness checkout** --
> the repository holding `.agents/` and this copy of the skill -- never the `.subagent/` of the target-repository
> worktree the PR branch sits in. A worktree is disposable (it gets renamed, and deleted once the PR merges); the
> harness outlives every run, so it is the only place a successor will think to look. Record the absolute path as
> `artifacts_dir` in `<repo>_pr<N>_state.json`.

### Step 2a: Determine the Review Scope (Full vs Increment-Scoped Mode)

Under `pr-review-loop`, the scope is set by [principle 12](../pr_review_loop/SKILL.md#12-convergence-rules)
(holon-agentic-coder#1001):

- **Full mode** (no `voted_head` in `<repo>_pr<N>_state.json`, or a standalone review): review the whole PR.
- **Increment-Scoped Mode** (a `voted_head` exists, the head of the last complete 3-reviewer ensemble): each reviewer
  receives `git diff <voted_head>..HEAD` and the files it touches, in addition to the full PR diff.
  - **Critical and Important** defects are reported **anywhere** in the PR.
  - **Nits** and **mutation testing** are confined to lines the increment changed. Before mutating, read
    `mutation_sweeps` in `_state.json`: an area already swept is mutated only where the increment changed it, and a
    first sweep of a new area is recorded there (area, iteration, head, mutants, survivors).
  - A Nit or surviving mutant a reviewer still notices on unchanged code is listed under a separate
    `Out of increment (deferral candidates)` heading, does not count toward the `NIT` trailer total, and is handed to
    the resolver to record as `rejected: deferred: unchanged code -> <issue ref>`. Items already in `deferred_findings`
    of `<repo>_pr<N>_coordination.json` are not re-raised.
  - State the scope (`full` or `increment <voted_head>..<head>`) at the top of every report.

### Step 3: Run Multi-Agent Ensemble Review (3 Independent Passes)

To eliminate single-pass LLM variance, flakiness, and missed edge cases, execute **3 independent review passes** (via
subagents or isolated subagent contexts):

> [!IMPORTANT] **Dispatch order depends on the runtime; independence never does.** Classify the parent's model runtime
> per [coordination.md section 4](../../coordination.md#4-dispatch-concurrency-local-vs-hosted-runtimes): on a
> **hosted** runtime the three passes are spawned concurrently; on a **local** runtime (`vmlx`, `ollama`, `lmstudio`,
> `mlx`, `localhost` model endpoint, or `$PI_PROVIDER` pointing at one) they are dispatched **strictly one at a time**,
> each pass completing before the next launches, because all three children share one local inference backend and
> concurrent children contend for it. Serial dispatch changes the launch schedule only: still three separate child
> contexts, still three separate briefs and reports, still three independent votes, still no reviewer seeing another
> reviewer's output. One child asked to play all three reviewers is not an ensemble and cannot yield a 3/3 verdict.

1. **Spawn 3 Independent Reviewer Subagents**:
   - Prior to spawning, read `.subagent/<repo>_pr<N>_coordination.json` and, when the legacy
     `.subagent/coordination.json` is also on disk, read it too and **union** the two ledgers' user-rejected
     recommendations and custom constraints. The union is mandatory while the transition is in flight: a resolver pass
     may have appended its rulings to either copy, so reading only one silently reopens findings the other closed.
   - Spawn subagents (`Reviewer Subagent 1`, `Reviewer Subagent 2`, `Reviewer Subagent 3`) using your coding agent's
     native subagent delegation mechanism -- **concurrently on a hosted runtime, one-at-a-time on a local runtime** (see
     the note above and
     [coordination.md section 4](../../coordination.md#4-dispatch-concurrency-local-vs-hosted-runtimes)). The concrete
     spawn mechanism depends on the orchestrating runtime; use the matching recipe from
     [subagents.md Dispatch Recipes](../../subagents.md#dispatch-recipes-per-runtime):
     - **In Antigravity (AGY)**: Call `invoke_subagent` with 3 entries, using `TypeName: "self"` (or
       `TypeName: "research"` for read-only review), `Model: "inherit"`, and distinct roles (`Reviewer Subagent 1`, `2`,
       `3`).
     - **In Claude Code**: One Task per reviewer with a write-capable `subagent_type` and the distinct roles as agent
       names.
     - **In Codex, pi, or any CLI-only agent**: Spawn 3 isolated child sessions as one-shot print-mode processes per the
       [pi child sessions recipe](../../subagents.md#pi-child-sessions-and-other-cli-only-agents)
       (`timeout <budget_s> pi -p --model <model> --provider <provider> --session-dir <session_dir> "<brief>" </dev/null`),
       serially on a local runtime.
   - Each reviewer subagent receives the PR Title, Description, Code Diff, and system prompt from
     `.agents/prompts/pr_review_prompt.md`, along with any user-rejected recommendations or constraints retrieved from
     the ledger.
   - Each reviewer subagent operates in an isolated context without visibility into the other reviewers' outputs.
   - **Subagent Fault Tolerance & Timeout Strategy**: If a subagent fails or times out (e.g. due to rate limits or API
     error), attempt 1 retry by spawning a fresh subagent instance in an isolated context. If a subagent fails after
     retry, record its status as `FAILED` in the voting breakdown; the overall PR review cannot receive an `APPROVED`
     verdict since strict 3/3 unanimous approval is required.

2. **Per-Reviewer Multi-Role Evaluation**: Each subagent evaluates the PR through activated specialist roles and
   categorizes findings using standard severity levels:
   - 🔴 **CRITICAL / BLOCKER**
   - 🟡 **IMPORTANT / IMPROVEMENT**
   - 🟢 **NIT / OPTIONAL**
   - ✅ **APPROVED / PASS**

> [!IMPORTANT] Ensure positive findings, praise, and explicit confirmations of well-designed changes are categorized as
> **`✅ APPROVED / PASS`** (or **`✅ APPROVED`**), not `🟢 NIT`.

### Step 3.1: Ensemble Consensus Synthesis & Deduplication

Once all 3 reviewer subagents complete their evaluations, synthesize a single **Consolidated Review Report**:

1. **Deduplicate & Union Findings**:
   - Merge duplicate findings flagged by multiple reviewers into single, clear review items, prepending multi-reviewer
     attribution tags to the finding title (e.g. `[Flagged by Reviewer 1 & 3]`).
   - Union all unique findings across all severity levels (🔴 **CRITICAL / BLOCKER**, 🟡 **IMPORTANT / IMPROVEMENT**, 🟢
     **NIT / OPTIONAL**, and ✅ **APPROVED / PASS**) from all 3 passes.
2. **Consolidated Dynamic Role Matrix**:
   - Aggregate role activations across all 3 review passes to form a single master Dynamic Role Activation Matrix. The
     full matrix stays in the on-disk consensus report; the posted comment carries the activated roles only, as one row
     and one short line each (step 3a of `pr_review_prompt.md`).

### Step 3.2: Consensus Verdict & Deferred CI Verification

> [!NOTE] **Ensemble Rule**: A PR can receive an overall **`APPROVED`** verdict **ONLY IF ALL THREE (3/3) independent
> review passes** return zero Critical (🔴) or Important (🟡) issues AND all GitHub Actions CI checks pass cleanly.

> [!NOTE] **Nits under `pr-review-loop`**: every finding (Critical, Important and Nit) carries a stable finding id so
> the resolver can record a per-finding disposition. When invoked by `pr-review-loop`, Nits are **actioned, not waved
> through**: the loop will not post an approval while an open actionable Nit remains. Nits the resolver previously
> `rejected` with a reason are passed in as already adjudicated -- do not re-raise them unless the diff changed under
> them. Under Increment-Scoped Mode (Step 2a), a Nit on code the increment did not change does not block approval; it is
> recorded as a deferral candidate, and the resolver still records its disposition.

1. **If ANY Reviewer Subagent identified Critical (🔴) or Important (🟡) issues, OR if any subagent failed/timed out
   (`FAILED` / `TIMEOUT` status)**:
   - **DO NOT** execute `gh pr checks`. Skip checking build status.
   - Set the overall ensemble review verdict to **`CHANGES_REQUESTED`**.

2. **If ALL THREE (3/3) Reviewer Subagents found NO Critical (🔴) or Important (🟡) issues (Ready to Approve)**:
   - Fetch the status of automated CI build and test checks for the target PR:
     ```bash
     gh pr checks <pr_url_or_number>
     ```
   - **If ALL CI checks pass cleanly**:
     - If non-blocking Nits or suggestions (`🟢 NIT / OPTIONAL`) were identified and advisory feedback is requested
       without formal approval, set the overall ensemble review verdict to **`COMMENT`**.
     - Otherwise, set the overall ensemble review verdict to **`APPROVED`**.
   - **If any CI check has failed or broken**:
     1. Fetch the failure logs using `gh run view <run_id> --log-failed`.
     2. Flag the CI build failure as a **🔴 CRITICAL / BLOCKER** finding in the review body.
     3. Set the review verdict to **`CHANGES_REQUESTED`**. The PR CANNOT receive an `APPROVED` verdict until all CI
        checks pass cleanly.

### Step 3.3: Append the Ensemble Review Breakdown Footer

The footer's shape is defined once, in step 3a of
[`pr_review_prompt.md`](../../prompts/pr_review_prompt.md#-step-3a-consensus-comment-the-only-body-posted-to-github).
Append it and fill in three values:

- `<subagent-id-N>`: the reviewer pass's subagent conversation or instance id (`subagent-1`, `conv-abc-123`).
- `<agent-name>`: the agent running the ensemble, from `HOLON_ROLE` or `AGENT_NAME` when set, otherwise your own
  identity.
- `<llm-model>`: the model used for the passes, from `MODEL_NAME` when set, otherwise the model you are running as.

### Step 3.4: Append the Machine-Readable Trailer Block

Every report written to `.subagent/` -- dry-run review, ensemble reviewer pass, consensus review, and resolution report
alike -- MUST carry the `<repo>_pr<N>_` prefix (see Step 2) and close with the trailer block as its last lines:

```text
VERDICT: <APPROVED | CHANGES_REQUESTED | COMMENT>
CI: <PASS | FAIL | SKIPPED | PENDING>
REPORT: <path to this report>
CRITICAL: <int>
IMPORTANT: <int>
NIT: <int>
FINDINGS: <int>
```

- `CRITICAL`, `IMPORTANT` and `NIT` are the totals recorded in the report body; `FINDINGS` is their sum. A pass's short
  final reply may instead carry the semicolon-separated ids of its open findings, which is what a resolver actions by
  name - but only the file's block is machine-parsed as the completeness signal, so never put ids there.
- The block is the file's last lines, after the Step 3.3 footer, and belongs to the on-disk report only; a body posted
  to GitHub carries no trailers.
- Write it into the stub before the prose and rewrite it after each appended finding, so it survives an aborted turn.
- It is the completeness signal the loop depends on: `pr-review-loop` principle 9 lets a pass review only
  `git diff <prior-head>..HEAD` when the prior report closes with this footer, and treats a report without it as a stub
  that must be completed by a full-file review.

### Step 4: Post the Review Back to GitHub (Real Mode vs Dry-Run Mode)

Check if **Dry-Run Mode** is enabled (e.g. via `--dry-run` parameter or loop instruction):

- **If Dry-Run Mode is ON**:
  - **DO NOT** execute `gh pr review`.
  - Skip posting comments to GitHub to prevent PR discussion thread clutter during intermediate loop iterations.
  - Output the structured review findings and verdict strictly to local context/logs for the resolver subagent.
  - **A dry run still keeps its files.** Write the report above and update the per-PR resume file
    `.subagent/<repo>_pr<N>_state.json` (Principle 10 of
    [`pr-review-loop`](../pr_review_loop/SKILL.md#10-every-pass-leaves-a-file-the-next-agent-can-read-cold)) exactly as
    a real pass does: report path, `status`, verdict, finding counts, `done`, `remaining`, `next_action`. The only thing
    dry-run mode suppresses is the GitHub write -- a dry run that leaves nothing durable behind is re-run from zero by
    whoever picks the work up next.

- **If Real Mode is ON (Default / Final Pass)**:
  - **Strict Single-Posting Invariant**: **The consensus review report MUST be posted strictly once to GitHub** using
    exclusively `gh pr review` (`--approve`, `--request-changes`, or `--comment`). **NEVER run `gh pr comment`** to post
    or dual-post the review body.
  - **Post the canonical consensus comment** - step 3a of
    [`pr_review_prompt.md`](../../prompts/pr_review_prompt.md#-step-3a-consensus-comment-the-only-body-posted-to-github)
    - whole, even for a clean `APPROVED` with zero findings. A summary paragraph, a verdict-and-counts one-liner, or the
      footer alone is **not** a valid posted review. Build the body from the ensemble reviewer reports, never from
      trailer counts, and expand a synthesiser output that came back condensed. Never post the machine-readable trailer
      block. The activation matrix and the per-finding detail stay in the on-disk reviewer reports, which is what the
      resolver actions; the comment itself carries the compact role table.
  - Write your review output to a temporary file (`.subagent/<repo>_pr<N>_review_body.md`) to prevent shell character
    escaping issues.
  - Submit the review to GitHub **strictly once** using the single `gh pr review` command matching your overall ensemble
    verdict:
    - **APPROVED**:
      ```bash
      gh pr review <pr_url_or_number> --approve -F .subagent/<repo>_pr<N>_review_body.md
      ```
    - **CHANGES REQUESTED**:
      ```bash
      gh pr review <pr_url_or_number> --request-changes -F .subagent/<repo>_pr<N>_review_body.md
      ```
    - **COMMENT**:
      ```bash
      gh pr review <pr_url_or_number> --comment -F .subagent/<repo>_pr<N>_review_body.md
      ```

- **Keep the receipt after posting.** Copy the submitted text verbatim to `.subagent/<repo>_pr<N>_posted_review.md`, and
  record in `.subagent/<repo>_pr<N>_state.json` under `posted_review`: the review `url`, `submitted_at`, the kind GitHub
  actually accepted -- which may be `COMMENT` after the own-PR fallback -- and the head SHA the review was written
  against. **Do not delete `_review_body.md`.**
- Update `.subagent/<repo>_pr<N>_state.json` with this pass's entry (report path, `status: "COMPLETE"`, verdict, finding
  counts, `done`, `remaining`, `next_action`) whether or not the post succeeded.

_Note (HTTP 422 Self-Review Fallback): GitHub disallows users from approving or requesting changes on their own PRs. If
`gh pr review --approve` or `--request-changes` fails with HTTP 422 (`Can not approve your own pull request` because the
PR author is the authenticated user), fall back **once** to
`gh pr review <pr_url_or_number> --comment -F .subagent/<repo>_pr<N>_review_body.md`. Do **NOT** call `gh pr comment` in
addition to (or instead of) `gh pr review`._

> [!CAUTION] **Agents MUST NEVER merge a Pull Request that targets `main`.** Submitting the review completes the review
> process. Do NOT run `gh pr merge`, do NOT add the PR to the merge queue, and do NOT enable auto-merge. PR merging is
> strictly reserved for the human maintainer.

### Step 5: Keep the Artifacts (Nothing Is Deleted)

- Never delete `<repo>_pr<N>_review_body.md`: it is the only local record of what was submitted. Its absence on PR #61
  forced a later session to reconstruct a verdict from the GitHub thread, which cannot say what head that review was
  written against (holon-agentic-coder#940).
- Keep the verbatim submitted text in `<repo>_pr<N>_posted_review.md` with its GitHub receipt (`url`, `submitted_at`,
  the kind GitHub actually accepted, head SHA), mirrored in `<repo>_pr<N>_state.json`.
- If the directory genuinely must be tidied, **move** this repo+PR's completed intermediates into
  `.subagent/<repo>_pr<N>_archive/`. Never `rm`, never a wildcard that could reach another PR's work, and never another
  repository's files.
