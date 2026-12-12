---
# holon-agentic-coder-ref-metadata-0849
title:
  "Coherence: split container/lifecycle.py (396 lines) below 350 by moving proxy readiness probing into
  container/proxy_readiness.py"
status: completed
type: task
priority: normal
tags:
  - holon-coherence
  - audit
  - modularity
created_at: 2026-12-08T23:21:27Z
updated_at: 2026-12-09T03:27:04Z
---

## Notes

Found by reading the Coherence findings of the fifth-merge audit `docs/ecosystem-audit-report-2026-12-08T22-10-34Z.md`
(Modularity 9.3, signal `>350=3`): `src/holon_coherence/container/lifecycle.py` is 396 lines on coherence `origin/main`
`c58132cf`, the largest production module. It holds the `ProxyLifecycle` orchestration and, separately, the HTTP
readiness probing (`_READINESS_PATHS`, `_READINESS_NETWORK_ERRORS`, `_Probe`, `_urlopen_no_proxy`,
`_probe_readiness_url`, `_probe_proxy_endpoints`, `_poll_until_ready`; lines 95-103 and 129-175), whose only caller is
`ProxyLifecycle.wait_until_ready`.

Proposed change: a behaviour-neutral move of the readiness probing into the new module
`src/holon_coherence/container/proxy_readiness.py` (public `poll_until_ready`), with the monkeypatch targets of the two
readiness test files updated. No budget file or ratchet edit: the override for `lifecycle.py` (611) only ratchets down
and the file stays above the 200 default, so no new stale override appears (bean `0637` is unaffected).

Measured (prototype in a throwaway detached worktree of `c58132cf`, removed afterwards): `lifecycle.py` 335 lines,
`proxy_readiness.py` 69 lines, ruff and mypy clean; 16 tests fail and only on patch targets (12 in
`tests/commands/test_start_proxy_ready.py`, 4 in `TestProxyLifecycleWaitUntilReady` of `tests/test_proxy_lifecycle.py`),
2580 pass. Does not fix a held-out benchmark task, so the open-task floor is not involved.

- 2026-12-08T23:24:47Z: Readiness (not launched): intent `todo/intent-0849-coh-split-proxy-readiness.json` (slug
  `coh-split-proxy-readiness`), touch set `src/holon_coherence/container/lifecycle.py`,
  `src/holon_coherence/container/proxy_readiness.py (new)`, `tests/commands/test_start_proxy_ready.py`,
  `tests/test_proxy_lifecycle.py`; none is a whole-tree ratchet path; file-disjoint from open coherence PRs #160 and
  #161 and from the sibling intents of beans `0849`-`0852`. `holon intent-check`: Missing none, 15 proposals, exit 1;
  the 15 proposed companions (cli.py, command_errors.py, commands/docker_ops.py, commands/start.py, container/image.py,
  host_local.py, settings.py and eight test files) need no edit: the prototype full-suite run failed only in the two
  test files already in scope, and `tests/test_proxy_lifecycle.py` is in no sibling intent.
  `launch_readiness.py --repo apps/holon-coherence --intent ...`: "No overlap in Holon-Agentic-Coder/holon-coherence for
  4 file(s).", exit 0. Coherence `origin/main` `c58132cf`, no `flow-*` worktree touches these files.
- 2026-12-08T23:29:20Z: Launch: pre-flight clean (launch_readiness exit 0 on 4 files; Coherence origin/main c58132cf CI
  green; holon/agent-claude image source-commit bc9eec7d equals installed engine); launching holon flow
  coh-split-proxy-readiness on claude-agent / claude-fable-5-2 with HOLON_TURN_STALL_SECONDS=600.
