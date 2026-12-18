from __future__ import annotations

import json
import re
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import TypeGuard

import issue_ref

HARNESS_ROOT = Path(__file__).resolve().parents[4]
RESERVED_COVERAGE_KEYS = frozenset({"excluded", "full_suite", "scores", "ledger", "pr", "merged_pr", "intent"})
ACCEPTANCE_SECTIONS = ("acceptance", "check", "common acceptance", "gaps to close", "next step", "done when")
SECTION_LIST = "Acceptance, Check, Common acceptance, Gaps to close, Next step or Done when"
INTENT_ACCEPTANCE_FIELDS = ("acceptance_criteria", "acceptance")
MATCH_THRESHOLD = 0.6
EXPLICIT_MATCH_THRESHOLD = 0.15
MIN_EXPLICIT_SHARED_TOKENS = 2
STOPWORDS = frozenset(
    {
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "by",
        "for",
        "from",
        "in",
        "into",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "with",
        "without",
        "when",
        "then",
        "not",
        "no",
        "must",
        "should",
        "each",
        "every",
        "any",
        "all",
        "only",
        "also",
        "can",
        "may",
        "via",
        "per",
    }
)
LIST_ITEM = re.compile(r"^\s*(?:[-*]\s+(?:\[[ xX]\]\s+)?|\d+[.)]\s+)(.*\S)\s*$")
TABLE_SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}")
SECTION_HEADING = re.compile(r"^(#{2,4})\s+(.*?)\s*$")


TICKED_LINE = re.compile(r"^\s*(?:[-*]|\d+[.)])\s+\[[xX]\]\s*(.*\S)\s*$")
MIN_WRAPPED_TICK_CHARS = 25
BOX_PREFIX = re.compile(r"^\[[ xX]\]\s*")


def issue_acceptance_markdown(issue: str) -> str | None:
    return issue_ref.gh_issue_body(issue)


def issue_comment_bodies(issue: str) -> list[str] | None:
    return issue_ref.gh_issue_comments(issue)


def item_key(text: str) -> str:
    return " ".join(BOX_PREFIX.sub("", text.strip()).replace("~~", "").lower().split())


def ticked_item_keys(markdown: str) -> set[str]:
    keys: set[str] = set()
    for line in markdown.splitlines():
        match = TICKED_LINE.match(line)
        if match:
            keys.add(item_key(match.group(1)))
    return keys


def is_section_heading(heading: str) -> bool:
    return heading.strip().lower().startswith(ACCEPTANCE_SECTIONS)


def has_acceptance_section(markdown: str) -> bool:
    return any(
        is_section_heading(heading.group(2))
        for heading in (SECTION_HEADING.match(line) for line in markdown.splitlines())
        if heading
    )


def _section_level_after(heading: re.Match[str], section_level: int | None) -> int | None:
    level = len(heading.group(1))
    if section_level is None or level <= section_level:
        return level if is_section_heading(heading.group(2)) else None
    return section_level


def _is_table_row(line: str) -> bool:
    return line.lstrip().startswith("|") and not TABLE_SEPARATOR.match(line)


def _table_row_text(line: str) -> str:
    cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
    return " ".join(cell for cell in cells if cell)


def _continues_last_item(line: str, items: list[str]) -> bool:
    return bool(items) and bool(line.strip()) and line.startswith((" ", "\t")) and not line.lstrip().startswith("|")


def _collect_section_line(line: str, items: list[str], ticks: list[bool]) -> None:
    item = LIST_ITEM.match(line)
    if item:
        items.append(item.group(1).strip())
        ticks.append(TICKED_LINE.match(line) is not None)
    elif _is_table_row(line):
        items.append(_table_row_text(line))
        ticks.append(False)
    elif _continues_last_item(line, items):
        items[-1] = f"{items[-1]} {line.strip()}"


def acceptance_entries(markdown: str) -> list[tuple[str, bool]]:
    items: list[str] = []
    ticks: list[bool] = []
    section_level: int | None = None
    for line in markdown.splitlines():
        heading = SECTION_HEADING.match(line)
        if heading:
            section_level = _section_level_after(heading, section_level)
        elif section_level is not None:
            _collect_section_line(line, items, ticks)
    return list(zip(items, ticks, strict=True))


def acceptance_items(markdown: str) -> list[str]:
    return [item for item, _ in acceptance_entries(markdown)]


def _comment_tick_covers(item: str, comment_keys: set[str]) -> bool:
    key = item_key(item)
    return any(
        key == ticked or (len(ticked) >= MIN_WRAPPED_TICK_CHARS and key.startswith(ticked)) for ticked in comment_keys
    )


def ticked_acceptance_items(markdown: str, comments: Iterable[str] | None) -> list[str]:
    comment_keys: set[str] = set()
    for comment in comments or ():
        comment_keys |= ticked_item_keys(comment)
    return [item for item, ticked in acceptance_entries(markdown) if ticked or _comment_tick_covers(item, comment_keys)]


def intent_items(intent: Mapping[str, object]) -> list[str]:
    found: list[str] = []
    for field in INTENT_ACCEPTANCE_FIELDS:
        value = intent.get(field)
        if isinstance(value, str):
            found.append(value)
        elif isinstance(value, list):
            found.extend(str(entry) for entry in value)
    return found


def stem(word: str) -> str:
    for suffix in ("ing", "ed", "es", "s"):
        if word.endswith(suffix) and len(word) - len(suffix) >= 3:
            return word[: -len(suffix)]
    return word


