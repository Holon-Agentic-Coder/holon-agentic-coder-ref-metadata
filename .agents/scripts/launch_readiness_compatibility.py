from __future__ import annotations

import re
from collections.abc import Iterable, Mapping

from launch_readiness_paths import NEW_FILE_SUFFIX, clean_path
from prototype_patch import FileChange, parse_patch

STATEMENT_FIELDS = ("goal", "assumptions", "constraints")
INTRODUCED_KIND = (
    r"(?:dependency|dependencies|tool(?!\s+(?:call|use|usage|telemetry|failure|count|name)s?\b)|gate|check|checker|"
    r"linter|workflow|job|flag|option|schema|format|api|script|field|subcommand|hook|"
    r"task(?!\s+(?:id|ids|table|floor|count|list|entry|entries|outcome|name|names|total)\b)|step|pin)"
)
INTRODUCTION = re.compile(
    rf"\b(?:new|introduc(?:e|es|ed|ing)|(?:add|adds|adding)\s+(?:a|an))\s+(?:[\w`'-]+\s+){{0,3}}?"
    rf"{INTRODUCED_KIND}s?(?![\w/-]|\.\w)",
    re.IGNORECASE,
)
FIELD_INTRO = re.compile(r"^goal:\s*'.*\bfields?'$", re.IGNORECASE)
NEGATED = re.compile(r"\b(?:no|not|without|never)\s+$|\b(?:no|not|without|never)\b", re.IGNORECASE)
GATE_PATH = re.compile(
    r"(?:^|/)(?:\.github/workflows/[^/]+|\.github/actions/[^/]+(?:/[^/]+)?|check_[^/]+\.py|hooks/[^/]+)$"
)
WORKFLOW_PATH = re.compile(r"(?:^|/)\.github/(?:workflows|actions)/.+\.ya?ml$")
WORKFLOW_SCRIPT_GOAL = re.compile(r"\bnew\s+(scripts/[A-Za-z0-9_.-]+\.py)\b", re.IGNORECASE)
COMPATIBILITY = re.compile(r"compatib|side[ -]by[ -]side|coexist", re.IGNORECASE)
ADDITIVE_COMPAT = re.compile(
    r"\b(?:additive|default\s+none|keeps?\s+working|byte-identical|unchanged|stays\s+\d+|ignored\s+by|"
    r"without\s+changing)\b",
    re.IGNORECASE,
)
RETIREMENT = re.compile(r"\bretir", re.IGNORECASE)
REQUIRED_STATEMENTS = (("compatibility plan", COMPATIBILITY), ("retirement condition", RETIREMENT))

DEP_PIN = re.compile(r"""["']([A-Za-z0-9_.-]+)==([^"']+)["']""")
DEP_SPEC = re.compile(r"""["']([A-Za-z0-9_.-]+)\s*[=<>!~]=?""")
TOOL_SECTION = re.compile(r"^\s*\[tool\.([A-Za-z0-9_-]+)(?!\.overrides\b)")
INI_SECTION = re.compile(r"^\s*\[{1,2}([^\]]+)\]{1,2}\s*$")
TASK_ASSIGN = re.compile(r"""^\s*([A-Za-z0-9_-]+)\s*=\s*["']""")
STEP_NAME = re.compile(r"^\s*-\s+name:\s*(.+?)\s*$")
JOB_HEADER = re.compile(r"^  ([A-Za-z0-9_-]+):\s*$")
WORKFLOW_SCRIPT = re.compile(r"(?:python3?|uv\s+run\s+python)\s+(?:-m\s+)?(scripts[./][A-Za-z0-9_./-]+)")

REMOVE_MARKER = re.compile(r"\s*\((?:delete|deleted|remove|removed)\)\s*$", re.IGNORECASE)
REMOVE_CLAUSE_NEGATED = re.compile(
    r"\b(?:do\s+not|don't|never|without|untouched|unchanged|kept|stays?|retires?\s+nothing|nothing\s+is\s+retired)\b",
    re.IGNORECASE,
)
REMOVE_CLAUSE_DEFERRED = re.compile(
    r"\b(?:later|future|separate|subsequent|next\s+slice|once\s+.*\s+clean|after\s+.*\s+merges?)\b",
    re.IGNORECASE,
)
REMOVE_TARGET = re.compile(
    r"\b(?:delet(?:e|es|ing)|remov(?:e|es|ing)|drop(?:s|ping)?|retir(?:e|es|ing))\s+"
    r"(?:the\s+|all\s+|existing\s+|legacy\s+|old\s+)?(?:[\w`'.-]+\s+){0,3}?"
    r"(?:tool|gate|check|checker|linter|workflow|job|script|hook|task|step(?![-\w])|pin|config(?:uration)?|"
    r"\[tool\.[\w.-]+\]|mypy|ruff|ty|pytest|prettier|eslint|flake8|black|pylint)\b"
    r"(?!\s+(?:ignore|ignores|pragma|pragmas|comment|comments)\b)",
    re.IGNORECASE,
)
ADD_OR_REPLACE_CUE = re.compile(
    r"\b(?:new|add|adds|adding|introduc(?:e|es|ed|ing)|replac(?:e|es|ed|ing)|switch(?:es|ing)?\s+to)\b",
    re.IGNORECASE,
)


