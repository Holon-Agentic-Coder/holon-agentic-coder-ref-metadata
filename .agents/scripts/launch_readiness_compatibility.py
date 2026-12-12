from __future__ import annotations

import re
from collections.abc import Mapping

from launch_readiness_paths import NEW_FILE_SUFFIX, clean_path

STATEMENT_FIELDS = ("assumptions", "constraints")
INTRODUCED_KIND = (
    r"(?:dependency|dependencies|tool|gate|check|checker|linter|workflow|job|flag|option|schema|format|api|script|"
    r"field|subcommand|hook)"
)
INTRODUCTION = re.compile(
    rf"\b(?:new|introduc(?:e|es|ed|ing)|(?:add|adds|adding)\s+(?:a|an))\s+(?:[\w`'-]+\s+){{0,3}}?"
    rf"{INTRODUCED_KIND}s?(?![\w/-]|\.\w)",
    re.IGNORECASE,
)
NEGATED = re.compile(r"\b(?:no|not|without|never)\s+$|\b(?:no|not|without|never)\b", re.IGNORECASE)
GATE_PATH = re.compile(r"(?:^|/)(?:\.github/workflows/[^/]+|check_[^/]+\.py|hooks/[^/]+)$")
COMPATIBILITY = re.compile(r"compatib|side[ -]by[ -]side|coexist", re.IGNORECASE)
RETIREMENT = re.compile(r"\bretir", re.IGNORECASE)
REQUIRED_STATEMENTS = (("compatibility plan", COMPATIBILITY), ("retirement condition", RETIREMENT))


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


def introduced_in_scope(scope: object) -> list[str]:
    entries = scope if isinstance(scope, list) else []
    return [
        f"new file: {clean_path(entry)}"
        for entry in entries
        if isinstance(entry, str) and NEW_FILE_SUFFIX.search(entry) and GATE_PATH.search(clean_path(entry))
    ]


def introductions(intent: Mapping[str, object]) -> list[str]:
    return introduced_in_goal(field_text(intent.get("goal"))) + introduced_in_scope(intent.get("scope"))


def compatibility_refusal(intent: Mapping[str, object]) -> str | None:
    found = introductions(intent)
    if not found:
        return None
    statement = " ".join(field_text(intent.get(field)) for field in STATEMENT_FIELDS)
    missing = [label for label, pattern in REQUIRED_STATEMENTS if not pattern.search(statement)]
    if not missing:
        return None
    return (
        f"Refused (compatibility): the intent introduces something new ({'; '.join(found)}) but its assumptions or "
        f"constraints state no {' and no '.join(missing)}. State what runs side by side with what it replaces, how "
        "both are checked, and the condition that retires the old one in a later slice (or that it retires nothing); "
        "old callers, open PRs, running flows and older checkpoints and ledgers must keep working."
    )
