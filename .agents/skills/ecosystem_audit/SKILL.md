---
name: ecosystem-audit
description: >-
  Audits software architecture, coding standards, modularity, test determinism, security/blast radius, self-improvement
  efficacy, and agent-loop economics across any Holon-managed repository (including Holon itself) using a 12-aspect
  rubric targeting 9.5+ / 10 (advisory until latched). Activate whenever the user or another skill asks for an ecosystem
  audit, architecture/code-quality audit, or 12-aspect scorecard across target repositories.
---

# Ecosystem Audit Skill (`ecosystem-audit`)

> [!NOTE] **Model tier:** The measurement script (`scripts/ecosystem_audit.py`) is mechanical and runs on any tier;
> qualitative scoring, regression synthesis, and remediation bean logging run on the session model or one tier below
> ([model-tiers.md](../../model-tiers.md)). Do not hard-code a model name here.

Provides a **dynamic, read-only, 12-aspect audit** for any repository using Holon (including Holon itself). Measures
static AST architecture/code metrics, supply-chain and guardrail integrity, knowledge/ledger health, and agent-loop
economics inside **throwaway detached worktrees**, supporting baseline latching before enforcing thresholds.

---

## Core Invariants & Rules

1. **Dynamic Target Scope**:
   - Never assume or hard-code specific repository names. Pass `--repo <path>` (repeatable) for any target repository,
     or let `--root` auto-discover every repository under `apps/*` (bare worktree layouts and standard clones alike).
2. **Throwaway Detached Worktree Isolation**:
   - Never check out, edit, build, or measure inside any `main` worktree. Resolve the repository's common git directory
     and commit SHA cleanly, check out a temporary detached worktree in `/tmp` via `temporary_worktree`, run all
     measurements there, and remove + prune it in `finally`.
3. **Advisory `9.5+` Target — Latch First (No Hard Gate Yet)**:
   - Every aspect targets **`9.5+ / 10`**, reported as advisory distance-to-target and qualitative remediation gaps.
   - **Do NOT fail builds or return non-zero simply because a score or metric is below `9.5`.** Latch current reality
     with `--write-baseline <snapshot.json>` first, track deltas with `--baseline <snapshot.json>`, and only enforce
     non-regression (`--fail-on-regression`) explicitly once latched.
4. **Zero Fabricated Metrics (`NOT_MEASURED`)**:
   - Every unavailable or uninstrumented metric (such as held-out Pass@1 evals or `tokens_median` when ledgers contain
     `tokens: null`) MUST be reported explicitly as `NOT_MEASURED` with a brief reason.
5. **Strictly Read-Only on Target Repositories**:
   - Never modify target repository code, branches, or ledgers; outputs go only to stdout, `--out`, `--out-dir`,
     `--write-baseline`, or caller-managed reports and `.beans/`.
6. **Timestamped Reports for Time-Series Plotting**:
   - Write each audit report to a new immutable UTC-timestamped filename
     `ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md` (and matching `.json` snapshot) using `--out-dir` rather than
     overwriting prior reports, so scores and metrics can be plotted over time.

---

## The 12-Aspect Rubric (Target: `9.5+ / 10`, Advisory)

|  #  | Aspect                                                      | Quantitative Signals (`ecosystem_audit.py`)                                                                              | `9.5+` Bar & Qualitative Review Focus                                                                              |
| :-: | :---------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------- |
|  1  | **Clean Architecture & Layer Boundaries**                   | `import_cycle_count`, `hub_modules` fan-in, `unimported_module_count`                                                    | 0 cycles; crisp DAG boundaries; low hub contention; no dead unimported modules left behind                         |
|  2  | **Modularity, Cohesion & File Sizing**                      | `files_over_200`, `files_over_350`, `files_over_400`, `budgets` (`over_budget`, `orphaned`, `stale`), `shallow_wrappers` | Single-responsibility modules within `<= 350L`; 0 stale/orphaned overrides; no shallow wrapper bloat               |
|  3  | **Complexity & Control Flow**                               | `max_cc`, `top_complexity` hotspots, `max_nesting`, `noqa_comments`                                                      | Low peak CC (`<= 15`), shallow nesting (`<= 4`), early returns, zero complexity `# noqa` escapes                   |
|  4  | **Clean Code & Idiomatic Python**                           | `return_typed_pct`, `static_typecheckers_configured` (`mypy`/`pyright`), `direct_env_reads`, `sys_exit_calls`            | Near-100% return typing with active `mypy`/`pyright` CI gate; typed settings over raw `os.environ`; zero DRY drift |
|  5  | **Intention-Revealing & Self-Doc Code**                     | `docstrings_total`, `why_comments`, `other_prose_comments`                                                               | Self-explaining identifiers; 0 docstrings/prose comments; `# why:` only where intent cannot be shown in code       |
|  6  | **Extensibility & Plug-in Seams**                           | Qualitative review of Protocols, registries, CLI/config dispatch                                                         | Dynamic discovery, Protocol abstractions, shared registries over hardcoded switch/table duplication                |
|  7  | **Testability, Verification & Determinism**                 | `test_functions`, `tests` LOC, `files_over_900`, `unittest_imports`; flakiness & feedback latency (`NOT_MEASURED`)       | 100% `pytest`, modular `< 1,000L` test files, behavior assertions, deterministic & fast patch-to-verdict loop      |
|  8  | **Error Handling, Resilience & Failure Modes**              | `bare_except`, `broad_except`, `silent_except_pass`                                                                      | 0 bare catches & 0 silent `pass`; fail-closed boundaries; idempotent crash/restart resume & transient retries      |
|  9  | **Security, Isolation, Blast Radius & Guardrail Integrity** | `unpinned_github_actions`, `unpinned_docker_from`, `guardrail_touch_count`, `skip_review_commit_mentions`, `touch_set`   | Pinned CI/Docker digests, secret redaction, high diff locality, 0 unauthorized guardrail/test/budget loosening     |
| 10  | **Observability, Provenance & Knowledge Retention**         | `extra_ledger_stores`, `chronological_violations`, `pending_fragment_*`, `kb_files`, `wisdom_files`, `repeat_rate_pct`   | Strictly 3 chronological ledgers, low pending backlog, image/artifact commit stamps, KB prevents repeat failures   |
| 11  | **Self-Improvement Efficacy & Non-Regression**              | `revert_commits`/`revert_rate_pct`, `hot_files`, `ev_error_median`, `bug_ev_drag_count`, `held_out_pass_at_1`            | Verified capability gains without `main` breakages, low revert/oscillation rate, calibrated EV, no Goodhart gaming |
| 12  | **Agent Loop Efficiency & Inference Economics**             | `duration_seconds_median`, `tokens_median`, `diff_lines_median`; `tool_fail_rate`/`compaction_loss` (`NOT_MEASURED`)     | Low wall-clock & token cost per verified merge, minimal review/CI churn, low tool thrashing & feedback latency     |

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

