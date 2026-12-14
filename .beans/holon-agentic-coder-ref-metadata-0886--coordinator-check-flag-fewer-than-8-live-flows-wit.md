---
# holon-agentic-coder-ref-metadata-0886
title: "Coordinator check: flag fewer than 8 live flows with no drafter running"
status: completed
type: task
priority: high
created_at: 2026-12-10T00:13:22Z
updated_at: 2026-12-13T14:50:04Z
---

## Notes

- 2026-12-10T00:34:14Z: Audit 2026-12-10T00:27:27Z (docs/ecosystem-audit-report-2026-12-10T00-27-27Z.md) measured idle
  slots from todo/flow-*.log LAUNCH to last line or 'Released the host power assertion': on 2026-12-09 (24.5 h) 91.0 of
  195.9 slot-hours had fewer than 8 live flows (46%); since the 21:53:21Z audit 17.8 of 20.8 slot-hours (86%); all 8
  slots empty 05:10-05:58Z, 19:44-19:59Z and 23:01Z-00:14Z (73 min, CF-0182). Hourly mean live flows on 12-09: 00h 4.9,
  02h 8.0, 05h 0.3, 19h 2.7, 21h 1.0, 23h 0.0. Ready (Stage 5 done) to merge-queue entry: #734 102 min, #736 68, #737
  71, #738 64, #739 60. The audit script's --ref is global, so the harness column needed a second run and a hand merge:
  a per-repo ref (--repo PATH@REF) is needed for one run with three columns. Large increment: idle share 46% to under
  10% in one turn of the check plus a drafter-always-running rule.
- 2026-12-10T02:27:24Z: Audit 2026-12-10T02:23:24Z (docs/ecosystem-audit-report-2026-12-10T02-23-24Z.md): since
  00:27:27Z, 7.8 of 15.5 slot-hours (50%) had fewer than 8 live flows (hourly mean live 4.6, 4.0, 3.0; never all 8
  empty). 01:33-02:11Z ran 3 flows while bean 0713 wave 1 prototypes ran their full suites (CF-0185). Ready intents not
  launched with no recorded reason: 0424 hac-reviewer-result-saved-early (drafted 00:27Z, no flow log by 02:24Z, about
  117 min), 0747 hac-test-tree-complexity-noqa and 0793 hac-resume-keeps-done-reviewers (drafted 02:12-02:14Z, 6 live at
  02:24Z). The check should log the reason an intent is held (overlap with which flow, host load). HAC home: launcher/
  admission and holon status.
- 2026-12-10T04:12:24Z: Audit 2026-12-10T04:08:38Z (docs/ecosystem-audit-report-2026-12-10T04-08-38Z.md): since
  02:23:24Z, 1.1 of 14.1 slot-hours (8%) had fewer than 8 live flows (was 50%); hourly mean live flows were 8.0 at 02h
  and 8.0 at 03h. The opposite failure showed up too: 9 live flows in 29 of 105 one-minute bins (CF-0187: ten launched,
  0829, 0867, 0409 v2, five 0713 wave-1 slices, 0793 and 0747) on host load 25-38. The check must flag both sides, fewer
  than 8 live with ready intents and a launch that would make a ninth, and the wrapper must refuse the ninth launch with
  a reason line instead of relying on the coordinator's count. HAC home: launcher/ admission.
- 2026-12-10T07:11:59Z: Audit 2026-12-10T07:06:42Z: idle slot share rose from 8% to 22% (5.25 of 23.9 slot-hours,
  04:08-07:06Z; hourly mean live 7.8, 7.3, 4.4, 1.0; 0 minutes over 8). From 06:43Z one flow was live. Intent 0904
  waited from 06:00Z on overlap with #759, which merged at 06:54Z; it was still unlaunched at 07:06Z.
