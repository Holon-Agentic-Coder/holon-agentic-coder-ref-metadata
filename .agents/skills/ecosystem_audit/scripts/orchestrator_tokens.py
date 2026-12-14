from __future__ import annotations

import json
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from flow_log_signals import parse_utc

CATEGORIES: tuple[str, ...] = (
    "coordinator",
    "pollers",
    "drafters",
    "harness_workers",
    "post_merge",
    "audits",
    "flow_drivers",
)
DEFAULT_BRAIN_DIR = Path.home() / ".gemini" / "antigravity-cli" / "brain"
TRANSCRIPT_SUBPATH = Path(".system_generated") / "logs" / "transcript.jsonl"
_CONTENT_RE = re.compile(r"content=(.*)", re.DOTALL)
_SENDER_RE = re.compile(r"\bsender=([^\s\]]+)")
_POLLER_ROLE_RE = re.compile(
    r"\byou are the (?:(?:standing|persistent)\s+)?(?:merge-queue watcher|slot keeper|poller)\b", re.IGNORECASE
)
_SUBAGENT_PATTERNS: tuple[tuple[str, str, int], ...] = (
    ("flow_drivers", r"\bbrief:\s*(?:launch|resume)\b|launch command:.*run_holon_flow\.py", re.I | re.S),
    ("post_merge", r"\bbrief:\s*post-merge\b|complete post-merge|batch readiness check", re.I),
    ("pollers", r"\bbrief:\s*(?:watcher|poller|merge-queue-watcher)\b", re.I),
    ("audits", r"\bbrief:\s*audit\b|\b(?:fifth-merge\s+)?self-improvement audit\b|ecosystem audit", re.I),
    ("drafters", r"\byou are (?:the drafter|drafting)\b|\bdrafting and prototyping\b|\balready-drafted\b|re-cut", re.I),
)
_SUBAGENT_RULES = tuple((cat, re.compile(pat, flags)) for cat, pat, flags in _SUBAGENT_PATTERNS)


@dataclass
class _Bucket:
    conversations: int = 0
    input_tokens: int = 0
    cache_read_tokens: int = 0
    output_tokens: int = 0
    turns: int = 0

    def add_turn(self, input_tokens: int, cache_read_tokens: int, output_tokens: int) -> None:
        self.input_tokens += input_tokens
        self.cache_read_tokens += cache_read_tokens
        self.output_tokens += output_tokens
        self.turns += 1

    def as_dict(self, *, include_conversations: bool = True) -> dict[str, int]:
        data = {
            "input_tokens": self.input_tokens,
            "cache_read_tokens": self.cache_read_tokens,
            "output_tokens": self.output_tokens,
            "turns": self.turns,
        }
        return {"conversations": self.conversations, **data} if include_conversations else data


def _nonneg_int(value: Any) -> int:
    return max(0, int(value)) if not isinstance(value, bool) and isinstance(value, int | float) else 0


def _first_row_fields(rows: Iterable[dict[str, Any]]) -> tuple[str, str, str | None]:
    for row in rows:
        first_type, first_content = str(row.get("type") or ""), str(row.get("content") or "")
        sender_match = _SENDER_RE.search(first_content[:500])
        return first_type, first_content, sender_match.group(1) if sender_match else None
    return "", "", None


def classify_conversation(first_type: str, first_content: str) -> str:
    if first_type == "USER_INPUT":
        return "coordinator"
    match = _CONTENT_RE.search(first_content)
    head = (match.group(1) if match else first_content).strip()[:600]
    if _POLLER_ROLE_RE.search(head[:250]):
        return "pollers"
    for category, pattern in _SUBAGENT_RULES:
        if pattern.search(head):
            return category
    if first_type == "SYSTEM_MESSAGE" and not _SENDER_RE.search(first_content[:500]):
        return "coordinator"
    return "harness_workers"


def _read_jsonl_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            parsed = json.loads(line)
        except ValueError:
            continue
        if isinstance(parsed, dict):
            rows.append(parsed)
    return rows


def _in_window(row: dict[str, Any], window_since: datetime | None, window_until: datetime | None) -> bool:
    if window_since is None and window_until is None:
        return True
    at = parse_utc(row.get("created_at"))
    if at is None or (window_since is not None and at < window_since):
        return False
    return window_until is None or at <= window_until


def _not_measured_payload(
    brain_dir: Path, reason: str, window_since: datetime | None, merged_prs: int | None
) -> dict[str, Any]:
    return {
        "status": "NOT_MEASURED",
        "reason": reason,
        "brain_dir": str(brain_dir),
        "window_since": window_since.strftime("%Y-%m-%dT%H:%M:%SZ") if window_since else None,
        "merged_prs": merged_prs,
        "conversations": 0,
        "totals": _Bucket().as_dict(include_conversations=False),
        "orchestrator_tokens_per_merged_pr": "NOT_MEASURED",
        "by_category": {cat: _Bucket().as_dict() for cat in CATEGORIES},
        "by_model": {},
    }


