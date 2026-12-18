from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import check_audit_log
import ecosystem_audit_render
import ecosystem_audit_thresholds
import pytest
from fake_project_gh import FakeProjectGh


def _repo_snapshot(
    name: str,
    *,
    files_over_350: int = 0,
    stale_overrides: int = 0,
    flake_rate: float | str | None = 0.0,
    latency: float | str | None = 15.0,
    idle_pct: float | None = 5.0,
) -> dict[str, Any]:
    ci_status = "NOT_MEASURED" if flake_rate is None or isinstance(flake_rate, str) else "MEASURED"
    su_block = (
        {
            "status": "MEASURED",
            "idle_slot_hours": 1.0,
            "total_slot_hours": 20.0,
            "idle_share_pct": idle_pct,
            "all_empty_minutes": 0,
            "over_cap_minutes": 0,
        }
        if idle_pct is not None
        else {"status": "NOT_MEASURED"}
    )
    return {
        "name": name,
        "input_path": f"/tmp/{name}",
        "ref": "HEAD",
        "commit_sha": "abcdef1234567890",
        "codebase": {
            "src": {
                "files": 10,
                "loc": 1000,
                "return_typed_pct": 100.0,
                "files_over_200": 1,
                "files_over_350": files_over_350,
                "files_over_400": 0,
                "max_cc": 10,
                "max_nesting": 3,
                "shallow_wrappers": 0,
                "shallow_wrapper_pct": 0.0,
                "bare_except": 0,
                "broad_except": 0,
                "silent_except_pass": 0,
                "docstrings_total": 0,
                "why_comments": 2,
                "other_prose_comments": 0,
                "noqa_comments": 0,
                "direct_env_reads": 0,
                "sys_exit_calls": 0,
            },
            "tests": {
                "files": 5,
                "loc": 500,
                "test_functions": 25,
                "unittest_imports": 0,
                "files_over_900": 0,
            },
            "architecture": {
                "import_cycle_count": 0,
                "hub_modules": [],
                "unimported_module_count": 0,
            },
            "budgets": {
                "present": True,
                "over_budget_count": 0,
                "orphaned_override_count": 0,
                "stale_override_count": stale_overrides,
            },
            "tooling": {
                "static_typecheckers_configured": ["ty"],
                "unpinned_github_actions_count": 0,
                "unpinned_docker_from_count": 0,
            },
            "target_shallow_wrapper_ratchet": {"status": "NOT_MEASURED", "reason": "absent"},
        },
        "agent_loop": {
            "knowledge": {
                "present": True,
                "missing_stores": [],
                "extra_ledger_stores": [],
                "chronological_violations": 0,
                "chronological_violations_historical": 0,
                "pending_fragment_files": 0,
                "pending_fragment_rows": 0,
                "kb_files": 1,
                "wisdom_files": 1,
                "calibration_rows": 5,
                "ev_error_median": 1.0,
                "bug_ev_drag_count": 0,
                "touch_set_precision_mean": 1.0,
                "tool_call_failure_rate": 0.0,
                "tool_call_failure_count": 0,
                "tool_call_count": 10,
                "tool_call_measured_count": 1,
                "tool_call_total_count": 1,
            },
            "git_history": {
                "revert_commits": 0,
                "commits_analyzed": 10,
                "revert_rate_pct": 0.0,
                "hot_files": [],
                "guardrail_touch_count": 0,
                "skip_review_commit_mentions": 0,
            },
            "held_out_benchmark": {"status": "MEASURED", "pass_at_1": 1.0, "passed": 10, "total": 10, "open_tasks": 0},
            "ci_verification": {
                "status": ci_status,
                "flake_rate": flake_rate,
                "flaky_runs": 0,
                "total_job_runs": 10,
                "patch_to_verdict_seconds_median": latency,
            },
            "slow_improvement_flags": {"status": "MEASURED", "flagged_count": 0, "flags": []},
            "slot_utilisation": su_block,
            "slice_economics": {
                "status": "MEASURED",
                "risk_adjusted_ev_per_slot_hour": 10.0,
                "normalised_ev_per_slot_hour": 1.0,
                "entropy_risk_correlation": 0.0,
                "attempts": 5,
                "bands": {},
                "risk": {"halt_rate": 0.0, "resume_rate": 0.0, "recut_rate": 0.0},
                "pr_timeline": {},
                "stage4_ci_wait": {},
            },
            "not_measured": {},
        },
    }


