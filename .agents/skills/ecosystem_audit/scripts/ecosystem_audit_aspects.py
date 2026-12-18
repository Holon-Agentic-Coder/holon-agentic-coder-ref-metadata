from __future__ import annotations

from typing import Any

from held_out_benchmark import saturation_note
from measure_agent_loop import MIN_TOKEN_SAMPLE_COUNT
from verification_history import format_flake_rate, format_latency_seconds

TARGET_SCORE = 9.5

ASPECT_TITLES: tuple[str, ...] = (
    "1. Clean Architecture & Layer Boundaries",
    "2. Modularity, Cohesion & File Sizing",
    "3. Complexity & Control Flow",
    "4. Clean Code & Idiomatic Python",
    "5. Intention-Revealing & Self-Doc Code",
    "6. Extensibility & Plug-in Seams",
    "7. Testability, Verification & Determinism",
    "8. Error Handling, Resilience & Failure Modes",
    "9. Security, Isolation, Blast Radius & Guardrail Integrity",
    "10. Observability, Provenance & Knowledge Retention",
    "11. Self-Improvement Efficacy & Non-Regression",
    "12. Agent Loop Efficiency & Inference Economics",
)


def format_num(value: Any, suffix: str = "") -> str:
    if value is None:
        return "NOT_MEASURED"
    return f"{value}{suffix}"


def target_ratchet_cell(repo: dict[str, Any]) -> str:
    ratchet = repo["codebase"].get("target_shallow_wrapper_ratchet", {})
    if ratchet.get("status") != "MEASURED":
        return "NOT_MEASURED"
    ratio_pct = round(100.0 * ratchet["wrapper_ratio"], 2)
    return f"{ratchet['wrapper_count']}/{ratchet['total_functions']} ({ratio_pct}%)"


def tool_call_failure_cell(repo: dict[str, Any]) -> str:
    knowledge = repo["agent_loop"]["knowledge"]
    rate = knowledge.get("tool_call_failure_rate")
    if rate is None:
        return "NOT_MEASURED"
    return (
        f"{rate} ({knowledge['tool_call_failure_count']}/{knowledge['tool_call_count']} calls, "
        f"{knowledge['tool_call_measured_count']}/{knowledge['tool_call_total_count']} executions)"
    )


def _band_cells(bands: dict[str, Any], key: str) -> str:
    return "/".join(format_num((bands.get(name) or {}).get(key)) for name in ("small", "medium", "large"))


def slice_economics_notes(agent_loop: dict[str, Any]) -> tuple[str, str]:
    economics = agent_loop.get("slice_economics") or {}
    if economics.get("status") != "MEASURED":
        return "size_cal_err=NOT_MEASURED", "ev_per_slot_h=NOT_MEASURED, halt=NOT_MEASURED, resume=NOT_MEASURED"
    bands, risk, timeline = economics["bands"], economics["risk"], economics.get("pr_timeline") or {}
    calibration = (
        f"size_cal_err(s/m/l)={_band_cells(bands, 'calibration_error_median')}, "
        f"entropy_risk_corr={format_num(economics['entropy_risk_correlation'])}"
    )
    loop = (
        f"ev_per_slot_h={format_num(economics['risk_adjusted_ev_per_slot_hour'])} "
        f"(s/m/l={_band_cells(bands, 'ev_per_slot_hour')}; normalised "
        f"{format_num(economics.get('normalised_ev_per_slot_hour'))}) over {economics.get('attempts')} attempts, "
        f"halt={format_num(risk['halt_rate'])} (s/m/l={_band_cells(bands, 'halt_rate')}), "
        f"resume={format_num(risk['resume_rate'])}, recut={format_num(risk.get('recut_rate'))}, "
        f"{review_and_queue_note(timeline)}, {stage4_ci_wait_note(economics.get('stage4_ci_wait') or {})}"
    )
    return calibration, loop


def review_and_queue_note(timeline: dict[str, Any]) -> str:
    return (
        f"review_iters(logs)={format_num(timeline.get('slice_review_iterations_median'))} "
        f"(window {format_num(timeline.get('slice_review_iterations_window_median'))}; "
        f"consensus_posted {format_num(timeline.get('consensus_reviews_posted_median'))}), "
        f"queue_min(window)={format_num(timeline.get('slice_merge_queue_wait_median'))} "
        f"(n={format_num(timeline.get('window_queued_prs'))}, longest "
        f"{format_num(timeline.get('slice_merge_queue_wait_longest'))}; all "
        f"{format_num(timeline.get('slice_merge_queue_wait_median_all'))}), "
        f"ready_to_queue_min(window)={format_num(timeline.get('slice_ready_to_queue_median'))} "
        f"(all {format_num(timeline.get('slice_ready_to_queue_median_all'))})"
    )


