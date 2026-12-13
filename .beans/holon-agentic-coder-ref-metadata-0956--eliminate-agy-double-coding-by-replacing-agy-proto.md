---
# holon-agentic-coder-ref-metadata-0956
title: "Eliminate AGY double-coding by replacing AGY prototype drafting with static AST checks or local-LLM Stage 1"
status: todo
type: task
priority: high
tags:
  - harness
  - self-improvement
  - holon-flow
  - tokens
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:35:36Z
---

## Notes

Requested by the maintainer (2026-12-13) after session transcript measurement showed 19 target-repo drafter subagents on
AGY `flash` consumed **`7.93M` uncached input + `336.99M` cache reads + `1.38M` output** (`26.8%` of total uncached
input and `30.9%` of total output across the session) coding full working `prototype-*.patch` files and running 15,000+
test suites _before_ local Qwen4 coded the exact same changes again inside `holon flow`.

Companion to bean `0590` (generate flow intents from beans inside Stage 1).

HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/intent_check/` (and `flow/launcher/`).

## Acceptance

- [ ] `launch_readiness.py` and `run_holon_flow.py` support a static-verified launch mode (default when running on local
      LLMs or when Stage 1 generates the intent per `0590`) that validates scope, AST import neighbours, companions,
      whole-tree ratchets, module budgets, and open-PR overlap without requiring an AGY-coded `prototype-*.patch` or a
      pre-launch full pytest run.
- [ ] When a pre-launch prototype _is_ desired for high-risk slices, drafting/prototyping can be delegated directly to
      the configured local runner (`--agent pi-agent --model <local-model>`) rather than AGY `flash`.
- [ ] Compatibility built in: existing `--prototype <patch>` verification remains supported side by side without
      breaking existing checks or tests.
- [ ] Unit tests under `uv run pytest` verify static-only readiness catches scope/companion/ratchet/overlap violations
      without a prototype patch while preserving `--prototype` checks when supplied.
- [ ] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution
