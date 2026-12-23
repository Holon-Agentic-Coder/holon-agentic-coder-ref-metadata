from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any


def repo_aliases(name: str) -> tuple[str, ...]:
    low = name.strip().lower()
    parts = [part for part in low.split("-") if part]
    aliases: list[str] = [low]
    if low == "harness" or "metadata" in parts:
        aliases.append("harness")
    elif len(parts) >= 3:
        aliases.append("".join(part[0] for part in parts))
    elif len(parts) == 2 and len(parts[1]) >= 3:
        aliases.append(parts[1][:3])
    return tuple(dict.fromkeys(aliases))


def repo_label(name: str) -> str:
    low = name.strip().lower()
    parts = [part for part in low.split("-") if part]
    if low == "harness" or "metadata" in parts:
        return "Harness"
    if len(parts) >= 3:
        return "".join(part[0] for part in parts).upper()
    if len(parts) == 2 and len(parts[1]) >= 3:
        return parts[1][:3].upper()
    return name


CATEGORY_KEYWORDS: dict[str, tuple[str, ...]] = {
    "over_350": ("350", "over 350", "files_over_350", ">350"),
    "stale_overrides": ("stale", "module_budgets"),
    "flake_rate": ("flake_rate", "flake"),
    "not_measured_verification": ("not_measured", "gh_ci_fetch", "ci verification", "flake_rate"),
    "idle_slot_h": ("idle_slot_h", "idle slot", "idle"),
}


@dataclass(frozen=True)
class ThresholdFinding:
    key: str
    category: str
    repo: str
    title: str
    issue_type: str
    priority: str
    tags: tuple[str, ...]
    detail: str


def _maybe_float(value: Any) -> float | None:
    return float(value) if isinstance(value, int | float) and not isinstance(value, bool) else None


def _num(mapping: Mapping[str, Any], key: str, default: float = 0.0) -> float:
    val = _maybe_float(mapping.get(key))
    return default if val is None else val


def _measured_num(mapping: Mapping[str, Any], key: str) -> float | None:
    return _maybe_float(mapping.get(key)) if mapping.get("status") == "MEASURED" else None


def _opt_penalty(value: float | None, scale: float, cap: float, missing: float) -> float:
    return missing if value is None else min(cap, max(0.0, value) * scale)


ASPECT_8_FORMULA_CHANGED_ON = "2026-12-23"
ASPECT_8_LEGACY_FIELD = "aspect_8_legacy_broad_except_score"


def _clamp_score(score: float) -> float:
    return round(max(0.0, min(10.0, score)), 1)


def _swallowed_error_base(src: Mapping[str, Any]) -> float:
    return 10.0 - 0.5 * _num(src, "bare_except") - 0.5 * _num(src, "silent_except_pass")


def _legacy_error_handling_raw(src: Mapping[str, Any]) -> float:
    return _swallowed_error_base(src) - 0.01 * min(_num(src, "broad_except"), 50)


def legacy_error_handling_score(src: Mapping[str, Any]) -> float:
    return _clamp_score(_legacy_error_handling_raw(src))


def _error_handling_raw(src: Mapping[str, Any]) -> float:
    if "unlogged_broad_except" not in src:  # why: an unmeasured signal must not score as zero unlogged handlers
        return _legacy_error_handling_raw(src)
    return _swallowed_error_base(src) - 0.5 * _num(src, "unlogged_broad_except")


def _codebase_scores(cb: Mapping[str, Any], al: Mapping[str, Any]) -> list[float]:
    src = cb.get("src") or {}
    tests = cb.get("tests") or {}
    arch = cb.get("architecture") or {}
    budgets = cb.get("budgets") or {}
    tool = cb.get("tooling") or {}
    ci = al.get("ci_verification") or {}
    kn = al.get("knowledge") or {}
    prec = _maybe_float(kn.get("touch_set_precision_mean"))
    prec_pen = max(0.0, (1.0 - prec) * 5.0) if prec is not None else 0.3
    flake_val = _maybe_float(ci.get("flake_rate"))
    lat_pen = 0.2 if _maybe_float(ci.get("patch_to_verdict_seconds_median")) is None else 0.0
    tc_pen = 0.0 if tool.get("static_typecheckers_configured") else 0.5
    return [
        10.0 - 0.5 * _num(arch, "import_cycle_count") - 0.1 * min(_num(arch, "unimported_module_count"), 10),
        10.0
        - 0.15 * _num(src, "files_over_350")
        - 0.05 * _num(budgets, "stale_override_count")
        - min(1.5, _num(src, "shallow_wrapper_pct") / 4.0),
        10.0 - 0.05 * max(0.0, _num(src, "max_cc") - 15) - 0.25 * max(0.0, _num(src, "max_nesting") - 4),
        10.0 - max(0.0, (100.0 - _num(src, "return_typed_pct")) * 0.1) - tc_pen,
        10.0 - 0.05 * _num(src, "docstrings_total") - 0.1 * _num(src, "other_prose_comments"),
        9.0 - 0.2 * _num(arch, "import_cycle_count") - 0.02 * min(_num(src, "shallow_wrappers"), 50),
        10.0 - 0.2 * _num(tests, "unittest_imports") - _opt_penalty(flake_val, 20.0, 3.0, 0.4) - lat_pen,
        _error_handling_raw(src),
        10.0
        - 0.5 * _num(tool, "unpinned_github_actions_count")
        - 0.5 * _num(tool, "unpinned_docker_from_count")
        - prec_pen,
    ]