def field_text(value: object) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, Mapping):
        return " ".join(field_text(entry) for entry in value.values())
    if isinstance(value, list):
        return " ".join(field_text(entry) for entry in value)
    return ""


def introduced_in_goal(goal: str) -> list[str]:
    found = []
    for match in INTRODUCTION.finditer(goal):
        before = goal[max(0, match.start() - 12) : match.start()]
        if not NEGATED.search(match.group(0)) and not NEGATED.search(before.split(".")[-1] + " "):
            found.append(f"goal: '{match.group(0)}'")
    return found


def introduced_in_scope(scope: object, goal: str = "") -> list[str]:
    entries = [entry for entry in (scope if isinstance(scope, list) else []) if isinstance(entry, str)]
    found = [
        f"new file: {clean_path(entry)}"
        for entry in entries
        if NEW_FILE_SUFFIX.search(entry) and GATE_PATH.search(clean_path(entry))
    ]
    has_workflow = any(WORKFLOW_PATH.search(clean_path(entry)) for entry in entries)
    if has_workflow:
        for entry in entries:
            cleaned = clean_path(entry)
            if NEW_FILE_SUFFIX.search(entry) and cleaned.startswith("scripts/") and cleaned.endswith(".py"):
                found.append(f"new file: {cleaned}")
        for match in WORKFLOW_SCRIPT_GOAL.finditer(goal):
            found.append(f"goal: '{match.group(0)}'")
    return found


def _hunk_lines(change: FileChange, prefix: str) -> list[str]:
    return [line[1:] for hunk in change.hunks for line in hunk.lines if line.startswith(prefix)]


def _taskipy_changes(change: FileChange) -> tuple[set[str], set[str]]:
    added: set[str] = set()
    removed: set[str] = set()
    in_tasks = False
    for hunk in change.hunks:
        for line in hunk.lines:
            body = line[1:] if line else ""
            section = INI_SECTION.match(body)
            if section:
                in_tasks = section.group(1).strip() == "tool.taskipy.tasks"
                continue
            if not in_tasks:
                continue
            task = TASK_ASSIGN.match(body)
            if not task:
                continue
            if line.startswith("+"):
                added.add(task.group(1))
            elif line.startswith("-"):
                removed.add(task.group(1))
    return added, removed


def _tool_names(lines: list[str]) -> set[str]:
    return {m.group(1).lower() for line in lines if (m := TOOL_SECTION.match(line))}


def _dep_names(lines: list[str]) -> set[str]:
    return {m.group(1).lower() for line in lines if (m := DEP_SPEC.search(line))}


def _pyproject_findings(path: str, change: FileChange) -> tuple[list[str], list[str]]:
    added_lines = _hunk_lines(change, "+")
    removed_lines = _hunk_lines(change, "-")
    removed_pkgs, added_pkgs = _dep_names(removed_lines), _dep_names(added_lines)
    removed_tools, added_tools = _tool_names(removed_lines), _tool_names(added_lines)
    added_tasks, removed_tasks = _taskipy_changes(change)

    intros = [
        f"new pin: {m.group(1)}=={m.group(2)} in {path}"
        for line in added_lines
        if (m := DEP_PIN.search(line)) and m.group(1).lower() not in removed_pkgs
    ]
    intros += [f"new config: [tool.{tool}] in {path}" for tool in sorted(added_tools - removed_tools)]
    intros += [f"new task: {task} in {path}" for task in sorted(added_tasks - removed_tasks)]

    removals = [f"removed dependency: {pkg} in {path}" for pkg in sorted(removed_pkgs - added_pkgs)]
    removals += [f"removed config: [tool.{tool}] in {path}" for tool in sorted(removed_tools - added_tools)]
    removals += [f"removed task: {task} in {path}" for task in sorted(removed_tasks - added_tasks)]
    return intros, removals


def _workflow_jobs(change: FileChange) -> tuple[set[str], set[str]]:
    added: set[str] = set()
    removed: set[str] = set()
    in_jobs = False
    for hunk in change.hunks:
        for line in hunk.lines:
            body = line[1:] if line else ""
            if body and not body[0].isspace():
                in_jobs = body.rstrip() == "jobs:"
                continue
            job = JOB_HEADER.match(body) if in_jobs else None
            if not job:
                continue
            if line.startswith("+"):
                added.add(job.group(1))
            elif line.startswith("-"):
                removed.add(job.group(1))
    return added, removed


