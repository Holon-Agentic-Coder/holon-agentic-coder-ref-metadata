---
name: clean-workspace
description:
  Audits, prunes, and safely deletes stale and merged Pull Requests, local Git branches, remote tracking refs,
  detached/merged worktrees, orphaned and superfluous local directories, stale PR review artifacts in local .subagent/,
  and temporary scratch files in todo/, across all managed repositories in the Holon ecosystem (holon-agentic-coder,
  holon-coherence, and holon-agentic-coder-ref-metadata). Activate this skill whenever the user asks to clean up the
  workspace, prune stale or merged branches/worktrees, remove leftover directories, purge .subagent review files, or
  tidy the todo directory.
---

# Clean Workspace Skill (`clean-workspace`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier: lowest.** This skill is mechanical, so run it in a dedicated subagent on the lowest-tier model,
> found by probing the harness as described in [`.agents/model-tiers.md`](../../model-tiers.md). Do not hard-code a
> model name here.

This skill provides an end-to-end, multi-repository hygiene workflow for auditing, pruning, and safely removing obsolete
branches, merged worktrees, orphaned filesystem directories, intermediate subagent review artifacts, and transient
scratchpad files across the Holon Agentic Coder ecosystem.

---

## 📐 Architecture & Operational Principles

1. **Multi-Repository Ecosystem Scope**: The Holon workspace orchestrates multiple repositories linked via bare clones
   and worktrees:
   - **`holon-agentic-coder`**: Fractal intent evolution engine (bare repo: `apps/holon-agentic-coder/.git`, primary
     worktree: `apps/holon-agentic-coder/main`).
   - **`holon-coherence`**: Optimization proxy gateway & wire telemetry (bare repo: `apps/holon-coherence/.git`, primary
     worktree: `apps/holon-coherence/main`).
   - **`holon-agentic-coder-ref-metadata`**: Control plane, metadata store, and orchestration harness (repository root).
   - Any per-agent feature, task, or verification worktrees nested under `apps/<repo>/<branch-dir>`.

2. **Strict Base Branch & Worktree Protection**: The primary trunk branch (`main`) across all repositories is **strictly
   protected** and must **never** be deleted, force-reset, or modified by cleanup operations:
   - `origin/main` / `origin/HEAD`
   - Local `main` branch
   - Primary `main` worktree directories (`apps/holon-agentic-coder/main`, `apps/holon-coherence/main`, repository root)

