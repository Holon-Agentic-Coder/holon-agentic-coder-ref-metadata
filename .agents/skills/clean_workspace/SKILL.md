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

4. **Safe Worktree Teardown Sequence**: Git forbids deleting a local branch that is currently checked out in an active
   worktree. The teardown sequence is:
   1. Inspect worktree cleanliness: `git -C <worktree_dir> status -sb` (ensure no uncommitted or untracked changes).
   2. Unmount worktree: `git -C <repo_main_worktree> worktree remove <worktree_dir>`.
   3. Check physical directory on filesystem: if lingering untracked files (e.g. `.idea/`, `.vscode/`, `.venv/`,
      `__pycache__/`) prevented directory deletion, inspect contents and remove via `rm -rf <worktree_dir>`.
   4. Delete local branch: `git -C <repo_main_worktree> branch -D <branch_name>`.
   5. Prune administrative metadata: `git -C <repo_main_worktree> worktree prune`.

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

### Phase 1: Discover Repositories & Synchronize Remote Tracking Refs

Synchronize tracking refs with `origin` across all repositories to ensure `origin/main` and remote tracking refs are
fresh:

```bash
# 1. Metadata root
git fetch origin --prune

# 2. holon-agentic-coder
if [ -d "apps/holon-agentic-coder/main" ]; then
  git -C apps/holon-agentic-coder/main fetch origin --prune
fi

# 3. holon-coherence
if [ -d "apps/holon-coherence/main" ]; then
  git -C apps/holon-coherence/main fetch origin --prune
fi
```

---

### Phase 2: Detect & Delete Merged Remote Branches on GitHub

Inspect remote branches in `holon-agentic-coder` and `holon-coherence`:

#### 1. Standard Feature & Task Branches

Identify branches whose PR is in state `MERGED` or `CLOSED`:

```bash
repo="apps/holon-coherence/main"  # or apps/holon-agentic-coder/main
gh_repo="Holon-Agentic-Coder/holon-coherence"

# List remote branches excluding HEAD and main
git -C "$repo" branch -r | sed 's/^[ *]*origin\///' | grep -vE '^(HEAD|main)$' | while read -r branch; do
  # Check PR status
  pr_state=$(gh pr list --repo "$gh_repo" --head "$branch" --state all --json state --jq '.[0].state' 2>/dev/null)
  if [ "$pr_state" = "MERGED" ] || [ "$pr_state" = "CLOSED" ]; then
    echo "Deleting merged/closed remote branch: $branch"
    git -C "$repo" push origin --delete "$branch"
  fi
done
```

#### 2. Holon Flow Provenance Trees (`I-.../**`)

Group flow branches by intent prefix and delete obsolete hierarchies:

```bash
repo="apps/holon-coherence/main"
gh_repo="Holon-Agentic-Coder/holon-coherence"

# Extract unique root intent identifiers
intent_prefixes=$(git -C "$repo" branch -r --list 'origin/I-*' | sed 's/^[ *]*origin\///' | sed -E 's/^(I-[0-9]+-[^\/]+).*/\1/' | sort -u)

for intent in $intent_prefixes; do
  # Check if any PR under this intent was merged or closed
  is_merged=$(gh pr list --repo "$gh_repo" --state all --search "$intent in:head" --json state --jq '.[] | select(.state == "MERGED" or .state == "CLOSED") | .state' 2>/dev/null | head -n 1)
  if [ -n "$is_merged" ]; then
    echo "Intent $intent is $is_merged. Pruning remote hierarchy..."
    branches_to_delete=$(git -C "$repo" branch -r --list "origin/$intent*" | sed 's/^[ *]*origin\///')
    if [ -n "$branches_to_delete" ]; then
      echo "$branches_to_delete" | xargs git -C "$repo" push origin --delete
    fi
  fi
done

git -C "$repo" fetch origin --prune
```

---

### Phase 3: Audit & Safely Remove Merged Git Worktrees

For each repository, inspect registered worktrees:

```bash
repo="apps/holon-coherence"  # bare repo directory
main_worktree="apps/holon-coherence/main"

git --git-dir="$repo/.git" worktree list
```

For every feature or task worktree (excluding `main`):

