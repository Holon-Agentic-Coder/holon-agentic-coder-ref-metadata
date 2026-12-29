from __future__ import annotations

import json
import re
import shutil
import subprocess
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path
from typing import Any

import harness_bootstrap
from flow_worktree import clean_slug
from harness_shell import git_stdout, utc_stamp
from launch_readiness_paths import intent_files, parse_touch_set
from launch_readiness_resume import check_with_target_config, detect_pinned_prettier_version
from resume_main_moves import main_moves_since_plan, refresh_main
from resume_plan import (
    mapping_field,
    read_flow_checkpoint,
    recorded_base,
    recorded_plan_branch,
    recorded_plan_files,
    resolve_plan_ref,
)
from resume_planned import plan_refs, plan_text_commits
from resume_recorded_branches import missing_branch_refusals

HARNESS_ROOT = harness_bootstrap.ROOT

FORMAT_FAIL_LINE = re.compile(r"Would reformat:\s+(.+?)\s*$")
CHECK_FAIL_LINE = re.compile(r"^([^:\s][^:]*\.py):\d+:\d+:")


def existing_flow_worktree(worktree: Path, slug: str) -> Path:
    resolved = worktree.resolve()
    if resolved.name == "main" and slug:
        candidate = resolved.parent / f"flow-{clean_slug(slug)}"
        if candidate.is_dir():
            return candidate
    return resolved


def read_recorded_checkpoint(checkpoint: Path | None, worktree: Path, slug: str) -> dict[str, Any]:
    target = checkpoint
    if (target is None or not target.is_file()) and slug:
        candidate = worktree / ".holon" / "flow" / f"checkpoint-{clean_slug(slug)}.json"
        if candidate.is_file():
            target = candidate
    return read_flow_checkpoint(target)


def _enters_stage_three(checkpoint_data: Mapping[str, Any], from_stage: str | None) -> bool:
    if from_stage is not None:
        return from_stage == "execute"
    current = checkpoint_data.get("current_stage")
    if isinstance(current, str):
        return current == "execute"
    completed = checkpoint_data.get("completed_stages")
    if isinstance(completed, list):
        return "plan" in completed and "execute" not in completed
    return False


def _is_ancestor(
    worktree: Path, ancestor: str, descendant: str, run: Callable[..., subprocess.CompletedProcess[str]]
) -> bool:
    done = run(
        ["git", "-C", str(worktree), "merge-base", "--is-ancestor", ancestor, descendant],
        capture_output=True,
        text=True,
        check=False,
    )
    return done.returncode == 0


def _plan_text_holds_main(
    worktree: Path, plan_branch: str, run: Callable[..., subprocess.CompletedProcess[str]]
) -> bool:
    if not plan_refs(worktree, plan_branch):
        return True
    written = plan_text_commits(worktree, plan_branch)
    # why: main merged into the plan branch after the plan was written makes the tip look new while the text is old
    return bool(written) and all(_is_ancestor(worktree, "refs/remotes/origin/main", commit, run) for commit in written)


def plan_tip_ancestry_failure(
    worktree: Path,
    checkpoint_data: Mapping[str, Any],
    from_stage: str | None,
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, str] | None:
    if not _enters_stage_three(checkpoint_data, from_stage):
        return None
    plan_branch = recorded_plan_branch(checkpoint_data)
    plan_ref = resolve_plan_ref(worktree, plan_branch)
    if plan_ref is None:
        return None
    if fetch_error := refresh_main(worktree):
        return {
            "kind": "plan-tip-ancestry",
            "ref": plan_branch or "HEAD",
            "fetch_error": fetch_error,
            "message": (
                "Refused (plan-tip-ancestry): origin/main could not be fetched, so nobody can say what main changed "
                f"since the plan ({fetch_error}); resume again once origin answers."
            ),
        }
    base = recorded_base(checkpoint_data)
    tip_ok = _is_ancestor(worktree, "refs/remotes/origin/main", plan_ref, run)
    base_ok = not base or _is_ancestor(worktree, "refs/remotes/origin/main", base, run)
    if tip_ok and base_ok and (base or _plan_text_holds_main(worktree, plan_branch, run)):
        return None
    label = plan_branch or "HEAD"
    return {
        "kind": "plan-tip-ancestry",
        "ref": label,
        "message": (
            f"Refused (plan-tip-ancestry): the plan of '{label}' predates origin/main and the resume enters Stage 3; "
            "amend the intent and resume from Stage 1 on the same branch and PR with --amend-intent (never re-cut), "
            "or with the maintainer's approval pass --accept-resume-failure plan-tip-ancestry."
        ),
    }


