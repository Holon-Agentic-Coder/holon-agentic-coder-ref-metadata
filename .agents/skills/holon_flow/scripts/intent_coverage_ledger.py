from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

import issue_ref
from intent_coverage_text import (
    RESERVED_COVERAGE_KEYS,
    all_coverage_paths,
    read_json_dict,
)

DEFAULT_PR_REPO = "Holon-Agentic-Coder/holon-agentic-coder"
PR_REASON = re.compile(r"delivered by PR\s*#(\d+)", re.IGNORECASE)
SIBLING_INTENT_REF = re.compile(r"(?:todo/)?(intent-[A-Za-z0-9_.-]+\.json)")
EMPTY_MAPPING: Mapping[str, Mapping[str, object]] = {}
EMPTY_MATCHES: Mapping[str, tuple[str, float]] = {}


def sibling_intent_ref(entry: Mapping[str, object]) -> str | None:
    for key in ("intent", "sibling"):
        raw = entry.get(key)
        if isinstance(raw, str) and raw.strip():
            return raw.strip()
    reason = str(entry.get("reason") or "")
    match = SIBLING_INTENT_REF.search(reason)
    return match.group(0) if match else None


def _normalize_intent_rel(ref: str) -> str:
    cleaned = ref.strip().lstrip("./")
    if cleaned.startswith("todo/"):
        return cleaned
    return f"todo/{cleaned}" if "/" not in cleaned else cleaned


def sibling_intent_exists(ref: str, root: Path) -> bool:
    candidate = Path(ref)
    if candidate.is_absolute():
        return candidate.is_file()
    rel = _normalize_intent_rel(ref)
    return (root / ref).is_file() or (root / rel).is_file()


