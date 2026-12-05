---
# holon-agentic-coder-ref-metadata-0684
title: "HAC: split agent_defaults.py below 350L and entrypoint/review_loop.py below 800L"
status: completed
type: task
priority: normal
created_at: 2026-12-03T13:34:09Z
updated_at: 2026-12-05T10:06:01Z
---

## Notes

### Evidence (2026-12-03 fifth-merge audit, `holon-agentic-coder@ca57b27f07`)

- `PR #495` (`0785a9832`) added lazy model capability resolution to
  `apps/sandbox-executor/src/sandbox_executor/agent_defaults.py`, growing it from `343` lines to **`352` lines** (`+2L`
  above the `350L` default cap). That caused a new baseline latch regression in `ecosystem_audit.py`:
  `codebase.src.files_over_350` regressed **`21 -> 22`** (`+1` vs latched baseline `21`) and masked its previously stale
  `494L` budget override.
- `PR #507` (`73540f2ce`) decomposed `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py`
  (`CC 29 -> 17`, removing `# noqa: C901, PLR0915`), **but** grew the module from `845` lines to **`904` lines** (`9`
  lines shy of its `913L` override, pushing `codebase.src.files_over_900` from `2 -> 3` alongside `flow/review/loop.py`
  `944L` and `env_registry.py` `911L`).
- Neither file is covered by `0677` (which targets `CC <= 15`, already satisfied by `agent_defaults.py` `max_cc=4`), nor
  `0489` Step 3 (`301–350L` modules without overrides).

### Proposed Change

1. Extract static model-capability/effort mapping tables or runner-default helpers from `agent_defaults.py` into a
   cohesive sibling leaf module (keeping `__getattr__` and public exports compatible) so `agent_defaults.py` drops
   `<= 300L` (fixing the `src.files_over_350` regression `22 -> 21`).
2. Split CLI option parsing / mode dispatch helpers from `entrypoint/review_loop.py` (`904L`) into a cohesive sibling
   module under `entrypoint/` so `entrypoint/review_loop.py` drops `<= 650L` (reducing `src.files_over_900` `3 -> 2`),
   with budget override follow-up coordinated under `0489`/`0585`.

### Expected Gain & Cost

- Clears the `src.files_over_350` baseline latch regression (`22 -> 21`), cuts `src.files_over_900` (`3 -> 2`), and
  improves Aspect 2 (`Modularity, Cohesion & File Sizing`).
- Cost: two small move-only/cohesive splits delivered via Holon flow.

## Acceptance Criteria

- [x] `apps/sandbox-executor/src/sandbox_executor/agent_defaults.py` is `<= 300` lines while preserving all public
      exports and `RUNNER_CAPABILITIES` compatibility.
- [ ] `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py` is `<= 650` lines with `CC <= 15` and
      nesting `<= 4`.
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 ([PR #518](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/518), merged into `main` as
  `98a8d21a33` at `2026-12-03T22:49:01Z`, `hac-split-agent-defaults`):** Completed all 5 stages (`antigravity-agent` /
  `gemini-4-neon`, re-cut after `CF-0103` with `agent_id.py` + `local_llm.py` cycle edge break + `agent_capabilities.py`
  extraction). Verified via `pr_readiness.py 518 --record` (`READY`, head `cd283d4531`, consensus `APPROVED` on
  `7165d9bb`, `18/18` CI `SUCCESS`, calibration at
  `plans/I-1796307505-hac-split-agent-defaults/P-1796307527-ANA-G4N_calibration.md`, Predicted EV `32.40`, Actual EV
  `41.19`, ΔEV `+8.79`). Worktree `flow-hac-split-agent-defaults`, local/remote branches, and state file pruned;
  `entrypoint/review_loop.py` (`904L -> <= 650L`) stays queued for Slice 2.
- **Slice 2 (Slot 2 backfill, `hac-split-review-loop-entry`):** Queuing `holon flow` with
  `todo/intent-0684-hac-split-review-loop-entry.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0684.json`) to extract `entrypoint/review_loop_prompt.py` and `entrypoint/review_loop_commit.py`
  (`<= 250L` each), slim `entrypoint/review_loop.py` `904L -> <= 650L`, decompose `_validate_mounted_workspace` to
  `CC <= 15`, and add `tests/test_review_loop_modules.py` (`0` overlap across all active flows and open READY PRs).

Slice 2 delivered via [HAC PR #568](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/568) (`ed8797c7ac`),
merged 2026-12-05: `entrypoint/review_loop.py` is 615 lines (<= 650) with validation decomposed; slice 1
(agent_defaults.py) was PR #518. all 5 stages completed, `pr_readiness.py --record` = `READY` (consensus, calibration
and CI gates ok).