3. **Multi-Layer Merge Verification**: A branch or worktree is eligible for deletion only when verified through multiple
   independent layers:
   - **GitHub Pull Request Merged**: Associated Pull Request is in state `MERGED` (verified via `gh pr view` or
     `gh pr list`).
   - **Direct Commit Ancestry**: The branch commits are fully reachable from `origin/main` (`git log origin/main..HEAD`
     is empty). Note that GitHub squash-merges create a new commit SHA on `main`, breaking ancestry checks;
     squash-merged branches must be verified using `gh pr list --state merged --json headRefName`.
   - **Closed / Abandoned PR or Closed GitHub Issue**: The branch is associated with a `CLOSED` PR with no active work,
     or its linked GitHub Issue (`gh issue view <N> --repo <owner>/<repo> --json state`) is `CLOSED` with all necessary
     code integrated (no open PR or live/parked flow remaining).
   - **Remote Ref Gone**: Tracking ref deleted upstream on `origin` (`[gone]` in `git branch -vv`).
   - **Post-merge trigger (holon-agentic-coder-ref-metadata#148)**: when this skill runs as a recorded post-merge step,
     the merge confirmation is a `pr_merged` event in `.subagent/events.jsonl` or exit 0 of
     `uv run python .agents/scripts/wait_for.py merged <owner/repo> <N>`, never a hand-written polling loop. That
     confirmation replaces waiting for the human to say the merge is done; it relaxes none of the protections here (kept
     audit branches stay, unmerged work is saved as patches first, `apps/*/main` is never touched). See
     [`.agents/watcher/README.md`](../../watcher/README.md).

4. **Open Cards, Live Flows and Backups**: nothing of an open card is deleted, nothing in a target repository is deleted
   while one of its flows lives, and nothing is deleted whose backup failed. Phases 1 to 5 are done by the script, which
   keeps these rules itself.

5. **Filesystem Is the Source of Truth for Directories**: `git worktree list` only reports registered worktrees. It
   cannot detect leftover directories whose registrations were already pruned, nor can it prevent directory litter.
   Directory hygiene requires an explicit **registry-vs-disk diff**:
   - Compare all physical directories on disk (`find apps/<repo> -mindepth 1 -maxdepth 1 -type d -not -name '.git'`)
     against `git worktree list --porcelain`.
   - Verify any unregistered directory is truly detached (`git -C <dir> status` fails), has no `.git` file/dir, contains
     only regenerable artifacts (IDE files, caches, virtual environments), and corresponds to a merged branch before
     deleting.

6. **Holon Flow Intent Hierarchy Pruning (`I-.../**`)**: Holon flow runs create multi-level provenance trees on
   `origin`:
   - Intent branch: `I-<timestamp>-<slug>/_`
   - Plan branch: `I-.../P-<timestamp>-<agent>-<model>/_`
   - Execution branch: `I-.../P-.../E-<timestamp>-<agent>-<model>/_`
   - Calibration branch: `I-.../P-.../E-.../calibrated` Intermediate intent and plan branches never have their own PRs.
     When the flow PR (execution or calibrated branch) is merged into `main`, query by intent prefix
     (`I-<timestamp>-<slug>`) and batch delete all related parent and sibling branches from `origin` in a single
     operation.

7. **Local `.subagent/` Review Artifact Hygiene & Active PR Protection**: The multi-agent PR review ensemble
   (`pr-review-loop`, `pr-reviewer`, `pr-review-resolver`) stores intermediate review iterations, candidate diffs,
   reviewer votes, and state files under `.subagent/`. Per `.agents/engineering-rules.md` (token conservation) and PR
   review loop state persistence invariants:
   - **STRICT PRESERVATION INVARIANT**:
     - `.subagent/.gitkeep`: Must **NEVER** be deleted.
     - **Active PR Files**: Any review artifacts belonging to open PRs (or unresolved loops) must **NEVER** be deleted.
     - **Harness-wide files**: `coordination.json` and `events.jsonl` are never removed.
     - **Recent, live and foreign files**: anything modified within `--todo-recent-hours` (default 24), referenced by a
       live or parked flow, checkpoint or held run lock, held with `--keep-pr <repo>#<N>` / `--keep-slug <slug>`, or
       named `local-llm-eval_*` (a separate project) stays.
   - **PRUNABLE ARTIFACTS** (maintainer, 2026-12-05; holon-agentic-coder-ref-metadata#262):
     - Every `<repo>_pr<N>_*` artifact (state, coordination, loop history, posted review, consensus and resolver
       iterations, diffs) once PR `<N>` is verified `MERGED` or `CLOSED`.
     - `flow_<slug>_state.json` once the PR its `pr_url` names is `MERGED` or `CLOSED` and the flow is not parked.
     - Stray one-off files (install logs, `ci_iter*.log`, `flow_*.log`, PR body drafts, patches) older than the
       `--retention-days` window; they are deleted, not archived.

8. **`todo/` Scratchpad Tidy & Strict Preservation Invariant**: The `todo/` directory is a local, git-ignored scratchpad
   for transient notes, flow intents, and agent drafts.
   - **STRICT INVARIANT — PRESERVED FILES**:
     - `todo/.gitkeep`: Must **NEVER** be deleted.
     - User-authored design specs, notes, or persistent scratchpads explicitly marked as retained (including audit
       snapshots and baselines).
     - Any intent, log or scratch file of an open GitHub Issue or a live/parked flow: named by an active/parked
       checkpoint, matching the slug of a held `holon-flow-run-<slug>.lock` or a `ps` runner, sharing the issue ID of an
       open GitHub Issue or live flow's intent (for example `todo/intent-coverage-<id>.json`), or modified within
       `--todo-recent-hours` (default 24).
   - **PRUNABLE TRANSIENT FILES**:
     - Temporary flow intent files (e.g., `todo/intent-<id>-*.json`) whose linked GitHub Issue is `CLOSED` and whose
       execution PR is `MERGED` (or `CLOSED` with no active/parked flow).
     - Temporary debug dumps, one-off test scripts, or ephemeral terminal captures.

---

## 🛠️ Step-by-Step Execution Guide

Follow these sequential phases when executing workspace cleanup:

### Phases 1 to 5: Fetch, Origin Branches, Worktrees, Stale Plans, Leftover Directories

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

The harness repository has its own short procedure:
[clean-branches, Step 2](../clean_branches/SKILL.md#step-2-the-harness-repository-only).

---

### Phase 6: Sync & Fast-Forward Base Branches

Fast-forward the `main` worktree in each repository to `origin/main`:

```bash
# Metadata repo root (only when it is on main; sync_main.py refuses any other branch)
uv run python .agents/scripts/sync_main.py .

# apps/holon-agentic-coder
if [ -d "apps/holon-agentic-coder/main" ]; then
  uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main
fi

# apps/holon-coherence
if [ -d "apps/holon-coherence/main" ]; then
  uv run python .agents/scripts/sync_main.py apps/holon-coherence/main
fi
```

Never `git pull` here: concurrent fetches in the same worktree rewrite its `FETCH_HEAD` between the pull's fetch and its
merge ("Cannot fast-forward to multiple branches"). `sync_main.py` fetches `main` into `origin/main` without writing
`FETCH_HEAD` (retrying on ref-lock contention), then runs `git merge --ff-only origin/main`; by hand that is
`git fetch --no-write-fetch-head origin +refs/heads/main:refs/remotes/origin/main` followed by
`git merge --ff-only origin/main`.

---

### Phase 7: Clean or Archive Stale `.subagent/` Review Files

Clean up or archive the review artifacts and flow state files of merged/closed PRs while strictly preserving open PRs,
live or parked flows and recently modified files:

```bash
# Relocate the artifacts of closed/merged PRs into .subagent/<repo>_pr<N>_archive/
# and prune archived intermediate bundles older than 30 days:
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --subagent-only --archive --retention-days 30

# Or delete them immediately:
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --subagent-only
```

> [!CAUTION] **Strict Preservation Rule**: Never run blanket deletion commands (such as `rm -rf .subagent/*` or
> `find .subagent -type f -delete`). Open PR review loops, live or parked flow state files and `coordination.json` /
> `events.jsonl` must remain intact.

---

### Phase 8: Clean Transient Scratch Files in `todo/`

Clean completed one-off scratch files while strictly preserving tracking documents and any `todo/` intent, log or
scratch file of an `OPEN` GitHub Issue or active/parked checkpoint, held run lock or live runner (by slug, issue id,
checkpoint reference or command line), plus anything modified within `--todo-recent-hours` (default 24). Only prune
`todo/intent-<id>-*.json` once the linked GitHub Issue is `CLOSED` (or its PR is `MERGED` and no further slices remain).
A full or `--git-only` run also prunes stale `<repo>/.git/holon-flow-run-*.lock` files, but only when a non-blocking
exclusive `flock` succeeds and no `ps` runner names the slug. Prefer the automated guard:

```bash
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --todo-only
```

Or if inspecting manually, never delete `todo/intent-*.json` when a matching
`apps/*/flow-<slug>/.holon/flow/checkpoint-*.json` or live `holon-flow-run-<slug>.lock` / `ps` runner exists:

```bash
if [ -d "todo" ]; then
  # 1. Delete only ephemeral debug logs or scrap files (e.g. *.tmp, *.log) and verified-completed intent JSONs
  uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --todo-only

  # 2. VERIFY PRESERVATION of persistent files
  [ -f "todo/.gitkeep" ] || touch "todo/.gitkeep"
  echo "Active files remaining in todo/:"
  ls -la todo/
fi
```

> [!CAUTION] **Strict Preservation Rule**: `todo/.gitkeep` and active `todo/intent-*.json` files for `OPEN` GitHub
> Issues must **NEVER** be deleted by any cleanup command. If `rm -rf todo/*` is ever considered, **STOP**. Always
> target specific transient file patterns (`intent-*.json`, `*.tmp`, `*.log`) only after confirming the linked GitHub
> Issue is `CLOSED` / merged.

---

### Phase 9: Verification & Summary Reporting

Verify workspace cleanliness across all targets:

```bash
# 1. Git status check
git status
git -C apps/holon-agentic-coder/main status
git -C apps/holon-coherence/main status

# 2. Worktree lists
git worktree list
git --git-dir=apps/holon-agentic-coder/.git worktree list
git --git-dir=apps/holon-coherence/.git worktree list

# 3. Final disk vs registry diff
for repo in apps/holon-agentic-coder apps/holon-coherence; do
  find "$PWD/$repo" -mindepth 1 -maxdepth 1 -type d -not -name '.git' | sort > /tmp/on_disk.txt
  git --git-dir="$repo/.git" worktree list --porcelain | sed -n 's/^worktree //p' | grep -Fxv "$PWD/$repo" | sort > /tmp/registered.txt
  echo "== $repo orphans =="
  comm -23 /tmp/on_disk.txt /tmp/registered.txt
done
```

Present a formatted Markdown report to the user summarizing:

- **Repositories Audited**: Scanned paths.
- **Worktrees Unmounted & Removed**: Closed/merged worktrees.
- **Remote Branches Pruned**: Remote tracking branches deleted on GitHub.
- **Local Branches Cleaned**: Deleted local branches.
- **Orphaned Directories Purged**: Residual filesystem folders deleted.
- **`.subagent/` Artifacts Purged**: Count and location of purged review files.
- **`todo/` Files Cleaned & Preserved**: Transient files removed vs persistent docs preserved.
- **Current Active State**: Table showing clean `main` branches.

---

## 🤖 Automated Script Execution

This skill includes an automated utility script at `.agents/skills/clean_workspace/scripts/clean_workspace.py`.

### Dry-Run Audit (Default / Safe Mode)

Inspects everything on disk, remotes, worktrees, `.subagent/`, and `todo/` without making changes:

```bash
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --dry-run
```

### Active Cleanup Mode

Executes the full cleanup; exits 3 when the git part of a repository was postponed because a flow is live:

```bash
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py
```

### Specific Target Cleanup

Clean only specific areas:

```bash
# Clean only .subagent review artifacts and todo scratch files
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --subagent-only --todo-only

# Clean only git branches and worktrees
uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only
```
