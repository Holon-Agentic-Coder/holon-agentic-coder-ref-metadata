from __future__ import annotations

import re
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import main_ci_check


@dataclass(frozen=True)
class CombinedResult:
    green: bool
    base_sha: str
    merged: tuple[int, ...]
    reason: str
    breaking_pr: int | None = None
    base_red: bool = False
    output_tail: str = ""
    flaky: tuple[str, ...] = ()
    local_only: bool = False
    failed_tests: tuple[str, ...] = ()
    first_error: str = ""
    environment_cause: str | None = None
    superseded: bool = False
    tests_not_run: str = ""


@dataclass(frozen=True)
class SuiteOutcome:
    green: bool
    detail: str = ""
    flaky: tuple[str, ...] = ()
    failed_tests: tuple[str, ...] = ()
    first_error: str = ""
    ran: bool = True


OUTPUT_TAIL_LINES = 40
ERROR_LINE_LIMIT = 40
ERROR_LINE_CHARS = 200
SHORT_SUMMARY_HEADER = re.compile(r"^=+ short test summary info =+$")
FAILED_NODE = re.compile(r"^(?:FAILED|ERROR) (.+?)(?: - .*)?$")
INFRA_FAILURE = re.compile(
    r"ERROR at (?:setup|teardown) of|PermissionError|ConnectionError|TimeoutError|BrokenPipeError|"
    r"Errno \d+|docker|rmtree",
    re.IGNORECASE,
)
ENVIRONMENT_CAUSE_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("uv is missing", re.compile(r"\buv: (?:command not found|not found|No such file)")),
    (
        "TLS certificate verification (UNABLE_TO_VERIFY_LEAF_SIGNATURE)",
        re.compile(r"UNABLE_TO_VERIFY_LEAF_SIGNATURE", re.I),
    ),
    ("DNS lookup failure (ENOTFOUND)", re.compile(r"\bENOTFOUND\b")),
    ("npm registry failure", re.compile(r"(?:registry\.npmjs\.org|npm\s+(?:ERR!|error)|npm\s+registry)", re.I)),
    (
        "git guard refusal (suite ran under the guard PATH)",
        re.compile(
            r"(?:git add -A / --all / \.|git stash|--no-verify|force-push|rebasing a flow branch) is forbidden",
            re.I,
        ),
    ),
    (
        "Docker daemon unavailable",
        re.compile(
            r"(?:cannot connect to the docker daemon|is the docker daemon running|docker\.sock|docker daemon)",
            re.I,
        ),
    ),
)


PASSED_TESTS = re.compile(r"\b[1-9]\d* passed\b")


def passed_a_test(output: str) -> bool:
    lines = output.strip().splitlines()
    return bool(lines) and PASSED_TESTS.search(lines[-1]) is not None


def classify_environment_failure(output: str) -> str | None:
    for label, pattern in ENVIRONMENT_CAUSE_PATTERNS:
        if pattern.search(output):
            return label
    return None


def first_error_line(output: str) -> str:
    lines = [line.strip() for line in output.splitlines() if line.strip()]
    for prefix in ("E ", "FAILED ", "ERROR "):
        matched = next((line for line in lines if line.startswith(prefix)), None)
        if matched is not None:
            return matched[:ERROR_LINE_CHARS]
    return lines[0][:ERROR_LINE_CHARS] if lines else ""


def failed_node_ids(output: str) -> tuple[str, ...] | None:
    nodes = [match.group(1) for match in map(FAILED_NODE.match, output.splitlines()) if match]
    if not nodes or any("::" not in node for node in nodes):
        return None
    return tuple(dict.fromkeys(nodes))


def failure_summary(output: str) -> str:
    lines = output.splitlines()
    start = next((index for index, line in enumerate(lines) if SHORT_SUMMARY_HEADER.match(line)), len(lines))
    errors = [line for line in lines[:start] if line.startswith("E ")][-ERROR_LINE_LIMIT:]
    kept = errors + lines[start:]
    return "\n".join(kept if kept else lines[-OUTPUT_TAIL_LINES:])


def main_ci_state(repo: str, sha: str) -> str | None:
    try:
        return main_ci_check.commit_ci(main_ci_check.gh_api, repo, sha).state
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError):
        return None


def cross_check_base_red(result: Any, repo: str, ci_state: Callable[[str, str], str | None] = main_ci_state) -> Any:
    if not result.base_red or not INFRA_FAILURE.search(result.output_tail):
        return result
    if ci_state(repo, result.base_sha) != main_ci_check.GREEN:
        return result
    reason = (
        f"local-only failure: push-to-main CI on `{result.base_sha[:8]}` is green and the local failure "
        "is a teardown/infra error (local-env-red)"
    )
    return result.__class__(
        green=result.green,
        base_sha=result.base_sha,
        merged=result.merged,
        reason=reason,
        breaking_pr=result.breaking_pr,
        base_red=False,
        output_tail=result.output_tail,
        flaky=result.flaky,
        local_only=True,
        failed_tests=result.failed_tests,
        first_error=result.first_error,
        environment_cause=result.environment_cause,
        superseded=result.superseded,
    )
