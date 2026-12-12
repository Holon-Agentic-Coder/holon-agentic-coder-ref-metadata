---
# holon-agentic-coder-ref-metadata-0826
title:
  "Coherence whole_tree_ratchets.json uses ratchet_files; Stage 3 admission needs ratchet_paths and refuses every
  concurrent coherence flow"
status: completed
type: bug
priority: high
tags:
  - coherence
  - flow-engine
  - overlap
created_at: 2026-12-08T11:00:48Z
updated_at: 2026-12-09T12:06:08Z
---

## Notes

Found launching bean `0823` (flow `coh-keep-tool-results-separate`) on 2026-12-08. Confirmed cause of its Stage 3
refusal:

- `holon-coherence` `origin/main` `df6a9c7` `holon-config/hygiene/whole_tree_ratchets.json` (added by coherence PR #152)
  has the keys `schema_version`, `scan_roots` and `ratchet_files`; `tests/test_whole_tree_ratchets_registry.py` pins
  exactly those keys.
- The engine (`sandbox_executor/flow/whole_tree_ratchets.py`, `parse_whole_tree_ratchets`) requires `ratchet_paths` and
  returns `AdmissionUnavailable` without it. `admission_decision._overlap_decision` loads the config only when another
  flow or waiter is in flight, so a lone coherence flow is admitted (bean `0822` at 10:59:30Z, bean `0790`) and every
  coherence flow that reaches Stage 3 while another is in flight is refused, whatever its files:
  `Stage 3 refused: the whole-tree ratchets config could not be loaded: holon-config/hygiene/whole_tree_ratchets.json field 'ratchet_paths' must be a list of non-empty strings`
  (flow log `todo/flow-coh-keep-tool-results-separate.log`, 10:59:56Z).
- Effect: coherence concurrency is 1 until this is fixed. The wrapper also reports it as "refused for a touch-set
  overlap", which it is not.

Fix options: rename the coherence key to `ratchet_paths` (config plus `tests/test_whole_tree_ratchets_registry.py`; a
solo sweep, since the config is itself a ratchet path), or make the engine accept `ratchet_files` as an alias. One
schema for both targets is the simpler rule.

- 2026-12-08T11:49:29Z: Slice decision: (1) coherence slice launched now as flow coh-ratchet-paths-key (solo; coherence
  origin/main a105ef4 green, no open PRs, no flow worktrees; launch_readiness exit 0, intent-check clean): rename
  ratchet_files to ratchet_paths, write scan_roots as directory entries src/ and scripts/ (the engine's entry_matches
  treats a root without a trailing slash as a literal file, so the guard would have been inert after a rename alone),
  pin the schema in tests/test_whole_tree_ratchets_registry.py. Covers acceptance 1 and the coherence half of 2. (2)
  Later HAC slice, not launched: a test loading HAC's own holon-config/hygiene/whole_tree_ratchets.json through
  parse_whole_tree_ratchets (HAC half of acceptance 2; today only synthetic configs are parsed in
  tests/flow/test_admission_whole_tree_ratchets.py), and a distinct refusal wording for config-load failures in
  flow/admission.py; check those files against live HAC flows before launch. (3) Harness item for acceptance 3:
  run_holon_flow.py line 1028 logs 'refused for a touch-set overlap' for every refusal containing 'or rerun with
  --allow-overlap', including the config-load one; it should label by is_overlap_refusal and print the engine's own
  refusal line otherwise. Directly editable harness code, not done in this run.
- 2026-12-08T12:04:37Z: Flow coh-ratchet-paths-key completed all 5 stages in 14.7 min on antigravity-agent/gemini-4-neon
  with no halt: coherence PR #157 (head 2dbfbd7), consensus APPROVED, calibration
  plans/I-1796730586-coh-ratchet-paths-key/P-1796730613-ANA-G4N_calibration.md in the PR diff (EV predicted 0.61, actual
  0.29), CI 12/12 green, MERGEABLE/CLEAN, diff scanned: no docstrings or non-why comments. Awaiting maintainer merge.
  Bean stays in-progress after the merge for the HAC slice (schema pin test on HAC's own config, config-load refusal
  wording) and the harness wrapper label in run_holon_flow.py.
- 2026-12-08T12:10:06Z: Coherence slice merged by the maintainer: coherence PR #157
  (https://github.com/Holon-Agentic-Coder/holon-coherence/pull/157) merged 2026-12-08T12:05:19Z as d14692cc (head
  2dbfbd7a; pr_readiness READY: consensus ok, calibration ok, pipeline 12/12 green). Post-merge: coherence main
  fast-forwarded to d14692cc, main CI MAIN GREEN, holon-coherence image and CLI reinstalled, flow worktree and
  I-1796730586-coh-ratchet-paths-key/ branches pruned locally and on origin (PRUNED CLEAN). launch_readiness.py now
  parses the coherence whole_tree_ratchets.json from origin/main (scan_roots and ratchet_paths) without
  RatchetConfigInvalid. Bean stays in-progress: remaining are the HAC slice (schema pin test on HAC's own config,
  distinct config-load refusal wording in flow/admission.py) and the harness wrapper mislabel in run_holon_flow.py.
- 2026-12-08T13:15:57Z: Bean 0831 flow coh-heldout-open-task-floor (coherence origin/main 3d05016, after PR #157) passed
  Stage 3 admission at 2026-12-08T12:48:33Z with 'the touch set overlaps no flow in flight' and no ratchets-config
  refusal. It was the only coherence flow in flight, so the config-load path with a second concurrent flow (acceptance
  item 1) is still not exercised.
- 2026-12-08T14:03:11Z: Acceptance item 1 observed with two coherence flows in flight on disjoint files (coherence
  origin/main c58132cf, claude-agent/claude-fable-5-2): flow coh-host-addr-mapped-v4-reject (bean 0837;
  host_addresses.py, tests/test_host_addresses.py) passed Stage 3 admission at 2026-12-08T14:02:36Z and flow
  coh-scrub-secret-camel-keys (bean 0833) at 2026-12-08T14:02:43Z, both with 'Stage 3 admission: the touch set overlaps
  no flow in flight.' and no ratchets-config refusal. The 0837 admission came 7 s before the 0833 one while 0833 was
  already past Stage 2, so the 0833 admission is the one certain to have loaded the config with another admitted flow in
  flight.
- 2026-12-08T14:03:12Z: Acceptance item 1 observed with two coherence flows in flight on coherence origin/main c58132c
  (after PR #157): flow coh-host-addr-mapped-v4-reject (bean 0837; host_addresses.py, test_host_addresses.py) passed
  Stage 3 admission at 2026-12-08T14:02:36Z and flow coh-scrub-secret-camel-keys (bean 0833; scrubbing.py,
  test_scrubbing.py) at 2026-12-08T14:02:43Z, 7 s later while the first was executing; both logged 'Stage 3 admission:
  the touch set overlaps no flow in flight.' and neither got the ratchets-config refusal (logs
  todo/flow-coh-scrub-secret-camel-keys.log, todo/flow-coh-host-addr-mapped-v4-reject.log).
- 2026-12-08T22:18:44Z: Acceptance item 3 (harness) met in harness commit 3544100: run_holon_flow.py now labels the
  refusal through admission_refusal_message, which says 'refused for a touch-set overlap' only when is_overlap_refusal
  holds and otherwise says the refusal is not a touch-set overlap and prints the engine's own refusal line; a
  config-load refusal is not waited out and build_flow_state records it as failed, not parked. Tests:
  tests/test_flow_host_power.py (test_a_config_load_refusal_is_not_labelled_a_touch_set_overlap,
  test_a_config_load_refusal_does_not_park_the_flow_as_an_overlap,
  test_a_touch_set_overlap_refusal_keeps_its_overlap_label). Acceptance item 1 was observed earlier; bean stays
  in-progress for the HAC half of item 2 (schema pin test on HAC's own config and distinct config-load refusal wording
  in the engine), which has a queued flow intent.
- 2026-12-09T11:41:41Z: PR #706 (https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/706), head
  9d1e6fa6673ba9ba2e77e3367a6c246a74627375, review approved (consensus; approved head
  f0caa858a63d64837a16e6f15584f6cf9194da12, carried over), calibrated
  (plans/I-1796795862-hac-ratchets-config-schema-pin/P-1796795927-CLA-CO5.5_calibration.md), model claude-opus-5-5 via
  claude-agent

## Acceptance

- With two coherence flows in flight on disjoint files, Stage 3 admission loads the coherence `whole_tree_ratchets.json`
  and admits the second flow.
- The two target repositories use one schema for `whole_tree_ratchets.json`, pinned by a test in each.
- The wrapper does not label a config-load refusal as a touch-set overlap.

## Resolution

Delivered via [PR #706](https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/706) and merged into `main`
(`6895a762`):

- **Key Architectural Deliverables**: `whole_tree_ratchets.json` schema pinned on the holon-agentic-coder side so that
  `ratchet_paths` admission loads the config (HAC half of the schema fix in this bean).
- **Verification & Tests**: PR head `9d1e6fa6` approved by review consensus and calibrated; `main` CI green on merged
  head `f1b8ee97` (`main_ci_check.py`).
- **Holon Flow Traversal**: Stage 5 calibration recorded at
  `plans/I-1796795862-hac-ratchets-config-schema-pin/P-1796795927-CLA-CO5.5_calibration.md`; all 5 stages completed.
- **All three acceptance items are met**: item 1 was observed on 2026-12-08; item 2 has the coherence half from flow
  coh-ratchet-paths-key and the HAC half from #706; item 3 is harness commit 3544100. The engine-side distinct
  config-load refusal wording (noted as a later HAC slice) is not an acceptance item and was not built.
