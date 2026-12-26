---
name: pr-review-resolver
description:
  Analyses an existing Pull Request review to determine whether each comment is accurate, justified by the actual code
  diff, and actionable. Fetches the PR diff and existing review comments using the `gh` CLI, evaluates each comment for
  correctness and relevance, and applies the code changes suggested by all valid comments to the current branch and
  commits them. Activate this skill whenever the user asks to audit, validate, or sanity-check the comments left on a
  Pull Request review.
---

# Pull Request Review Resolver Skill

This skill critically evaluates an existing PR review against the actual code diff. It checks whether each review
comment is technically correct, grounded in the diff, proportionate in severity, and accompanied by actionable
recommendations. For every comment that passes the evaluation, it **applies the suggested code changes** to the current
branch and commits them.

## 🛠️ Step-by-Step Execution Guide

Follow these steps when tasked with resolving a Pull Request review:

### Step 1: Verify GitHub CLI Authentication

Ensure the host shell is logged into GitHub by running:

```bash
gh auth status
```

_If authentication fails, instruct the user to run `gh auth login` in their terminal before proceeding._

### Step 2: Fetch the PR Diff and Existing Review Comments

Fetch all the material needed to perform the evaluation:

```bash
# Fetch the title and description
gh pr view <pr_url_or_number> --json title,body

# Fetch the raw code diff
gh pr diff <pr_url_or_number>

# Fetch all existing review comments (reviews with body text)
gh pr view <pr_url_or_number> --json reviews --jq '.reviews[] | select(.body != "") | {author: .author.login, state: .state, body: .body, submittedAt: .submittedAt}'
```

### Step 3: Evaluate Each Comment

For each comment found in the existing reviews, internally evaluate it through the following lenses:

#### 3a. Diff Grounding

Is the comment anchored to a real change in the diff? Verify that the file, line range, or code pattern cited by the
comment actually exists in the diff. Comments referencing code **not present** in the diff are **invalid**.

#### 3b. Technical Accuracy

Is the technical claim correct? Evaluate whether the described problem is genuinely caused by the code as written.
Technically incorrect claims are **invalid**.

#### 3c. Actionability

Does the comment include a concrete recommendation or proposed code change? Vague comments with no clear action are
**invalid**.

#### 3d. Relevance

Is this comment in scope for the PR? Comments flagging pre-existing issues unrelated to the current changeset are **out
of scope** — do not apply them.

#### 3e. User Rejections (Ledger Check)

Has the user explicitly rejected this recommendation? Read `.subagent/<repo>_pr<N>_coordination.json` and, when the
legacy `.subagent/coordination.json` is also on disk, read it too and **union** both ledgers' `rejected_suggestions` —
during the namespacing transition a ruling may have been appended to either copy, so reading only one silently reopens
findings the other closed. If the review comment's request or topic matches one of the rejected suggestions, it is
**invalid** — do not apply it. Findings this pass disproves as inaccurate, out of scope, or contrary to a
higher-priority rule are appended to that same namespaced ledger under `rejected_suggestions` (with `finding`,
`evidence` and `ruling`) so later review passes stop re-raising them; that write-back, not a human prompt, is what
converges a stalled loop.

### Step 4: Apply Changes from Valid Comments & Findings

For every comment or review finding that passes all checks (grounded, accurate, actionable, in scope, and NOT rejected
by the user in the ledger), apply the suggested code change directly to the working tree (located in the repository root
or the target repository worktree under `apps/holon-agentic-coder` or `apps/holon-coherence`):

- Evaluate and apply valid recommendations across **Critical (🔴), Important (🟡), and Nit / Optional (🟢)** findings
  found in the review report or PR comments.
- **Strict Requirement**: All Critical (🔴) and Important (🟡) issues MUST be resolved. **Every Nit / Optional (🟢)
  finding MUST also be actioned**: applied when valid and actionable, otherwise explicitly `rejected` with a one-line
  reason (not diff-grounded, inaccurate, out of scope, or conflicting with a higher-severity finding). Never leave a Nit
  without a disposition.
- Record a disposition table (`id | severity | applied/rejected | reason`) in the resolver report; rejected Nits are
  passed to the next review pass as already adjudicated.
- An overall `APPROVED` verdict permits **only `rejected`-with-reason Nits** to remain.
- Use the proposed code diff or recommendation from the comment/finding as the specification for the change.
- Make the minimal edit required — do not refactor or touch code outside the scope of the comment.
- If a comment's suggestion conflicts with another valid comment's suggestion on the same lines, apply them together and
  resolve the conflict sensibly.
