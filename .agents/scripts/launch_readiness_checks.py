from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

import harness_bootstrap
import check_slot_utilisation
import flow_registry
import intent_coverage
from harness_shell import git_stdout
from launch_readiness_budget_check import live_budget_check_refusal
from launch_readiness_hygiene import (
    budget_headroom_refusal,
    harness_reference_refusal,
    import_cycle_advisories,
    slug_length_refusal,
    unverified_ratchet_refusal,
)
from launch_readiness_paths import intent_files
from launch_readiness_resume import resume_refusal_lines
from launch_readiness_scope import scope_path_refusal
from resume_preflight import resume_preflight_refusal

HARNESS_ROOT = harness_bootstrap.ROOT
STATIC_ONLY_ENV = "HOLON_LAUNCH_STATIC_ONLY"
FULL_SUITE_ENV = "HOLON_LAUNCH_FULL_SUITE"
TRUTHY_ENV = frozenset({"1", "true", "yes", "on"})

_DEFAULT_PROCESS_LISTER = check_slot_utilisation.list_process_lines

CHECKED_ITEM = re.compile(r"^\s*[-*]\s+\[[xX]\]\s+")
UNCHECKED_ITEM = re.compile(r"^\s*[-*]\s+\[\s\]\s+(.*\S)\s*$")
MAINTAINER_ONLY_TARGET = re.compile(
    r"(?:holon-config/hygiene/)?module_budgets\.json|\bmodule\s+budget\s+file\b|reserved_paths\.json",
    re.IGNORECASE,
)
NEGATED_EDIT = re.compile(
    r"\b(?:never|do\s+not|don't|without|must\s+not|not)\s+(?:edit|touch|modify|change|prun)\w*",
    re.IGNORECASE,
)
POSITIVE_MAINTAINER_AUTH = re.compile(
    r"(?:maintainer\s+instruction\s*:|maintainer,\s*\d{4}-\d{2}-\d{2}\s*:)",
    re.IGNORECASE,
)
NEGATED_MAINTAINER_NOTE = re.compile(r"no\s+maintainer\s+instruction|blocked\s+on", re.IGNORECASE)
PUBLIC_NAME_CUE = re.compile(
    r"\b(?:new\s+(?:public\s+)?(?:function|constant|helper|class|symbol|name)|add\w*\s+public)\b",
    re.IGNORECASE,
)
NETWORK_READ_CUE = re.compile(
    r"\b(?:git\s+fetch|gh\s+(?:pr|run|api|issue)|network|urllib|https?://|base[- ]ci)\b",
    re.IGNORECASE,
)


def unchecked_acceptance_items(markdown: str) -> list[str]:
    items: list[str] = []
    section_level: int | None = None
    for line in markdown.splitlines():
        heading = intent_coverage.SECTION_HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            if section_level is None or level <= section_level:
                section_level = level if intent_coverage.is_section_heading(heading.group(2)) else None
            continue
        if section_level is None:
            continue
        if CHECKED_ITEM.match(line):
            continue
        unchecked = UNCHECKED_ITEM.match(line)
        if unchecked:
            items.append(unchecked.group(1).strip())
        elif items and line.strip() and line.startswith((" ", "\t")) and not line.lstrip().startswith("|"):
            items[-1] = f"{items[-1]} {line.strip()}"
    return items


def _has_recorded_maintainer_instruction(intent: Mapping[str, object], markdown: str) -> bool:
    if str(intent.get("module_budget_change") or "").strip():
        return True
    for line in markdown.splitlines():
        if POSITIVE_MAINTAINER_AUTH.search(line) and not NEGATED_MAINTAINER_NOTE.search(line):
            return True
    return False


def maintainer_only_acceptance_refusal(
    intent: Mapping[str, object], issue: str, root: Path = HARNESS_ROOT
) -> str | None:
    markdown = intent_coverage.issue_acceptance_markdown(issue)
    if markdown is None:
        return None
    if _has_recorded_maintainer_instruction(intent, markdown):
        return None
    blocked = [
        item
        for item in unchecked_acceptance_items(markdown)
        if MAINTAINER_ONLY_TARGET.search(item) and not NEGATED_EDIT.search(item)
    ]
    if not blocked:
        return None
    listed = "; ".join(blocked)
    return (
        f"Refused (maintainer-only acceptance): issue {issue} has unchecked acceptance item(s) naming a "
        f"maintainer-only path with no recorded maintainer instruction (module_budget_change): {listed}"
    )


