import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FULL_SHA_USE = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)@[0-9a-f]{40}(\s|$)")
USES_LINE = re.compile(r"^\s*(?:-\s*)?uses:\s*(\S+)")
DIGEST_FROM = re.compile(r"^FROM\s+\S+@sha256:[0-9a-f]{64}(\s|$)", re.IGNORECASE)


def unpinned_uses(text: str) -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        match = USES_LINE.match(line)
        if match and not match.group(1).startswith("./") and not FULL_SHA_USE.match(line):
            problems.append(f"line {number}: {line.strip()}")
    return problems


def unpinned_from(text: str) -> list[str]:
    problems = []
    for number, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        is_from = re.match(r"^FROM\s", stripped, re.IGNORECASE)
        if is_from and stripped.split()[1] != "scratch" and not DIGEST_FROM.match(stripped):
            problems.append(f"line {number}: {stripped}")
    return problems


def test_every_workflow_action_is_pinned_to_a_full_commit_sha() -> None:
    workflows = sorted((ROOT / ".github").rglob("*.yml"))
    assert workflows
    problems = {str(path): unpinned_uses(path.read_text()) for path in workflows}
    assert {path: found for path, found in problems.items() if found} == {}


def test_every_dockerfile_from_is_pinned_to_a_digest() -> None:
    dockerfiles = sorted(path for path in (ROOT / ".agents").rglob("Dockerfile*"))
    assert dockerfiles
    problems = {str(path): unpinned_from(path.read_text()) for path in dockerfiles}
    assert {path: found for path, found in problems.items() if found} == {}


def test_an_unpinned_action_is_detected() -> None:
    assert unpinned_uses("      - uses: actions/checkout@v7\n")
    assert unpinned_uses("        uses: actions/checkout@" + "a" * 40 + " # why: v7\n") == []
    assert unpinned_uses("        uses: ./.github/actions/local\n") == []


def test_an_undigested_from_is_detected() -> None:
    assert unpinned_from("FROM python:3.13-slim\n")
    assert unpinned_from("FROM python:3.13-slim@sha256:" + "b" * 64 + "\n") == []