def queued_intent_paths(root: Path) -> set[str]:
    queue_file = root / "todo" / "slot-queue.json"
    if not queue_file.is_file():
        return set()
    try:
        data = json.loads(queue_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    rows = (data["queue"] if "queue" in data else data.get("entries", [])) if isinstance(data, dict) else data
    if not isinstance(rows, list):
        return set()
    return {
        _normalize_intent_rel(row["intent_path"])
        for row in rows
        if isinstance(row, Mapping) and isinstance(row.get("intent_path"), str)
    }


def sibling_is_queued(ref: str, root: Path, queued: set[str] | None = None) -> bool:
    if not sibling_intent_exists(ref, root):
        return False
    entries = queued_intent_paths(root) if queued is None else queued
    return _normalize_intent_rel(ref) in entries


def pr_number_for_exclusion(entry: Mapping[str, object]) -> int | None:
    pr_value = entry.get("pr")
    if isinstance(pr_value, int) and not isinstance(pr_value, bool):
        return pr_value
    reason = str(entry.get("reason") or "")
    match = PR_REASON.search(reason)
    return int(match.group(1)) if match else None


def half_coverage_refusal(
    issue: str,
    acceptance_list: list[str],
    covered_count: int,
    valid_excluded: Mapping[str, Mapping[str, object]],
    root: Path,
) -> str | None:
    if not acceptance_list or 2 * covered_count >= len(acceptance_list):
        return None
    queued = queued_intent_paths(root)
    unqueued: list[str] = []
    for item, entry in valid_excluded.items():
        if pr_number_for_exclusion(entry) is not None:
            continue
        sibling = sibling_intent_ref(entry)
        if not sibling or not sibling_is_queued(sibling, root, queued):
            unqueued.append(item)
    if not unqueued and valid_excluded:
        return None
    listed = "\n".join(f"  - {item}" for item in unqueued)
    suffix = f":\n{listed}" if listed else "."
    return (
        f"Issue {issue}: intent covers only {covered_count} of {len(acceptance_list)} acceptance items "
        f"(fewer than half); every remaining sibling item must "
        f"reference a queued sibling intent in todo/slot-queue.json{suffix}"
    )


def _merged_pr_from_file(data: Mapping[str, object]) -> int | None:
    for key in ("merged_pr", "pr"):
        val = data.get(key)
        if isinstance(val, int) and not isinstance(val, bool):
            return val
    return None


def _verified_pr(
    pr_value: object,
    repo: str,
    pr_check: Callable[[int, str], bool | None] | None,
) -> int | None:
    if not isinstance(pr_value, int) or isinstance(pr_value, bool):
        return None
    if pr_check is not None and pr_check(pr_value, repo) is False:
        return None
    return pr_value


def _item_merged_pr_in_file(
    item: str,
    data: Mapping[str, object],
    pr_check: Callable[[int, str], bool | None] | None,
) -> int | None:
    ledger = data.get("ledger")
    if isinstance(ledger, Mapping) and isinstance(ledger.get(item), Mapping):
        row = ledger[item]
        if (found := _verified_pr(row.get("pr"), str(row.get("repo") or DEFAULT_PR_REPO), pr_check)) is not None:
            return found
    if isinstance(data.get(item), str) and data.get(item) and (file_pr := _merged_pr_from_file(data)) is not None:
        return file_pr
    raw_excluded = data.get("excluded")
    if isinstance(raw_excluded, Mapping) and isinstance(raw_excluded.get(item), Mapping):
        exc = raw_excluded[item]
        exc_pr = pr_number_for_exclusion(exc)
        return _verified_pr(exc_pr, str(exc.get("repo") or DEFAULT_PR_REPO), pr_check)
    return None


def _item_merged_pr(
    item: str,
    files: list[dict[str, object]],
    pr_check: Callable[[int, str], bool | None] | None = None,
) -> int | None:
    for data in files:
        if (found := _item_merged_pr_in_file(item, data, pr_check)) is not None:
            return found
    return None


def _item_open_ref(item: str, files: list[dict[str, object]]) -> str:
    for data in files:
        ledger = data.get("ledger")
        if isinstance(ledger, Mapping) and isinstance(ledger.get(item), Mapping):
            intent = ledger[item].get("intent")
            if isinstance(intent, str) and intent:
                return f"waiting on {intent}"
        raw_excluded = data.get("excluded")
        if isinstance(raw_excluded, Mapping) and isinstance(raw_excluded.get(item), Mapping):
            exc = raw_excluded[item]
            if sibling := sibling_intent_ref(exc):
                return f"waiting on {sibling}"
            if reason := str(exc.get("reason") or "").strip():
                return reason
    return "no merged PR"


def issue_ledger(
    issue: str, acceptance_list: list[str], root: Path, pr_check: Callable[[int, str], bool | None] | None = None
) -> dict[str, dict[str, object]]:
    files = [read_json_dict(path) for path in all_coverage_paths(issue, root)]
    rows: dict[str, dict[str, object]] = {}
    for item in acceptance_list:
        merged_pr = _item_merged_pr(item, files, pr_check=pr_check)
        rows[item] = (
            {"pr": merged_pr, "status": "merged"}
            if merged_pr is not None
            else {"pr": None, "status": "open", "detail": _item_open_ref(item, files)}
        )
    return rows


def issue_closure_refusal(
    issue: str, acceptance_list: list[str], root: Path, pr_check: Callable[[int, str], bool | None] | None = None
) -> str | None:
    if not acceptance_list:
        return f"Issue {issue} lists no acceptance items in its acceptance section."
    ledger = issue_ledger(issue, acceptance_list, root, pr_check=pr_check)
    open_items = [(item, row["detail"]) for item, row in ledger.items() if row.get("pr") is None]
    if not open_items:
        return None
    listing = "\n".join(f"  - {item} ({detail})" for item, detail in open_items)
    return (
        f"Issue {issue} cannot close: {len(open_items)} of {len(acceptance_list)} acceptance item(s) "
        f"have no merged PR in the coverage ledger:\n{listing}"
    )


def _existing_scores(data: Mapping[str, object]) -> dict[str, float]:
    raw = data.get("scores")
    if not isinstance(raw, Mapping):
        return {}
    return {str(k): float(v) for k, v in raw.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}


def _existing_ledger(data: Mapping[str, object]) -> dict[str, dict[str, object]]:
    raw = data.get("ledger")
    if not isinstance(raw, Mapping):
        return {}
    return {str(k): dict(v) for k, v in raw.items() if isinstance(v, Mapping)}


def _apply_matched_rows(
    data: dict[str, object],
    scores: dict[str, float],
    ledger: dict[str, dict[str, object]],
    matched: Mapping[str, tuple[str, float]],
    intent_ref: str | None,
    pr_number: int | None,
) -> None:
    for acceptance_item, (intent_item, score) in matched.items():
        data[acceptance_item] = intent_item
        rounded = round(score, 4)
        scores[acceptance_item] = rounded
        row = dict(ledger.get(acceptance_item, {}))
        row.update({"intent_item": intent_item, "score": rounded})
        if intent_ref:
            row["intent"] = intent_ref
        if pr_number is not None:
            row["pr"] = pr_number
        ledger[acceptance_item] = row


def _apply_excluded_rows(
    ledger: dict[str, dict[str, object]],
    valid_excluded: Mapping[str, Mapping[str, object]],
) -> None:
    for acceptance_item, entry in valid_excluded.items():
        if acceptance_item in ledger:
            continue
        row: dict[str, object] = {}
        if sibling := sibling_intent_ref(entry):
            row["intent"] = sibling
        if exc_pr := pr_number_for_exclusion(entry):
            row["pr"] = exc_pr
        ledger[acceptance_item] = row


def write_coverage_record(
    path: Path,
    matched: Mapping[str, tuple[str, float]],
    *,
    intent_ref: str | None = None,
    pr_number: int | None = None,
    acceptance_list: Iterable[str] = (),
    valid_excluded: Mapping[str, Mapping[str, object]] = EMPTY_MAPPING,
) -> dict[str, object]:
    data = read_json_dict(path)
    scores = _existing_scores(data)
    ledger = _existing_ledger(data)
    _apply_matched_rows(data, scores, ledger, matched, intent_ref, pr_number)
    _apply_excluded_rows(ledger, valid_excluded)
    for acceptance_item in acceptance_list:
        val = data.get(acceptance_item)
        if isinstance(val, str) and val and acceptance_item not in ledger and pr_number is not None:
            ledger[acceptance_item] = {"intent_item": val, "pr": pr_number}
    if scores:
        data["scores"] = scores
    if ledger:
        data["ledger"] = ledger
    if pr_number is not None:
        data["merged_pr"] = pr_number
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return data


def _merge_targets(issue: str, root: Path, slug: str) -> list[Path]:
    paths = all_coverage_paths(issue, root)
    key = issue_ref.issue_key(issue)
    if slug:
        slug_path = root / "todo" / f"intent-coverage-{key}-{slug}.json"
        if slug_path.is_file():
            return [slug_path]
    generic = root / "todo" / f"intent-coverage-{key}.json"
    if generic.is_file():
        return [generic]
    return paths if len(paths) == 1 else []


def _row_matches_slug(row: Mapping[str, object], slug: str) -> bool:
    if not slug:
        return True
    intent_ref = str(row.get("intent") or "")
    if not intent_ref:
        return True
    base_slug = re.sub(r"-v\d+$", "", slug)
    return slug in intent_ref or (bool(base_slug) and base_slug in intent_ref)


def record_pr_merge(
    issue: str,
    pr_number: int,
    root: Path,
    *,
    slug: str = "",
    matched_items: Mapping[str, tuple[str, float]] = EMPTY_MATCHES,
) -> list[Path]:
    updated: list[Path] = []
    for path in _merge_targets(issue, root, slug):
        data = read_json_dict(path)
        ledger = _existing_ledger(data)
        for item, value in list(data.items()):
            if item in RESERVED_COVERAGE_KEYS or not isinstance(value, str) or not value:
                continue
            row = dict(ledger.get(item, {}))
            if not _row_matches_slug(row, slug):
                continue
            row["intent_item"] = value
            row["pr"] = pr_number
            ledger[item] = row
        for _item, existing_row in list(ledger.items()):
            if existing_row.get("pr") is None and _row_matches_slug(existing_row, slug) and existing_row.get("intent"):
                existing_row["pr"] = pr_number
        if ledger:
            data["ledger"] = ledger
        data["merged_pr"] = pr_number
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        if matched_items:
            write_coverage_record(path, matched_items, pr_number=pr_number)
        updated.append(path)
    return updated