def _cwd_pair(node: ast.expr) -> str | None:
    if not isinstance(node, ast.Tuple) or len(node.elts) != 2:
        return None
    left, right = node.elts
    if (
        isinstance(left, ast.Constant)
        and isinstance(left.value, str)
        and isinstance(right, ast.Constant)
        and isinstance(right.value, str)
    ):
        return f"{left.value}::{right.value}"
    return None


def _feature_worktree_cwd_tests(repo_dir: Path) -> list[str]:
    for rel in ("apps/sandbox-executor/tests/conftest.py", "tests/conftest.py"):
        conftest = repo_dir / rel
        if not conftest.is_file():
            continue
        try:
            tree = ast.parse(conftest.read_text(encoding="utf-8"))
        except SyntaxError:
            continue
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            if not any(isinstance(t, ast.Name) and t.id == "_FEATURE_WORKTREE_CWD_TESTS" for t in node.targets):
                continue
            if isinstance(node.value, ast.Call) and node.value.args and isinstance(node.value.args[0], ast.Set):
                pairs = (_cwd_pair(e) for e in node.value.args[0].elts)
                return sorted(pair for pair in pairs if pair is not None)
    return []


def _init_shape_tests(repo_dir: Path, scope: set[str]) -> list[str]:
    if not any(path.endswith("__init__.py") for path in scope):
        return []
    hits = git_stdout(repo_dir, "grep", "-l", "__init__.py", "--", "tests/", "apps/*/tests/") or ""
    return sorted(line.strip() for line in hits.splitlines() if line.strip())


def _stale_base_advisory(intent: Mapping[str, object], repo_dir: Path, issue: str | None, root: Path) -> str | None:
    if not issue:
        return None
    record = intent_coverage.coverage_file(issue, root, str(intent.get("slug") or "")).get(
        intent_coverage.FULL_SUITE_KEY
    )
    base_sha = str(record.get("base_sha") or "") if isinstance(record, dict) else ""
    head_sha = (git_stdout(repo_dir, "rev-parse", "origin/main") or "").strip()
    if base_sha and head_sha and not head_sha.startswith(base_sha):
        return (
            f"Advisory (stale-full-suite-base): full_suite.base_sha ({base_sha}) differs from current "
            f"origin/main ({head_sha[:12]})."
        )
    return None


def _lazy_exports_advisory(scope: set[str], joined: str) -> str | None:
    touches_flow = any(
        path.endswith(".py") and ("/flow/" in path or path.startswith("flow/")) and "tests/" not in path
        for path in scope
    )
    if (
        touches_flow
        and PUBLIC_NAME_CUE.search(joined)
        and "lazy_exports.json" not in joined
        and "flow_export_map" not in joined
    ):
        return (
            "Advisory (lazy-exports): intent touches HAC flow/ and may add a public name; state whether "
            "flow/lazy_exports.json is regenerated with flow_export_map --write."
        )
    return None


def launch_advisories(
    intent: Mapping[str, object],
    repo_dir: Path | None,
    issue: str | None = None,
    root: Path = HARNESS_ROOT,
) -> list[str]:
    advisories: list[str] = []
    scope = intent_files(dict(intent))
    joined = f"{intent.get('goal') or ''}\n{intent.get('description') or ''}"
    if repo_dir is not None and repo_dir.is_dir():
        init_tests = _init_shape_tests(repo_dir, scope)
        if init_tests:
            advisories.append(
                f"Advisory (file-shape-tests): scope touches __init__.py; check target hygiene tests: "
                f"{', '.join(init_tests)}"
            )
        if any("/flow/" in path or path.startswith("flow/") for path in scope) and NETWORK_READ_CUE.search(joined):
            cwd_tests = _feature_worktree_cwd_tests(repo_dir)
            if cwd_tests:
                advisories.append(
                    "Advisory (feature-worktree-cwd-tests): goal adds network/git/gh calls on a flow path; "
                    f"_FEATURE_WORKTREE_CWD_TESTS in conftest.py lists: {', '.join(cwd_tests)}"
                )
        if stale := _stale_base_advisory(intent, repo_dir, issue, root):
            advisories.append(stale)
        advisories.extend(import_cycle_advisories(intent, repo_dir))
    if lazy := _lazy_exports_advisory(scope, joined):
        advisories.append(lazy)
    return advisories


def advisory_lines(
    intent: Mapping[str, object] | None,
    repo_dir: Path | None,
    issue: str | None = None,
    root: Path = HARNESS_ROOT,
) -> list[str]:
    if intent is None:
        return []
    lines = launch_advisories(intent, repo_dir, issue, root)
    for line in lines:
        print(line)
    return lines


