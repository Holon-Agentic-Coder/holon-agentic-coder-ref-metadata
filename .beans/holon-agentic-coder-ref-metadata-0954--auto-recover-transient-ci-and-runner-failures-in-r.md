---
# holon-agentic-coder-ref-metadata-0954
title: "Auto-recover transient CI and runner failures in run_holon_flow.py without coordinator LLM turns"
status: completed
type: task
priority: high
tags:
  - harness
  - self-improvement
  - resilience
  - holon-flow
created_at: 2026-12-13T22:34:54Z
updated_at: 2026-12-13T22:47:46Z
---

## Notes

Requested by the maintainer (2026-12-13) after PR `#806` (`0933` `hac-retire-mypy-v2`) halted in Stage 4 despite 3/3
unanimous `APPROVED (0/0/0)` and 17/18 CI green solely due to a transient GitHub Actions Cache export 404
(`ERROR: not_found`) in `Docker Build/build` followed by a transient resolver `Connection error.`. Recovering required
manual coordinator inspection, `gh run rerun <run> --failed`, and resuming `--from-stage review` — all deterministic
pattern matching.

HAC home: `apps/sandbox-executor/src/sandbox_executor/flow/review/` (and `flow/launcher/`).

## Acceptance

- [x] `run_holon_flow.py` (and its extracted recovery helper) inspects failed Stage 4 exits and CI check logs for known
      transient infrastructure signatures: GitHub Actions Cache export `ERROR: not_found`, capacity-cancelled runner
      jobs (zero steps), and local/hosted runner `Connection error.` / network disconnects.
- [x] On a matched transient CI failure, it triggers `gh run rerun <run_id> --failed`, waits bounded for the rerun, and
      auto-resumes `--from-stage review` up to a configurable retry cap (default 2) without waking the coordinator LLM.
- [x] Non-transient code/test/scope failures never auto-rerun and halt immediately as before.
- [x] Unit tests under `uv run pytest` cover each transient pattern, bounded retry exhaustion, and fail-closed refusal
      on real code/scope failures.
- [x] Code is self-explaining: no docstrings and no comments except `# why:`.

## Resolution

Implemented `.agents/skills/holon_flow/scripts/flow_transient_recovery.py` (250L) and wired bounded Stage 4/CI transient
auto-recovery (`--transient-retry-cap`, default 2) into `.agents/skills/holon_flow/scripts/run_holon_flow.py`. Added
unit tests in `tests/test_flow_transient_recovery.py` covering GHA cache `ERROR: not_found`, capacity-cancelled
zero-step CI jobs, resolver `Connection error.` disconnects, bounded retry exhaustion, and fail-closed refusal on
code/test/scope/non-review failures.
