#!/usr/bin/env python3
from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REGISTRY_PATH = ROOT / ".agents" / "invariants.yml"
AGENTS_PATH = ROOT / "AGENTS.md"
ISSUE_OWNER = "Holon-Agentic-Coder"
ISSUE_REFERENCE = re.compile(r"^([A-Za-z0-9._-]+)#(\d+)$")
STATUSES = {"enforced", "partial", "missing"}
RUNS_AT = {"pre-commit", "commit-msg", "ci", "flow-gate", "agent-hook", "on-demand"}
IssueStateReader = Callable[[str], str | None]
LIST_FIELDS = {"agents_rules", "issues", "runs_at", "checks"}
ENTRY_START = re.compile(r"^  - (\w+): (.*)$")
FIELD = re.compile(r"^    (\w+):(?: (.*))?$")
LIST_ITEM = re.compile(r"^      - (.*)$")
HARD_RULE_TITLE = re.compile(r"^- \*\*(.+?)\*\*")
TARGET_DIRECTORY = "apps"
TARGET_MAIN_WORKTREES = ("apps/holon-agentic-coder/main/", "apps/holon-coherence/main/")


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] == '"':
        return value[1:-1].replace('\\"', '"')
    return value


def load_registry(path: Path = REGISTRY_PATH) -> list[dict]:
    return parse_registry(path.read_text(), path.name)


def parse_registry(text: str, name: str = REGISTRY_PATH.name) -> list[dict]:
    lines = text.splitlines()
    if not lines or lines[0] != "invariants:":
        raise ValueError(f"{name}: first line must be 'invariants:'")
    entries: list[dict] = []
    current_list: list | None = None
    for number, line in enumerate(lines[1:], start=2):
        if line.strip():
            current_list = _parse_registry_line(entries, current_list, number, line)
    return entries


def _parse_registry_line(entries: list[dict], current_list: list | None, number: int, line: str) -> list | None:
    if start := ENTRY_START.match(line):
        entries.append({start.group(1): unquote(start.group(2))})
        return None
    if field := FIELD.match(line):
        if not entries:
            raise ValueError(f"line {number}: field before the first entry")
        return _set_field(entries[-1], field.group(1), field.group(2), number)
    if item := LIST_ITEM.match(line):
        if current_list is None:
            raise ValueError(f"line {number}: list item outside a list field")
        current_list.append(unquote(item.group(1)))
        return current_list
    raise ValueError(f"line {number}: unsupported syntax: {line!r}")


def _set_field(entry: dict, key: str, value: str | None, number: int) -> list | None:
    if key not in LIST_FIELDS:
        entry[key] = unquote(value or "")
        return None
    entry[key] = []
    if value not in (None, "[]"):
        raise ValueError(f"line {number}: list field '{key}' takes block items or []")
    return None if value == "[]" else entry[key]


def hard_rule_titles(agents_text: str) -> list[str]:
    section = agents_text.split("## ⚖️ Hard Rules", 1)[1].split("\n---", 1)[0]
    return [match.group(1) for line in section.splitlines() if (match := HARD_RULE_TITLE.match(line))]


def check_reference(check: str) -> str:
    _, _, reference = check.partition(":")
    return reference


def is_target_check(check: str) -> bool:
    return check_reference(check).startswith(f"{TARGET_DIRECTORY}/")


def target_checkout_present(root: Path) -> bool:
    return (root / TARGET_DIRECTORY).is_dir()


def target_reference_problems(name: str, check: str) -> list[str]:
    if check_reference(check).startswith(TARGET_MAIN_WORKTREES):
        return []
    return [f"{name}: target check outside a main worktree: {check}"]


def unverifiable_target_checks(entries: list[dict], root: Path = ROOT) -> list[str]:
    if target_checkout_present(root):
        return []
    return [check for entry in entries for check in entry.get("checks", []) if is_target_check(check)]


def resolve_test(reference: str, root: Path) -> str | None:
    file_part, _, test_name = reference.partition("::")
    path = root / file_part
    if not path.is_file():
        return f"test file missing: {file_part}"
    if not test_name or not re.search(rf"^\s*def {re.escape(test_name)}\(", path.read_text(), re.MULTILINE):
        return f"test not found: {reference}"
    return None


def resolve_workflow(reference: str, root: Path) -> str | None:
    file_part, _, job = reference.partition("#")
    path = root / file_part
    if not path.is_file():
        return f"workflow missing: {file_part}"
    jobs_block = path.read_text().split("\njobs:\n", 1)
    if len(jobs_block) < 2 or not re.search(rf"^  {re.escape(job)}:\s*$", jobs_block[1], re.MULTILINE):
        return f"workflow job not found: {reference}"
    return None


