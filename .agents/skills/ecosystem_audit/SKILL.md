---
name: ecosystem-audit
description: >-
  Audits software architecture, coding standards, modularity, test determinism, security/blast radius, self-improvement
  efficacy, and agent-loop economics across any Holon-managed repository (including Holon itself) using a 12-aspect
  rubric targeting 9.5+ / 10 (advisory until latched). Activate whenever the user or another skill asks for an ecosystem
  audit, architecture/code-quality audit, or 12-aspect scorecard across target repositories.
---

# Ecosystem Audit Skill (`ecosystem-audit`)

> Clock-read UTC timestamps only: take every time you write from `uv run python .agents/scripts/stamp.py now` (or
> `date -u +%Y-%m-%dT%H:%M:%SZ`), never typed or copied; see [.agents/rules.md](../../rules.md).

> [!NOTE] **Model tier:** The measurement script (`scripts/ecosystem_audit.py`) and the renderer
> (`scripts/ecosystem_audit_render.py`) are mechanical and run on any tier. **LLM synthesis is opt-in:** routine
> session-start and fifth-merge audits use only those two scripts (0 LLM calls for scoring, report, deltas, threshold
> findings and issue filing); qualitative scoring and regression synthesis run on the session model or one tier below
> ([model-tiers.md](../../model-tiers.md)) only when the user or the main orchestrator explicitly requests an open-ended
> architectural review, named by the `--llm-synthesis` flag of the renderer or by an explicit instruction. Do not
> hard-code a model name here.

Provides a **dynamic, read-only, 12-aspect audit** for any repository using Holon (including Holon itself). Measures
static AST architecture/code metrics, supply-chain and guardrail integrity, knowledge/ledger health, and agent-loop
economics inside **throwaway detached worktrees**, supporting baseline latching before enforcing thresholds.

---

## Core Invariants & Rules

1. **The Score Is Primary; Measurement Accuracy Is Key; Everything Else Is Ancillary**:
   - The **12-aspect `/10` scorecard** (`## Deterministic 12-Aspect Scorecard` — per-aspect scores, 12-aspect mean, and
     deltas vs the prior report) is the primary output of every audit. Every audit report and response MUST lead with
     it.
   - **Accuracy of measurement is key**: invest rigor in ensuring the signals feeding each score are faithful,
     reproducible, non-stale, and free of silent omissions or synthetic proxies. Whenever a measurement is unavailable
     or broken, report `NOT_MEASURED` explicitly rather than guessing or masking the score.
   - **Everything else is ancillary**: raw counts such as lines of code (LOC), file counts, auxiliary inventory tables,
     and detailed signal dumps exist only as supporting evidence to diagnose and verify the score — never as a
     substitute for the score itself.
2. **Dynamic Target Scope**:
   - Never assume or hard-code specific repository names. Pass `--repo <path>` (repeatable) for any target repository,
     or let `--root` auto-discover every repository under `apps/*` (bare worktree layouts and standard clones alike).
   - The harness repository is an extra target in every self-improvement audit: pass `--repo <harness root> --ref HEAD`
     (its `.agents/scripts/`, `.agents/skills/*/scripts/` and `tests/` are scored on the same 12 aspects, as a third
     report column).
3. **Throwaway Detached Worktree Isolation**:
   - Never check out, edit, build, or measure inside any `main` worktree. Resolve the repository's common git directory
     and commit SHA cleanly, check out a temporary detached worktree in `/tmp` via `temporary_worktree`, run all
     measurements there, and remove + prune it in `finally`.
4. **Advisory `9.5+` Target — Latch First (No Hard Gate Yet)**:
   - Every aspect targets **`9.5+ / 10`**, reported as advisory distance-to-target and qualitative remediation gaps.
   - **Do NOT fail builds or return non-zero simply because a score or metric is below `9.5`.** Latch current reality
     with `--write-baseline <snapshot.json>` first, track deltas with `--baseline <snapshot.json>`, and only enforce
     non-regression (`--fail-on-regression`) explicitly once latched.
5. **Zero Fabricated Metrics (`NOT_MEASURED`)**:
   - Every unavailable or uninstrumented metric (such as held-out Pass@1 evals or `tokens_median` when ledgers contain
     `tokens: null`) MUST be reported explicitly as `NOT_MEASURED` with a brief reason.