def _loop_scores(al: Mapping[str, Any]) -> list[float]:
    kn = al.get("knowledge") or {}
    gh = al.get("git_history") or {}
    su = al.get("slot_utilisation") or {}
    econ = al.get("slice_economics") or {}
    held = al.get("held_out_benchmark") or {}
    slow = al.get("slow_improvement_flags") or {}
    if not kn.get("present"):
        a10 = 7.0
    else:
        a10 = (
            10.0
            - 0.5 * len(kn.get("missing_stores") or [])
            - 0.2 * _num(kn, "chronological_violations")
            - min(1.5, _num(kn, "pending_fragment_files") / 1000.0)
        )
    pass_at_1 = _measured_num(held, "pass_at_1")
    pass_pen = 0.5 if pass_at_1 is None else max(0.0, (1.0 - pass_at_1) * 3.0)
    a11 = 10.0 - 0.2 * _num(gh, "revert_commits") - 0.1 * (_measured_num(slow, "flagged_count") or 0.0) - pass_pen
    risk = econ.get("risk") or {}
    halt_raw = risk.get("halt_rate") if econ.get("status") == "MEASURED" else None
    halt_val = float(halt_raw) if isinstance(halt_raw, int | float) else None
    a12 = (
        10.0 - _opt_penalty(_measured_num(su, "idle_share_pct"), 0.04, 3.0, 0.5) - _opt_penalty(halt_val, 5.0, 3.0, 0.5)
    )
    return [a10, a11, a12]


def score_repo_aspects(repo: Mapping[str, Any]) -> list[float]:
    cb = repo.get("codebase") or {}
    al = repo.get("agent_loop") or {}
    return [_clamp_score(s) for s in [*_codebase_scores(cb, al), *_loop_scores(al)]]


def _tf(
    cat: str,
    repo: str,
    title: str,
    detail: str,
    prio: str = "normal",
    kind: str = "task",
    tag: str = "audit",
) -> ThresholdFinding:
    return ThresholdFinding(f"{cat}:{repo}", cat, repo, title, kind, prio, (repo, "audit", tag), detail)


def _repo_ci_finding(name: str, ci: Mapping[str, Any], flake_threshold: float) -> ThresholdFinding | None:
    flake = _maybe_float(ci.get("flake_rate"))
    lat = _maybe_float(ci.get("patch_to_verdict_seconds_median"))
    if flake is None or lat is None:
        detail = f"ci_verification={ci.get('status') or 'NOT_MEASURED'}"
        return _tf(
            "not_measured_verification",
            name,
            f"Restore CI verification metrics (NOT_MEASURED) for {name}",
            detail,
            "high",
            "bug",
            "verification",
        )
    if flake > flake_threshold:
        pct = round(flake * 100.0, 2)
        return _tf(
            "flake_rate",
            name,
            f"Investigate CI flake_rate spike ({pct}%) in {name}",
            f"flake_rate={flake}",
            "high",
            "bug",
            "verification",
        )
    return None


def _idle_finding(
    su: Mapping[str, Any], idle_share_threshold: float, seen_idle: bool
) -> tuple[ThresholdFinding | None, bool]:
    if seen_idle or su.get("status") != "MEASURED" or _num(su, "idle_share_pct") < idle_share_threshold:
        return None, seen_idle
    pct, total = su["idle_share_pct"], su.get("total_slot_hours")
    return (
        _tf(
            "idle_slot_h",
            "harness",
            f"Reduce elevated idle_slot_h ({pct}% idle across {total} slot-h)",
            f"idle_slot_hours={su.get('idle_slot_hours')}/{total} ({pct}%)",
            "high",
            "task",
            "slots",
        ),
        True,
    )


def _repo_threshold_findings(
    repo: Mapping[str, Any],
    flake_threshold: float,
    idle_share_threshold: float,
    seen_idle: bool,
) -> tuple[list[ThresholdFinding], bool]:
    name = str(repo["name"])
    cb = repo.get("codebase") or {}
    al = repo.get("agent_loop") or {}
    src = cb.get("src") or {}
    budgets = cb.get("budgets") or {}
    found: list[ThresholdFinding] = []
    if (over := int(src.get("files_over_350") or 0)) > 0:
        found.append(
            _tf(
                "over_350",
                name,
                f"Split {over} source module(s) over 350 lines in {name}",
                f"files_over_350={over}",
                tag="modularity",
            )
        )
    if budgets.get("present") and (stale := int(budgets.get("stale_override_count") or 0)) > 0:
        found.append(
            _tf(
                "stale_overrides",
                name,
                f"Prune {stale} stale module_budgets.json override(s) in {name}",
                f"stale_override_count={stale}",
                tag="hygiene",
            )
        )
    if ci_finding := _repo_ci_finding(name, al.get("ci_verification") or {}, flake_threshold):
        found.append(ci_finding)
    idle_finding, seen_idle = _idle_finding(al.get("slot_utilisation") or {}, idle_share_threshold, seen_idle)
    if idle_finding is not None:
        found.append(idle_finding)
    return found, seen_idle


def extract_threshold_findings(
    report: Mapping[str, Any],
    *,
    flake_threshold: float = 0.02,
    idle_share_threshold: float = 25.0,
) -> list[ThresholdFinding]:
    findings: list[ThresholdFinding] = []
    seen_idle = False
    for repo in report.get("repos") or []:
        repo_findings, seen_idle = _repo_threshold_findings(repo, flake_threshold, idle_share_threshold, seen_idle)
        findings.extend(repo_findings)
    return findings