def resolve_file(reference: str, root: Path) -> str | None:
    return None if (root / reference).is_file() else f"file missing: {reference}"


RESOLVERS = {"test": resolve_test, "workflow": resolve_workflow, "hook": resolve_file, "script": resolve_file}


def resolve_check(check: str, root: Path = ROOT) -> str | None:
    kind, _, reference = check.partition(":")
    if kind not in RESOLVERS or not reference:
        return f"unknown check form: {check!r}"
    return RESOLVERS[kind](reference, root)


def entry_problems(entry: dict, root: Path = ROOT) -> list[str]:
    name = entry.get("id", "<no id>")
    problems = []
    if entry.get("status") not in STATUSES:
        problems.append(f"{name}: status must be one of {sorted(STATUSES)}")
    for place in entry.get("runs_at", []):
        if place not in RUNS_AT:
            problems.append(f"{name}: unknown runs_at {place!r}")
    if not entry.get("runs_at"):
        problems.append(f"{name}: runs_at is empty")
    if entry.get("status") == "enforced" and not entry.get("checks"):
        problems.append(f"{name}: enforced without a check")
    if entry.get("status") == "partial" and not entry.get("checks"):
        problems.append(f"{name}: partial without a check; mark it missing")
    targets_absent = not target_checkout_present(root)
    for check in entry.get("checks", []):
        if is_target_check(check):
            problems += target_reference_problems(name, check)
            if targets_absent:
                continue
        if (problem := resolve_check(check, root)) is not None:
            problems.append(f"{name}: {problem}")
    return problems


def gh_issue_state(reference: str) -> str | None:
    match = ISSUE_REFERENCE.match(reference)
    if not match:
        return None
    command = ["gh", "issue", "view", match.group(2), "--repo", f"{ISSUE_OWNER}/{match.group(1)}", "--json", "state"]
    done = subprocess.run(command, capture_output=True, text=True, check=False, timeout=30)
    if done.returncode != 0:
        return None
    return json.loads(done.stdout or "{}").get("state")


def reference_problem(name: str, issue: str, state_of: IssueStateReader | None) -> str | None:
    if not ISSUE_REFERENCE.match(issue):
        return f"{name}: issue {issue!r} must be written repo#N"
    state = state_of(issue) if state_of is not None else "OPEN"
    if state is None:
        return f"{name}: issue {issue} does not exist"
    if state != "OPEN":
        return f"{name}: issue {issue} is {state.lower()}; update the entry"
    return None


def issue_problems(entry: dict, state_of: IssueStateReader | None = None) -> list[str]:
    name = entry.get("id", "<no id>")
    if entry.get("status") not in {"missing", "partial"}:
        return []
    issues = entry.get("issues", [])
    if not issues:
        return [f"{name}: {entry.get('status')} without an open issue"]
    found = (reference_problem(name, issue, state_of) for issue in issues)
    return [problem for problem in found if problem is not None]


def unmapped_hard_rules(entries: list[dict], agents_text: str) -> list[str]:
    mapped = {rule for entry in entries for rule in entry.get("agents_rules", [])}
    return [title for title in hard_rule_titles(agents_text) if title not in mapped]


def dangling_agents_rules(entries: list[dict], agents_text: str) -> list[str]:
    titles = set(hard_rule_titles(agents_text))
    return [rule for entry in entries for rule in entry.get("agents_rules", []) if rule not in titles]


def all_problems(entries: list[dict] | None = None, state_of: IssueStateReader | None = None) -> list[str]:
    entries = load_registry() if entries is None else entries
    agents_text = AGENTS_PATH.read_text()
    problems = [f"hard rule without a registry entry: {title}" for title in unmapped_hard_rules(entries, agents_text)]
    problems += [
        f"registry names a hard rule AGENTS.md lacks: {rule}" for rule in dangling_agents_rules(entries, agents_text)
    ]
    for entry in entries:
        problems += entry_problems(entry) + issue_problems(entry, state_of)
    return problems


def main(argv: list[str] | None = None) -> int:
    live = "--live" in (argv or [])
    entries = load_registry()
    problems = all_problems(entries, gh_issue_state if live else None)
    for problem in problems:
        print(problem, file=sys.stderr)
    unverified = len(unverifiable_target_checks(entries))
    if unverified:
        print(f"{unverified} target-repo checks unverified: {TARGET_DIRECTORY}/ is not checked out here")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
