---
name: clean-branches
description:
  Audits, prunes, and safely deletes stale and merged Pull Requests, local Git branches, remote tracking refs, and
  detached worktrees, cleans up completed Holon flow intent hierarchy branches (I-.../_, P-.../_, E-.../calibrated), and
  detects orphaned or superfluous leftover directories that no git worktree command will report, across all managed
  repositories in the Holon ecosystem (holon-agentic-coder, holon-coherence, and holon-agentic-coder-ref-metadata).
  Activate this skill whenever the user asks to remove stale or merged branches, clean up completed PR branches, prune
  deleted remote refs, clean worktrees, or find leftover, stray, or superfluous directories in the workspace.
---

# Clean Branches & Worktrees Skill (`clean-branches`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill automates the identification and safe deletion of stale, merged, and orphaned branches, worktrees, and Pull
Requests across all active projects within the Holon Agentic Coder workspace.

> [!NOTE] For comprehensive end-to-end workspace cleanup including intermediate `.subagent/` review artifacts, temporary
> files in the `todo/` directory, and automated script execution, refer to the
> [`clean-workspace`](../clean_workspace/SKILL.md) skill.

---

## 📐 Architecture & Operational Principles

1. **Multi-Repository Scope**: The Holon workspace manages several repositories with checkout worktrees:
   - **`holon-agentic-coder`**: Fractal intent evolution engine (worktree: `apps/holon-agentic-coder/main`, bare repo:
     `apps/holon-agentic-coder/.git`).
   - **`holon-coherence`**: Optimization proxy gateway & wire telemetry (worktree: `apps/holon-coherence/main`, bare
     repo: `apps/holon-coherence/.git`).
   - **`holon-agentic-coder-ref-metadata`**: Control plane, metadata store, and orchestration harness (repository root).

2. **Strict Base Branch Protection**: The primary trunk branch (`main` / `master`) across all repositories is **strictly
   protected** and must **never** be deleted or force-reset:
   - `origin/main`
   - Local `main`

3. **Multi-Layer Merge & Stale Verification**: A branch is considered eligible for deletion if:
   - **PR Merged on GitHub**: The branch has an associated Pull Request in state `MERGED` verified via `gh pr view` or
     `gh pr list`.
   - **Git Merged into Base**: The branch is fully merged into `origin/main` (`git branch --merged origin/main` or
     `git branch -r --merged origin/main`). Note that squash-merged PR branches do not share commit ancestry with
     `origin/main`; always check merged PRs via `gh pr list --state merged` to identify merged branches.
   - **Remote Pruned**: The remote tracking ref on `origin` was already deleted (prunable via `git fetch --prune`).

4. **Open Cards, Live Flows and Backups**: nothing of an open card is deleted, nothing in a target repository is deleted
   while one of its flows lives, and nothing is deleted whose backup failed.

5. **Remote Deletion Protocol**: a remote branch goes only when its pull request is `MERGED` or `CLOSED` or its card is
   closed, by the ways of Steps 1 and 2.

6. **Filesystem Is the Source of Truth for Directories**: `git worktree list` enumerates only _registered_ worktrees. It
   is blind in both directions: it cannot see a leftover directory whose registration was already pruned, and it still
   reports a registration whose directory was deleted by hand. Directory hygiene therefore requires an explicit
   **registry-vs-disk diff**, cross-checked against the bare repository's `.git/worktrees/` administrative metadata —
   three independent sources of truth. A cleanup that only calls `git worktree list` can announce a clean workspace
   while stale directories are still sitting on disk. The script of Step 1 does this comparison.

7. **No Unlinkable Directory May Be Deleted Blindly**: An orphaned directory is outside Git's reach, so `git status`
   cannot report whether it holds unsaved work. Its safety must be established by direct inspection — residual contents,
   absence of any `.git` gitfile, a detached-worktree probe, and the merged/closed state of the matching branch — never
   assumed from the directory name. If any residual file looks like authored work rather than a regenerable artefact,
   stop and surface it to the user instead of deleting it.

8. **Holon Flow Intent Hierarchy & Provenance Tree Cleanup**: Changes driven by the Holon flow create multi-stage
   provenance branches on `origin`:
   - Intent: `I-<timestamp>-<slug>/_`
   - Plan: `I-<timestamp>-<slug>/P-<timestamp>-<agent>-<model>/_`
   - Execution: `I-<timestamp>-<slug>/P-.../E-<timestamp>-<agent>-<model>/_`
   - Calibration: `I-<timestamp>-<slug>/P-.../E-.../calibrated` Only one branch in this hierarchy (typically the
     execution or calibrated branch) is submitted as a GitHub Pull Request. The intermediate intent and plan branches,
     as well as sibling execution/calibration branches, do **not** have their own GitHub PRs. When the flow PR is merged
     on GitHub (frequently via squash-merge) or closed, standard Git ancestry checks
     (`git branch -r --merged origin/main`) fail to detect these unlinked parent and sibling branches as merged, and
     querying `gh pr list --head <branch>` for `I-.../_` returns empty. Therefore, agents must group flow branches by
     their root intent identifier (`I-<timestamp>-<slug>`), determine if ANY branch under that intent was merged or
     closed, and prune the entire tree of related remote and local branches. The script of Step 1 does this.

