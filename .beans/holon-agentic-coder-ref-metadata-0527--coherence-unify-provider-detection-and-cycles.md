---
# holon-agentic-coder-ref-metadata-0527
title: "Unify provider detection, make ProviderFormat extensible, and break import cycles"
status: completed
type: task
priority: high
tags:
  - holon-coherence
  - architecture
  - extensibility
  - refactor
created_at: 2026-11-26T13:35:00Z
updated_at: 2026-12-05T11:53:53Z
---

## Problem

Provider detection logic is duplicated and already diverges between the proxy addon and the provider registry. Extending
`holon-coherence` with a new LLM provider requires editing closed `Literal` types and hardcoded provider branches across
multiple modules, while circular imports connect `parsers/` ↔ `providers/` and `commands/docker_ops.py` ↔
`commands/endpoints.py`.

## Evidence

- `src/holon_coherence/proxy/addon.py:82-126` (`detect_provider`) vs `src/holon_coherence/providers/__init__.py:69-115`:
  disagree on `"claude"` model and `"system"`-vs-`"messages"` detection precedence.
- `src/holon_coherence/providers/base.py:10`: closed `ProviderName = Literal["anthropic", "openai", "gemini"]`;
  `ProviderFormat` lacks a `matches(url, payload)` seam; concrete providers nominally inherit from `Protocol`.
- `src/holon_coherence/parsers/sse.py:44-57`: hardcoded `KNOWN_PROVIDERS` omits `ollama`/`vllm`.
- `src/holon_coherence/proxy/routing.py:78-86`, `src/holon_coherence/proxy/steps/clean_payload.py:54-58`: branch on
  provider name strings; `src/holon_coherence/hybrid_cache.py:173-175` ignores its `provider` parameter.
- Import cycles: `parsers/tokens.py:84` and `parsers/sse.py:58,64` deferred-import `providers.get_provider`;
  `commands/docker_ops.py:24-25,122` ↔ `commands/endpoints.py:6-10`; sibling imports from `providers/anthropic.py` in
  `providers/openai.py:11` and `providers/gemini.py:11`.
- Newly surfaced AST cycle (`c26a0c1` audit): `payload_cleaner(2) <-> providers(4)` bidirectional package cycle
  (`src/holon_coherence/payload_cleaner.py` ↔ `src/holon_coherence/providers/`).
- Duplicate `in_container` helper in `src/holon_coherence/host_local.py:218-219` and
  `src/holon_coherence/container/lifecycle.py:153-154`.

## Proposed Change

1. Move shared message/turn helpers (`merge_consecutive_roles`, etc.) into a leaf `providers/_common.py` module and use
   structural `Protocol` typing instead of inheriting from `ProviderFormat`.
2. Add a `matches(url, payload)` (and capability/header hooks) seam to `ProviderFormat` so `detect_provider` delegates
   to a single registry-ordered lookup and `KNOWN_PROVIDERS` is derived dynamically from the registry (covering
   `ollama`/`vllm`).
3. Break all import cycles (`parsers/` ↔ `providers/`, `payload_cleaner` ↔ `providers/`, and `commands/docker_ops.py` ↔
   `commands/endpoints.py`) and add an acyclic-import boundary test.
4. Consolidate `in_container` into a single shared helper.

## Acceptance Criteria

- Exactly one provider-detection code path exists across `proxy/addon.py` and `providers/`.
- Zero circular imports remain between `parsers/`, `payload_cleaner`, `providers/`, and `commands/` (verified by an
  automated import test).
- Registering a new provider via `register_provider()` requires no core `Literal` or string `if/elif` edits.

## Notes

- Target repository: `holon-coherence` (evaluated at `HEAD 18084f3`).
- Source: 2026-11 ecosystem architecture & source-code review (`docs/ecosystem-audit-report-2026-11.md`).
- Audit refresh (`2026-11-27`, `ce39bf34d`): PR `#63` (`0524` slice 1) added a new bidirectional cycle
  `commands <-> container` (`4 <-> 3`: `container/lifecycle.py:443,468,494` imports `commands.web_token`), and PR `#61`
  added a `TYPE_CHECKING` back-edge `reduction_passes -> payload_cleaner` (`1 <-> 1`). Move `web_token` helpers into
  `container/` or a shared leaf and include both edges in the acyclic-import boundary test (coordinated with Bean
  `0621`).
