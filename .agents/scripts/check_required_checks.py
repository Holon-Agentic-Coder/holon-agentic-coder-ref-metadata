#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from collections.abc import Callable, Sequence
from typing import Any

REPOS = ("Holon-Agentic-Coder/holon-agentic-coder", "Holon-Agentic-Coder/holon-coherence")
BRANCH = "main"

Api = Callable[[str], Any]


def gh_api(path: str) -> Any:
    return json.loads(subprocess.check_output(["gh", "api", path], text=True))


def required_contexts(rules: Sequence[dict[str, Any]]) -> list[str]:
    contexts: list[str] = []
    for rule in rules:
        if rule.get("type") != "required_status_checks":
            continue
        for check in (rule.get("parameters") or {}).get("required_status_checks") or []:
            context = check.get("context") if isinstance(check, dict) else None
            if context and context not in contexts:
                contexts.append(context)
    return contexts


def repo_problem(api: Api, repo: str, branch: str = BRANCH) -> tuple[str | None, list[str]]:
    try:
        rules = api(f"repos/{repo}/rules/branches/{branch}")
    except (subprocess.CalledProcessError, OSError, ValueError) as error:
        return f"cannot read the {branch} rules of {repo}: {error}", []
    if not isinstance(rules, list):
        return f"unexpected {branch} rules payload for {repo}", []
    contexts = required_contexts(rules)
    if not contexts:
        return f"{repo} {branch} has no active required_status_checks rule with a check", []
    return None, contexts


def main(argv: list[str] | None = None, api: Api = gh_api) -> int:
    parser = argparse.ArgumentParser(description="Fail when a target main branch has no required status checks.")
    parser.add_argument("--repo", action="append", help="owner/name to check (repeatable; default: both targets).")
    args = parser.parse_args(argv)
    failed = False
    for repo in args.repo or REPOS:
        problem, contexts = repo_problem(api, repo)
        if problem:
            failed = True
            print(f"REQUIRED CHECKS MISSING: {problem}")
        else:
            print(f"REQUIRED CHECKS OK: {repo} {BRANCH}: {', '.join(contexts)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