| Flag                     | Description                                                                                             | Default                       |
| :----------------------- | :------------------------------------------------------------------------------------------------------ | :---------------------------- |
| `--repo`                 | Target repository path (repeatable; accepts bare/worktree/clone roots)                                  | Auto-discovered under `apps/` |
| `--root`                 | Workspace root used for `--repo` auto-discovery                                                         | Current working directory     |
| `--ref`                  | Git ref to resolve in each repository                                                                   | `origin/main`, `main`, `HEAD` |
| `--window`               | Recent commits scanned for reverts, hot files, and guardrail edits                                      | `50`                          |
| `--harness-root`         | Optional harness root for `.agents/ledger/coordinator-failures.jsonl`                                   | Auto-detected if present      |
| `--json`                 | Emit machine-readable JSON instead of Markdown                                                          | `false`                       |
| `--out`                  | Write rendered Markdown or JSON output to file (mutually exclusive with `--out-dir`)                    | `stdout`                      |
| `--out-dir`              | Write a new UTC-timestamped `ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.{md,json}` file into directory | `none`                        |
| `--write-baseline`       | Write current JSON snapshot as a latched baseline                                                       | `none`                        |
| `--baseline`             | Compare current metrics against a latched JSON baseline                                                 | `none`                        |
| `--fail-on-regression`   | Exit `1` if `--baseline` detects a latched metric regression                                            | `false`                       |
| `--benchmark-entrypoint` | `NAME=PROJECT:MODULE` held-out benchmark for repo `NAME` (repeatable); overrides discovery              | Discovered per repo           |
| `--history-dir`          | Directory of earlier timestamped reports for the held-out pass@1 per-audit trend                        | `--out-dir`                   |

### Held-out pass@1 per Repository and per Audit

Each repository reports `held_out_pass_at_1` from its own benchmark entrypoint: a module run as
`uv run --frozen python -m <MODULE> --commit-sha <sha> --out <report.json>` inside `PROJECT`, writing a
`PassAtOneReport` (`metric`, `commit_sha`, `pass_at_1`, `passed`, `total`). The script discovers it at
`src/<pkg>/benchmark/__main__.py` or `apps/*/src/<pkg>/benchmark/__main__.py` in a project with `pyproject.toml`;
`--benchmark-entrypoint` picks one when there are several. No entrypoint, an ambiguous one, a failed run or a report for
another commit is `NOT_MEASURED` with the reason.

Every report carries a `Held-out pass@1` snapshot row. With `--out-dir` (or `--history-dir`) the Markdown report adds a
`Held-out pass@1 per Audit` table plotting every earlier report in that directory; export the series as CSV with
`uv run python .agents/skills/ecosystem_audit/scripts/held_out_history.py <report-dir>`.

### 3. Qualitative Review & Bean Synthesis (When Called from Audits)

When invoked directly or via [`self-improvement-audit.md`](../../self-improvement-audit.md):

1. Inspect the script's JSON/Markdown output (`--json` reveals `top_complexity`, `largest_files`, `import_cycles`,
   `hot_files`, `guardrail_touch_commits`, and `not_measured` details).
2. Perform qualitative review for Aspects 6, 8, 9, 10, 11, and 12 (Protocol/plugin extensibility, crash resilience, diff
   minimality, KB utility, oscillation/Goodhart risks, churn).
3. Record each actionable gap as one bean (or extend an existing open bean) and report distances to the `9.5+` target
   honestly, keeping every unmeasured signal marked `NOT_MEASURED`.
