from __future__ import annotations

import os
import re
import shlex
import subprocess
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path, PurePosixPath

import issue_ref
import stoppages
import timestamps
from harness_shell import run_captured
from launch_readiness_symbols import RepoSnapshot, text_entries
from stoppages_github import read_github

JSONL_FILE_RE = re.compile(r"\b([\w./-]+\.jsonl)\b")
GateRunner = Callable[[Sequence[str], Path], subprocess.CompletedProcess[str]]


def ledger_reader_findings(
    snapshot: RepoSnapshot, intent: Mapping[str, object], scope: set[str], already_flagged: set[str]
) -> tuple[list[str], list[tuple[str, str]]]:
    sources = [*text_entries(intent, ("goal", "description", "acceptance_criteria")), *sorted(scope)]
    ledgers = list(dict.fromkeys(PurePosixPath(m).name for text in sources for m in JSONL_FILE_RE.findall(text)))
    surfaced: list[str] = []
    omissions: list[tuple[str, str]] = []
    by_path: dict[str, list[str]] = {}
    for ledger in ledgers:
        for path in snapshot.grep_py(ledger):
            if path not in scope and path not in already_flagged:
                by_path.setdefault(path, []).append(ledger)
    for path, names in sorted(by_path.items()):
        joined = ", ".join(names)
        surfaced.append(f"Ledger reader: {path} (references {joined})")
        omissions.append((path, f"reads or writes {joined} outside scope"))
    return surfaced, omissions


def extract_gate_commands(intent: Mapping[str, object], extra_cmds: Sequence[str] = ()) -> list[list[str]]:
    raw_items: list[object] = []
    for key in ("gate_commands", "gate_command", "gate"):
        val = intent.get(key)
        if isinstance(val, list):
            raw_items.extend(val)
        elif isinstance(val, str) and val.strip():
            raw_items.append(val)
    raw_items.extend(extra_cmds)
    commands: list[list[str]] = []
    for item in raw_items:
        if isinstance(item, str) and item.strip():
            commands.append(shlex.split(item))
        elif isinstance(item, list) and item and all(isinstance(part, str) for part in item):
            commands.append([str(part) for part in item])
    return commands


def _gate_output_files(output: str, tracked: Sequence[str]) -> list[str]:
    found: set[str] = set()
    for path in tracked:
        name = PurePosixPath(path).name
        pattern = r'(?:^|[\s:/`\'"])' + re.escape(name) + r'(?=[:\s`\'"]|$)'
        if path in output or (name in output and re.search(pattern, output, re.MULTILINE)):
            found.add(path)
    return sorted(found)


def _default_gate_runner(cmd: Sequence[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return run_captured(list(cmd), cwd=cwd)


def gate_failure_refusals(
    intent: Mapping[str, object],
    repo_dir: Path | None,
    snapshot: RepoSnapshot | None,
    scope: set[str],
    gate_commands: Sequence[str] = (),
    gate_runner: GateRunner | None = None,
) -> tuple[list[str], list[str]]:
    if repo_dir is None or snapshot is None:
        return [], []
    commands = extract_gate_commands(intent, gate_commands)
    if not commands:
        return [], []
    runner = gate_runner or _default_gate_runner
    surfaced: list[str] = []
    refusals: list[str] = []
    for cmd in commands:
        done = runner(cmd, repo_dir)
        if done.returncode == 0:
            continue
        failing = _gate_output_files(f"{done.stdout}\n{done.stderr}", snapshot.tracked)
        outside = [path for path in failing if path not in scope]
        if outside:
            label = " ".join(cmd)
            listed = ", ".join(outside)
            surfaced.append(f"Gate failure outside scope ({label}): {listed}")
            refusals.append(f"Refused (gate failure outside scope): {label} failed on {listed}")
    return surfaced, refusals


def stoppage_listing(root: Path) -> stoppages.Listing:
    table = stoppages.process_table()
    if stoppages.is_foreign_process(table, str(os.getpid())):
        return stoppages.Listing()
    return stoppages.collect(root, read_github, table, timestamps.utc_now())


def stoppage_refusals(issue: str | None, intent_path: Path | None, root: Path) -> list[str]:
    if intent_path is None:
        return []
    listing = stoppage_listing(root)
    untaken = listing.stoppages
    named = issue or issue_ref.issue_ref_from_intent_name(intent_path.name)
    card = stoppages.full_ref(named) if named else ""
    if not untaken or card in {stop.card for stop in untaken + listing.taken}:
        return []
    listed = ", ".join(f"{stop.card} ({stop.kind})" for stop in untaken)
    return [
        f"Refused (stoppage-first): nobody handles {listed}; resume them or take them first with "
        "'uv run python .agents/scripts/stoppages.py --take <card> --by <name>'"
    ]