- Audit refresh (`2026-11-27`, `4a02926b`): Live root+subpackage AST scan also surfaced a fifth bidirectional cycle
  `hybrid_cache (1) <-> proxy (1)` (`src/holon_coherence/hybrid_cache.py:35` imports `holon_coherence.proxy.scrubbing`
  <-> `src/holon_coherence/proxy/addon.py:11` imports `holon_coherence.hybrid_cache`). Note
  `tests/test_import_cycle_ratchet.py` (`#76`) currently inspects subpackages only (extending to root modules tracked in
  Bean `0632`). `0527` slice 1 (`coherence-provider-format-seam`) hit `CF-0061` on pre-`#77` branch `334357d` and was
  re-cut onto `4a02926b`.

## Flow

- **Progress (`2026-11-27`):** [PR #84](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/84)
  (`coherence-provider-format-seam`, merge commit `71d46b44`, `Predicted EV 2.63 / Actual EV 5.70 / ΔEV +3.07`) merged
  into `main`, extracting `src/holon_coherence/providers/_common.py`, adding structural `ProviderFormat.matches()` in
  `providers/base.py`, unifying detection/lookup across `providers/registry.py`, `proxy/addon.py`, and
  `proxy/routing.py`, deriving `KNOWN_PROVIDERS` dynamically in `parsers/sse.py`, breaking the `parsers/` ↔ `providers/`
  import cycle, and adding tests in `tests/providers/test_provider_format_seam.py`. Bean remains `in-progress` because
  remaining import cycles (`commands/docker_ops.py` ↔ `commands/endpoints.py`, `payload_cleaner` ↔ `providers/`,
  `commands` ↔ `container`, `hybrid_cache` ↔ `proxy`) and `in_container` consolidation remain open.
- **Progress (`2026-11-27`):** Slice 2 (`coherence-commands-cycle`,
  [PR #87](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/87), merge commit `3a10087c21`, head `800aa7d3`,
  review `APPROVED` on `088e102f`, `10/10` CI `SUCCESS`, Stage 5 calibration
  `plans/I-1795795465-coherence-commands-cycle/P-1795795544-ANA-G4N_calibration.md`, `ΔEV +0.30`) merged into `main`,
  breaking the `commands <-> container` bidirectional import cycle by moving `web_token` helpers into
  `src/holon_coherence/container/web_token.py`.
- **Progress (`2026-11-27`):** Slice 3 (`coherence-docker-endpoints`,
  [PR #92](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/92), merge commit `596a7367a6`, head `a261b10f`,
  review `APPROVED` on `3f4a9f4b`, `10/10` CI `SUCCESS`, Stage 5 calibration
  `plans/I-1795799828-coherence-docker-endpoints/P-1795799850-ANA-G4N_calibration.md`,
  `Predicted EV -0.77 / Actual EV 0.28 / ΔEV +1.05`) merged into `main`, breaking the
  `commands/docker_ops.py <-> commands/endpoints.py` circular import. Bean remains `in-progress` for remaining
  `payload_cleaner` <-> `providers/` `TYPE_CHECKING` back-edges, `hybrid_cache` <-> `proxy` cycle, and `in_container`
  consolidation.
- **Progress (2026-12-01):** [PR #97](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/97)
  (`coherence-cleaner-protocol`, merge commit `b1baf074`, head `d4eee22d`, review `APPROVED`, calibration `ok`) merged
  into `main`, adding the structural `ContextCleaner` Protocol in `providers/base.py` so `providers/` and
  `reduction_passes.py` no longer import `payload_cleaner`. Remaining before close: `tests/test_import_cycle_ratchet.py`
  still baselines `payload_cleaner <-> providers` (2/4) and `reduction_passes <-> payload_cleaner` (1/1), so the
  zero-cycle acceptance item is not enforced by an automated test yet; `hybrid_cache <-> proxy` (1/1) remains open. Bean
  stays `in-progress`.
- **Progress (2026-12-03):** [PR #104](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/104)
  (`coherence-hybrid-cache-cycle`, merge commit `28507d4335afa0c2f27c76505ea9e9f3fab3a247`, head `dabc899bad`,
  `2026-12-03T02:42:12Z`, `pr_readiness.py 104 --record` = `READY`, `APPROVED` on `57fc42cd`, `10/10` CI `SUCCESS`,
  calibrated at `plans/I-1796129536-coherence-hybrid-cache-cycle/P-1796129558-CLA-CO5.5_calibration.md`) merged into
  `main`, extracting `src/holon_coherence/scrubbing.py`, breaking the `hybrid_cache <-> proxy` cycle, and dropping
  `tests/test_import_cycle_ratchet.py:BASELINE_CYCLE_EDGES` to `{}`; pruned worktree
  `flow-coherence-hybrid-cache-cycle`. Bean stays `in-progress` for `1` remaining module-level AST cycle reported by
  `ecosystem-audit` (`cycles=1` at `28507d433`) and `in_container` consolidation (deferred while focusing on
  `holon-agentic-coder`).

- Progress (`2026-12-05T10:05:49Z`):
  [coherence PR #114](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/114) (`e94576c28f`)
  (`coh-provider-format`, READY) merged 2026-12-05: last module-level cycle (`commands/docker_ops.py` package import)
  broken, AST/Tarjan test `tests/test_module_import_cycles.py` pins zero SCCs, `route_local_target` local-protocol
  adaptation is registry-driven. Remaining for AC 3: `payload_cleaner.py` `_is_clean_user_message` still branches on
  `provider == "gemini"`/`"anthropic"` (legacy wrapper, overlaps 0530 shim retirement).
- Progress (`2026-12-05T11:27:03Z`): verified on coherence `origin/main` `a58dc6d`: AC 1 (PR #84) and AC 2 (PR #114)
  delivered; AC 3 open only for `payload_cleaner.py` `JSONContextCleaner._is_clean_user_message`, which has zero callers
  in `src/` and `tests/` (dead code; AST scan finds no other provider-name string compare in `src/`). Flow
  `coh-provider-name-branch-guard` (claude-agent/opus) launched: deletes the dead method and adds an allowlist-free AST
  guard `tests/providers/test_no_provider_name_branches.py`. The "2 unimported packages" note is an audit false
  positive: `proxy.normalise` and `proxy.translation` are imported via their submodules by `mitm_addon.py`,
  `proxy/__init__.py` and `proxy/steps/*`; metric bug logged as bean 0738, no coherence change needed.
- Progress (`2026-12-05T11:35:48Z`):
  [coherence PR #123](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/123)
  (`coh-provider-name-branch-guard`, head `cb43bdff`) READY: review APPROVED 3/3 on iteration 1 (0 findings, 0 nits),
  calibrated (`plans/I-1796469825-coh-provider-name-branch-guard/P-1796469848-CLA-CO5.5_calibration.md`, Predicted EV
  -0.03 / Actual EV 0.14), 12/12 CI SUCCESS, MERGEABLE/CLEAN. Closes AC 3 on merge; awaiting maintainer merge.

## Resolution

Delivered via [PR #123](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/123) and merged into `main`
(`f8e80b4`, 2026-12-05T11:46:46Z), completing the slices #84, #87, #92, #97, #104 and #114:

- **Key Architectural Deliverables**: AC 1 single provider-detection path (#84); AC 2 zero import cycles pinned by
  `tests/test_module_import_cycles.py` (#114) and `tests/test_import_cycle_ratchet.py` (#104); AC 3 #123 deleted the
  dead `JSONContextCleaner._is_clean_user_message` (last provider-name string branch) and added the allowlist-free AST
  guard `tests/providers/test_no_provider_name_branches.py`. The audit's "2 unimported packages" item
  (`proxy.normalise`, `proxy.translation`) was a false positive of the audit metric, fixed in bean 0738 (re-measured 0).
  `in_container` consolidation was a proposed change, not an acceptance criterion.
- **Verification & Tests**: `pr_readiness.py 123 --record` READY: head `d72f92c1`, APPROVED on `f97a94b0`, 12/12 CI
  SUCCESS; main CI green on the sweep head (`main_ci_check.py`).
- **Holon Flow Traversal**: flow `coh-provider-name-branch-guard` ran all 5 stages; calibration
  `plans/I-1796469825-coh-provider-name-branch-guard/P-1796469848-CLA-CO5.5_calibration.md` (Predicted EV -0.03 / Actual
  EV 0.14).
