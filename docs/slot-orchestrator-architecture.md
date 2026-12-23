# `apps/slot-orchestrator` Architecture & Script Porting Blueprint

> **Parent Epic:** [holon-agentic-coder#1773](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1773) —
> _Slot as a first-class Holon flow citizen (bounded LLM sessions, post-PR clean stage, end-to-end token/time
> efficiency)_
>
> **Related Epics:** [holon-agentic-coder#1535](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1535)
> (deterministic slot orchestrator),
> [holon-agentic-coder#824](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/824) (push-first GitHub
> Event Hub),
> [holon-agentic-coder-ref-metadata#353](https://github.com/Holon-Agentic-Coder/holon-agentic-coder-ref-metadata/issues/353)
> (`holon` CLI sole entry point)

---

## 1. Executive Summary & Design Principles

Today, slot management is split across three places:

1. **Engine (`apps/sandbox-executor`)** — 43 modules in `sandbox_executor/orchestration/` and 28 CLI/helper modules in
   `cli/commands/` mixed inside the single-flow executor.
2. **Harness control plane (`holon-agentic-coder-ref-metadata`)** — **100** Python files in `.agents/scripts/` and
   **98** Python files in `.agents/skills/*/scripts/` holding the real `slot_keeper`, `launch_readiness`,
   `resume_preflight`, `post_merge_prune`, `flow_progress`, `clean_workspace`, `run_247`, `prioritise_issues`, and
   `ecosystem_audit` logic.
3. **Target CI/hygiene scripts (`holon-agentic-coder/scripts/`)** — **54** repo-local CI, ratchet, and bookkeeping
   scripts that belong in `scripts/` (not inside a slot daemon).

Promoting slot management into a dedicated workspace package **`apps/slot-orchestrator`** beside `apps/sandbox-executor`
turns the **slot** into a first-class citizen of Holon flow with five core principles:

1. **Bounded LLM sessions:** Every slot run owns a unique `session_id` and tears down its agent session/conversation,
   Docker container, and proxy state at terminal hand-off (`In review`, `halted`, `parked`, `failed`) with
   `clean_shutdown: bool` telemetry. Waiting on human merge holds **0 slots** and **0 open LLM sessions**.
2. **Deterministic zero-token control plane:** Queueing, readiness, board sync, post-PR cleanup (`post_pr_clean`), quota
   scheduling, and status rendering execute with **0 LLM tokens**.
3. **Push-first GitHub events:** Driven by
   [holon-agentic-coder#824](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/824) (`gh event listen` +
   `gh webhook forward` + REST+ETag cache), never `gh project item-list` or `gh pr view` polling loops.
4. **Two-level LLM orchestration with isolated slot context:** Above ephemeral per-stage workers sits a clean two-level
   LLM hierarchy — an **Overall Flow Orchestrator LLM** (`plane: flow_orchestrator`) for fleet scheduling and cross-slot
   priorities, and a **Per-Slot Orchestrator LLM** (`plane: slot_orchestrator`) bound 1:1 to each active slot run with
   its own isolated context, queryable via `holon slot ask` (read-only) and steered via `holon slot steer` (audited).
5. **End-to-end plane/model/tier/runtime attribution:** Every attempt/turn tags `plane` (`flow_orchestrator`,
   `slot_orchestrator`, `flow`, `other_chat`, keeping `orchestration` as a backward-compatible aggregate rollup),
   `stage`, `agent`, `model`, `model_tier`, and `runtime` (`hosted`, `local`) so cheap low-tier orchestration tokens are
   never mixed with frontier coding tokens or slower high-tier local LLMs.
6. **Compatibility built in:** Existing `sandbox_executor.orchestration` imports stay as thin re-exports and harness
   scripts stay intact until each corresponding `apps/slot-orchestrator` subpackage reaches CI parity; legacy scripts
   retire only in Card 8 (`holon-agentic-coder#1794`).

---

## 2. Target Workspace & Package Architecture

```mermaid
flowchart TD
  OP["Human Operator (holon slot ask / steer)"] -->|"ask / steer (read-only vs audited)"| SA
  OP -->|"fleet Q&A / policy"| OFO["Level 1: Overall Flow Orchestrator LLM (plane: flow_orchestrator)"]
  OFO -->|"query slot detail (no raw diffs in fleet ctx)"| SA
  OFO -->|"dispatch ephemeral specialists (0-token first)"| SPEC
  GH["GitHub (PRs, Issues, Project #2)"] -->|"gh event listen + gh webhook forward"| HUB["Event Hub Daemon (hac#824)"]
  HUB -->|"REST + ETag cache"| SO["Level 0: apps/slot-orchestrator (0 LLM tokens)"]
  HUB -->|"Read-only /run/holon/event-hub.sock"| SE["Level 3: apps/sandbox-executor (plane: flow, Stages 1-5)"]

  subgraph SO["Level 0: apps/slot-orchestrator (uv workspace member, 0 LLM tokens)"]
    direction TB
    CORE["core/ (slot table, leases, lifecycle, budgets)"]
    SESS["sessions/ (session_id, dossier, teardown, clean_shutdown)"]
    SA["slot_agent/ (Level 2: Per-Slot Orchestrator LLM, IPC socket)"]
    SPEC["specialists/ (14 ephemeral fleet specialist subagents)"]
    READ["readiness/ (launch_readiness, resume_preflight)"]
    POST["post_merge/ (post_pr_clean, prune, rebuild)"]
    QUEUE["queue/ (Project #2 sync, slicing, archiving)"]
    TEL["telemetry/ (plane/tier/runtime, cost, TPS, waste)"]
    RES["resilience/ (quota, reset, outage, suite lock, power)"]
    STAT["status/ (holon slot-status, zero-token progress)"]
  end

  SO -->|"dispatch / monitor / shutdown"| SE
  SO <-->|"proxy session + TTFT/TPS/cache telemetry"| COH["holon-coherence MITM sidecar"]
  SO -->|"repo CI & ratchet checks (subprocess)"| SCRIPTS["holon-agentic-coder/scripts/"]
```

### Target Directory Layout

```text
holon-agentic-coder/
├── pyproject.toml                       # [tool.uv.workspace] members = ["apps/sandbox-executor", "apps/slot-orchestrator"]
├── scripts/                             # 54 repo-local CI, hygiene, and ratchet scripts (stay here)
├── apps/
│   ├── sandbox-executor/                # Single-flow executor (Stages 1-5) + compatibility re-exports
│   └── slot-orchestrator/
│       ├── pyproject.toml
│       ├── src/slot_orchestrator/
│       │   ├── cli/                     # watch-slots, slot-metrics, slot-status, slot ask/steer, watch-merges, launch-check, admission-check
│       │   ├── core/                    # Extracted from sandbox_executor/orchestration/ (table, leases, gate, budgets, superseded)
│       │   ├── sessions/                # Bounded LLM session lifecycle, dossier persistence, teardown, clean_shutdown summary
│       │   ├── slot_agent/              # Per-Slot Orchestrator LLM (isolated context, IPC socket, ask/steer, dossier Q&A)
│       │   ├── specialists/             # 14 ephemeral fleet specialist subagents (deterministic-first, independent tiers)
│       │   ├── readiness/               # Ported launch_readiness*.py + resume_preflight.py
│       │   ├── post_merge/              # post_pr_clean stage (ff, CI, acceptance, superseded close, prune, safe rebuild)
│       │   ├── queue/                   # Project #2 sync, parent/child slicing, Done archiving, pick-order ranking
│       │   ├── telemetry/               # Plane/model/tier/runtime ledger, hosted pricing, local TPS, waste/yield
│       │   ├── resilience/              # Quota/reset scheduler (run_247), outage recovery, suite lock, host power, ntfy
│       │   └── status/                  # Live zero-token status renderer (flow_progress* port)
│       └── tests/
```

---

## 3. Bounded Slot Session Lifecycle & `post_pr_clean` Stage

```mermaid
stateDiagram-v2
  [*] --> Queued
  Queued --> Drafting: "Slot claims card (new session_id)"
  Drafting --> Preflight: "Intent + coverage written"
  Preflight --> Drafting: "Refused (bounded redraft cap)"
  Preflight --> Parked: "Over retry cap / budget / overlap"
  Preflight --> Running: "Stages 1-5 (intent, plan, execute, review, calibrate)"
  Running --> SessionShutdown: "Terminal exit (ready / halted / parked / failed)"
  SessionShutdown --> InReview: "PR ready (0 slots, 0 LLM sessions held)"
  SessionShutdown --> Parked: "Halted / parked (0 open LLM sessions)"
  InReview --> PostPrClean: "Event Hub merge event (0 LLM tokens)"
  PostPrClean --> Done: "main ff + CI green + acceptance criteria verified + pruned + safe rebuild"
  PostPrClean --> Queued: "Unmet acceptance criterion (reopen + unmet-acceptance)"
  Done --> [*]
```

Every transition into `SessionShutdown` persists the Per-Slot Orchestrator's structured **slot dossier** (intent,
decisions, acceptance criteria status, PR/SHA, halt details), explicitly closes the agent conversation/process
(including the Per-Slot Orchestrator LLM session), stops and removes the Docker container, flushes `holon-coherence`
proxy session state, and writes a session-summary row (`clean_shutdown: bool`, cleanup errors, leaked container/process
counts).

Every transition into `PostPrClean` executes deterministically with **0 LLM tokens**:

1. Fast-forward `apps/<target>/main` and verify CI green on the merge commit.
2. Verify every body + comment acceptance criterion against the merged diff (reopen with `unmet-acceptance` if any is
   unmet; otherwise close issue, tick parent slice acceptance criterion, and move card to `Done`).
3. Close deprecated/superseded PRs immediately with linking comments.
4. Prune the merged flow worktree, local/hierarchy branches (`I-...`, `P-...`, `E-...`), and stale flow artifacts
   (`todo/`, `.subagent/`).
5. Trigger safe image rebuilds when image inputs changed, without disrupting running slots (`meta#81`).
6. Emit a `StageAttempt` row breaking down wall-clock time per step (`tokens_in: 0`, `tokens_out: 0`).

### 3.1 Per-Slot Orchestrator LLM, `holon slot ask` & `holon slot steer` (`hac#1850`)

Above the ephemeral Stage 1–5 workers (`plane: flow`) and below the fleet-level **Overall Flow Orchestrator LLM**
(`plane: flow_orchestrator`), each active slot run owns a dedicated **Per-Slot Orchestrator LLM**
(`plane: slot_orchestrator`) in `slot_agent/`:

- **Isolated context:** Bound 1:1 to `(slot_id, session_id, card_id)` for the lifetime of that slot run, holding only
  that card's intent, acceptance criteria, stage transitions, halt/amendment history, PR review feedback, and Event Hub
  updates for its PR. Zero cross-slot context bleed.
- **Fleet delegation without raw transcript bloat:** The Overall Flow Orchestrator LLM never loads raw per-card diffs or
  stage transcripts; when it needs detail on a slot, it queries that slot's orchestrator directly over the same per-slot
  Unix/IPC socket used by the human operator.
- **Live warm-context Q&A + post-teardown dossier Q&A:** While the slot is active,
  `holon slot ask <slot-id> "<question>"` queries the live Slot Orchestrator's warm context without interrupting or
  polluting running Stage 1–5 workers. After `SessionShutdown` (holding **0 open LLM sessions** during merge wait or
  park), `holon slot ask <slot-id|session-id> "<question>"` runs an ephemeral one-shot Q&A turn seeded from the
  persisted slot dossier plus session transcript/checkpoint and immediately exits cleanly.
- **Strict read-only `ask` vs. audited `steer`:** `holon slot ask` is strictly read-only and never mutates code, git, or
  flow state. Explicit operator directives or intent amendments use a separate
  `holon slot steer <slot-id> "<instruction>"` command recorded in the slot session audit log.
- **Independent model & fallback chain:** Each `SlotRow` in `slot-table.json` supports optional backward-compatible
  `orchestrator_model` / `orchestrator_fallback_chain` fields independent from the coding `fallback_chain`
  ([hac#1848](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1848)), reusing the same cooldown/outage
  registry and auto-promotion semantics.

### 3.2 Dedicated Specialist Subagents Under the Overall Flow Orchestrator (`hac#1854`)

Recurring fleet-level actions are delegated to 14 dedicated specialists in `specialists/` rather than bloating the
Overall Flow Orchestrator LLM context or spending high-tier tokens inline.

**Shared contract:**

- **Deterministic first (`0` LLM tokens):** Execute deterministic scripts first; invoke a specialist LLM only when
  judgment is needed.
- **Bounded ephemeral session:** Every invocation gets a unique `session_id` and shuts down cleanly
  (`clean_shutdown: bool`) upon returning its structured result (`hac#1787`).
- **Independent model tier & fallback chain:** Each specialist configures its own tier (`lowest` / `low` / `mid` /
  `high`) and optional fallback chain (`hac#1848`), decoupled from coding slots.
- **Telemetry attribution (`hac#1792`):** Metered under `plane: flow_orchestrator`, `stage: specialist_<name>` with
  `(session_id, card_id, agent, model, model_tier, runtime)`.
- **Slot isolation (`hac#1850`):** Specialists never mutate or pollute any active Per-Slot Orchestrator context or
  interrupt running Stage 1–5 workers.

| Slug                     | Tier               | Deterministic First / Boundary   | Responsibility                                                                                                                            |
| ------------------------ | ------------------ | -------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------- |
| `post_merge_cleanup`     | `lowest` / `low`   | Wraps `post_pr_clean` (`#1789`)  | Post-merge / post-review cleanup; LLM invoked only for unusual merge conflicts, ambiguous superseded PRs, or unexpected CI states.        |
| `card_steward`           | `lowest` / `low`   | REST / GraphQL card mutations    | Create, edit, close, delete, and archive cards; manage parent/child sub-issue links, labels, Project #2 status/priority, epic rollups.    |
| `solution_architect`     | `high` (on-demand) | Read-only repo inspection        | Scope ambiguous epics, cross-cutting architecture decisions, compatibility plans, and slice boundaries before drafting.                   |
| `conflict_resolver`      | `low`              | Mechanical ledger/KB resolver    | Merge `origin/main` into conflicted PR branches (never rebase flow branches), settle ledger/KB and additive conflicts, escalate others.   |
| `intent_drafter`         | `low` / `mid`      | `launch_readiness --static-only` | Read-only `origin/main` recon, disjoint touch-set design, static readiness checks, keeping slots backfilled.                              |
| `halt_triager`           | `low` / `mid`      | Checkpoint/state classifier      | Diagnose halts, overlaps, and refusals; decide `--amend-intent` vs. `--retire-plan` vs. park vs. engine bug issue (never re-cut).         |
| `acceptance_auditor`     | `low`              | Terminal acceptance gate `#1502` | Verify body and comment acceptance criteria against PR/merged diffs, catching false positives/negatives before `In review` / `Done`.      |
| `ci_diagnoser`           | `low`              | Event Hub check-run payloads     | Triggered by red CI checks; separate real regressions from flakes, runner issues, or harness invariant drift.                             |
| `env_builder`            | `lowest`           | `install-holon` / `holon doctor` | Safe `install-holon` / `install-coherence` rebuilds in clean windows (`meta#81`), `main` worktree sync, local LLM (`omlx-server`) check   |
| `backlog_triager`        | `low`              | Board/label invariant checks     | Classify `Backlog`/untriaged cards, assign priority/labels, group related cards into epics, flag maintainer-decision `type:task` items.   |
| `negative_ev_analyser`   | `low` / `mid`      | Calibration EV trigger (`#1859`) | Forensic read-only trace across Intent → Plan → Execution → Review for each negative-EV PR; emits `negative_ev_trace` JSONL + section.    |
| `self_improvement_agent` | `mid` / `high`     | After `negative_ev_analyser`     | Prescriptive review of `negative_ev_trace` + ledger history proposing improvements mapped to owners/draft issues (no silent target edit). |
| `retro_analyst`          | `mid` (periodic)   | `holon slot-metrics` report      | Periodic fleet-wide rollup of `holon slot-metrics`, `coordinator-failures.jsonl`, and `negative_ev_trace` trends into rules/issues.       |
| `pr_review_coordinator`  | `low`              | Event Hub PR review events       | Handle harness PR reviews, post-Stage-4 human review comments while `In review`, and close deprecated/superseded PRs immediately.         |

### 3.3 Negative-EV Post-Mortem & Closed-Loop Intake Learning (`hac#1859`)

Empirical analysis across `920` `*_calibration.md` reports on `origin/main` (`844` parsed) found `39` `EV_observed < 0`
(`4.6%`), `22` `EV_clean < 0` (`2.6%`), `18/39` scoring `p_actual == 0.0` despite `merged_commits > 0`, and `396/844`
(`46.9%`) carrying a nonzero `EV_pred` residual averaging **`+10.09`** (masking raw negative-EV micro-slices).

Every negative-EV PR is classified into one of five root-cause buckets and fed back into intake, slicing, routing, and
calibration:

- **`wrong_problem`** (low intrinsic value / premature churn) → tighten `backlog_triager` & `solution_architect`
  reject/defer rules.
- **`under_bundled`** (fixed 5-stage overhead dominates small `Impact <= 15` edits) → bundle sibling hygiene/sweep items
  in `intent_drafter` & `backlog_triager`.
- **`wrong_tier_or_runner`** (slow local or heavy frontier model on mechanical work) → adjust tier/runner routing.
- **`execution_drag`** (high rework/tokens/runtime or failure drag on a valid high-impact card) → trigger earlier
  decomposition/preflight checks and tighter stage budgets.
- **`ev_model_distortion`** (phantom `+10.09` `EV_pred` residual, `p_actual == 0.0` on merged commits, or overly broad
  failure drag) → fix calibration physics/scoring so `EV_pred` and `EV_actual` match.

Closed-loop pipeline:

1. **Stage 2 pre-execution gate (`raw EV_pred <= 0`):** Refuse/pause Stage 3 when raw `p*I + μL − λS − C <= 0` unless
   bundled or explicitly overridden.
2. **Step 1 — `negative_ev_analyser` (forensic, read-only, `low`/`mid` tier):** On every negative-EV PR
   (`EV_observed < 0` or `EV_clean < 0`), traces all four upstream stages (**Intent → Plan → Execution → Review**) to
   attribute where and why value turned negative, appending a `negative_ev_trace` JSONL record under `holon-knowledge/`
   and rendering `## Negative-EV Post-Mortem` in `*_calibration.md` and the PR summary.
3. **Step 2 — `self_improvement_agent` (prescriptive, `mid`/`high` tier):** Consumes the `negative_ev_trace` plus recent
   ledger history (separating recurring defects from one-offs) and recommends concrete improvements (_what we could have
   done better_) mapped to owners — intake/bundling rules (`backlog_triager` / `intent_drafter`), EV gates, tier/runner
   routing, preflight checks, or draft `holon-agentic-coder` issues routed via `card_steward` (never silently mutating
   target code).
4. **Periodic fleet rollup (`retro_analyst`, `#1854`):** Aggregates `negative_ev_trace` records and
   `self_improvement_agent` proposals by origin and root-cause bucket to tune fleet thresholds, routing, and calibration
   bug filings.

---

## 4. Plane, Model-Tier & Runtime Telemetry Model

Every row appended to the unified `StageMetricsLog` carries:

| Field             | Values / Meaning                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| ----------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| `session_id`      | Unique identifier binding all turns and teardown of one slot run                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| `plane`           | `flow_orchestrator`, `slot_orchestrator`, `flow`, or `other_chat` (never collapsed into one unweighted sum; `orchestration` retained as a backward-compatible aggregate rollup)                                                                                                                                                                                                                                                                                                                  |
| `stage`           | `triage`, `draft`, `preflight_bootstrap`, `intent`, `plan`, `execute`, `review_ensemble`, `review_resolve`, `review_ci_wait`, `calibrate`, `conflict_resolve`, `resume_amend`, `acceptance_verify`, `post_pr_clean`, `slot_supervise`, `slot_triage_amend`, `slot_qa`, `slot_steer`, `specialist_<name>`, `orchestration`, `self_improvement`, `other_chats`, plus typed waits (`quota_cooldown`, `ci_wait`, `human_wait`, `overlap_slot_wait`, `github_rate_limit_wait`, `local_fallback_wait`) |
| `agent` / `model` | Exact runner and model id                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| `model_tier`      | `lowest`, `low`, `mid`, or `high`                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| `runtime`         | `hosted` or `local`                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| Token anatomy     | `tokens_in`, `tokens_out`, `cached_read_tokens`, `cache_write_tokens`, `reasoning_tokens`, peak context, compactions, coherence proxy savings                                                                                                                                                                                                                                                                                                                                                    |
| Speed & compute   | TTFT, decode time, prefill TPS, output TPS, tool-exec time split, active LLM vs. wait time                                                                                                                                                                                                                                                                                                                                                                                                       |
| Cost & yield      | Hosted USD/quota-unit cost (per-model, per-token-type), local inference compute-time, wasted-token %, first-pass yield, spend per merged PR / acceptance criterion / net LOC                                                                                                                                                                                                                                                                                                                     |
| System health     | Calibration predicted vs. actual, tool failure rate, GitHub GraphQL/REST calls, quota hits, fallbacks (`fallback_from`, `fallback_reason`), `clean_shutdown: bool`                                                                                                                                                                                                                                                                                                                               |

### 4.1 Per-Slot Ordered Fallback Chains (`hac#1848`)

Each `SlotRow` in `slot-table.json` keeps its primary `agent`, `model`, `runner_class`, and `env_var_names` fields and
adds an optional backward-compatible `fallback_chain`: an ordered list of
`{agent, model, runner_class, env_var_names?, on?: ["quota", "network", "outage"]}` entries (defaulting `on` to all
three transient triggers). The effective chain is `[primary, *fallback_chain]` — for example
`antigravity-agent/gemini-4-neon (hosted)` → `antigravity-agent/gemini-4-carbon (hosted)` →
`claude-agent/claude-opus-5-5 (hosted)` → `pi-agent/<local-model> (local)`.

- **Shared cooldown & outage registry (`resilience/`):** when one slot records a quota reset or network/provider outage
  for `(agent, model)`, peer slots skip directly past that unhealthy entry instead of burning duplicate failed turns.
- **Strict trigger scope:** fallback fires only on `quota`, `network`, or `outage` failures — never on deterministic
  code/test failures, admission overlaps, touch-set violations, or schema errors.
- **Mid-flow continuity:** fallback cleanly tears down the failed session (`#1787`), switches to the next healthy entry,
  and resumes from the existing checkpoint, branch, and PR (zero re-cut).
- **Local fallback admission cap:** hosted slots falling back to a `local` backend share the host's local concurrency
  cap plus `max_cpu_load` / `min_free_memory_mb` checks; overflow slots park in `local_fallback_wait`.
- **Auto-promotion back to primary:** once a higher-priority backend's cooldown/outage clears, the slot automatically
  promotes back to it at the next stage boundary (and on the next card), never staying stuck on fallback.
- **Attribution:** every stage attempt records actual `(agent, model, tier, runner_class)`, `fallback_from`, and
  `fallback_reason` so hosted cost and local TPS stay accurate across mid-flow runner switches.

---

## 5. Complete Script-by-Script Audit & Porting Matrix

### 5.1 Existing Engine Modules (`apps/sandbox-executor`, 43 + 28 files) → Extract in Card 1 (`hac#1786`)

| Source Path                                                                                                                                                                                                                                                                                                                                                             | Action                                                               | Destination                                                                                     |
| ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------- |
| `orchestration/slot_*.py`, `work_queue.py`, `card_moves.py`, `flow_exit.py`, `flow_lease.py`, `flow_supervision.py`, `github_budget.py`, `host_limits.py`, `launch_ledger.py`, `stage_budgets.py`, `stage_metrics.py`, `metrics_summary.py`, `token_telemetry.py`, `transient_recovery.py`, `superseded_*.py`, `issue_coverage.py`, `static_launch_check.py` (43 files) | Extract (keep compat re-exports in `sandbox_executor.orchestration`) | `apps/slot-orchestrator/src/slot_orchestrator/core/`, `telemetry/`, `readiness/`, `post_merge/` |
| `cli/commands/watch_slots*.py`, `slot_metrics.py`, `watch_merges.py`, `launch_check.py`, `admission_check.py`, `_launch_check_gates.py`, `flow_runs.py`, `flow_status.py`, `flow_watchdog.py`                                                                                                                                                                           | Move CLI wiring (delegate via `holon` top-level entry point)         | `apps/slot-orchestrator/src/slot_orchestrator/cli/`                                             |
| `cli/commands/flow*.py`, `_flow_*.py` (single-flow Stages 1–5)                                                                                                                                                                                                                                                                                                          | Stay in `apps/sandbox-executor`                                      | `apps/sandbox-executor`                                                                         |

### 5.2 Harness `.agents/scripts/` (100 files)

| Group (Count)                       | Files                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | Action                                                                        | Destination / Card                             |
| ----------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | ----------------------------------------------------------------------------- | ---------------------------------------------- |
| Launch readiness (17)               | `launch_readiness.py`, `launch_readiness_assumptions.py`, `launch_readiness_budget_check.py`, `launch_readiness_checks.py`, `launch_readiness_companions.py`, `launch_readiness_compatibility.py`, `launch_readiness_gates.py`, `launch_readiness_holders.py`, `launch_readiness_hygiene.py`, `launch_readiness_parked.py`, `launch_readiness_paths.py`, `launch_readiness_prototype.py`, `launch_readiness_prototype_report.py`, `launch_readiness_ratchets.py`, `launch_readiness_reserved.py`, `launch_readiness_resume.py`, `launch_readiness_scope.py`, `launch_readiness_symbols.py` _(18 incl. entrypoint)_ | **Port**                                                                      | `readiness/` — Card 3 (`hac#1788`)             |
| Resume preflight (1)                | `resume_preflight.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              | **Port**                                                                      | `readiness/` — Card 3 (`hac#1788`)             |
| Prototype helpers (4)               | `prototype_imports.py`, `prototype_patch.py`, `prototype_references.py`, `local_proto_runner.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | **Retire** (superseded by static-only drafting rule, `meta#374`)              | Retire in Card 8 (`hac#1794`)                  |
| Post-merge prune & sync (7)         | `post_merge_prune.py`, `post_merge_prune_heads.py`, `post_merge_prune_intents.py`, `post_merge_prune_plans.py`, `post_merge_prune_superseded.py`, `sync_main.py`, `image_build_guard.py`                                                                                                                                                                                                                                                                                                                                                                                                                           | **Port**                                                                      | `post_merge/` — Card 4 (`hac#1789`)            |
| PR/CI/batch readiness (11)          | `combined_check.py`, `combined_check_ci.py`, `combined_check_classify.py`, `main_ci_check.py`, `main_ci_check_issues.py`, `main_ci_check_model.py`, `main_ci_check_runs.py`, `pr_readiness.py`, `pr_readiness_evaluate.py`, `pr_readiness_report.py`, `batch_ledger.py`                                                                                                                                                                                                                                                                                                                                            | **Port**                                                                      | `post_merge/` — Card 4 (`hac#1789`)            |
| Batch ledger commit (1)             | `batch_readiness_commit.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | **Retire / Harness-only** (writes harness batch ledger)                       | Stays in harness until retirement              |
| Board, cards & invariants (9)       | `archive_old_project_done.py`, `check_board_invariants.py`, `check_ready_prs_in_review.py`, `flow_card.py`, `gh_card_intent.py`, `gh_card_parse.py`, `gh_cross_host_checkpoint.py`, `issue_ref.py`, `project_cards.py`                                                                                                                                                                                                                                                                                                                                                                                             | **Port**                                                                      | `queue/` — Card 5 (`hac#1790`)                 |
| Slot keeper (6)                     | `slot_keeper.py`, `slot_keeper_holds.py`, `slot_keeper_launch_log.py`, `slot_keeper_lifecycle.py`, `slot_keeper_queue.py`, `slot_keeper_wake.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                   | **Retire** (superseded by `apps/slot-orchestrator` core + `queue/`)           | Retire in Card 8 (`hac#1794`)                  |
| Polling watchers (6)                | `event_watcher.py`, `event_watcher_github.py`, `event_watcher_log.py`, `merge_queue_watcher.py`, `merge_queue_watcher_gh.py`, `merge_queue_watcher_post.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                        | **Replace** with Event Hub (`hac#824`)                                        | Retire in Card 8 (`hac#1794`)                  |
| Utilisation, suite lock & wait (3)  | `check_slot_utilisation.py`, `suite_lock.py`, `wait_for.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        | **Port**                                                                      | `telemetry/` (Card 6) & `resilience/` (Card 7) |
| Model probe & briefs (3)            | `lowest_model.py`, `make_brief.py`, `check_flow_states.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | **Port** subset (`lowest_model`, flow state check) / retire `make_brief`      | `core/` & `sessions/` (Cards 1–2)              |
| Git guards & ledger (6)             | `git_guard.py`, `git_guard_git.py`, `git_guard_main_worktree.py`, `git_guard_repl.py`, `audit_git_safety.py`, `ledger_promotion.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                | **Port** git guard to sandbox-only (`hac#1462`); promotion stays in `hac#887` | `hac#1462` / `hac#887`                         |
| Harness repo-local meta checks (25) | `check_audit_log.py`, `check_code_shape.py`, `check_coding_model.py`, `check_commit_replay.py`, `check_commit_trailers.py`, `check_failure_ledger.py`, `check_hac_home.py`, `check_main_worktrees.py`, `check_required_checks.py`, `check_self_explaining.py`, `check_test_commands.py`, `check_ty_pins.py`, `harness_bootstrap.py`, `harness_build.py`, `harness_commit.py`, `harness_lock.py`, `harness_root_guard.py`, `harness_shell.py`, `install_git_hooks.py`, `invariant_registry.py`, `pre_commit_check.py`, `staged_validation.py`, `stamp.py`, `timestamps.py`                                          | **Stay in harness** (govern harness git/docs/commits only)                    | Harness repo                                   |

### 5.3 Harness `.agents/skills/*/scripts/` (98 files)

| Skill (Count)                                | Files / Scope                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               | Action                                                   | Destination / Card                  |
| -------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------------- | ----------------------------------- |
| `clean_workspace` (7)                        | `clean_workspace*.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       | **Port** flow-artifact cleanup                           | `post_merge/` — Card 4 (`hac#1789`) |
| `post_pr_merge` (2)                          | `post_merge_cards.py`, `post_merge_next.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 | **Port**                                                 | `post_merge/` — Card 4 (`hac#1789`) |
| `flow_progress` (16)                         | `flow_progress*.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | **Port** (`holon slot-status`, Event Hub backed)         | `status/` — Card 8 (`hac#1794`)     |
| `prioritise_issues` (6)                      | `prioritise_issues*.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     | **Port**                                                 | `queue/` — Card 5 (`hac#1790`)      |
| `run_247` (2)                                | `limit_reset.py`, `watch_limits.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         | **Port**                                                 | `resilience/` — Card 7 (`hac#1793`) |
| `holon_flow` (34)                            | `flow_quota*.py`, `flow_outage.py`, `flow_fallback.py`, `flow_recovery.py`, `flow_transient_recovery.py`, `host_power.py`, `host_sleep.py`, `notify_ntfy.py` (9) → **Port** to `resilience/`; `flow_registry.py`, `flow_control.py`, `flow_state.py`, `flow_process.py`, `flow_docker.py`, `flow_env.py`, `flow_gates.py`, `flow_base_ci.py`, `flow_batch_readiness.py`, `flow_failure.py`, `flow_holon_check.py`, `flow_issue_only.py`, `flow_local_cap.py`, `flow_resume_hint.py`, `flow_runs.py`, `flow_target.py`, `flow_worktree.py`, `gh_retry.py`, `runner_image.py` (19) → **Merge into `core/` & `sessions/`**, retiring `run_holon_flow.py` (`meta#353`); `intent_coverage*.py` (5) → **Unify** with `readiness/` | **Port / Merge / Retire**                                | Cards 1, 2, 3, 7, 8                 |
| `ecosystem_audit` (28)                       | `orchestrator_tokens.py`, `flow_attempts.py`, `flow_log_signals.py`, `measure_slice_economics.py`, `gh_pr_timeline.py` (5) → **Port** to `telemetry/` (Card 6); remaining 23 audit/AST/report scripts → **Stay in harness** (or port later under `meta#526`)                                                                                                                                                                                                                                                                                                                                                                                                                                                                | **Partial Port**                                         | Card 6 (`hac#1792`) / `meta#526`    |
| `install_holon` (1), `install_coherence` (1) | `install_holon.py`, `install_coherence.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  | **Invoke** safely from `post_merge/` (`meta#81`)         | Invoked by Card 4 (`hac#1789`)      |
| `resolve_conflict` (1)                       | `resolve_known.py`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          | **Stay / Reuse** by engine conflict resolver (`hac#889`) | `apps/sandbox-executor`             |

### 5.4 Target `holon-agentic-coder/scripts/` (54 files)

All 54 files in `holon-agentic-coder/scripts/` are **repo-local CI, hygiene, and ratchet tools** (module budgets,
self-explaining diffs, shallow wrappers, bookkeeping gates, CI durations/timings, macOS relevance, ledger checks,
prettier pins, sharding, pre-commit checks). They **stay in `scripts/`** so CI workflows and local contributors can run
them independently; `apps/slot-orchestrator` invokes only the relevant ones as subprocesses during `readiness/` and
`post_merge/` (e.g., `check_module_budgets.py`, `check_ledger_rows_append_only.py`, `ci_timing_gate.py`).

---

## 6. Sequenced Roadmap (Cards under `holon-agentic-coder#1773`)

| Order | Card                                                                               | Priority | Deliverable                                                                                               | Depends On                |
| ----: | ---------------------------------------------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------- | ------------------------- |
|     1 | [hac#1786](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1786) | P0       | Scaffold `apps/slot-orchestrator` workspace package & extract `sandbox_executor/orchestration`            | —                         |
|     2 | [hac#1787](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1787) | P0       | Bounded LLM session lifecycle (`session_id`, explicit teardown, `clean_shutdown`)                         | `#1786`                   |
|     3 | [hac#1788](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1788) | P0       | Port `launch_readiness*` (18) & `resume_preflight` into `readiness/`                                      | `#1786`                   |
|     4 | [hac#1789](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1789) | P0       | Promote `post-pr-merge` & workspace cleanup into deterministic `post_pr_clean` stage                      | `#1786`, `#824`           |
|     5 | [hac#1790](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1790) | P1       | Port Project #2 board sync, slicing, Done archiving & `prioritise_issues*` into `queue/`                  | `#1786`                   |
|     6 | [hac#1792](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1792) | P1       | Unified `plane`/`model`/`tier`/`runtime` telemetry, hosted cost, local TPS & waste in `telemetry/`        | `#1786`, `#1787`          |
|     7 | [hac#1793](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1793) | P1       | Port `run_247`, quota/outage recovery, suite lock, host power & notifications into `resilience/`          | `#1786`                   |
|     8 | [hac#1848](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1848) | P1       | Per-slot ordered agent/LLM fallback chains across hosted and local runners                                | `#1786`, `#1787`, `#1793` |
|     9 | [hac#1850](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1850) | P1       | Per-slot orchestrator LLM with isolated context and interactive `holon slot ask` / `holon slot steer`     | `#1786`, `#1787`          |
|    10 | [hac#1854](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1854) | P1       | 14 dedicated specialist subagents under Overall Flow Orchestrator (deterministic-first, bounded sessions) | `#1786`, `#1787`, `#1850` |
|    11 | [hac#1859](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1859) | P1       | Negative-EV analyser (Intent→Plan→Exec→Review) + self-improvement agent & Stage 2 `EV<=0` gate            | `#1786`, `#1792`, `#1854` |
|    12 | [hac#1794](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/1794) | P1       | Port `flow_progress*` (16) into `holon slot-status` & retire superseded harness scripts                   | Cards 2–11, `#824`        |

Cards 2, 3, 5, and 7 can run in parallel immediately after Card 1 (`#1786`) lands. Card 4 runs in parallel once `#1786`
and `#824` Event Hub land. Card 6 runs once `#1786` and `#1787` land. Card 8 (`#1848`) runs once `#1786`, `#1787`, and
`#1793` land. Card 9 (`#1850`) runs once `#1786` and `#1787` land (integrating with `#1792` and `#1848`). Card 10
(`#1854`) runs once `#1786`, `#1787`, and `#1850` land (integrating with `#1789`, `#1790`, `#1792`, and `#1848`). Card
11 (`#1859`) runs once `#1786`, `#1792`, and `#1854` land (related to `#899`). Card 12 (`#1794`) closes out the
migration once parity is verified in CI.
