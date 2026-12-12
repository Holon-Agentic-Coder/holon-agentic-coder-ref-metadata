---
# holon-agentic-coder-ref-metadata-0921
title: "Coherence: proxy pipeline steps depend on a typed ProxyAddon protocol and a generic StepSpec instead of Any"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - extensibility
created_at: 2026-12-10T10:48:28Z
updated_at: 2026-12-10T13:09:10Z
---

## Notes

Aspect 6 (Extensibility and seams, Coherence 9.4; the rubric asks for Protocol-typed plug-in seams). On Coherence main
`a835388` the proxy step pipeline is typed Any end to end: `_FlowContext.addon: Any`,
`StepSpec.fn: Callable[[Any], Outcome]`, `run_steps(ctx: Any)`, and steps reach undeclared addon members through getattr
(`_base_wire_log_dir`, `default_passive`) or on an Any (`intercept_request_with_stats`).

Fix: `RequestInterceptor` and `ProxyAddon` Protocols in steps/base.py, a generic `StepSpec[ContextT]`, typed
run_steps/run_guarded and pipelines, attribute reads instead of getattr, `_base_wire_log_dir` initialised in
MitmproxyAddon, and a seam test. mitm_addon.py (held) untouched; flow stays Any. HAC home: HAC's own plug-in seams (HAC
0794).

- 2026-12-10T10:56:10Z: Intent drafted: todo/intent-0921-coh-proxy-step-seam.json (slug coh-proxy-step-seam,
  holon-coherence), coverage todo/intent-coverage-0921-coh-proxy-step-seam.json. Prototype on COH main a835388 (patch
  todo/prototype-coh-proxy-step-seam.patch): 9 files (1 new), +179 -32, 1 concern (typed step seam). Full uv run task
  test 2691 passed, 9 deselected, 0 failed; ruff, ruff format, mypy, budget check green; changed modules mypy --strict
  clean. launch_readiness --bean 0921 exit 0, No overlap; holon intent-check missing only the new test file. Predicted
  EV 0.45 (COH scale), P(clean) 0.75, 1.3 slot-hours incl. 0.35 queue; F3 0.23, F4 0.15. mitm_addon.py (0918) untouched.
  Disjoint from 0918, 0917, coh-ledger-promotion-pr, 0919 and 0920. Not launched.
- 2026-12-10T12:47:35Z: PR #175 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/175), head
  a706ab456ec16a8e9258f9cc0ef6b277814323cc, approved (3 reviewers, opus), calibrated
  (plans/I-1796900299-coh-proxy-step-seam/P-1796900325-CLA-CO5.5_calibration.md on E-1796900545-CLA-CO5.5/calibrated),
  model claude-opus-5-5, CI 12/12 success, MERGEABLE/CLEAN, not draft
- 2026-12-10T13:07:06Z: PR #175 merged 2026-12-10T13:03:13Z (merge d5eda95d; main e25149d7 CI green on both PRs).
  Acceptance 1 (Protocols, generic StepSpec, no addon getattr) and 2 (tests/proxy/test_step_seam.py) are on origin/main.
  Acceptance 3 (mypy --strict, full suite) rests on PR #175 head CI 12/12 green; not re-run against origin/main, so the
  bean stays open for that confirmation.

## Acceptance

- [x] Proxy steps depend on declared RequestInterceptor and ProxyAddon Protocols and a generic StepSpec instead of Any,
      with no getattr reads of addon members.
- [x] A seam test proves MitmproxyAddon satisfies ProxyAddon and that a new step runs against any ProxyAddon without
      editing the addon.
- [x] Changed modules pass mypy --strict; no behaviour change; the full suite passes. Code is self-explaining: no
      docstrings and no comments except `# why:`.

## Resolution

Verified on Coherence origin/main e25149d7 (PR #175 merge d5eda95d) in a detached throwaway worktree:
`_FlowContext.addon` is `ProxyAddon`, `StepSpec[ContextT]`, `run_steps` and `run_guarded` are generic over the step
context, and no step reads an addon member through getattr (the remaining getattr reads are on the mitmproxy flow, which
stays Any by scope); tests/proxy/test_step_seam.py passes (5 passed); `uv run mypy --strict` on the 6 changed source
modules plus the seam test is clean; the full suite (`uv run task test` under suite_lock) passes, 2768 passed, 9
deselected; the PR diff adds no docstrings and only two `# why:` comments.
