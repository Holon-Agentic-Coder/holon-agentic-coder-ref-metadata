---
# holon-agentic-coder-ref-metadata-0839
title:
  "Command guard refuses to run scripts with a main worktree as cwd or project; a read-only measurement leaves no trace
  (CF-0163)"
status: completed
type: task
priority: high
tags:
  - harness
  - guard
created_at: 2026-12-08T12:44:14Z
updated_at: 2026-12-08T23:21:34Z
---

## Notes

Found by the 2026-12-08T12:40:36Z fifth-merge self-improvement audit
(`docs/ecosystem-audit-report-2026-12-08T12-40-36Z.md`).

### Evidence

- `CF-0163` (`2026-12-08T12:39:51Z`): the post-merge subagent for HAC `#683 #684 #685 #688` ran
  `scripts/check_shallow_wrappers.py` from inside `apps/holon-agentic-coder/main` to get a wrapper count.
  `check_main_worktrees.py` exited `0`, because a read-only run changes nothing it can see.
- It repeats `CF-0153` (`2026-12-07T21:02:01Z`, the same script through `uv --project apps/holon-agentic-coder/main`)
  and `CF-0120`. The rule was already in the standing git-safety preamble ("Never check out, edit, build or measure in a
  `main` worktree") and the brief carried that preamble, so the rule text did not hold.
- `0568`, `0731` and `0753` (all completed) detect a main worktree that has changed. None of them can detect a
  measurement that leaves the tree as it was. `0566` and `0578` (open) cover git commands, not where a script runs.

### Proposed change

1. Extend the command guard (the hook that already checks git commands, and its REPL-shell counterpart from `0578`) to
   refuse a command when its working directory, a leading `cd`, a `git -C`, a `uv --project` or a script path argument
   resolves inside `apps/*/main`, unless the command is on a short allowlist: `git fetch`, `git pull --ff-only`,
   `git worktree`, `git log`, `git show`, `git status`, `git rev-parse`, and the install skills' own commands.
2. In `.agents/skills/post_pr_merge/SKILL.md`, say where a figure for a bean note comes from: the flow's own execution
   or calibration record, or the audit snapshot; never a fresh run in a `main` worktree.

### Expected gain and cost

- Gain: the third recorded repeat of this breach becomes impossible instead of forbidden; no further ledger rows on it.
- Cost: one guard rule with tests; a false refusal is possible for a new legitimate command and is fixed by adding it to
  the allowlist.

## Acceptance

- [x] A command that runs `python`, `uv run`, `pytest`, `make` or a repository script with `apps/*/main` as its working
      directory, `--project` or script path is refused before it runs, with a message that names a throwaway detached
      worktree as the place to measure.
- [x] The allowlisted git commands and the `post-pr-merge` fast-forward still pass.
- [x] `.agents/skills/post_pr_merge/SKILL.md` names the sources a bean-note figure may come from.
- [x] `uv run pytest` covers the refusals and the allowlist; the check has its entry in `.agents/invariants.yml`.

## Resolution

Delivered in the harness (no target repository change):

- `.agents/scripts/git_guard.py`: the Bash `PreToolUse` hook now also refuses `python*`, `uv`/`uvx` (`run`, `sync` and
  any subcommand but `tool`, `cache`, `self`, `python`), `pytest`, `make`, a shell script and a directly executed script
  when the working directory (hook cwd, a leading `cd`/`pushd`), a `uv --project`/`--directory`/`--script`, a
  `make -C`/`-f`, a `pytest` path or the script path resolves inside `apps/<repo>/main`. It looks through `env`,
  `timeout`, assignments, `bash -c`, `eval`, pipes and command substitution. The refusal names a throwaway detached
  worktree (`git -C apps/<repo>/main worktree add --detach ../measure-<name> origin/main`).
- Still allowed: every git command the guard allowed before (`fetch`, `pull --ff-only`, `merge --ff-only`, `worktree`,
  `log`, `show`, `status`, `rev-parse`), harness scripts that take a main worktree as an argument (`sync_main.py`,
  `check_main_worktrees.py`, `pr_readiness.py --target-dir`, `run_holon_flow.py --target-worktree`), the install skills'
  `uv tool install --editable apps/<repo>/main...`, and read-only tools (`cat`, `ls`, `rg`, `wc`).
- `.agents/skills/post_pr_merge/SKILL.md` Step 3 names the sources of a bean-note figure; `.agents/rules.md` rule 4 no
  longer tells agents to `cd` into a main worktree to run Python.
- `.agents/invariants.yml`: entry `no-script-runs-in-main-worktrees`, `partial` with open bean `0578`, because the hook
  is registered for the Bash tool only and the REPL shell is not covered until `0578` lands.
- Tests: `tests/test_git_guard.py` adds 43 refused forms, 51 allowed forms, the cwd cases, the hook exit code, and a
  test that runs every `bash` block line of the post-merge skill through the guard.
- Known limit: a `cd` inside a subshell `( ... )` is treated as lasting for the rest of the command line (as the git
  rules already did), so a runner after `(cd apps/<repo>/main && git log)` on the same line is refused; put it in a
  separate command. `xargs` and `find -exec` are not looked through.
