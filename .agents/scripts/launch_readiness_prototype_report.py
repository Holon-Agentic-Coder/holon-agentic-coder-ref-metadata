from __future__ import annotations

import re
from collections.abc import Iterable, Mapping
from pathlib import Path

from harness_shell import git_stdout
from launch_readiness_paths import intent_files
from launch_readiness_prototype import (
    ChangedModule,
    Finding,
    caller_findings,
    changed_modules,
    dodge_findings,
    private_name_findings,
)
from prototype_imports import ModuleIndex, bindings, imported_paths, module_key, parsed
from prototype_patch import Prototype, PrototypeUnreadable, read_prototype

HOLDING_NOTE = re.compile(
    r"held by|is held|holds it|open pull request|running flow|another flow|queued flow|in flight", re.IGNORECASE
)
PATH_TOKEN = re.compile(r"[\w./-]+\.(?:py|md|json|toml|ya?ml|cfg|txt)\b")
CHECK_REASONS = {
    "private-names": "the prototype uses its private names",
    "type-checker-dodges": "the prototype adds a type-checker workaround aimed at it",
    "callers": "it calls helpers the prototype changes",
    "references": "it references names the prototype moves, renames or removes",
}
SHOWN_DETAILS = 4


def _texts(intent: Mapping[str, object], key: str, field: str | None = None) -> list[str]:
    value = intent.get(key)
    entries = value if isinstance(value, list) else []
    if field is None:
        return [str(entry) for entry in entries]
    return [str(entry.get(field, "")) for entry in entries if isinstance(entry, dict)]


def resolve_mentions(text: str, files: Iterable[str]) -> set[str]:
    known = sorted(files)
    found: set[str] = set()
    for token in PATH_TOKEN.findall(text):
        token = token.strip("./") if token.startswith("./") else token
        found.update(path for path in known if path == token or path.endswith("/" + token))
    return found


def waived(finding: Finding, statements: list[str]) -> bool:
    helper = re.compile(rf"\b{re.escape(finding.detail.split(' ', 1)[0])}\b")
    return any(
        finding.target in statement
        or (finding.check == "callers" and finding.source in statement and bool(helper.search(statement)))
        for statement in statements
    )


def format_findings(findings: Iterable[Finding]) -> list[str]:
    grouped: dict[tuple[str, str], list[Finding]] = {}
    for finding in findings:
        grouped.setdefault((finding.check, finding.target), []).append(finding)
    lines = []
    for (check, target), items in sorted(grouped.items()):
        details = sorted({item.detail for item in items})
        places = sorted({item.where for item in items})
        shown = ", ".join(details[:SHOWN_DETAILS]) + (
            f" and {len(details) - SHOWN_DETAILS} more" if len(details) > SHOWN_DETAILS else ""
        )
        lines.append(
            f"Refused (prototype {check}): {target} is out of scope, but {CHECK_REASONS[check]}: "
            f"{shown} (at {', '.join(places[:SHOWN_DETAILS])}). Scope it in, or name {target} in an intent "
            "assumption with the reason it is unaffected."
        )
    return lines


def waived_reference_warnings(findings: Iterable[Finding]) -> list[str]:
    grouped: dict[str, list[Finding]] = {}
    for finding in findings:
        grouped.setdefault(finding.target, []).append(finding)
    lines = []
    for target, items in sorted(grouped.items()):
        details = ", ".join(sorted({item.detail for item in items}))
        places = ", ".join(sorted({item.where for item in items}))
        lines.append(
            f"Warning (prototype waived references): {target} stays out of scope by an intent assumption, but "
            f"references {details} (at {places}); it works only while the old module still exposes those names, "
            "and reviewers flag a reference kept alive by an incidental re-export, so confirm the assumption is true."
        )
    return lines


def holder_refusals(intent: Mapping[str, object], files: set[str], held: Mapping[str, set[str]]) -> list[str]:
    lines = []
    for note in _texts(intent, "out_of_scope"):
        if not HOLDING_NOTE.search(note):
            continue
        for path in sorted(resolve_mentions(note, files)):
            holders = sorted(label for label, paths in held.items() if path in paths)
            named = ", ".join(holders) if holders else "no current holder found"
            lines.append(
                f"Refused (prototype held-out file): {path} is left out of scope because another flow or pull request "
                f"holds it ({named}; note: {note!r}). Wait for that holder to finish and scope the file in, instead "
                "of designing around it."
            )
    return lines


def importers(prototype: Prototype, modules: list[ChangedModule], index: ModuleIndex) -> dict[str, set[str]]:
    stems = sorted({module_key(module.path).rsplit("/", 1)[-1] for module in modules})
    found: dict[str, set[str]] = {module.path: set() for module in modules}
    if not stems:
        return found
    listed = git_stdout(
        prototype.repo, "grep", "-l", "-w", "-E", "(" + "|".join(stems) + ")", prototype.base, "--", "*.py"
    )
    for line in (listed or "").splitlines():
        caller = line.split(":", 1)[-1]
        tree = parsed(prototype.base_text(caller))
        if tree is None:
            continue
        for binding in bindings(tree, caller, index).values():
            if binding.module_path in found and binding.module_path != caller:
                found[binding.module_path].add(caller)
    return found


def neighbour_warnings(
    prototype: Prototype, modules: list[ChangedModule], index: ModuleIndex, intent: Mapping[str, object]
) -> list[str]:
    excluded = resolve_mentions("\n".join(_texts(intent, "out_of_scope")), prototype.files_after())
    imported_by = importers(prototype, modules, index)
    neighbours: dict[str, set[str]] = {}
    for module in modules:
        for neighbour in (imported_paths(module.tree, module.path, index) | imported_by[module.path]) & excluded:
            neighbours.setdefault(neighbour, set()).add(module.path)
    return [
        f"Warning (prototype import neighbours): {neighbour} is excluded from the scope but is a direct import "
        f"neighbour of {', '.join(sorted(changed))}, which the prototype changes; confirm it is unaffected."
        for neighbour, changed in sorted(neighbours.items())
    ]


def prototype_report(
    repo_dir: Path, base: str, patch_text: str, intent: Mapping[str, object], held: Mapping[str, set[str]]
) -> tuple[list[str], list[str]]:
    try:
        prototype = read_prototype(repo_dir, base, patch_text)
    except PrototypeUnreadable as error:
        return [f"Refused (prototype): the prototype patch cannot be read at {base}: {error}"], []
    scope = intent_files(dict(intent))
    index = ModuleIndex(prototype.files_after())
    modules = changed_modules(prototype, index)
    texts = {module.path: prototype.post_text(module.path) for module in modules}
    findings = [
        *private_name_findings(modules, scope),
        *dodge_findings(modules, scope, texts),
        *caller_findings(prototype, scope),
    ]
    statements = _texts(intent, "assumptions", "statement")
    refusals = format_findings(finding for finding in findings if not waived(finding, statements))
    refusals += holder_refusals(intent, prototype.files_after(), held)
    waived_references = [
        finding for finding in findings if finding.check == "references" and waived(finding, statements)
    ]
    return refusals, neighbour_warnings(prototype, modules, index, intent) + waived_reference_warnings(
        waived_references
    )