6. **Strictly Read-Only on Target Repositories**:
   - Never modify target repository code, branches, or ledgers; outputs go only to stdout, `--out`, `--out-dir`,
     `--write-baseline`, or caller-managed reports and GitHub Issues.
7. **Timestamped Reports for Time-Series Plotting**:
   - Write each audit report to a new immutable UTC-timestamped filename
     `ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` (and matching `.json` snapshot) using `--out-dir` rather than
     overwriting prior reports, so scores and metrics can be plotted over time. One run writes both files under one
     timestamp: `--out-dir docs --snapshot-dir todo`.

---

## The 12-Aspect Rubric (Target: `9.5+ / 10`, Advisory)

|  #  | Aspect                                                      | Quantitative Signals (`ecosystem_audit.py`)                                                                                                                                                                                                                                                                                                                                                          | `9.5+` Bar & Qualitative Review Focus                                                                                                    |
| :-: | :---------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   | `import_cycle_count`, `hub_modules` fan-in, `unimported_module_count`                                                                                                                                                                                                                                                                                                                                | 0 cycles; crisp DAG boundaries; low hub contention; no dead unimported modules left behind                                               |
|  2  | **Modularity, Cohesion & File Sizing**                      | `files_over_200`, `files_over_350`, `files_over_400`, `budgets` (`over_budget`, `orphaned`, `stale`), `shallow_wrappers`                                                                                                                                                                                                                                                                             | Single-responsibility modules within `<= 350L`; 0 stale/orphaned overrides; no shallow wrapper bloat                                     |
|  3  | **Complexity & Control Flow**                               | `max_cc`, `top_complexity` hotspots, `max_nesting`, `noqa_comments`                                                                                                                                                                                                                                                                                                                                  | Low peak CC (`<= 15`), shallow nesting (`<= 4`), early returns, zero complexity `# noqa` escapes                                         |
|  4  | **Clean Code & Idiomatic Python**                           | `return_typed_pct`, `static_typecheckers_configured` (`mypy`/`pyright`), `direct_env_reads`, `sys_exit_calls`                                                                                                                                                                                                                                                                                        | Near-100% return typing with active `mypy`/`pyright` CI gate; typed settings over raw `os.environ`; zero DRY drift                       |
|  5  | **Intention-Revealing & Self-Doc Code**                     | `docstrings_total`, `why_comments`, `other_prose_comments`                                                                                                                                                                                                                                                                                                                                           | Self-explaining identifiers; 0 docstrings/prose comments; `# why:` only where intent cannot be shown in code                             |
|  6  | **Extensibility & Plug-in Seams**                           | Qualitative review of Protocols, registries, CLI/config dispatch                                                                                                                                                                                                                                                                                                                                     | Dynamic discovery, Protocol abstractions, shared registries over hardcoded switch/table duplication                                      |
|  7  | **Testability, Verification & Determinism**                 | `test_functions`, `tests` LOC, `files_over_900`, `unittest_imports`, `flake_rate` (per job & overall), `patch_to_verdict_seconds_median`                                                                                                                                                                                                                                                             | 100% `pytest`, modular `< 1,000L` test files, behavior assertions, deterministic & fast patch-to-verdict loop                            |
|  8  | **Error Handling, Resilience & Failure Modes**              | `bare_except`, `broad_except`, `silent_except_pass`, `unlogged_broad_except` (`except Exception` handler with no raise, log call or use of the bound exception; same rule as hac `test_broad_except_visibility.py`). Score: 10 - 0.5 per bare, silent-pass or unlogged broad handler, floor 0; `broad_except` is unscored (changed 2026-12-23; former value in `aspect_8_legacy_broad_except_score`) | 0 bare catches, 0 silent `pass` & 0 unlogged broad handlers; fail-closed boundaries; idempotent crash/restart resume & transient retries |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** | `unpinned_github_actions`, `unpinned_docker_from`, `guardrail_touch_count`, `skip_review_commit_mentions`, `touch_set`                                                                                                                                                                                                                                                                               | Pinned CI/Docker digests, secret redaction, high diff locality, 0 unauthorized guardrail/test/budget loosening                           |
| 10  | **Observability, Provenance & Knowledge Retention**         | `extra_ledger_stores`, `chronological_violations`, `pending_fragment_*`, `kb_files`, `wisdom_files`, `repeat_rate_pct`                                                                                                                                                                                                                                                                               | Strictly 3 chronological ledgers, low pending backlog, image/artifact commit stamps, KB prevents repeat failures                         |
| 11  | **Self-Improvement Efficacy & Non-Regression**              | `revert_commits`/`revert_rate_pct`, `hot_files`, `ev_error_median`, `bug_ev_drag_count`, `held_out_pass_at_1`; `slice_economics` cal. error per size band, entropy-risk corr, `slow_improvement_flags`                                                                                                                                                                                               | Verified capability gains without `main` breakages, low revert/oscillation rate, calibrated EV, no Goodhart gaming                       |
| 12  | **Agent Loop Efficiency & Inference Economics**             | `duration_seconds_median`, `tokens_median`, `diff_lines_median`; `risk_adjusted_ev_per_slot_hour` (overall, per band), halt/resume rates; `tool_fail_rate`/`compaction_loss` (`NOT_MEASURED`)                                                                                                                                                                                                        | Low wall-clock & token cost per verified merge, minimal review/CI churn, low tool thrashing & feedback latency                           |