- 2026-12-08T23:39:56Z: First launch ran against the wrong repository: the launch command had no --target-worktree, so
  the wrapper defaulted to holon-agentic-coder. It was not stopped; it ended on its own at Stage 3 (execute produced no
  changes), no PR opened. Stray worktree and local branches removed; remote branches
  I-1796772574-coh-split-proxy-readiness/* left on the holon-agentic-coder origin as evidence; log kept as
  todo/flow-coh-split-proxy-readiness.wrong-target-hac.log. Relaunching with --target-worktree
  apps/holon-coherence/main.
- 2026-12-08T23:57:39Z: parked 2026-12-08: relaunch on Coherence (worktree
  apps/holon-coherence/flow-coh-split-proxy-readiness, intent branch I-1796773220-coh-split-proxy-readiness/_, base
  c58132cf) halted at Stage 2 after 15.3 min, no PR: the plan Prettier gate ran npx --yes prettier@3.8.4 (the Coherence
  workflow pin) in a role image that carries only 3.10.2, and the registry fetch failed UNABLE_TO_VERIFY_LEAF_SIGNATURE
  (TLS interception; re-measured from host and from holon/agent-claude at 23:56Z). Blocked by bean 0854 (CF-0169 names
  this flow); a resume now repeats the failure. Resume from checkpoint
  apps/holon-coherence/flow-coh-split-proxy-readiness/.holon/flow/checkpoint-coh-split-proxy-readiness.json with
  --target-worktree apps/holon-coherence/main on claude-agent / claude-fable-5-2 when 0854 is delivered or the registry
  is reachable.
- 2026-12-09T00:38:15Z: Resume: registry reachable again (npx --yes prettier@3.8.4 --version prints 3.8.4 inside
  holon/agent-claude, re-measured by this driver); resuming the parked flow from its checkpoint (plan stage) with
  --target-worktree apps/holon-coherence/main on claude-agent / claude-fable-5-2, HOLON_TURN_STALL_SECONDS=600.
  Coherence origin/main c58132cf, CI green.
- 2026-12-09T01:05:20Z: Flow complete, awaiting maintainer merge: Coherence PR #164 (head 864be847), Stage 4 consensus
  APPROVED 3/3 at iteration 1 (no stall-budget error), Stage 5 calibration
  plans/I-1796773220-coh-split-proxy-readiness/P-1796776726-CLA-CF5.2-2_calibration.md in the PR diff, all 12 checks
  pass, MERGEABLE/CLEAN. lifecycle.py 335 lines, proxy_readiness.py 69 lines; code diff is the 4 scope files only; no
  docstring or non-why comment added.
- 2026-12-09T03:27:04Z: Post-merge: PR #164 merged into holon-coherence main at 2fa8134 (sweep head 95b68f27);
  Resolution written; coherence install ran on main 95b68f27.

## Acceptance

- src/holon_coherence/container/lifecycle.py is below 350 lines and no longer defines the readiness probing: _Probe,
  _urlopen_no_proxy, _probe_readiness_url, _probe_proxy_endpoints, _READINESS_PATHS, _READINESS_NETWORK_ERRORS and the
  polling loop live in src/holon_coherence/container/proxy_readiness.py, which is at or below 200 lines and does not
  import lifecycle.py.
- ProxyLifecycle.wait_until_ready keeps its signature, defaults and behaviour and delegates to
  proxy_readiness.poll_until_ready; lifecycle.**all** is unchanged and every existing import from
  holon_coherence.container.lifecycle still resolves.
- tests/commands/test_start_proxy_ready.py and the TestProxyLifecycleWaitUntilReady tests in
  tests/test_proxy_lifecycle.py patch the moved names on holon_coherence.container.proxy_readiness and pass with their
  assertions unchanged; no test is removed.
- holon-config/hygiene/module_budgets.json and every ratchet test are unchanged, and no shallow wrapper is added.
- The held-out benchmark is unchanged by this refactor: uv run --frozen python -m holon_coherence.benchmark --commit-sha
  `<sha>` --out `<report.json>` reports the same total, passed and open_tasks, and the same outcome per task, as on the
  flow's base commit (total 49, passed 41, open_tasks 8 on main c58132cf).
- uv run pytest, uv run task lint and uv run task typecheck pass.
- No docstrings and no comments other than '# why:' comments appear in the diff.

## Resolution

Delivered via [PR #164](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/164) and merged into `main`
(`2fa8134`, Holon-Agentic-Coder/holon-coherence `main` at `95b68f27` after the sweep):

- **Key Architectural Deliverables**: Proxy readiness probing moved out of `container/lifecycle.py` into the new
  `container/proxy_readiness.py` (public `poll_until_ready`); `lifecycle.py` 396 to 335 lines, `proxy_readiness.py` 69
  lines; `ProxyLifecycle.wait_until_ready` keeps its signature and delegates; tests retarget the moved patch names with
  assertions unchanged.
- **Verification & Tests**: head `864be847` CI 12/12 green (unit and integration on Linux and macOS, hygiene,
  ledger-invariants, no-harness-references, docker-build); consensus APPROVED 3/3 and Stage 5 calibration present in the
  PR diff (`pr_readiness.py --record`: no outstanding gates); `uv run pytest`, `task lint` and `task typecheck` green in
  the flow.
- **Holon Flow Traversal**: all 5 stages (Intent -> Plan -> Execute -> Review Loop -> Calibration) completed in flow
  `coh-split-proxy-readiness` on claude-agent/claude-fable-5-2.
