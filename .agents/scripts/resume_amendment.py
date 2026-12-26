from __future__ import annotations

import re
from collections.abc import Mapping
from typing import Any

from resume_plan import mapping_field, recorded_plan_branch

NEW_FILE_PREFIX = re.compile(r"^new:\s*", re.IGNORECASE)
NEW_FILE_SUFFIX = re.compile(r"\s+\(new\)$", re.IGNORECASE)
BRACE_RENAME = re.compile(r"\{[^{}]* => ([^{}]*)\}")
PLAN_ID = re.compile(r"P-\d+-.+")
ALLOWING_LISTS = ("scope", "scope_expansion")
EXCLUDING_LISTS = ("out_of_scope", "reserved")
SCOPE_ONLY_FIELDS = frozenset({*ALLOWING_LISTS, *EXCLUDING_LISTS, "required_files"})
ENGINE_WRITTEN_FIELDS = frozenset(
    {
        "status",
        "created_at",
        "intent_id",
        "branch",
        "id",
        "work_item_context",
        "consulted_knowledge_ids",
        "replan_feedback",
        "original_slug",
        "parent_intent_id",
        "sub_intent_depth",
        "repairs_base",
        "root_scope",
        "amendment_in_place",
        "amended_split_flow",
    }
)


def _listed_path(item: object) -> str:
    raw = item.get("path") if isinstance(item, Mapping) else item
    if not isinstance(raw, str):
        return ""
    named = NEW_FILE_SUFFIX.sub("", NEW_FILE_PREFIX.sub("", raw.strip())).strip().removeprefix("./")
    clean = BRACE_RENAME.sub(r"\1", named.strip("`").strip().replace("\\", "/")).replace("//", "/")
    if " => " in clean:
        clean = clean.split(" => ")[-1].strip().rstrip("}").strip()
    return clean.removeprefix("./").lstrip("/")


def _paths(intent: Mapping[str, Any], field: str) -> list[str]:
    listed = intent.get(field)
    return list(dict.fromkeys(filter(None, map(_listed_path, listed)))) if isinstance(listed, list) else []


def _is_engine_recorded(item: object) -> bool:
    return isinstance(item, Mapping) and "stage" in item


def _amended(recorded: Mapping[str, Any], intent: Mapping[str, Any]) -> dict[str, Any]:
    amended = {**recorded, **{key: value for key, value in intent.items() if key not in ENGINE_WRITTEN_FIELDS}}
    stored, given = recorded.get("scope_expansion"), intent.get("scope_expansion")
    if isinstance(stored, list) and isinstance(given, list):
        listed = {_listed_path(item) for item in given}
        kept = [item for item in stored if _is_engine_recorded(item) and _listed_path(item) not in listed]
        amended["scope_expansion"] = [*given, *kept]
    return amended


def _narrowed(recorded: Mapping[str, Any], amended: Mapping[str, Any]) -> list[str]:
    narrowed = []
    for field in ALLOWING_LISTS:
        after = _paths(amended, field)
        if removed := [path for path in _paths(recorded, field) if path not in after]:
            narrowed.append(f"{field} removes {', '.join(removed)}")
    for field in EXCLUDING_LISTS:
        before = _paths(recorded, field)
        if added := [path for path in _paths(amended, field) if path not in before]:
            narrowed.append(f"{field} adds {', '.join(added)}")
    return narrowed


def _amended_in_place(context: Mapping[str, Any], recorded: Mapping[str, Any], plan_branch: str) -> bool:
    intent_parts = str(context.get("intent_branch") or "").removesuffix("/_").split("/")
    plan_parts = plan_branch.removesuffix("/_").split("/")
    is_root_plan = len(intent_parts) == 1 and plan_parts[:-1] == intent_parts and plan_branch.endswith("/_")
    return is_root_plan and PLAN_ID.fullmatch(plan_parts[-1]) is not None and not recorded.get("parent_intent_id")


def dropped_fields_refusal(checkpoint_data: Mapping[str, Any], intent: Mapping[str, Any]) -> str | None:
    recorded = mapping_field(mapping_field(checkpoint_data, "context"), "intent_data")
    dropped = [
        key
        for key, value in recorded.items()
        if key not in ENGINE_WRITTEN_FIELDS
        and key not in intent
        and not (key == "scope_expansion" and isinstance(value, list) and all(map(_is_engine_recorded, value)))
    ]
    if not dropped:
        return None
    return (
        f"Refused (amendment-drops-fields): the amended intent leaves out {', '.join(dropped)}, which the checkpoint "
        "records and the engine refuses to drop. Put each field back as the checkpoint has it, then resume again."
    )


def narrowing_amendment_refusal(checkpoint_data: Mapping[str, Any], intent: Mapping[str, Any]) -> str | None:
    context = mapping_field(checkpoint_data, "context")
    recorded = mapping_field(context, "intent_data")
    if not recorded or not _amended_in_place(context, recorded, recorded_plan_branch(checkpoint_data)):
        return None
    amended = _amended(recorded, intent)
    replanning = [
        key
        for key in intent
        if key not in ENGINE_WRITTEN_FIELDS | SCOPE_ONLY_FIELDS
        and (key not in recorded or recorded[key] != amended[key])
    ]
    narrowed = _narrowed(recorded, amended)
    if not replanning or not narrowed:
        return None
    return (
        f"Refused (amendment-narrows-scope): the amendment changes the replanning field(s) {', '.join(replanning)} and "
        f"also narrows the scope ({'; '.join(narrowed)}), which the engine refuses. Put those paths back as the "
        "checkpoint has them, or amend the scope alone, then resume again."
    )