- Skip any comment that failed one or more checks — do not apply changes from unverified, inaccurate, or rejected
  feedback.

> [!IMPORTANT] All Critical (🔴) and Important (🟡) issues must be resolved before a PR can be approved, and every Nit /
> Optional (🟢) finding must be `applied` or `rejected` with a recorded reason. Only adjudicated-rejected Nits may
> remain on approval.

### Step 4a: Verify Fast-First

Run the cheapest checks first, and do not start a slower step while a faster one is failing:

1. **Static checks (seconds):** the repository's lint task (for example `uv run task lint`), `npx prettier --check` on
   the markdown files you changed (using the target repository's configuration), and YAML lint (for example
   `make lint-yaml`) if a workflow or YAML file changed.
2. **Affected subset (seconds to a minute):** run only the tests the change can affect, before any full-suite run.
   Derive the subset from the diff: every changed or added test file, plus every test file that imports or references a
   changed source module. For example, list the changed paths with `git diff --name-only <base>...HEAD`, then grep the
   test directory for each changed module's import name. Run them together from the repository root, for example
   `uv run pytest <subset> -q`. Fix any failure here before going on.
3. **Full suite:** CI on the pull request runs it (maintainer, 2026-12-26: "targeted tests should be the default"). Run
   the repository's full test task locally (for example `uv run task test`) only when the pull request has no CI.

Fix every failure before moving on to the next step. A Prettier or lint failure found after a full suite run wastes that
run, and so does one found by CI after the push.

### Step 5: Commit the Applied Changes

Once all valid changes have been applied, stage and commit them to the current branch:

```bash
git status --porcelain   # confirm only the paths you edited are listed
git add <path/you/edited> <another/path/you/edited>
git commit -m "fix: apply validated PR review suggestions from <pr_url_or_number>

Changes applied:
- <bullet list of applied comment titles>

Skipped (invalid/out of scope):
- <bullet list of skipped comment titles>

Action-Origin: pr_review
Review-Severity: <critical|important|nit>
Review-Iteration: <n>
Review-Finding-Ids: <comma-separated ids>"
```

> [!WARNING] **Never `git add -A` or `git add .`.** Stage the explicit paths this pass edited, immediately after
> re-running `git status --porcelain`. A parallel agent session or the human maintainer can hold unrelated in-flight
> edits in the same worktree, and a blanket add commits them under your message -- the hazard
> holon-agentic-coder-ref-metadata#133 records as the reason `pr-review-loop` runs Phase A0.5 before every pass.

Do **not** push to the remote unless the user explicitly instructs you to do so (or when operating within an automated
`pr-review-loop` iteration).

> [!CAUTION] **Agents MUST NEVER merge a Pull Request that targets `main`.** Resolving review findings only updates the
> branch for review. Do NOT run `gh pr merge`, do NOT add the PR to the merge queue, and do NOT enable auto-merge.
> Merging is strictly reserved for the human maintainer.

### Step 6: Write the Resolution Report

Save the adjudication (verified findings, applied edits, skipped items with reasons, gate output) to
`.subagent/<repo>_pr<N>_resolver_iter_<iteration>_{short_git_commit}.md`, where `<repo>` is the repository name (for
example `holon-agentic-coder`) and `<N>` is the bare PR number. Every other scratch file this pass creates follows the
same prefix — `.subagent/<repo>_pr<N>_<purpose>_iter_<iteration>_{short_git_commit}.<ext>` — because `.subagent/` is
shared across sessions and pull requests in one checkout, and unscoped names collide. Close the report with the
machine-readable trailer block defined in step 3.4 of the `pr-reviewer` skill, and write the report incrementally so an
aborted or timed-out final message cannot lose the adjudication.

Write that file under the **harness** `.subagent/` — the `holon-agentic-coder-ref-metadata` checkout, not the
target-repository worktree's — because the worktree is renamed mid-loop or deleted once the PR merges, and this report
is what a successor needs afterwards. Then update the per-PR resume file `.subagent/<repo>_pr<N>_state.json` (Principle
10 of [`pr-review-loop`](../pr_review_loop/SKILL.md#10-every-pass-leaves-a-file-the-next-agent-can-read-cold)) with this
pass's entry: report path, `status`, verdict, finding counts, and in `done` / `remaining` exactly which findings were
applied and which were skipped with the reason. A resolver pass that commits and pushes but leaves no state update
behind forces the next iteration to re-adjudicate every finding from scratch.