def _discover_transcripts(brain_dir: Path) -> tuple[list[tuple[str, Path]], str | None]:
    if not brain_dir.exists() or not brain_dir.is_dir():
        return [], f"brain directory not found: {brain_dir}"
    try:
        entries = sorted(brain_dir.iterdir())
    except OSError as exc:
        return [], f"brain directory unreadable ({exc})"
    return [
        (entry.name, entry / TRANSCRIPT_SUBPATH)
        for entry in entries
        if entry.is_dir() and (entry / TRANSCRIPT_SUBPATH).is_file()
    ], None


def _per_merged_pr(totals: _Bucket, merged_prs: int | None) -> tuple[str, dict[str, float] | str, str | None]:
    if merged_prs is None:
        return "NOT_MEASURED", "NOT_MEASURED", "merged PR count unavailable"
    if merged_prs <= 0:
        return "NOT_MEASURED", "NOT_MEASURED", "0 merged PRs in audit window"
    per_pr = {key: round(val / merged_prs, 1) for key, val in totals.as_dict(include_conversations=False).items()}
    return "MEASURED", per_pr, None


def _tree_member_ids(
    parsed: dict[str, tuple[str | None, list[dict[str, Any]]]], root_conversation_id: str | None
) -> set[str]:
    if root_conversation_id is None:
        return set(parsed)
    children: dict[str, list[str]] = {}
    for cid, (parent_id, _) in parsed.items():
        if parent_id:
            children.setdefault(parent_id, []).append(cid)
    included: set[str] = set()
    queue = [root_conversation_id] if root_conversation_id in parsed else []
    while queue:
        cur = queue.pop()
        if cur not in included:
            included.add(cur)
            queue.extend(children.get(cur, ()))
    return included


def _accumulate_conversations(
    parsed: dict[str, tuple[str | None, list[dict[str, Any]]]],
    included: set[str],
    window_since: datetime | None,
    window_until: datetime | None,
) -> tuple[_Bucket, dict[str, _Bucket], dict[str, _Bucket]]:
    totals, by_category, by_model = _Bucket(), {cat: _Bucket() for cat in CATEGORIES}, {}
    for cid in sorted(included):
        _, rows = parsed[cid]
        category = classify_conversation(*_first_row_fields(rows)[:2])
        conv_turns = 0
        for row in rows:
            if row.get("type") != "PLANNER_RESPONSE" or not _in_window(row, window_since, window_until):
                continue
            in_tok = _nonneg_int(row.get("input_tokens"))
            cache_tok = _nonneg_int(row.get("cache_read_tokens"))
            out_tok = _nonneg_int(row.get("output_tokens"))
            model = str(row.get("model") or "unknown")
            totals.add_turn(in_tok, cache_tok, out_tok)
            by_category[category].add_turn(in_tok, cache_tok, out_tok)
            by_model.setdefault(model, _Bucket()).add_turn(in_tok, cache_tok, out_tok)
            conv_turns += 1
        if conv_turns:
            totals.conversations += 1
            by_category[category].conversations += 1
    return totals, by_category, by_model


def measure_orchestrator_tokens(
    brain_dir: Path | None = None,
    window_since: datetime | None = None,
    window_until: datetime | None = None,
    merged_prs: int | None = None,
    root_conversation_id: str | None = None,
) -> dict[str, Any]:
    resolved_dir = (brain_dir or DEFAULT_BRAIN_DIR).expanduser()
    transcripts, discover_err = _discover_transcripts(resolved_dir)
    if discover_err is not None:
        return _not_measured_payload(resolved_dir, discover_err, window_since, merged_prs)
    parsed: dict[str, tuple[str | None, list[dict[str, Any]]]] = {}
    unreadable = 0
    for cid, path in transcripts:
        try:
            rows = _read_jsonl_rows(path)
        except OSError:
            unreadable += 1
            continue
        parsed[cid] = (_first_row_fields(rows)[2], rows)
    if transcripts and not parsed and unreadable:
        return _not_measured_payload(
            resolved_dir, f"transcripts unreadable in {resolved_dir}", window_since, merged_prs
        )
    totals, by_category, by_model = _accumulate_conversations(
        parsed, _tree_member_ids(parsed, root_conversation_id), window_since, window_until
    )
    status, per_pr, reason = _per_merged_pr(totals, merged_prs)
    result: dict[str, Any] = {
        "status": status,
        "brain_dir": str(resolved_dir),
        "window_since": window_since.strftime("%Y-%m-%dT%H:%M:%SZ") if window_since else None,
        "merged_prs": merged_prs,
        "conversations": totals.conversations,
        "unreadable_transcripts": unreadable,
        "totals": totals.as_dict(include_conversations=False),
        "orchestrator_tokens_per_merged_pr": per_pr,
        "by_category": {cat: by_category[cat].as_dict() for cat in CATEGORIES},
        "by_model": {model: by_model[model].as_dict(include_conversations=False) for model in sorted(by_model)},
    }
    if reason is not None:
        result["reason"] = reason
    return result