0. **Live-Runner & Parked-Checkpoint Guard**:
   - Verify no live runner holds `<repo>/.git/holon-flow-run-<slug>.lock` (`fcntl.flock(LOCK_SH | LOCK_NB)`) and no
     `ps -A -o args=` process names the worktree path or slug (`flow-<slug>`, `run_holon_flow.py`, `holon flow`). Never
     delete a live runner's worktree even if its PR is `MERGED`.
   - Check `<worktree_path>/.holon/flow/checkpoint-*.json`. If a checkpoint exists and is not completed
     (`current_stage != "completed"`, `"calibrate"` not in `completed_stages`, or `admission.status == "blocked"` /
     `admission.state == "blocked"`), and its PR is not `MERGED`/`CLOSED`, **never delete** the worktree — even if
     `git log origin/main..HEAD` is empty on `flow-<slug>`.
   - Prefer `uv run python .agents/skills/clean_workspace/scripts/clean_workspace.py --git-only`, which enforces both
     guards automatically.
1. **Safety Check**: Verify clean status:
   ```bash
   git -C "$worktree_path" status -sb
   ```
   If uncommitted changes exist, stop and report to user.
2. **Unmount Worktree**:
   ```bash
   git -C "$main_worktree" worktree remove "$worktree_path"
   ```
3. **Physical Directory Check**:
   ```bash
   if [ -d "$worktree_path" ]; then
     echo "Removing lingering directory $worktree_path..."
     rm -rf "$worktree_path"
   fi
   ```
4. **Delete Local Branch**:
   ```bash
   git -C "$main_worktree" branch -D "$branch_name"
   ```
5. **Prune Administrative Files**:
   ```bash
   git -C "$main_worktree" worktree prune
   ```

---

### Phase 3b: Delete Stale Plans & Stale Worktrees (maintainer, 2026-11-23)

