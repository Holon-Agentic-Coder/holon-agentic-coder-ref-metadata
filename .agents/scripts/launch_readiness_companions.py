from __future__ import annotations

import json
import re
import shutil
from collections.abc import Mapping, Sequence
from pathlib import Path, PurePosixPath

from harness_shell import run_captured
from launch_readiness_gates import GateRunner, gate_failure_refusals, ledger_reader_findings
from launch_readiness_paths import intent_files
from launch_readiness_symbols import (
    RepoSnapshot,
    defined_symbols,
    dotted_modules,
    extract_tokens,
    load_snapshot,
    text_entries,
    text_matches_token,
)
from prototype_imports import ModuleIndex, bindings, imported_paths, parsed

CHANGE_CUE = re.compile(
    r"\b(?:retir\w*|remov\w*|delet\w*|drop\w*|deprecat\w*|replac\w*|eliminat\w*|chang\w*|modif\w*|updat\w*|alter\w*|"
    r"fix\w*|restor\w*|refactor\w*|fail[- ]closed|boundar\w*|default\w*|signatur\w*|parameter\w*|argument\w*|kwarg\w*|"
    r"return\w*|behavio[u]?r|emit\w*|forward\w*|probe\w*|protocol|persisted|verdict|seriali[sz]\w*)\b|sys\.modules",
    re.IGNORECASE,
)
ADAPTER_OP_CUE = re.compile(
    r"\b(?:add\w*|new|implement\w*|support\w*|create\w*|method|operation|endpoint|command|clear|hold|label|GitForge)\b",
    re.IGNORECASE,
)
STANDALONE_FORGE_CUE = re.compile(
    r"(?:standalone\s+(?:module[- ]level\s+)?helper|outside\s+GitForge|without\s+(?:changing|modifying)\s+GitForge)",
    re.IGNORECASE,
)
VERDICT_PERSIST_CUE = re.compile(
    r"\b(?:persisted[- ]verdict|review_state|ReviewerResult|carried_finding\w*|seriali[sz]\w*\s+verdict|"
    r"verdict\s+(?:seriali[sz]\w*|persist\w*|restor\w*))\b",
    re.IGNORECASE,
)
GITFORGE_TRIO_SUFFIXES = (
    "flow/github/forge.py",
    "tests/flow/github/fake_github.py",
    "tests/flow/github/test_forge_protocol.py",
)
RECORDS_SUFFIXES = ("flow/review/records.py", "tests/flow/review/test_carried_finding_clean_tree.py")
SIZE_SCOPE_THRESHOLD = 12
SIZE_CRITERIA_THRESHOLD = 8


