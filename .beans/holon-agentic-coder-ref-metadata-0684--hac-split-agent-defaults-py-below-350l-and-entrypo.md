---
# holon-agentic-coder-ref-metadata-0684
title: "HAC: split agent_defaults.py below 350L and entrypoint/review_loop.py below 800L"
status: in-progress
type: task
priority: normal
created_at: 2026-12-03T13:34:09Z
updated_at: 2026-12-03T14:16:05Z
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

- [ ] `apps/sandbox-executor/src/sandbox_executor/agent_defaults.py` is `<= 300` lines while preserving all public
      exports and `RUNNER_CAPABILITIES` compatibility.
- [ ] `apps/sandbox-executor/src/sandbox_executor/entrypoint/review_loop.py` is `<= 650` lines with `CC <= 15` and
      nesting `<= 4`.
- [ ] `uv run pytest` and `uv run task lint` pass with self-explaining code.

## Resolution

- **Slice 1 (launched in Slot 4, `hac-split-agent-defaults`):** Launched `holon flow` with
  `todo/intent-0684-hac-split-agent-defaults.json` (`antigravity-agent` / `gemini-4-neon`,
  `todo/intent-coverage-0684.json`) targeting `apps/holon-agentic-coder/main` to extract model-capability and
  normalisation helpers into pure leaf module `apps/sandbox-executor/src/sandbox_executor/agent_capabilities.py` so
  `agent_defaults.py` drops from `352L` to `<= 300L` (zero shallow wrappers, lazy `RUNNER_CAPABILITIES` preserved, tests
  in `tests/test_agent_capabilities.py`). `entrypoint/review_loop.py` (`904L -> <= 650L`) stays deferred to Slice 2
  behind `PR #514` (`0677` s2). `holon intent-check` = 0 missing, 0 warnings; `coverage_refusal = None`; 0 overlap
  across all active/open intents.
  - **Stage 2 Re-cut (`CF-0103`):** First plan (`P-1796306936-ANA-G4N`) halted on `plan_touch_set_out_of_scope` after
    discovering pre-existing SCC edge `local_llm.py:92 -> agent_defaults` in `test_import_cycle_ratchet.py`. Updated
    `todo/intent-0684-hac-split-agent-defaults.json` to include `agent_id.py (new)` (zero-dependency
    `normalise_agent_id`), `local_llm.py` (`858/859L` 0-net-line import swap breaking `local_llm -> agent_defaults`),
    and `tests/test_dry_normalization_numstat.py`, cleaned aborted worktree/branches, and relaunched Slot 4.