def full_suite_requested(environ: Mapping[str, str] | None = None) -> bool:
    env = os.environ if environ is None else environ
    return env.get(FULL_SUITE_ENV, "").strip().lower() in TRUTHY_ENV


def is_static_only(args: argparse.Namespace, environ: Mapping[str, str] | None = None) -> bool:
    if getattr(args, "static_only", False):
        return True
    if getattr(args, "full_suite", False) or getattr(args, "prototype", None) is not None:
        return False
    return not full_suite_requested(environ)


def _issue_checks(static_only: bool) -> list[tuple[str, Callable[..., str | None]]]:
    checks = [
        ("intent-coverage", intent_coverage.coverage_refusal),
        ("maintainer-only-acceptance", maintainer_only_acceptance_refusal),
    ]
    if not static_only:
        checks.insert(1, ("full-suite", intent_coverage.full_suite_refusal))
    return checks


def issue_checks_for(*, static_only: bool) -> list[str]:
    return [name for name, _ in _issue_checks(static_only)]


def issue_refusals(intent_path: Path, issue: str, root: Path = HARNESS_ROOT, *, static_only: bool = False) -> list[str]:
    intent = json.loads(intent_path.read_text(encoding="utf-8"))
    checks = _issue_checks(static_only)
    return [
        r if r.startswith("Refused (") else f"Refused ({name}): {r}"
        for name, check in checks
        if (r := check(intent, issue, root))
    ]


def _other_process_lines() -> list[str]:
    if check_slot_utilisation.list_process_lines is not _DEFAULT_PROCESS_LISTER:
        return check_slot_utilisation.list_process_lines()
    output = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True, check=False)
    excluded = {os.getpid(), os.getppid()}
    lines: list[str] = []
    for raw in output.stdout.splitlines():
        parts = raw.strip().split(None, 1)
        if len(parts) == 2 and parts[0].isdigit() and int(parts[0]) in excluded:
            continue
        if len(parts) == 2:
            lines.append(parts[1])
    return lines


def _state_dir() -> Path:
    override = os.environ.get("HOLON_FLOW_STATE_DIR")
    return Path(override) if override else HARNESS_ROOT / ".subagent"


def _exclude_waiting_keys(live: set[str]) -> set[str]:
    return flow_registry.filter_active_flow_keys(_state_dir(), live, exclude_waiting=True, exclude_released=True)


def launch_admission_refusal(
    candidate_intent: str | Path | None = None,
    *,
    cap: int | None = None,
    process_lines: Iterable[str] | None = None,
) -> str | None:
    lines = list(process_lines) if process_lines is not None else _other_process_lines()
    live = _exclude_waiting_keys(check_slot_utilisation.live_flow_keys(lines))
    resolved_cap = check_slot_utilisation.configured_cap(cap)
    candidate = str(candidate_intent) if candidate_intent else None
    decision = check_slot_utilisation.check_launch_admission(live, candidate, cap=resolved_cap)
    return None if decision.admitted else decision.reason


def hygiene_refusals(
    intent: Mapping[str, object] | None,
    repo_dir: Path | None,
    prototype_path: Path | None = None,
) -> list[str]:
    if intent is None:
        return []
    checks = (
        slug_length_refusal(intent),
        harness_reference_refusal(intent),
        budget_headroom_refusal(intent, repo_dir, prototype_path=prototype_path),
        unverified_ratchet_refusal(intent),
        scope_path_refusal(intent, repo_dir),
        live_budget_check_refusal(intent, repo_dir),
    )
    return [line for line in checks if line is not None]


def extra_readiness_lines(
    args: argparse.Namespace,
    intent: Mapping[str, object] | None,
    repo_dir: Path | None,
    root: Path = HARNESS_ROOT,
) -> list[str]:
    advisory_lines(intent, repo_dir, args.issue, root)
    refusals = resume_refusal_lines(
        repo_dir, intent, args.from_stage, args.confirm_adopt_plan, args.retire_plan, args.check_prettier
    )
    if args.from_stage is None:
        for line in hygiene_refusals(intent, repo_dir, prototype_path=getattr(args, "prototype", None)):
            print(line)
            refusals.append(line)
    elif intent is not None:
        slug, retired = str(intent.get("slug") or ""), args.retire_plan
        if preflight_err := resume_preflight_refusal(repo_dir, slug, intent, None, args.from_stage, retired=retired):
            print(preflight_err)
            refusals.append(preflight_err)
    if getattr(args, "check_launch_cap", False) and (cap_refusal := launch_admission_refusal(args.intent)):
        print(cap_refusal)
        refusals.append(cap_refusal)
    return refusals