def stage4_ci_wait_note(ci_wait: dict[str, Any]) -> str:
    if ci_wait.get("stage4_ci_wait_slot_hours") is None:
        return "s4_ci_wait_h(window)=NOT_MEASURED"
    waits = ci_wait.get("stage4_ci_waits")
    return (
        f"s4_ci_wait_h(window)={format_num(ci_wait.get('stage4_ci_wait_slot_hours'))} "
        f"(macOS {format_num(ci_wait.get('stage4_ci_wait_macos_slot_hours'))}, other "
        f"{format_num(ci_wait.get('stage4_ci_wait_other_slot_hours'))}, unattributed "
        f"{format_num(ci_wait.get('stage4_ci_wait_unattributed_slot_hours'))}; macOS share "
        f"{format_num(ci_wait.get('stage4_ci_wait_macos_share'))} over {waits} waits)"
    )


def ci_verification_note(ci: dict[str, Any]) -> str:
    flake = format_flake_rate(ci.get("flake_rate"), ci.get("flaky_runs"), ci.get("total_job_runs"))
    latency = format_latency_seconds(ci.get("patch_to_verdict_seconds_median"))
    return f"flake_rate={flake}, patch_to_verdict_seconds_median={latency}"


def slow_improvement_note(slow: dict[str, Any]) -> str:
    if slow.get("status") != "MEASURED":
        return "slow_improvements=NOT_MEASURED"
    count = int(slow.get("flagged_count") or 0)
    if count == 0:
        return "slow_improvements=0"
    labels = [
        f"issue:{item['issue']}" if item.get("kind") == "issue" else str(item.get("metric")) for item in slow["flags"]
    ]
    return f"slow_improvements={count} ({', '.join(labels[:5])})"


def idle_slot_note(agent_loop: dict[str, Any]) -> str:
    su = agent_loop.get("slot_utilisation") or {}
    if su.get("status") != "MEASURED":
        return "idle_slot_h=NOT_MEASURED"
    cap_note = f", cap={format_num(su.get('slot_cap'))}" if su.get("slot_cap") is not None else ""
    return (
        f"idle_slot_h={format_num(su.get('idle_slot_hours'))}/{format_num(su.get('total_slot_hours'))} "
        f"({format_num(su.get('idle_share_pct'), '%')}, empty_min={format_num(su.get('all_empty_minutes'))}, "
        f"over_cap_min={format_num(su.get('over_cap_minutes'))}{cap_note})"
    )


def orchestrator_tokens_note(agent_loop: dict[str, Any]) -> str:
    orch = agent_loop.get("orchestrator_tokens") or {}
    per_pr = orch.get("orchestrator_tokens_per_merged_pr")
    if orch.get("status") != "MEASURED" or not isinstance(per_pr, dict):
        return "orchestrator_tokens_per_pr=NOT_MEASURED"
    return (
        f"orchestrator_tokens_per_pr=in:{per_pr['input_tokens']}, cache:{per_pr['cache_read_tokens']}, "
        f"out:{per_pr['output_tokens']}, turns:{per_pr['turns']}"
    )


def _tokens_label(kn: dict[str, Any]) -> str:
    tokens_med = kn.get("tokens_median")
    tokens_measured = int(kn.get("tokens_measured_count") or 0)
    tokens_total = int(kn.get("tokens_total_count") or 0)
    if tokens_med is not None and tokens_total > 0:
        coverage_pct = round(100.0 * tokens_measured / tokens_total, 1)
        partial_tag = " PARTIAL" if tokens_measured < MIN_TOKEN_SAMPLE_COUNT else ""
        return f"{format_num(tokens_med)} ({tokens_measured}/{tokens_total}, {coverage_pct}%{partial_tag})"
    if tokens_med is not None:
        return format_num(tokens_med)
    if tokens_total > 0:
        return f"N/A (0/{tokens_total})"
    return "N/A"


