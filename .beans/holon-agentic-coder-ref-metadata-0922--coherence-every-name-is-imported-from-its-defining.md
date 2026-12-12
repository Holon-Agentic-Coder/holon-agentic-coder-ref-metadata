---
# holon-agentic-coder-ref-metadata-0922
title:
  "Coherence: every name is imported from its defining module; package, CLI and command re-export facades removed (2
  turns)"
status: completed
type: task
priority: normal
created_at: 2026-12-10T11:41:18Z
updated_at: 2026-12-11T00:04:03Z
---

## Notes

Aspects 1, 2 and 4 (Coherence Aspect 4 is 9.4 in `docs/ecosystem-audit-report-2026-12-10T07-06-42Z.md`; the rubric asks
for one import path per name and no glue-only modules). On Coherence main `e16dd73` an AST scan finds 369 imports in 64
files that import a name through a module that does not define it, and 24 modules that list 391 names in `__all__` they
only import. Pure facades: `commands/__init__.py` (165 lines, 73 names, one importer: `cli.py`), `proxy/__init__.py` (92
lines, 39 names incl. private test hooks, no importer), `ab_testing`, `metrics`, `experimental`, `proxy/normalise` and
`proxy/translation` package modules (no importers), `cli.py` (253 lines, 64 re-exported names), plus `parsers/sse.py`'s
`__getattr__` alias for `KNOWN_PROVIDERS`. Counterpart of HAC's lazy-export and shallow-wrapper cuts.

Fix in two turns (7c sweep, ambitious sizing). Turn 1 (this intent): every file no running Coherence flow holds (209 of
369 through-imports, 219 of 391 re-exported names, 7 of 10 package facades) plus a guard test with a frozen allowance.
Turn 2 (solo, after coh-single-owner-constants, coh-mypy-strict-sweep, coh-ci-uv-provisioning and coh-proxy-step-seam
merge): repoint the 160 through-imports left in their 28 files, drop the allowance to the package root and add a
through-import check. `providers/translation.py` (11-line facade) can only be deleted with its budget override, which
needs the maintainer (same blocker as bean 0637). cli.py's override (253) becomes a stale notice at 122 lines. HAC home:
HAC's own import-path guard (HAC 0713 lazy exports).

- 2026-12-10T11:43:41Z: Intent drafted: todo/intent-0922-coh-no-reexport-facades.json (slug coh-no-reexport-facades,
  holon-coherence), coverage todo/intent-coverage-0922-coh-no-reexport-facades.json (turn-2 item excluded as out of
  scope). Prototype on COH main e16dd73 (patch todo/prototype-coh-no-reexport-facades.patch): 43 files (1 new), +300
  -661, 1 concern (import from the defining module, delete re-exports; uniform mechanical sweep over every file no
  running COH flow holds). Through-imports 369 -> 177, re-exported **all** names 391 in 24 modules -> 172 in 16, 7
  package facades emptied, cli.py 253 -> 122 lines. Full suite via suite_lock.py 2739 passed, 9 deselected, 0 failed;
  ruff, ruff format, mypy, budget check green. Merge simulation with the four running COH flows' diffs
  (single-owner-constants, mypy-strict-sweep, ci-uv-provisioning, proxy-step-seam) applied on main: ruff and strict mypy
  clean (223 files), suite 2766 passed; it caught one strict re-export assertion (test_stop docker_ops.handle_stop),
  fixed in the prototype. launch_readiness --bean 0922 exit 0, No overlap, no Refused; holon intent-check missing only
  the new guard test. Predicted EV 0.6 (COH scale), P(clean) 0.75, 1.6 slot-hours incl. 0.35 queue; F3 0.18, F4 0.17.
  Not launched. Turn 2 waits for the four running COH flows to merge; providers/translation.py deletion needs the
  maintainer budget prune (as 0637).
- 2026-12-10T13:13:32Z: PR #178 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/178), head
  36b80aeaa662782f0dc31069741f1fd5a409f45b, approved (review iteration 1, 3/3 reviewers APPROVED, critical 0 important 0
  nit 0), calibrated (plans/I-1796903128-coh-no-reexport-facades/P-1796903543-CLA-CO5.5_calibration.md in PR diff),
  model claude-agent claude-opus-5-5, MERGEABLE/CLEAN, not draft, final head CI success
- 2026-12-10T22:05:26Z: post-merge 2026-12-10T22:02:06Z: PR #178 (merge 9ec514a) delivers turn 1 only: package re-export
  modules emptied, guard tests/test_no_reexport_facades.py on main, main CI green. Remains open: acceptance item 4 (turn
  2: repoint remaining through-imports, shrink allowance to package root, guard rejects through-imports).