def branch_changed_files(worktree: Path) -> list[str]:
    if git_stdout(worktree, "rev-parse", "--verify", "--quiet", "refs/remotes/origin/main^{commit}") is None:
        return []
    committed = git_stdout(worktree, "diff", "--name-only", "origin/main...HEAD") or ""
    unstaged = git_stdout(worktree, "diff", "--name-only") or ""
    untracked = git_stdout(worktree, "ls-files", "--others", "--exclude-standard") or ""
    candidates = {*committed.splitlines(), *unstaged.splitlines(), *untracked.splitlines()}
    return sorted(
        path for path in candidates if path and not path.startswith(".holon/") and (worktree / path).is_file()
    )


def _plan_touch_set(worktree: Path, plan_branch: str, changed: Iterable[str]) -> set[str]:
    found: set[str] = set().union(*recorded_plan_files(worktree, plan_branch).values())
    for path in changed:
        if path.startswith("plans/") and path.endswith(".md") and not path.endswith("_calibration.md"):
            found |= parse_touch_set((worktree / path).read_text(encoding="utf-8", errors="replace"))
    return found


def allowed_resume_paths(
    worktree: Path,
    intent: Mapping[str, Any] | None,
    checkpoint_data: Mapping[str, Any],
    changed: Iterable[str] = (),
) -> set[str]:
    context = mapping_field(checkpoint_data, "context")
    raw_intent = dict(intent) if intent is not None else dict(mapping_field(context, "intent_data"))
    return intent_files(raw_intent) | _plan_touch_set(worktree, recorded_plan_branch(checkpoint_data), changed)


def _ruff_prefix(worktree: Path, run: Callable[..., subprocess.CompletedProcess[str]]) -> list[str] | None:
    if shutil.which("uv") and (worktree / "pyproject.toml").is_file():
        return ["uv", "run", "ruff"]
    if ruff_bin := shutil.which("ruff"):
        return [ruff_bin]
    if run is not subprocess.run:
        return ["uv", "run", "ruff"]
    return None


def _normalise_reported_path(worktree: Path, raw: str) -> str:
    cleaned = raw.strip().removeprefix("./")
    try:
        return Path(cleaned).resolve().relative_to(worktree.resolve()).as_posix()
    except ValueError:
        return cleaned


def _parse_ruff_format_paths(worktree: Path, output: str, candidates: list[str]) -> list[str]:
    matched = [
        _normalise_reported_path(worktree, m.group(1))
        for line in output.splitlines()
        if (m := FORMAT_FAIL_LINE.search(line))
    ]
    return sorted({p for p in matched if p in candidates}) or candidates


def _parse_ruff_check_paths(worktree: Path, output: str, candidates: list[str]) -> list[str]:
    matched = [
        _normalise_reported_path(worktree, m.group(1))
        for line in output.splitlines()
        if (m := CHECK_FAIL_LINE.match(line.strip()))
    ]
    return sorted({p for p in matched if p in candidates}) or candidates