def build_aspect_summary(repo_result: dict[str, Any]) -> list[dict[str, str]]:
    cb = repo_result["codebase"]
    src = cb["src"]
    tests = cb["tests"]
    arch = cb["architecture"]
    budgets = cb["budgets"]
    tooling = cb["tooling"]
    al = repo_result["agent_loop"]
    kn = al["knowledge"]
    gh = al["git_history"]

    typecheckers = ", ".join(tooling["static_typecheckers_configured"]) or "none"
    budget_note = (
        f"over={budgets['over_budget_count']}, orphaned={budgets['orphaned_override_count']}, "
        f"stale={budgets['stale_override_count']}"
        if budgets.get("present")
        else f"budgets={budgets.get('status', 'NOT_MEASURED')}"
    )
    ledger_note = (
        f"extra_stores={len(kn['extra_ledger_stores'])}, chrono_bad={kn['chronological_violations']}, "
        f"chrono_hist={kn.get('chronological_violations_historical', 0)}, "
        f"pending={kn['pending_fragment_files']}f/{kn['pending_fragment_rows']}r, "
        f"kb={kn['kb_files']}, wisdom={kn['wisdom_files']}"
        if kn.get("present")
        else f"knowledge={kn.get('status', 'NOT_MEASURED')}"
    )
    cal_note = (
        f"cals={kn['calibration_rows']}, ev_err_med={format_num(kn['ev_error_median'])}, "
        f"bug_drag={kn['bug_ev_drag_count']}"
        if kn.get("present")
        else "cals=NOT_MEASURED"
    )
    if kn.get("present"):
        eff_note = (
            f"dur_med={format_num(kn.get('duration_seconds_median'), 's')}, "
            f"tokens_med={_tokens_label(kn)}, diff_med={format_num(kn.get('diff_lines_median'))}"
        )
    else:
        eff_note = "tokens=NOT_MEASURED, dur=NOT_MEASURED"
    touch_note = format_num(kn.get("touch_set_precision_mean"))
    ratchet_note = f"ratchet_wrappers={target_ratchet_cell(repo_result)}"
    tool_fail_note = f"tool_fail_rate={tool_call_failure_cell(repo_result)}"
    held_out = al.get("held_out_benchmark", {})
    size_cal_note, slot_note = slice_economics_notes(al)
    pass_note = (
        f"pass@1={format_num(held_out['pass_at_1'])} ({held_out['passed']}/{held_out['total']}) "
        f"{saturation_note(held_out)}".rstrip()
        if held_out.get("status") == "MEASURED"
        else "pass@1=NOT_MEASURED"
    )

    summaries = [
        (
            f"cycles={arch['import_cycle_count']}, hubs={len(arch['hub_modules'])}, "
            f"unimported={arch['unimported_module_count']}"
        ),
        (
            f"src_files={src['files']} ({src['loc']}L), >200={src['files_over_200']}, "
            f">350={src['files_over_350']}, {budget_note}, wrappers={src['shallow_wrappers']}, {ratchet_note}"
        ),
        f"max_cc={src['max_cc']}, max_nesting={src['max_nesting']}, noqa={src['noqa_comments']}",
        (
            f"return_typed={format_num(src['return_typed_pct'], '%')}, typecheckers=[{typecheckers}], "
            f"env_reads={src['direct_env_reads']}, sys_exit={src['sys_exit_calls']}"
        ),
        (
            f"src_docstrings={src['docstrings_total']}, why={src['why_comments']}, "
            f"other_prose={src['other_prose_comments']}"
        ),
        "qualitative review required (Protocols/registries/unified seams)",
        (
            f"test_files={tests['files']} ({tests['loc']}L, {tests['test_functions']} tests), "
            f"unittest={tests['unittest_imports']}, >900L={tests['files_over_900']}; "
            f"{ci_verification_note(al.get('ci_verification') or {})}"
        ),
        (
            f"bare_except={src['bare_except']}, broad_except={src['broad_except']}, "
            f"silent_pass={src['silent_except_pass']}, "
            f"unlogged_broad={src.get('unlogged_broad_except', 0)}"
        ),
        (
            f"unpinned_actions={tooling['unpinned_github_actions_count']}, "
            f"unpinned_docker={tooling['unpinned_docker_from_count']}, "
            f"guardrail_commits={gh['guardrail_touch_count']}, "
            f"skip_review_mentions={gh['skip_review_commit_mentions']}, touch_precision={touch_note}"
        ),
        ledger_note,
        (
            f"reverts={gh['revert_commits']}/{gh['commits_analyzed']} ({gh['revert_rate_pct']}%), "
            f"hot_files={len(gh['hot_files'])}, {cal_note}, {size_cal_note}, {pass_note}, "
            f"{slow_improvement_note(al.get('slow_improvement_flags') or {})}"
        ),
        f"{eff_note}; {tool_fail_note}; {slot_note}; {idle_slot_note(al)}; "
        f"{orchestrator_tokens_note(al)}; compaction_loss=NOT_MEASURED",
    ]
    return [
        {"aspect": title, "signals": signal, "target": f"{TARGET_SCORE}+ (advisory, not enforced)"}
        for title, signal in zip(ASPECT_TITLES, summaries, strict=True)
    ]