def _workflow_findings(path: str, change: FileChange) -> tuple[list[str], list[str]]:
    added_lines = _hunk_lines(change, "+")
    removed_lines = _hunk_lines(change, "-")
    removed_steps = {m.group(1) for line in removed_lines if (m := STEP_NAME.match(line))}
    added_steps = [m.group(1) for line in added_lines if (m := STEP_NAME.match(line))]
    added_jobs, removed_jobs = _workflow_jobs(change)
    removed_scripts = {m.group(1) for line in removed_lines for m in WORKFLOW_SCRIPT.finditer(line)}
    added_scripts = [m.group(1) for line in added_lines for m in WORKFLOW_SCRIPT.finditer(line)]

    intros = [f"new job: {job} in {path}" for job in sorted(added_jobs - removed_jobs)]
    intros += [f"new step: {step} in {path}" for step in dict.fromkeys(added_steps) if step not in removed_steps]
    intros += [
        f"new workflow script: {script} in {path}"
        for script in dict.fromkeys(added_scripts)
        if script not in removed_scripts
    ]

    removals = [f"removed job: {job} in {path}" for job in sorted(removed_jobs - added_jobs)]
    return intros, removals


def _patch_findings(patch_text: str | None) -> tuple[list[str], list[str]]:
    if not patch_text:
        return [], []
    intros: list[str] = []
    removals: list[str] = []
    for path, change in sorted(parse_patch(patch_text).items()):
        if change.new_file and GATE_PATH.search(path):
            intros.append(f"new file: {path}")
        if change.deleted and GATE_PATH.search(path):
            removals.append(f"deleted file: {path}")
        if path == "pyproject.toml" or path.endswith("/pyproject.toml"):
            p_intros, p_removals = _pyproject_findings(path, change)
            intros.extend(p_intros)
            removals.extend(p_removals)
        elif WORKFLOW_PATH.search(path):
            w_intros, w_removals = _workflow_findings(path, change)
            intros.extend(w_intros)
            removals.extend(w_removals)
    return list(dict.fromkeys(intros)), list(dict.fromkeys(removals))


def _text_removals(intent: Mapping[str, object]) -> list[str]:
    found: list[str] = []
    for field in STATEMENT_FIELDS:
        for clause in re.split(r"[.;\n]+", field_text(intent.get(field))):
            if REMOVE_CLAUSE_NEGATED.search(clause) or REMOVE_CLAUSE_DEFERRED.search(clause):
                continue
            for match in REMOVE_TARGET.finditer(clause):
                found.append(f"{field}: '{match.group(0)}'")
    return found


def _scope_removals(scope: object) -> list[str]:
    entries = scope if isinstance(scope, list) else []
    removals: list[str] = []
    for entry in entries:
        if not isinstance(entry, str) or not REMOVE_MARKER.search(entry):
            continue
        cleaned = REMOVE_MARKER.sub("", entry.strip().strip("`").strip()).removeprefix("./")
        if GATE_PATH.search(cleaned) or cleaned.endswith("pyproject.toml"):
            removals.append(f"removed file: {cleaned}")
    return removals


def _removals(intent: Mapping[str, object], patch_removals: Iterable[str]) -> list[str]:
    found = [*patch_removals, *_scope_removals(intent.get("scope")), *_text_removals(intent)]
    return list(dict.fromkeys(found))


def introductions(intent: Mapping[str, object], patch_text: str | None = None) -> list[str]:
    patch_intros, _ = _patch_findings(patch_text)
    goal = field_text(intent.get("goal"))
    items = [
        *introduced_in_goal(goal),
        *introduced_in_scope(intent.get("scope"), goal),
        *patch_intros,
    ]
    return list(dict.fromkeys(items))


def _only_additive_fields(found: list[str], statement: str) -> bool:
    return bool(found) and all(FIELD_INTRO.match(item) for item in found) and bool(ADDITIVE_COMPAT.search(statement))


def compatibility_refusal(intent: Mapping[str, object], patch_text: str | None = None) -> str | None:
    patch_intros, patch_removals = _patch_findings(patch_text)
    goal = field_text(intent.get("goal"))
    found = list(
        dict.fromkeys(
            [
                *introduced_in_goal(goal),
                *introduced_in_scope(intent.get("scope"), goal),
                *patch_intros,
            ]
        )
    )
    removals = _removals(intent, patch_removals)
    if removals and (found or ADD_OR_REPLACE_CUE.search(goal)):
        intro_desc = "; ".join(found) if found else "a replacement in the goal"
        return (
            f"Refused (compatibility): the intent removes ({'; '.join(removals)}) in the same slice as introducing "
            f"({intro_desc}). Land the new one side by side first, and retire the old one only in a later slice."
        )
    if not found:
        return None
    statement = " ".join(field_text(intent.get(field)) for field in STATEMENT_FIELDS)
    if _only_additive_fields(found, statement):
        return None
    missing = [label for label, pattern in REQUIRED_STATEMENTS if not pattern.search(statement)]
    if not missing:
        return None
    return (
        f"Refused (compatibility): the intent introduces something new ({'; '.join(found)}) but its goal, "
        f"assumptions or constraints state no {' and no '.join(missing)}. State what runs side by side with what it "
        "replaces, how both are checked, and the condition that retires the old one in a later slice (or that it "
        "retires nothing); old callers, open PRs, running flows and older checkpoints and ledgers must keep working."
    )
