from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

HIGH_RISK_SCORE_THRESHOLD = 6
UNTESTABLE_VALUES = frozenset({"untestable"})
LOW_OR_MEDIUM_IMPACTS = frozenset({"low", "medium"})
REQUIRED_RISK_FIELDS = ("likelihood", "testability", "score", "response")


@dataclass(frozen=True)
class AssumptionEntry:
    identifier: str
    raw: Mapping[str, object]


def _non_empty_text(value: object) -> str:
    return value.strip() if isinstance(value, str) else ""


def _extract_assumption(item: object) -> tuple[str, Mapping[str, object]]:
    if isinstance(item, str):
        return _non_empty_text(item), {}
    if isinstance(item, Mapping):
        identifier = (
            _non_empty_text(item.get("id"))
            or _non_empty_text(item.get("statement"))
            or _non_empty_text(item.get("assumption"))
        )
        return identifier, item
    return "", {}


def _parse_assumptions(raw_items: list[object]) -> tuple[list[AssumptionEntry], list[str]]:
    entries: list[AssumptionEntry] = []
    violations: list[str] = []
    seen: set[str] = set()
    for index, item in enumerate(raw_items, start=1):
        identifier, raw = _extract_assumption(item)
        if not identifier:
            violations.append(f"assumption entry {index} must be a non-empty string or object with an id or statement")
            continue
        if identifier in seen:
            violations.append(f"duplicate assumption '{identifier}'")
            continue
        seen.add(identifier)
        entries.append(AssumptionEntry(identifier=identifier, raw=raw))
    return entries, violations


def _index_by_assumption_id(raw: object) -> dict[str, object]:
    if isinstance(raw, Mapping):
        return {key.strip(): value for key, value in raw.items() if isinstance(key, str) and key.strip()}
    if not isinstance(raw, list):
        return {}
    indexed: dict[str, object] = {}
    for item in raw:
        if not isinstance(item, Mapping):
            continue
        key = _non_empty_text(item.get("assumption_id")) or _non_empty_text(item.get("id"))
        if key:
            indexed[key] = item
    return indexed


def _has_validation_content(entry: object) -> bool:
    if isinstance(entry, str):
        return bool(entry.strip())
    if isinstance(entry, Mapping):
        return any(
            (isinstance(value, str) and bool(value.strip()))
            or (not isinstance(value, str) and value not in (None, False, [], {}))
            for key, value in entry.items()
            if key not in ("assumption_id", "id")
        )
    return bool(entry)


def _validation_violations(intent: Mapping[str, object], entries: list[AssumptionEntry]) -> list[str]:
    indexed = _index_by_assumption_id(intent.get("assumption_validation"))
    if not indexed:
        return ["intent must declare a non-empty 'assumption_validation' entry for its assumptions"]
    return [
        f"assumption '{entry.identifier}' has no 'assumption_validation' entry"
        for entry in entries
        if not _has_validation_content(indexed.get(entry.identifier))
    ]


def _missing_risk_field(field_name: str, value: object) -> bool:
    if field_name == "score":
        return isinstance(value, bool) or not isinstance(value, (int, float))
    if field_name == "likelihood":
        return not (_non_empty_text(value) or (isinstance(value, (int, float)) and not isinstance(value, bool)))
    return not _non_empty_text(value)


def _missing_risk_fields(risk: Mapping[str, object]) -> list[str]:
    return [field_name for field_name in REQUIRED_RISK_FIELDS if _missing_risk_field(field_name, risk.get(field_name))]


def _pr_question_violation(entry: AssumptionEntry, risk: Mapping[str, object] | None) -> str | None:
    pr_question = _non_empty_text(entry.raw.get("pr_question")) or (
        _non_empty_text(risk.get("pr_question")) if risk is not None else ""
    )
    if not pr_question:
        return None
    impact = _non_empty_text(entry.raw.get("impact")).lower() or (
        _non_empty_text(risk.get("impact")).lower() if risk is not None else ""
    )
    if impact in LOW_OR_MEDIUM_IMPACTS:
        return f"assumption '{entry.identifier}' cannot use 'pr_question' with '{impact}' impact"
    return None


def _risk_violations_for_entry(entry: AssumptionEntry, risk: object) -> list[str]:
    violations: list[str] = []
    if not isinstance(risk, Mapping):
        violations.append(f"assumption '{entry.identifier}' has no 'assumption_risk' entry")
        if pr_err := _pr_question_violation(entry, None):
            violations.append(pr_err)
        return violations
    missing = _missing_risk_fields(risk)
    if missing:
        violations.append(
            f"assumption '{entry.identifier}' assumption_risk is missing required field(s): {', '.join(missing)}"
        )
    score = risk.get("score")
    testability = _non_empty_text(risk.get("testability")).lower()
    mitigation = _non_empty_text(risk.get("mitigation")) or _non_empty_text(entry.raw.get("mitigation"))
    if (
        isinstance(score, (int, float))
        and not isinstance(score, bool)
        and score >= HIGH_RISK_SCORE_THRESHOLD
        and testability in UNTESTABLE_VALUES
        and not mitigation
    ):
        violations.append(f"assumption '{entry.identifier}' is high-score and untestable and requires a 'mitigation'")
    if pr_err := _pr_question_violation(entry, risk):
        violations.append(pr_err)
    return violations


def assumption_schema_refusal(intent: Mapping[str, object]) -> str | None:
    raw_items = intent.get("assumptions")
    # why: minimal test intents and legacy callers omit assumptions altogether or pass an empty list
    if raw_items is None or raw_items == []:
        return None
    if not isinstance(raw_items, list):
        return "Refused (assumption schema): intent 'assumptions' must be a list."
    entries, violations = _parse_assumptions(raw_items)
    if entries:
        violations.extend(_validation_violations(intent, entries))
        risk_index = _index_by_assumption_id(intent.get("assumption_risk"))
        for entry in entries:
            violations.extend(_risk_violations_for_entry(entry, risk_index.get(entry.identifier)))
    if not violations:
        return None
    return "Refused (assumption schema):\n" + "\n".join(f"  - {item}" for item in violations)