---

## Execution Workflow

### 1. Run the Measurement Script

Auto-discover repositories under `--root` (defaults to current directory) and emit Markdown:

```bash
uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py
```

Target specific external or local repositories explicitly:

```bash
uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py \
  --repo /path/to/repo-a \
  --repo /path/to/repo-b \
  --ref origin/main \
  --json
```

Write the timestamped Markdown report (including the `## Deterministic 12-Aspect Scorecard` table with `/10` per-aspect
scores, overall 12-aspect means, and deltas against the latest earlier report in `--out-dir`) and its JSON snapshot in
one run (one shared timestamp, the report's `generated_at`):

```bash
uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py \
  --out-dir docs \
  --snapshot-dir todo
```

To re-render a saved JSON snapshot with deterministic threshold findings (or append a `0-LLM` audit log entry), use
`scripts/ecosystem_audit_render.py --snapshot <snapshot.json> --write-report`. That is the whole routine audit. Pass
`--llm-synthesis` only when an open-ended architectural review is explicitly requested: it records the request in the
audit log entry and the caller then runs the qualitative review of section 3.

### 2. Latch First, Then Track Deltas

Record a baseline snapshot before starting an improvement wave, then compare subsequent runs against it:

```bash
uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py \
  --write-baseline todo/ecosystem-baseline.json

uv run python .agents/skills/ecosystem_audit/scripts/ecosystem_audit.py \
  --baseline todo/ecosystem-baseline.json
```

Pass `--fail-on-regression` only in an explicit regression gate once a repository's metrics are latched. Never hard-fail
simply because scores are below the `9.5+` target.

### CLI Flags

| Flag                     | Description                                                                                                                                          | Default                          |
| :----------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------- | :------------------------------- |
| `--repo`                 | Target repository path (repeatable; accepts bare/worktree/clone roots)                                                                               | Auto-discovered under `apps/`    |
| `--root`                 | Workspace root used for `--repo` auto-discovery                                                                                                      | Current working directory        |
| `--ref`                  | Git ref to resolve in each repository                                                                                                                | `origin/main`, `main`, `HEAD`    |
| `--window`               | Recent commits scanned for reverts, hot files, and guardrail edits                                                                                   | `50`                             |
| `--harness-root`         | Optional harness root for `.agents/ledger/coordinator-failures.jsonl`                                                                                | Auto-detected if present         |
| `--json`                 | Emit machine-readable JSON instead of Markdown                                                                                                       | `false`                          |
| `--out`                  | Write rendered Markdown or JSON output to file (mutually exclusive with `--out-dir`)                                                                 | `stdout`                         |
| `--out-dir`              | Write a new UTC-timestamped `ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` into directory, plus its `.json` snapshot (`--json`: the snapshot only) | `none`                           |
| `--snapshot-dir`         | Directory for the `.json` snapshot written with `--out-dir`                                                                                          | `--out-dir`                      |
| `--write-baseline`       | Write current JSON snapshot as a latched baseline                                                                                                    | `none`                           |
| `--baseline`             | Compare current metrics against a latched JSON baseline                                                                                              | `none`                           |
| `--fail-on-regression`   | Exit `1` if `--baseline` detects a latched metric regression                                                                                         | `false`                          |
| `--benchmark-entrypoint` | `NAME=PROJECT:MODULE` held-out benchmark for repo `NAME` (repeatable); overrides discovery                                                           | Discovered per repo              |
| `--history-dir`          | Directory of earlier timestamped reports for the held-out pass@1 per-audit trend (repeatable)                                                        | `--snapshot-dir` and `--out-dir` |

### Held-out pass@1 per Repository and per Audit

Each repository reports `held_out_pass_at_1` from its own benchmark entrypoint: a module run as
`uv run --frozen python -m <MODULE> --commit-sha <sha> --out <report.json>` inside `PROJECT`, writing a
`PassAtOneReport` (`metric`, `commit_sha`, `pass_at_1`, `passed`, `total`). The script discovers it at
`src/<pkg>/benchmark/__main__.py` or `apps/*/src/<pkg>/benchmark/__main__.py` in a project with `pyproject.toml`;
`--benchmark-entrypoint` picks one when there are several. No entrypoint, an ambiguous one, a failed run or a report for
another commit is `NOT_MEASURED` with the reason.

Every report carries a `Held-out pass@1` snapshot row. With `--out-dir` (or `--history-dir`) the Markdown report adds a
`Held-out pass@1 per Audit` table plotting every earlier audit found in the snapshot and report directories; the JSON
snapshots are the source, so hand-written Markdown reports in a directory add no rows and remove none. Export the series
as CSV with `uv run python .agents/skills/ecosystem_audit/scripts/held_out_history.py <report-dir> [<report-dir> ...]`.

### Slice Economics: Risk-adjusted EV per Slot-hour, Entropy and Risk

`agent_loop.slice_economics` counts every wrapper attempt of every flow slug: the `===== LAUNCH`/`===== RESUME` blocks
of `<harness>/todo/flow-<slug>.log`, the append-only run rows the wrapper writes to
`<harness>/.subagent/flow_runs.jsonl` (one row per attempt: slug, attempt, pid, start, end, exit code, halt kind,
resume-of; a row replaces the log block of the same pid) and, for slugs with neither, the latest
`.subagent/flow_<slug>_state.json`. A log block with no exit line is `killed` unless its pid is alive (running) or the
flow worktree's checkpoint says `completed`. Attempts join the target's calibration rows by `calibration_report_path`; a
slug belongs to the repository when its calibration row is on the audited ref (it merged), its log names the repository,
or its PR URL does.

- `risk_adjusted_ev_per_slot_hour` = sum over merged flows of actual EV x 1[merged without re-cut] / slot-hours, where
  slot-hours sum every attempt (start to its last log line), halted, killed and resumed attempts included; idle time
  between attempts and merge-queue wait are not slot-hours. It is reported per repository only and never summed across
  repositories. `normalised_ev_per_slot_hour` divides the credited EV by the repository's mean absolute merged actual
  EV, so a merged flow of average magnitude scores 1.0 in either repository (`ev_normalisation` states the method).
- Bands by `files_changed`: small < 15, medium 15-30, large > 30; each band gives flows, merged, attempts, slot-hours,
  EV per slot-hour, halt rates and calibration error median (Aspect 11). Unmerged flows have no `files_changed` and stay
  unbanded.
- Entropy: calibration error |predicted EV - actual EV| median and variance, slot-hour variance. Risk: `halt_rate` (a
  slug with any halted attempt, or a `failed`/`halted_for_human`/`sync_conflict` summary in the raw executions ledger,
  superseded rows included), split into `wrapper_halt_rate` and `ledger_halt_rate` (the latter is the definition of the
  gh-timeline audits); `resume_rate` (more than one attempt that reached a stage); `recut_rate`. They are reported
  separately, with their Pearson correlation (calibration error vs halts + resumes + re-cuts) once 3 or more calibrated
  flows exist.
- Audit window (harness issue #322): from the `generated_at` of the latest snapshot in `--snapshot-dir` (else
  `--out-dir`), or the last 24 h when there is none; the snapshot records it as `audit_window` and each windowed figure
  says so.
- `pr_timeline` (one `gh api graphql` read of the latest 150 PRs per repository, cached for the audit run):
  `slice_merge_queue_wait_median` (first enqueue to merge, minutes, over merged flow PRs that went through the queue in
  the window; `window_queued_prs` counts them, `slice_merge_queue_wait_longest` is the window maximum) beside
  `slice_merge_queue_wait_median_all` over every PR read; `slice_ready_to_queue_median` (last ready-for-review to first
  enqueue, the maintainer wait, window) beside `slice_ready_to_queue_median_all`; `slice_recut_rate` (merged flow PRs
  whose slug minus `-vN`/`-rN` also has a closed PR). `slice_review_iterations_median` counts the
  `[Review Loop] Starting review iteration` lines of each merged flow's `todo/flow-<slug>.log` (every attempt), and
  `slice_review_iterations_window_median` the flows merged in the window; the gh count of posted Ensemble Consensus
  Reviews stays as `consensus_reviews_posted_median` (the engine posts one per PR, so it is not an iteration count).
  Without `gh` the gh figures are `NOT_MEASURED` with the reason; diff dispersion across packages and concerns per
  intent stay `NOT_MEASURED`.
- `stage4_ci_wait`: `stage4_ci_wait_slot_hours` sums the `[Review Loop] CI wait settled after Ns` lines of the
  repository's flow logs in the window, split by the runner of the line's slowest check into
  `stage4_ci_wait_macos_slot_hours`, `..._other_...` and `..._unattributed_...` (older lines name no slowest check),
  with `stage4_ci_wait_macos_share` (macOS hours over attributed hours); `NOT_MEASURED` when the window has no such
  line. The Aspect 12 note prints all of these with their window labels.

### Tool-call Failure Rate and the Target's Own Wrapper Ratchet

`tool_call_failure_rate` sums `tool_call_count` and `tool_call_failure_count` over the execution summary rows
(`entry_type: summary`, canonical and pending, one row per `execution_id`: the latest `ledger_revision` that measured
tool calls) and is printed with its coverage (`measured/total executions`); with no measured row it is `NOT_MEASURED`
with the reason.

When a repository ships `scripts/check_shallow_wrappers.py`, the audit runs `<script> --json` inside its throwaway
worktree and records `target_shallow_wrapper_ratchet` (`wrapper_count`, `total_functions`, `wrapper_ratio`) in the
snapshot, and prints it in the report next to the audit's own AST figure. A repository without the script, or a run that
fails, is `NOT_MEASURED` with the reason. Quote this figure from the latest snapshot; never re-measure it by hand.

The snapshot row also gives the open-task count (`open N`: tasks failing on the measured commit, read from the report's
`open_tasks` or derived as `total - passed`). A repository with a recorded floor in
`.agents/held_out_open_task_floors.json` (`{"<repo>": {"open_task_floor": N, "issue": "<repo>#<N>"}}`, or
`--open-task-floors`) whose open-task count is below it is reported as `SATURATED` with that issue, in the snapshot row,
the Aspect 11 signals and on stderr: log new real open-defect tasks (reproduced on `main`, never synthetic) before
launching more fixes. A defect issue for a repository with a held-out benchmark adds its failing case to the held-out
tasks before its fix flow is launched, so the supply of open tasks follows the defects found.

### 3. Qualitative Review & GitHub Issue Filing (Opt-in)

Routine audits stop after step 1 (the renderer files the threshold findings). Run this section only when an open-ended
architectural review is explicitly requested (`--llm-synthesis` or a named instruction), invoked directly or via
[`self-improvement-audit.md`](../../self-improvement-audit.md):

1. Lead every audit report and summary with the `## Deterministic 12-Aspect Scorecard` (`/10` per-aspect scores,
   12-aspect means, and deltas vs the prior report) rendered directly by `ecosystem_audit.py` — the score and the
   accuracy of its underlying measurements are primary, while raw counts (LOC, file counts, signal tables) are ancillary
   supporting context. Use `--json` only as supporting diagnostics (`top_complexity`, `largest_files`, `import_cycles`,
   `hot_files`, `guardrail_touch_commits`, and `not_measured` details).
2. Perform qualitative review for Aspects 6, 8, 9, 10, 11, and 12 (Protocol/plugin extensibility, crash resilience, diff
   minimality, KB utility, oscillation/Goodhart risks, churn).
3. File each actionable finding as a GitHub Issue (`gh issue create --repo <owner>/<repo>`) with `## Scope`,
   `## Acceptance` (`- [ ]` checkboxes), `Priority`, and `Predicted EV` (or comment on an existing open issue after
   deduplicating against open issues), and add it to GitHub Project #2 (`Holon Ecosystem`, `PVT_kwDOD5xIM84Bvutc`,
   `gh project item-add 2 --owner Holon-Agentic-Coder --url <issue_url>`) with `Status = Ready` (actionable now) or
   `Backlog` (deferred/parent), and its Priority field set in the same step. Record completed audit log entries in
   `docs/self-improvement-audits.md` and keep every unmeasured signal marked `NOT_MEASURED`.