def _snapshot(generated_at: str = "2026-12-13T22:00:00Z", *repos: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": 1,
        "generated_at": generated_at,
        "target_score": 9.5,
        "target_enforced": False,
        "repos": list(repos),
    }


def test_deterministic_score_and_delta_against_previous_report(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    prev_md = """# Ecosystem Audit Report (2026-12-13T13-37-52Z)

| # | Aspect | HAC (vs earlier) | COH (vs earlier) |
| --- | --- | --- | --- |
| 1 | Architecture & boundaries | 9.5 (=) | 10.0 (=) |
| 2 | Modularity & sizing | 9.0 (=) | 9.0 (=) |
|   | **Mean (12 aspects)** | **9.25** (=) | **9.50** (=) |
"""
    (docs_dir / "ecosystem-audit-report-2026-12-13T13-37-52Z.md").write_text(prev_md, encoding="utf-8")
    (docs_dir / "ecosystem-audit-report-2026-12-13T23-00-00Z.md").write_text(prev_md, encoding="utf-8")

    snap = _snapshot(
        "2026-12-13T22-00-00Z".replace("22-00-00Z", "22:00:00Z"),
        _repo_snapshot("holon-agentic-coder", files_over_350=2),
        _repo_snapshot("holon-coherence"),
    )
    snap_path = tmp_path / "snap.json"
    snap_path.write_text(json.dumps(snap), encoding="utf-8")
    audits_file = docs_dir / "self-improvement-audits.md"
    audits_file.write_text("# Self-Improvement Audit Log\n\n## Entries\n", encoding="utf-8")

    rc = ecosystem_audit_render.main(
        [
            "--snapshot",
            str(snap_path),
            "--root",
            str(tmp_path),
            "--write-report",
            "--update-audit-log",
            "--trigger",
            "fifth-merge",
        ]
    )
    assert rc == 0
    written = docs_dir / "ecosystem-audit-report-2026-12-13T22-00-00Z.md"
    assert written.is_file()
    text = written.read_text(encoding="utf-8")
    assert "vs ecosystem-audit-report-2026-12-13T13-37-52Z.md" in text
    assert "| 1 | Clean Architecture & Layer Boundaries | 10.0 (+0.5) | 10.0 (=) |" in text
    assert "| 2 | Modularity, Cohesion & File Sizing | 9.7 (+0.7) | 10.0 (+1.0) |" in text
    assert "**9.88 (+0.63)**" in text
    assert "**9.90 (+0.40)**" in text
    audit_text = audits_file.read_text(encoding="utf-8")
    assert "Fifth-Merge Audit (0-LLM)" in audit_text
    assert check_audit_log.check_audit_log(audit_text) == []


def test_threshold_extraction_covers_all_five_triggers() -> None:
    snap = _snapshot(
        "2026-12-13T22:00:00Z",
        _repo_snapshot("holon-agentic-coder", files_over_350=3, stale_overrides=4, flake_rate=0.05, idle_pct=40.0),
        _repo_snapshot("holon-coherence", flake_rate="NOT_MEASURED", latency="NOT_MEASURED", idle_pct=40.0),
    )
    findings = ecosystem_audit_thresholds.extract_threshold_findings(snap)
    categories = [f.category for f in findings]
    assert categories == [
        "over_350",
        "stale_overrides",
        "flake_rate",
        "idle_slot_h",
        "not_measured_verification",
    ]


def _audit_log_titles(tmp_path: Path, *flags: str) -> list[tuple[str, list[str]]]:
    snap_path = tmp_path / "snap.json"
    snap_path.write_text(json.dumps(_snapshot("2026-12-13T22:00:00Z", _repo_snapshot("holon-agentic-coder"))), "utf-8")
    recorded: list[tuple[str, list[str]]] = []

    def appender(_root: Path, _audits: Path, title: str, bullets: Any) -> str:
        recorded.append((title, list(bullets)))
        return title

    argv = ["--snapshot", str(snap_path), "--root", str(tmp_path), "--update-audit-log", *flags]
    assert ecosystem_audit_render.main(argv, audit_appender=appender) == 0
    return recorded


def test_the_routine_audit_records_zero_llm_and_synthesis_is_recorded_only_when_requested(tmp_path: Path) -> None:
    ((routine_title, routine_bullets),) = _audit_log_titles(tmp_path)
    assert routine_title == "Routine Audit (0-LLM)"
    assert "LLM synthesis" not in " ".join(routine_bullets)
    ((opt_in_title, opt_in_bullets),) = _audit_log_titles(tmp_path, "--llm-synthesis")
    assert opt_in_title == "Routine Audit (LLM synthesis)"
    assert "LLM synthesis requested explicitly" in opt_in_bullets[0]


def test_the_renderer_makes_no_llm_call_and_the_docs_state_synthesis_is_opt_in() -> None:
    root = Path(__file__).resolve().parents[1]
    renderer = (root / ".agents/skills/ecosystem_audit/scripts/ecosystem_audit_render.py").read_text("utf-8")
    assert not any(token in renderer for token in ("anthropic", "openai", "claude -p", "llm_client"))
    skill = " ".join((root / ".agents/skills/ecosystem_audit/SKILL.md").read_text("utf-8").split())
    audit = " ".join((root / ".agents/self-improvement-audit.md").read_text("utf-8").split())
    assert "LLM synthesis is opt-in" in skill
    assert "--llm-synthesis" in skill
    assert "Routine audits run 0 LLM synthesis" in audit
    assert "only on an explicit request" in audit
    assert (
        "qualitative scoring, regression synthesis, and remediation GitHub Issue logging run on the session model"
        not in skill
    )


def test_deduplicate_and_file_issues_respects_open_issues_and_dry_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    gh = FakeProjectGh()
    gh.open_lists["Holon-Agentic-Coder/holon-agentic-coder"] = [
        {"number": 100, "title": "HAC files_over_350 cleanup", "labels": [{"name": "holon-agentic-coder"}]}
    ]
    gh.open_lists["Holon-Agentic-Coder/holon-coherence"] = [
        {"number": 101, "title": "Unrelated work", "labels": [{"name": "enhancement"}]}
    ]
    snap = _snapshot(
        "2026-12-13T22:00:00Z",
        _repo_snapshot("holon-agentic-coder", files_over_350=2),
        _repo_snapshot("holon-coherence", stale_overrides=3, flake_rate=0.1),
    )
    snap_path = tmp_path / "snap.json"
    snap_path.write_text(json.dumps(snap), encoding="utf-8")

    assert (
        ecosystem_audit_render.main(
            ["--snapshot", str(snap_path), "--root", str(tmp_path), "--write-report", "--file-issues", "--dry-run"],
            gh=gh,
        )
        == 0
    )
    assert gh.created == []
    assert not (tmp_path / "docs" / "ecosystem-audit-report-2026-12-13T22-00-00Z.md").exists()
    dry_out = capsys.readouterr().out
    assert "Deduplicated against open issue `holon-agentic-coder#100`" in dry_out
    assert "Filed `DRY-RUN`: `holon-coherence`" in dry_out

    assert (
        ecosystem_audit_render.main(["--snapshot", str(snap_path), "--root", str(tmp_path), "--file-issues"], gh=gh)
        == 0
    )
    assert [created["title"] for created in gh.created] == [
        "Prune 3 stale module_budgets.json override(s) in holon-coherence",
        "Investigate CI flake_rate spike (10.0%) in holon-coherence",
    ]
    assert {created["repo"] for created in gh.created} == {"Holon-Agentic-Coder/holon-coherence"}
    assert all(created["labels"][1].startswith("priority:P") for created in gh.created)
    for number in (900, 901):
        card = f"ITEM_NODE_holon-coherence_{number}"
        assert gh.field_values[card]["Status"] == "Ready"
    out = capsys.readouterr().out
    assert "Deduplicated against open issue `holon-agentic-coder#100`" in out
    assert "Filed `holon-coherence#900`" in out
    assert "Filed `holon-coherence#901`" in out