---

## 🛠️ Step-by-Step Execution Guide

When executing this skill, follow these sequential phases across all managed repositories:

### Step 1: Target Repositories

One command does the worktrees, local branches, origin branches and leftover directories of `holon-agentic-coder` and
`holon-coherence`. **Never write a script of your own for it, and never type the git commands by hand**
([why](../post_pr_merge/SKILL.md#step-4-clean-up-pr-worktree--branches)):

```bash
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only --dry-run
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only
```

- **Exit 3 and `CLEANUP DEFERRED`**: a flow of that repository is live or its registry entry cannot be read. Nothing
  more is deleted there and the command is noted in `todo/flow-baseline/cleanup-pending.md`. Report it and stop; never
  work around it.
- **`BACKUP FAILED` or `FETCH FAILED`**: what it names was kept, because its bundle, a copy or the fetch before it
  failed. The exit code stays 0, so read the output, report the cause and run it again.
- **Kept with a reason**: an open card or one whose state cannot be read, an open pull request, a live process or held
  run lock, a parked checkpoint, uncommitted files, or neither a card nor a pull request. Report it; do not delete it.

Branches without a worktree are deleted on origin by the same command, and locally by naming their merged pull request:
`uv run python .agents/scripts/post_merge_prune.py --repo apps/<repo> --pr <N> --no-sweep`.

---

### Step 2: The Harness Repository Only

This part is for the worktrees and branches of `holon-agentic-coder-ref-metadata` only; no flow uses its git
configuration and no script covers it. For each worktree and branch other than `main` and the root checkout:

1. Keep it when its card is open, its pull request is open, or `ps -A -o args=` names it.
2. Back it up when `git log origin/main..<branch>` lists commits and the pull request is not merged:
   `git bundle create todo/stale-worktree-backups/<name>.bundle <branch>`, then `git bundle verify` on that file.
   Without a verified bundle nothing is deleted. Stop on uncommitted files (`git -C <worktree> status -sb`) and report
   them.
3. Delete it:

   ```bash
   git worktree remove <harness_worktree>
   git branch -D <harness_branch>
   git push origin --delete <harness_branch>
   git worktree prune
   ```

---

### Step 3: Sync & Fast-Forward Base Branches

Ensure the baseline `main` worktree in each repository is fast-forwarded to `origin/main`:

```bash
# Metadata repo root (only when it is on main; sync_main.py refuses any other branch)
uv run python .agents/scripts/sync_main.py .

# apps/holon-agentic-coder
uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main

# apps/holon-coherence
uv run python .agents/scripts/sync_main.py apps/holon-coherence/main
```

Never `git pull` here: concurrent fetches in the same worktree rewrite its `FETCH_HEAD` between the pull's fetch and its
merge ("Cannot fast-forward to multiple branches"). `sync_main.py` fetches `main` into `origin/main` without writing
`FETCH_HEAD` (retrying on ref-lock contention), then runs `git merge --ff-only origin/main`; by hand that is
`git fetch --no-write-fetch-head origin +refs/heads/main:refs/remotes/origin/main` followed by
`git merge --ff-only origin/main`.

---

### Step 4: Verify Repository Hygiene & Report Summary

Run a final verification across all repositories:

```bash
git status
git branch -a
```

Run the `--git-only --dry-run` command of Step 1 once more: what it still lists as orphaned directory or unmounted
worktree is left over and belongs in the report. A report derived only from `git worktree list` is not sufficient
evidence.

Format a concise summary report for the user detailing:

- **Repositories Audited**: All repositories scanned.
- **Worktrees & Directories Removed**: Any temporary worktrees unmounted and physical directories deleted on disk.
- **Orphaned / Superfluous Directories Removed**: Directories present on disk without a worktree registration, what
  remained inside them (e.g. `.idea/`, `*.iml`, caches), and the evidence relied on to prove no unpushed work was
  destroyed.
- **Dangling Worktree Registrations**: Registry entries and `.git/worktrees/<name>` metadata cleared by
  `git worktree prune`, or "None".
- **Remote Branches Deleted**: Remote branches pruned or deleted on GitHub.
- **Local Branches Deleted**: Local stale tracking branches removed.
- **⚠️ Unremovable Directories / Attention Required**: Explicitly itemize any directories that could not be deleted,
  including their path, ownership, and error reason (or state "None" if all directories were cleanly deleted). Also list
  any directory deliberately **kept** because it contained authored work, with its contents.
- **Current Active State**: Table showing clean `main` branches and worktrees.