def ruff_failures(
    worktree: Path,
    files: list[str],
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> list[tuple[str, str]]:
    py_files = [path for path in files if path.endswith(".py")]
    if not py_files:
        return []
    prefix = _ruff_prefix(worktree, run)
    if prefix is None:
        return []
    found: list[tuple[str, str]] = []
    checks = (
        ("ruff-format", [*prefix, "format", "--check", *py_files], _parse_ruff_format_paths),
        ("ruff-check", [*prefix, "check", "--output-format", "concise", *py_files], _parse_ruff_check_paths),
    )
    for kind, cmd, parser in checks:
        try:
            done = run(cmd, cwd=worktree, capture_output=True, text=True, timeout=60, check=False)
        except (OSError, subprocess.TimeoutExpired):
            continue
        if done.returncode != 0:
            output = f"{done.stdout or ''}\n{done.stderr or ''}"
            for path in parser(worktree, output, py_files):
                found.append((path, kind))
    return found


def prettier_failures(
    worktree: Path,
    files: list[str],
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> list[tuple[str, str]]:
    version = detect_pinned_prettier_version(worktree)
    md_files = [path for path in files if path.endswith(".md")]
    if version is None or not md_files:
        return []
    try:
        done = check_with_target_config(worktree, version, md_files, run)
    except (OSError, subprocess.TimeoutExpired):
        return [(path, "prettier") for path in md_files]
    if done.returncode == 0:
        return []
    output = f"{done.stdout or ''}\n{done.stderr or ''}"
    named = [path for path in md_files if path in output]
    return [(path, "prettier") for path in (named or md_files)]


def _is_accepted(failure: Mapping[str, str], accepted: set[str]) -> bool:
    if not accepted:
        return False
    kind = failure["kind"]
    file_path = failure.get("file", "")
    return bool(
        kind in accepted or (kind.startswith("ruff") and "ruff" in accepted) or (file_path and file_path in accepted)
    )


def _judged_ancestry(
    worktree: Path,
    intent: Mapping[str, Any] | None,
    checkpoint_data: Mapping[str, Any],
    changed: Iterable[str],
    ancestry: dict[str, str],
) -> tuple[list[str], list[dict[str, str]]]:
    if "fetch_error" in ancestry:
        return [], [ancestry]
    moves = main_moves_since_plan(worktree, intent, checkpoint_data, changed)
    if moves.clear:
        return [moves.approval_line(ancestry["ref"])], []
    return [], [{**ancestry, "message": f"{ancestry['message']} {moves.refusal_detail()}"}]


def evaluate_resume_preflight(
    worktree: Path,
    slug: str,
    intent: Mapping[str, Any] | None = None,
    checkpoint: Path | None = None,
    from_stage: str | None = None,
    accept_failures: Iterable[str] = (),
    state_dir: Path | None = None,
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
) -> dict[str, Any]:
    flow_wt = existing_flow_worktree(worktree, slug)
    checkpoint_data = read_recorded_checkpoint(checkpoint, flow_wt, slug)
    failures: list[dict[str, str]] = []
    standing_approvals: list[str] = []
    changed = branch_changed_files(flow_wt)
    if ancestry := plan_tip_ancestry_failure(flow_wt, checkpoint_data, from_stage, run=run):
        approval, refused = _judged_ancestry(flow_wt, intent, checkpoint_data, changed, ancestry)
        standing_approvals += approval
        failures += refused
    allowed = allowed_resume_paths(flow_wt, intent, checkpoint_data, changed)
    for path, kind in [*ruff_failures(flow_wt, changed, run=run), *prettier_failures(flow_wt, changed, run=run)]:
        if path not in allowed:
            failures.append(
                {
                    "kind": kind,
                    "file": path,
                    "message": (
                        f"Refused ({kind}): {path} fails {kind} outside intent scope and plan touch set "
                        f"(pass --accept-resume-failure {kind} or {path} to override)."
                    ),
                }
            )
    accepted_set = {item.strip() for item in accept_failures if item.strip()}
    remaining = [item for item in failures if not _is_accepted(item, accepted_set)]
    report = {
        "slug": slug,
        "worktree": str(flow_wt),
        "ok": not remaining,
        "failures": failures,
        "accepted": [item for item in failures if _is_accepted(item, accepted_set)],
        "standing_approvals": standing_approvals,
        "refusals": [item["message"] for item in remaining],
        "checked_at": utc_stamp(),
    }
    if state_dir is not None and slug:
        state_dir.mkdir(parents=True, exist_ok=True)
        out = state_dir / f"flow_{clean_slug(slug)}_resume_preflight.json"
        out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def resume_preflight_refusal(
    worktree: Path | None,
    slug: str,
    intent: Mapping[str, Any] | None = None,
    checkpoint: Path | None = None,
    from_stage: str | None = None,
    accept_failures: Iterable[str] = (),
    state_dir: Path | None = None,
    run: Callable[..., subprocess.CompletedProcess[str]] = subprocess.run,
    retired: Iterable[str] = (),
    log: Callable[[str], None] = print,
) -> str | None:
    if worktree is None:
        return None
    flow_wt = existing_flow_worktree(worktree, slug)
    if not flow_wt.is_dir() or git_stdout(flow_wt, "rev-parse", "--git-dir") is None:
        return None
    retiring = tuple(retired) if from_stage == "plan" else ()
    if missing := missing_branch_refusals(flow_wt, read_recorded_checkpoint(checkpoint, flow_wt, slug), retiring):
        return "\n".join(missing)
    report = evaluate_resume_preflight(
        flow_wt,
        slug,
        intent=intent,
        checkpoint=checkpoint,
        from_stage=from_stage,
        accept_failures=accept_failures,
        state_dir=state_dir,
        run=run,
    )
    for line in report["standing_approvals"]:
        log(line)
    refusals = report["refusals"]
    return "\n".join(refusals) if refusals else None