def load_intent_check_json(path: Path | None) -> dict[str, object] | None:
    if path is None or not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def run_intent_check(intent_path: Path, repo_dir: Path) -> dict[str, object] | None:
    holon_bin = shutil.which("holon")
    if holon_bin is None:
        return None
    done = run_captured([holon_bin, "intent-check", str(intent_path), "--target-worktree", str(repo_dir), "--json"])
    if not done.stdout.strip():
        return None
    try:
        data = json.loads(done.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _proposed_companion_findings(
    check_data: Mapping[str, object] | None,
    snapshot: RepoSnapshot | None,
    scope: set[str],
    tokens: list[str],
    scope_modules: set[str],
) -> tuple[list[str], list[tuple[str, str]]]:
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    raw_proposed = check_data.get("proposed") if isinstance(check_data, Mapping) else None
    if not isinstance(raw_proposed, list):
        return surfaced, omissions
    candidates = [*tokens, *sorted(scope_modules)]
    for item in raw_proposed:
        if not isinstance(item, Mapping):
            continue
        path = str(item.get("path") or "").strip()
        if not path or path in scope:
            continue
        reason = str(item.get("reason") or "proposed companion")
        source = str(item.get("source") or "intent")
        surfaced.append(f"Proposed companion: {path} ({reason}; from {source})")
        text = snapshot.read(path) if snapshot is not None else ""
        matched = [tok for tok in candidates if text_matches_token(text, tok)]
        if matched:
            omissions.append((path, f"Proposed companion ({reason}; from {source}) matching {', '.join(matched[:3])}"))
    return surfaced, omissions


def _sibling_matches_for_path(
    snapshot: RepoSnapshot, path: str, scope: set[str], tokens: list[str]
) -> tuple[list[str], list[tuple[str, str]]]:
    pure = PurePosixPath(path)
    prefix = f"{pure.parent}/{pure.stem}_" if str(pure.parent) != "." else f"{pure.stem}_"
    siblings = [p for p in snapshot.tracked if p.startswith(prefix) and p.endswith(".py") and p not in scope]
    if not siblings:
        return [], []
    base_text = snapshot.read(path)
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    for sib in siblings:
        sib_text = snapshot.read(sib)
        matched = [
            tok
            for tok in tokens
            if tok != pure.stem and not text_matches_token(base_text, tok) and text_matches_token(sib_text, tok)
        ]
        if matched:
            joined = ", ".join(repr(m) for m in matched[:3])
            surfaced.append(f"Split sibling: {sib} (matches {joined}; absent from {path})")
            omissions.append((sib, f"split sibling of {path} matching {joined} absent from {path}"))
    return surfaced, omissions


def _split_sibling_findings(
    snapshot: RepoSnapshot, scope: set[str], tokens: list[str]
) -> tuple[list[str], list[tuple[str, str]]]:
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    for path in sorted(p for p in scope if p.endswith(".py")):
        found_surfaced, found_omissions = _sibling_matches_for_path(snapshot, path, scope, tokens)
        surfaced.extend(found_surfaced)
        omissions.extend(found_omissions)
    return surfaced, omissions


def _scan_target_symbols(
    snapshot: RepoSnapshot, scope: set[str], tokens: list[str], scope_modules: set[str], has_cue: bool
) -> list[str]:
    targets: list[str] = []
    seen: set[str] = set()
    if has_cue:
        defined: set[str] = set()
        for path in scope:
            if path.endswith(".py"):
                defined |= defined_symbols(snapshot.read(path))
        for tok in tokens:
            if (tok in defined or tok in scope_modules or "." in tok) and tok not in seen:
                seen.add(tok)
                targets.append(tok)
    if any(p.endswith("container_env.py") for p in scope) or "forwarded_env" in tokens:
        for tok in ("forwarded_env", "env_file_lines"):
            if tok not in seen:
                seen.add(tok)
                targets.append(tok)
    return targets


def _symbol_caller_findings(
    snapshot: RepoSnapshot,
    scope: set[str],
    targets: list[str],
    already_flagged: set[str],
) -> tuple[list[str], list[tuple[str, str]]]:
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    by_path: dict[str, list[str]] = {}
    for sym in targets:
        needle = sym.rsplit(".", 1)[-1] if "." in sym and re.fullmatch(r"[A-Za-z_][\w.]*", sym) else sym
        for path in snapshot.grep_py(needle):
            if path in scope or path in already_flagged:
                continue
            if sym == "env_file_lines" and "characterisation" not in path:
                continue
            if text_matches_token(snapshot.read(path), sym):
                by_path.setdefault(path, []).append(sym)
    for path, matched in sorted(by_path.items()):
        joined = ", ".join(matched[:3])
        surfaced.append(f"Symbol caller: {path} (references {joined})")
        omissions.append((path, f"references {joined} outside scope"))
    return surfaced, omissions


def _domain_companion_findings(
    snapshot: RepoSnapshot, intent: Mapping[str, object], scope: set[str], joined: str, already_flagged: set[str]
) -> tuple[list[str], list[tuple[str, str]]]:
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    constraint_text = "\n".join(text_entries(intent, ("constraints", "assumptions")))
    wanted: list[tuple[str, str]] = []
    if (
        any(p.endswith("flow/github/adapter.py") for p in scope)
        and ADAPTER_OP_CUE.search(joined)
        and not STANDALONE_FORGE_CUE.search(constraint_text)
    ):
        wanted.extend((suffix, "GitForge protocol trio for adapter.py operation") for suffix in GITFORGE_TRIO_SUFFIXES)
    if any("flow/review/" in p for p in scope) and VERDICT_PERSIST_CUE.search(joined):
        wanted.extend((suffix, "persisted verdict / review_state schema") for suffix in RECORDS_SUFFIXES)
    for suffix, reason in wanted:
        for path in snapshot.tracked:
            if path.endswith(suffix) and path not in scope and path not in already_flagged:
                surfaced.append(f"Domain companion: {path} ({reason})")
                omissions.append((path, reason))
                already_flagged.add(path)
    return surfaced, omissions


def _size_advisory(intent: Mapping[str, object], scope: set[str]) -> str | None:
    criteria = intent.get("acceptance_criteria")
    criteria_count = len(criteria) if isinstance(criteria, list) else 0
    if len(scope) > SIZE_SCOPE_THRESHOLD or criteria_count > SIZE_CRITERIA_THRESHOLD:
        return (
            f"Advisory (intent-size): {len(scope)} scope paths and {criteria_count} criteria "
            f"(>{SIZE_SCOPE_THRESHOLD} paths or >{SIZE_CRITERIA_THRESHOLD} criteria); consider splitting."
        )
    return None


def _snapshot_companion_findings(
    snapshot: RepoSnapshot | None,
    intent: Mapping[str, object],
    scope: set[str],
    tokens: list[str],
    scope_modules: set[str],
    joined: str,
    flagged: set[str],
) -> tuple[list[str], list[tuple[str, str]]]:
    if snapshot is None:
        return [], []
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    targets = _scan_target_symbols(snapshot, scope, tokens, scope_modules, bool(CHANGE_CUE.search(joined)))
    for found_surfaced, found_omissions in (
        _split_sibling_findings(snapshot, scope, tokens),
        _symbol_caller_findings(snapshot, scope, targets, flagged),
        _domain_companion_findings(snapshot, intent, scope, joined, flagged),
        ledger_reader_findings(snapshot, intent, scope, flagged),
    ):
        surfaced.extend(found_surfaced)
        omissions.extend(found_omissions)
        flagged.update(path for path, _ in found_omissions)
    return surfaced, omissions


def _collect_neighbour_edges(
    snapshot: RepoSnapshot, index: ModuleIndex, scoped_py: list[str], excluded: set[str]
) -> dict[str, set[str]]:
    neighbours: dict[str, set[str]] = {}
    for path in scoped_py:
        if (tree := parsed(snapshot.read(path))) is not None:
            for imported in imported_paths(tree, path, index) & excluded:
                neighbours.setdefault(imported, set()).add(path)
    scoped_set = set(scoped_py)
    for ext in sorted(p for p in excluded if p.endswith(".py")):
        if (tree := parsed(snapshot.read(ext))) is not None:
            for bound in bindings(tree, ext, index).values():
                if bound.module_path in scoped_set:
                    neighbours.setdefault(ext, set()).add(bound.module_path)
    return neighbours


def _static_neighbour_advisories(
    snapshot: RepoSnapshot | None, intent: Mapping[str, object], scope: set[str]
) -> list[str]:
    if snapshot is None:
        return []
    out_of_scope = set(text_entries(intent, ("out_of_scope",)))
    excluded = {p for p in snapshot.tracked if any(p == r or p.endswith("/" + r.lstrip("./")) for r in out_of_scope)}
    index = ModuleIndex(snapshot.tracked)
    scoped_py = [p for p in sorted(scope) if p.endswith(".py") and p in index.files]
    if not excluded or not scoped_py:
        return []
    neighbours = _collect_neighbour_edges(snapshot, index, scoped_py, excluded)
    return [
        f"Advisory (static import neighbours): {n} is excluded from the scope but is a direct AST import "
        f"neighbour of {', '.join(sorted(c))}; confirm it is unaffected."
        for n, c in sorted(neighbours.items())
    ]


def companion_report(
    intent: Mapping[str, object],
    intent_path: Path | None,
    repo_dir: Path | None,
    *,
    intent_check_json: Path | None = None,
    ack_excluded_companions: str | None = None,
    gate_commands: Sequence[str] = (),
    gate_runner: GateRunner | None = None,
    static_only: bool = False,
) -> tuple[list[str], list[str]]:
    scope = intent_files(dict(intent))
    texts = text_entries(intent, ("goal", "description", "acceptance_criteria"))
    joined = "\n".join(texts)
    tokens = extract_tokens(texts, scope)
    scope_modules = dotted_modules(scope)
    snapshot = load_snapshot(repo_dir) if repo_dir is not None else None
    check_data = load_intent_check_json(intent_check_json)
    if check_data is None and intent_path is not None and repo_dir is not None:
        check_data = run_intent_check(intent_path, repo_dir)

    surfaced, omissions = _proposed_companion_findings(check_data, snapshot, scope, tokens, scope_modules)
    flagged = {path for path, _ in omissions}
    snap_surfaced, snap_omissions = _snapshot_companion_findings(
        snapshot, intent, scope, tokens, scope_modules, joined, flagged
    )
    surfaced.extend(snap_surfaced)
    omissions.extend(snap_omissions)
    if advisory := _size_advisory(intent, scope):
        surfaced.append(advisory)
    if static_only:
        surfaced.extend(_static_neighbour_advisories(snapshot, intent, scope))

    gate_surfaced, gate_refusals = gate_failure_refusals(
        intent, repo_dir, snapshot, scope, gate_commands=gate_commands, gate_runner=gate_runner
    )
    surfaced.extend(gate_surfaced)

    ack = ack_excluded_companions.strip() if ack_excluded_companions else ""
    if not omissions:
        return surfaced, gate_refusals
    if ack:
        surfaced.append(f"Acknowledged excluded companions (--ack-excluded-companions): {ack}")
        return surfaced, gate_refusals
    refusals = [
        f"Refused (excluded companion): {path} ({reason}); include in scope or pass "
        '--ack-excluded-companions "<justification>".'
        for path, reason in omissions
    ]
    return surfaced, [*refusals, *gate_refusals]