- 2026-12-10T22:12:25Z: Turn-2 intent drafted: todo/intent-0922-coh-reexport-facades-t2.json (slug
  coh-reexport-facades-t2, holon-coherence), coverage todo/intent-coverage-0922.json, prototype
  todo/prototype-coh-reexport-facades-t2.patch on COH main 9ec514a: 48 files (2 deleted: proxy/translation/**init**.py
  and gemini_openai.py), +235 -575, 1 concern (import from the defining module, delete re-exports; sweep).
  Through-imports 181 in 37 files -> 1 (reserved hybrid_cache.py); re-exported **all** names 181 in 17 modules -> 31 in
  6 (package root, budget-pinned ab_testing/evaluation and providers/translation, reserved-pinned proxy/scrubbing and
  providers.resolve_provider, mitm_addon.addons for mitmproxy); guard gains a through-import check with a file allowance
  and stale check; root lazy MITMProxyInterceptor now resolves from proxy.addon. Full suite via suite_lock.py 2772
  passed, 9 deselected, 0 failed; ruff, ruff format, task lint (budgets), task typecheck and mypy --strict
  --no-implicit-reexport on every edited file green. launch_readiness --bean 0922 exit 0, no Refused, no waived
  references; 4 import-neighbour warnings are the reserved/budget-pinned files kept unchanged on purpose. Disjoint from
  the concurrent COH strict-typing turn (it keeps commands.endpoints and container.docker_run_args relaxed; dropping
  those is a follow-up after this lands). Predicted EV 0.6 (COH scale), P(clean) 0.8, 1.5 slot-hours + 0.35 queue. Not
  launched.
- 2026-12-10T22:24:35Z: Turn-2 intent re-cut: tests/proxy/test_scrubbing.py dropped from scope and prototype (scrubbing
  tests maintainer-reserved); it keeps importing via holon_coherence.proxy.scrubbing under a new MAINTAINER_RESERVED
  through-import allowance entry in tests/test_no_reexport_facades.py; assumption A7 added; 47 files; through-import
  from-imports 181 -> 2. Prototype on main 9ec514a: full suite 2772 passed/9 deselected/0 failed (suite_lock), task lint
  and typecheck exit 0; also applies and typechecks on PR #181 head 6f1a8dc. launch_readiness exit 1, no Refused: only
  blocker is whole-tree ratchet overlap with open PR #181 (coh-mypy-relaxed-final); relaunch readiness once #181 merges.
- 2026-12-10T23:36:32Z: Flow coh-reexport-facades-t2 retired after two Stage 2 halts (planner put the directory
  src/holon_coherence/proxy/translation/ in the Touch Set; CF-0210, engine bean 0938); v1 plan saved to
  todo/retired-coh-reexport-facades-t2-v1.patch, worktree and branches removed, no PR. Re-cut as
  todo/intent-0922-coh-reexport-facades-t2-v2.json (slug coh-reexport-facades-t2-v2, same scope and prototype, plus a
  file-only Touch Set constraint); launch_readiness exit 0, no overlap for 47 files, prototype applies at Coherence main
  4e0ee51. Not launched.
- 2026-12-10T23:58:43Z: PR #183 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/183), head
  f977d5596ecaa278536d2de2a412c92ccbb30815, approved (review loop consensus), calibrated (calibration report in PR
  diff), model claude-opus-5-5 via claude-agent
- 2026-12-11T00:04:03Z: Turn 2 delivered via PR #183 (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/183),
  merged into holon-coherence main (d568ad7d). Verified on main: re-export package modules commands, proxy, ab_testing,
  metrics, experimental, proxy.normalise and parsers are empty; proxy.translation (incl. gemini_openai.py) deleted;
  cli.py 114 lines; through-imports left only in the reserved and budget-pinned files; guard
  tests/test_no_reexport_facades.py has the through-import check, stale-entry checks and resolver self-test. main CI
  green on the merge commit (unit, make, integration, hygiene, macOS gate, docker-build, ledger-invariants,
  no-harness-references, commit-trailers). Remaining follow-up (not an acceptance item): providers/translation.py
  deletion waits for its budget override prune (maintainer).

## Acceptance

- [x] Every file no other open work holds imports each name from its defining module; the re-export package modules
      (commands, proxy, ab_testing, metrics, experimental, proxy.normalise, proxy.translation) are empty and cli.py
      keeps only what it uses plus names held work still imports.
- [x] A guard test fails on a new re-export outside a frozen allowance with named reasons, on a stale named allowance
      entry, on an importing package **init** and on a module-level **getattr** alias outside the package root.
- [x] No behaviour change; ruff, mypy, the module budget check and the full suite pass, also with the open Coherence
      branches merged. Code is self-explaining: no docstrings and no comments except `# why:`.
- [x] Turn 2 (after the open Coherence work merges): the remaining through-imports in the then-free files are repointed,
      the allowance shrinks to the package root (plus providers/translation.py until its budget override is pruned) and
      the guard also rejects through-imports.

## Resolution

## Resolution

Delivered via [PR #178](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/178) (turn 1, merge `9ec514a`) and
[PR #183](https://github.com/Holon-Agentic-Coder/holon-coherence/pull/183) (turn 2, merge `d568ad7d`) into
`holon-coherence` `main`:

- **Key Architectural Deliverables**: package re-export modules emptied (commands, proxy, ab_testing, metrics,
  experimental, proxy.normalise, parsers); `proxy/translation` deleted; through-imports repointed to defining modules
  except reserved and budget-pinned files; `cli.py` trimmed to 114 lines; package root lazy `MITMProxyInterceptor`
  resolves from `proxy.addon`.
- **Verification & Tests**: guard `tests/test_no_reexport_facades.py` with frozen named-reason allowance, through-import
  check, stale-entry and resolver self-tests; main CI green on `d568ad7d` (unit, make, integration, hygiene, macOS gate,
  docker-build, ledger-invariants, no-harness-references, commit-trailers).
- **Holon Flow Traversal**: turn 2 flow `I-1796945882-coh-reexport-facades-t2-v2` completed intent, plan, execute,
  review loop and calibration (PR #183 calibrated, review approved).
- **Open follow-up**: `providers/translation.py` deletion waits for its budget override to be pruned (maintainer),
  tracked with bean 0637.