def tokens(text: str) -> set[str]:
    words = re.findall(r"[a-z0-9]+", text.lower().replace("`", " "))
    return {stem(word) for word in words if word not in STOPWORDS and len(word) > 1}


def code_spans_present(acceptance_item: str, intent_item: str) -> bool:
    return all(span.lower() in intent_item.lower() for span in re.findall(r"`([^`]+)`", acceptance_item))


def similarity(acceptance_item: str, intent_item: str) -> float:
    wanted = tokens(acceptance_item)
    if not wanted:
        return 1.0
    return len(wanted & tokens(intent_item)) / len(wanted)


def explicit_match_score(acceptance_item: str, intent_item: str) -> float | None:
    wanted = tokens(acceptance_item)
    if not wanted:
        return 1.0
    shared = wanted & tokens(intent_item)
    min_shared = 1 if len(wanted) == 1 else MIN_EXPLICIT_SHARED_TOKENS
    if len(shared) < min_shared:
        return None
    score = len(shared) / len(wanted)
    return score if score >= EXPLICIT_MATCH_THRESHOLD else None


FULL_SUITE_KEY = "full_suite"
COMMIT_SHA = re.compile(r"^[0-9a-f]{7,40}$")
FULL_SUITE_SHAPE = (
    '{"full_suite": {"base_sha": "<origin/main sha the prototype ran on>", "exit_code": 0, "passed": <count>, '
    '"failed": 0}}'
)


def is_count(value: object) -> TypeGuard[int]:
    return isinstance(value, int) and not isinstance(value, bool)


def full_suite_problems(record: Mapping[str, object]) -> list[str]:
    problems = []
    exit_code = record.get("exit_code")
    if not is_count(exit_code) or exit_code != 0:
        problems.append(f"exit_code is {exit_code!r}, not 0")
    passed = record.get("passed")
    if not is_count(passed) or passed < 1:
        problems.append(f"passed is {passed!r}, not a positive count")
    failed = record.get("failed", 0)
    if not is_count(failed) or failed != 0:
        problems.append(f"failed is {failed!r}, not 0")
    if not COMMIT_SHA.match(str(record.get("base_sha") or "")):
        problems.append("base_sha is not the hex commit the suite ran on")
    return problems


def coverage_file_pattern(issue: str) -> re.Pattern[str]:
    return re.compile(rf"^intent-coverage-{re.escape(issue_ref.issue_key(issue))}(?![0-9])")


def all_coverage_paths(issue: str, root: Path) -> list[Path]:
    todo = root / "todo"
    if not todo.is_dir():
        return []
    pattern = coverage_file_pattern(issue)
    key = issue_ref.issue_key(issue)
    return sorted(path for path in todo.glob(f"intent-coverage-{key}*.json") if pattern.match(path.name))


def has_coverage_files(issue: str, root: Path) -> bool:
    return bool(all_coverage_paths(issue, root))


def read_json_dict(path: Path) -> dict[str, object]:
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def coverage_path(issue: str, root: Path = HARNESS_ROOT, slug: str = "") -> Path:
    todo = root / "todo"
    per_slug = todo / f"intent-coverage-{issue_ref.issue_key(issue)}-{slug}.json"
    if slug and per_slug.is_file():
        return per_slug
    return todo / f"intent-coverage-{issue_ref.issue_key(issue)}.json"


def target_coverage_path(issue: str, root: Path = HARNESS_ROOT, slug: str = "") -> Path:
    todo = root / "todo"
    stem_name = f"intent-coverage-{issue_ref.issue_key(issue)}"
    return todo / (f"{stem_name}-{slug}.json" if slug else f"{stem_name}.json")


def coverage_file(issue: str, root: Path = HARNESS_ROOT, slug: str = "") -> dict[str, object]:
    path = coverage_path(issue, root, slug)
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def explicit_mapping(issue: str, root: Path = HARNESS_ROOT, slug: str = "") -> dict[str, str]:
    data = coverage_file(issue, root, slug)
    return {
        str(key): str(value)
        for key, value in data.items()
        if key not in RESERVED_COVERAGE_KEYS and isinstance(value, str) and value
    }


def exclusions(issue: str, root: Path = HARNESS_ROOT, slug: str = "") -> dict[str, dict[str, object]]:
    raw = coverage_file(issue, root, slug).get("excluded")
    if not isinstance(raw, dict):
        return {}
    return {str(item): entry for item, entry in raw.items() if isinstance(entry, dict)}


def full_suite_refusal(intent: Mapping[str, object], issue: str, root: Path = HARNESS_ROOT) -> str | None:
    slug = str(intent.get("slug") or "")
    coverage_name = f"todo/{coverage_path(issue, root, slug).name}"
    record = coverage_file(issue, root, slug).get(FULL_SUITE_KEY)
    if not isinstance(record, dict):
        return (
            f"Issue {issue}: {coverage_name} records no full-suite result for the intent's prototype; a pending "
            "suite means wait. This opt-in check (HOLON_LAUNCH_FULL_SUITE=1) is off by default: drafters never run "
            f"the target's full suite. When opted in, record {FULL_SUITE_SHAPE}."
        )
    problems = full_suite_problems(record)
    if not problems:
        return None
    return (
        f"Issue {issue}: the full-suite result in {coverage_name} is not a pass ({'; '.join(problems)}); launch only "
        "on a passing full suite (opt-in check)."
    )