Phase 3 removes only worktrees whose branch is merged. Unmerged leftovers are cleaned up as well, by the same rules the
`post-pr-merge` skill applies after every merge
([Step 4b and 4c](../post_pr_merge/SKILL.md#4b-delete-stale-plans-maintainer-2026-11-23)):

- **Stale plan**: a flow worktree on an intent or plan branch (`I-.../_` or `I-.../P-.../_`, no execution branch cut),
  with no open pull request, no live `holon-flow-run-<slug>.lock` `flock` or `ps` process, no parked
  `.holon/flow/checkpoint-*.json` (`admission.status == "blocked"` / `admission.state == "blocked"`) waiting to resume,
  and a base that `origin/main` has moved past.
- **Stale worktree**: any other flow worktree (superseded earlier attempt, interrupted execution branch of a paused
  issue, detached leftover) with no open pull request, no live `holon-flow-run-<slug>.lock` `flock` and no live process
  (`holon flow`, `run_holon_flow.py`, role container or usage-limit waiter naming its slug), no parked
  `admission.status == "blocked"` checkpoint waiting to resume, a base that `origin/main` has moved past, and nothing
  touching it for at least two hours (newest of its last commit and its `.holon/flow/checkpoint-*.json` mtime), or whose
  linked GitHub Issue is `CLOSED` with all PRs merged/closed.

For each one:

1. **Back up first.** If it has commits on no remote branch, or uncommitted changes, save them before deleting:
   `git -C apps/<repo> bundle create <harness>/todo/stale-worktree-backups/<slug>-<date>.bundle <its I-*-<slug>/ branches>`,
   and copy uncommitted files beside it. Delete nothing until the bundle verifies.
2. Remove the worktree (`--force` after the backup), delete its `I-*-<slug>/` and `flow-<slug>` branches locally and on
   origin.
3. If the linked GitHub Issue is still `OPEN`, return its Project #2 card (`PVT_kwDOD5xIM84Bvutc`) to `Status = Ready`
   (clearing `Host` and `Lease Until`) and post a one-line dated comment naming the backup so the issue restarts from
   current `main` with a fresh `-vN` intent. Keep its `todo/intent-*.json` while the issue remains `OPEN`; prune it once
   `CLOSED`.

Never delete a worktree with an open PR or a live process, never a branch that is the head or base of an open PR (check
`gh pr list --state open --json headRefName,baseRefName`), and never the `main` worktree. Report what was deleted, what
was backed up and what was kept.

### Phase 4: Registry-vs-Disk Diff & Orphan Directory Purge

Derive the complete directory truth by diffing the filesystem against `git worktree list`:

```bash
for repo_dir in apps/holon-agentic-coder apps/holon-coherence; do
  [ -d "$repo_dir/.git" ] || continue

  find "$PWD/$repo_dir" -mindepth 1 -maxdepth 1 -type d -not -name '.git' | sort > /tmp/on_disk.txt
  git --git-dir="$repo_dir/.git" worktree list --porcelain | sed -n 's/^worktree //p' | grep -Fxv "$PWD/$repo_dir" | sort > /tmp/registered.txt

  # Find on disk, but NOT registered
  orphans=$(comm -23 /tmp/on_disk.txt /tmp/registered.txt)
  for d in $orphans; do
    echo "Found orphan candidate: $d"
    # Pre-check: must have no live holon-flow-run-*.lock / ps runner, no active/parked checkpoint, no .git, and be detached
    if [ -n "$(find "$d/.holon/flow" -maxdepth 1 -name 'checkpoint-*.json' 2>/dev/null)" ]; then
      echo "⚠️ WARNING: Directory $d contains flow checkpoints; verify completion before touching. Preserving."
    elif [ ! -e "$d/.git" ] && git -C "$d" status 2>&1 | grep -q "must be run in a work tree"; then
      echo "Verified detached orphan directory. Residual contents:"
      ls -la "$d"
      rm -rf "$d"
      echo "Removed orphan directory: $d"
    else
      echo "⚠️ WARNING: Directory $d is not an orphan or contains a git repository. Preserving."
    fi
  done
done
```

---

### Phase 5: Clean Local Stale & Tracking Branches

In each repository's primary worktree:

1. **Delete Gone Tracking Branches**:
   ```bash
   git -C <repo_main_worktree> branch -vv | grep ': gone]' | awk '{print $1}' | xargs -r git -C <repo_main_worktree> branch -D
   ```
2. **Delete Local Flow Hierarchy Branches (`I-.../**`)**: Never run a blanket
   `branch --list 'I-*' | xargs -r ... branch -D` — that destroys parked and live flow branches. Group local `I-*`
   branches by root intent prefix (`I-<timestamp>-<slug>`), spare any prefix whose slug has a live
   `holon-flow-run-<slug>.lock` / `ps` runner or an active/parked `.holon/flow/checkpoint-*.json`, and delete only
   prefixes whose PR is verified `MERGED` or `CLOSED`:
   ```bash
   for intent_prefix in $(git -C <repo_main_worktree> for-each-ref --format='%(refname:short)' 'refs/heads/I-*' \
     | sed -E 's/^(I-[0-9]+-[^\/]+).*/\1/' | sort -u); do
     slug="${intent_prefix#I-*-}"
     if uv run python -c '
   import fcntl, glob, json, os, sys
   from pathlib import Path
   bare, slug, prefix = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
   for lp in bare.glob(f"holon-flow-run-*{slug}*.lock"):
       fd = os.open(lp, os.O_RDONLY)
       try:
           fcntl.flock(fd, fcntl.LOCK_SH | fcntl.LOCK_NB)
           fcntl.flock(fd, fcntl.LOCK_UN)
       except OSError:
           sys.exit(0)
       finally:
           os.close(fd)
   for cp in glob.glob(f"{bare.parent}/flow-*/.holon/flow/checkpoint-*.json"):
       data = json.loads(Path(cp).read_text())
       done = data.get("current_stage") == "completed" or "calibrate" in (data.get("completed_stages") or [])
       adm = data.get("admission") or (data.get("context") or {}).get("admission") or {}
       blocked = adm.get("status") == "blocked" or adm.get("state") == "blocked"
       if (not done or blocked) and (slug in cp or prefix in Path(cp).read_text()):
           sys.exit(0)
   sys.exit(1)
   ' "<repo_bare_dir>" "$slug" "$intent_prefix" \
       || ps -A -o args= | grep -v grep | grep -E "run_holon_flow\.py|holon flow" | grep -q "$slug"; then
       continue
     fi
     pr_state=$(gh pr list --repo <owner>/<repo> --state all --search "$intent_prefix in:head" \
       --json state --jq '[.[] | select(.state == "MERGED" or .state == "CLOSED")][0].state // empty')
     if [ "$pr_state" = "MERGED" ] || [ "$pr_state" = "CLOSED" ]; then
       git -C <repo_main_worktree> for-each-ref --format='%(refname:short)' "refs/heads/$intent_prefix/*" "refs/heads/$intent_prefix" \
         | xargs -r -n1 git -C <repo_main_worktree> branch -D
     fi
   done
   ```
3. **Delete Merged Feature Branches**:
   ```bash
   git -C <repo_main_worktree> branch --merged origin/main | grep -vE '^\*|main$' | xargs -r git -C <repo_main_worktree> branch -D
   ```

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

Executes the full 9-phase cleanup with safety confirmations:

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
