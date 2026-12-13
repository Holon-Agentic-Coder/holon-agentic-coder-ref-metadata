#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))

import harness_root_guard  # noqa: E402
import stamp  # noqa: E402
from git_guard_git import FLOW_BRANCH, is_flow_worktree  # noqa: E402
from harness_shell import git  # noqa: E402

REPOSITORY_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_TARGETS = (".", "apps/holon-agentic-coder/main", "apps/holon-coherence/main")
BASELINE_NAME = "holon-git-safety-baseline.json"
FLOW_REWRITE_RE = re.compile(r"^(?:rebase\b|reset:\s+moving to\b|commit \(amend\)|branch:\s+Reset)", re.IGNORECASE)
DEFAULT_HAC_HOME = "sandbox_executor.git_safety"


def common_git_dir(repo: Path) -> Path:
    raw = git(repo, "rev-parse", "--git-common-dir", optional_locks=False).stdout.strip()
    resolved = Path(raw)
    return resolved if resolved.is_absolute() else (repo / resolved).resolve()


def baseline_path(repo: Path) -> Path:
    return common_git_dir(repo) / BASELINE_NAME


def stash_entries(repo: Path) -> list[str]:
    result = git(repo, "stash", "list", "--format=%H|%gs", optional_locks=False)
    return [line for line in result.stdout.splitlines() if line]


def audited_refs(repo: Path) -> list[str]:
    refs = ["HEAD"]
    listed = git(repo, "for-each-ref", "--format=%(refname:short)", "refs/heads", optional_locks=False)
    for branch in listed.stdout.splitlines():
        if branch and FLOW_BRANCH.match(branch) and branch not in refs:
            refs.append(branch)
    return refs


def reflog_entries(repo: Path, ref: str) -> list[str]:
    result = git(repo, "reflog", "show", "--format=%H|%gs", ref, optional_locks=False)
    if result.returncode != 0:
        return []
    return [line for line in result.stdout.splitlines() if line]


def current_state(repo: Path) -> dict[str, Any]:
    return {
        "stash": stash_entries(repo),
        "reflogs": {ref: reflog_entries(repo, ref) for ref in audited_refs(repo)},
    }


def record_baseline(path: Path, state: dict[str, Any]) -> None:
    staging = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    staging.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    staging.replace(path)


def new_reflog_entries(current: Sequence[str], recorded: Sequence[str]) -> list[str]:
    if not recorded:
        return list(current)
    delta = len(current) - len(recorded)
    if delta >= 0 and list(current[delta:]) == list(recorded):
        return list(current[:delta])
    seen = set(recorded)
    return [entry for entry in current if entry not in seen]


def _ref_violations(repo: Path, ref: str, entries: Sequence[str], recorded_reflogs: dict[str, Any]) -> list[str]:
    previous = recorded_reflogs.get(ref)
    if not isinstance(previous, list):
        previous = []
    is_flow = bool(FLOW_BRANCH.match(ref)) or (ref == "HEAD" and is_flow_worktree(str(repo)))
    found: list[str] = []
    for entry in new_reflog_entries(entries, previous):
        subject = entry.split("|", 1)[1] if "|" in entry else entry
        if "forced-update" in subject.lower():
            found.append(f"{repo} ({ref}): forced reflog update: {subject}")
        elif is_flow and FLOW_REWRITE_RE.search(subject):
            found.append(f"{repo} ({ref}): flow branch history rewrite in reflog: {subject}")
    return found


def check_repo(repo: Path, accept: bool = False) -> list[str]:
    if not repo.is_dir():
        return [f"{repo}: missing"]
    if git(repo, "rev-parse", "--git-dir", optional_locks=False).returncode != 0:
        return [f"{repo}: not a git repository"]
    current = current_state(repo)
    path = baseline_path(repo)
    if accept or not path.exists():
        record_baseline(path, current)
        return []
    try:
        recorded = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{repo}: git safety baseline {path} is unreadable; inspect, then rerun with --accept"]
    if not isinstance(recorded, dict):
        return [f"{repo}: git safety baseline {path} is malformed; inspect, then rerun with --accept"]
    violations: list[str] = []
    recorded_stash = recorded.get("stash")
    if current["stash"] != (recorded_stash if isinstance(recorded_stash, list) else []):
        violations.append(f"{repo}: git stash list changed")
    raw_reflogs = recorded.get("reflogs")
    recorded_reflogs: dict[str, Any] = raw_reflogs if isinstance(raw_reflogs, dict) else {}
    for ref, entries in current["reflogs"].items():
        violations.extend(_ref_violations(repo, ref, entries, recorded_reflogs))
    if not violations:
        record_baseline(path, current)
    return violations


def default_repos(root: Path) -> list[Path]:
    return [root / relative for relative in DEFAULT_TARGETS if (root / relative).is_dir()]


def record_ledger_violations(violations: Sequence[str], ledger: Path, refs: Sequence[str] | None = None) -> str:
    fields = {
        "failure": "; ".join(violations),
        "my_part": "detected post-run git safety violation during coordinator audit",
        "cost": "untracked git stash or flow-branch reflog rewrite",
        "rule": "never stash or rewrite flow-branch history; run post-run stash/reflog audit after every subagent",
    }
    row = stamp.append_ledger_row("git-safety", fields, list(refs or []), ledger=ledger, hac_home=DEFAULT_HAC_HOME)
    return str(row["id"])


def audit_and_record(
    root: Path,
    repos: Sequence[Path] | None = None,
    accept: bool = False,
    record_ledger: bool = False,
    ledger_path: Path | None = None,
) -> tuple[list[str], str | None]:
    targets = list(repos) if repos is not None else default_repos(root)
    violations = [violation for repo in targets for violation in check_repo(repo, accept=accept)]
    ledger_id: str | None = None
    if violations and record_ledger:
        target_ledger = ledger_path or (root / ".agents" / "ledger" / "coordinator-failures.jsonl")
        ledger_id = record_ledger_violations(violations, target_ledger, refs=[str(r) for r in targets])
    return violations, ledger_id


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="audit_git_safety.py")
    parser.add_argument("root", nargs="?", type=Path, default=REPOSITORY_ROOT)
    parser.add_argument("--repo", action="append", type=Path, default=None)
    parser.add_argument("--accept", action="store_true")
    parser.add_argument("--record-ledger", action="store_true")
    parser.add_argument("--ledger", type=Path, default=None)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if refusal := harness_root_guard.real_workspace_refusal("audit_git_safety.py", "root", args.root):
        print(refusal, file=sys.stderr)
        return 2
    repos = args.repo if args.repo is not None else None
    violations, ledger_id = audit_and_record(
        args.root,
        repos=repos,
        accept=args.accept,
        record_ledger=args.record_ledger,
        ledger_path=args.ledger,
    )
    for violation in violations:
        print(violation, file=sys.stderr)
    if ledger_id:
        print(f"recorded failure ledger entry {ledger_id}", file=sys.stderr)
    return 1 if violations else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