- 2026-12-10T15:35:00Z: Audit 2026-12-10T15:28:42Z: idle slots rose again. From 12:06Z to 15:30Z there were 9.5 idle
  slot-hours of 27.2 (35%; 22% at 07:06Z, 8% at 04:13Z). Never more than 7 flows were live; 6-7 flows for 110 of 204
  min; 3 live at 15:30Z after four flows finished between 14:28Z and 15:23Z. Three slots sat idle 12:25-12:49Z after the
  base-CI halts (bean 0928).
- 2026-12-10T23:20:22Z: Audit 2026-12-10T23:13:09Z: idle slot share 88% in the window 15:28-23:13Z (7.18 of 61.9
  slot-hours busy), never more than 3 live flows, no live flow 16:34-16:50Z, 20:02-22:09Z and 22:19-23:07Z, while the
  coordinator-failure ledger has no row for these gaps (CF-0207 and CF-0208 only). Up from 35% (15:28Z audit) and 22%
  (07:06Z). Repeat of CF-0182 / CF-0194 class; the check this bean asks for would have flagged the 2 h 7 min gap. HAC
  home: holon status (with 0887).
- 2026-12-13T13:41:56Z: Audit 2026-12-13T13:37:52Z (docs/ecosystem-audit-report-2026-12-13T13-37-52Z.md): Dec 12-13 idle
  capacity losses from CF-0217 (slot-keeper died 2026-12-12T13:59Z on gh timeout, ~18h x 2 slots idle), CF-0218 (queue
  schema mismatch), and 2026-12-13T11:38:47Z-13:35:41Z (30 consecutive keeper passes live=0 cap=2 while 0933 was held on
  cross-repo COH PR #185 overlap, logged as bean 0943).
- 2026-12-13T14:20:37Z: Delivered .agents/scripts/check_slot_utilisation.py, tests/test_check_slot_utilisation.py, and
  enforced merges-never-hold-slots in .agents/invariants.yml (covers <8 live flows with no drafter running and <3
  waiting intents, check_launch_admission 9th-flow refusal/admission, and measure_idle_slot_hours). Remaining for items
  4 and 6: wire measure_idle_slot_hours into ecosystem_audit Aspect 12 and wire check_launch_admission into
  run_holon_flow.py or launch_readiness.py (not touched here per brief exclusions).

## Acceptance

- [x] A coordinator check (for example in bean_progress or slot_keeper) reports fewer than 8 live flows with no drafter
      running and fewer than 3 drafted intents waiting.
- [x] A test under tests/ covers the flagged and the clean case.
- [x] The merges-never-hold-slots entry in .agents/invariants.yml becomes enforced and names the check.

- [x] Idle slot-hours (slot-hours with fewer than 8 live flows while beans were ready) and ready-intent merge waits are
      measured from the flow logs or bean_progress and reported by the ecosystem audit under Aspect 12.
- [x] The audit runs the harness repository as an extra target (`--repo <harness root> --ref HEAD`) and the report
      carries a third column for it.
- [x] A launch that would make a ninth live flow is refused with a reason line (wrapper or launch_readiness), with a
      test for the refused and the admitted case (CF-0187).

## Resolution

- Wired `check_slot_utilisation.measure_idle_slot_hours` into
  `.agents/skills/ecosystem_audit/scripts/flow_log_signals.py`, `measure_agent_loop.py`, `ecosystem_audit_aspects.py`
  (Aspect 12 `idle_slot_h=...`), and `ecosystem_audit_report.py` (`Idle slot-hours (window)` row), with unit coverage in
  `tests/test_ecosystem_audit_slice_economics.py`.
- Wired `check_launch_admission` into `.agents/scripts/launch_readiness_checks.py` (`launch_admission_refusal`),
  `.agents/scripts/launch_readiness.py` (`--check-launch-cap`, `<= 350` lines),
  `.agents/skills/holon_flow/scripts/run_holon_flow.py` (`preflight:launch-cap`), and `.agents/scripts/make_brief.py`
  (`WRAPPER_CHECKS`), with refused and admitted unit tests in `tests/test_check_slot_utilisation.py`.
