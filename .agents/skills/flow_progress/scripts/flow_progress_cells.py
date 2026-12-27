from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

import independent_check
from flow_progress_models import (
    ACTIVE_CARD_STATUSES,
    STAGE_ORDER,
    LiveFlowTree,
    ProjectCard,
    PullRequestInfo,
    WorktreeFlow,
)
from flow_progress_timing import _truncate, format_duration, format_etime
from flow_progress_worktrees import _dict_field


def _clean_halt_error(error: str) -> str:
    if not error:
        return ""
    msg = error.replace("Autonomous review halted: ", "").replace("Autonomous review failed: ", "")
    msg = msg.replace("Stage 4 failed: ", "").replace("Stage 3 refused: ", "")
    return _truncate(msg, 72)


def _attempt_rank(wt: WorktreeFlow | None, live: LiveFlowTree | None, pr: PullRequestInfo | None) -> tuple[float, ...]:
    live_score = 2.0 if live and live.kind == "running" else 1.0 if live else 0.0
    stage_score = float(STAGE_ORDER.index(wt.current_stage)) if wt and wt.current_stage in STAGE_ORDER else -1.0
    recency = wt.stage_started.timestamp() if wt and wt.stage_started else 0.0
    return (live_score, 1.0 if pr else 0.0, stage_score, recency)


def _derive_agent_model(wt: WorktreeFlow | None, live: LiveFlowTree | None) -> tuple[str, str]:
    agent = (live.agent if live else None) or (wt.agent if wt else None) or ""
    model = (live.model if live else None) or (wt.model if wt else None) or ""
    if not agent and model:
        agent = (
            "claude-agent"
            if model.startswith("claude-")
            else "antigravity-agent"
            if model.startswith("gemini-")
            else ""
        )
    return agent or "—", model or "—"


def _live_activity(live: LiveFlowTree | None) -> str | None:
    if not (live and live.kind == "running" and (live.docker_role or live.docker_iteration is not None)):
        return None
    fallback = "review" if live.docker_iteration is not None else "role container"
    role = "resolver" if live.docker_resolve else (live.docker_role or fallback)
    iteration = f" iter {live.docker_iteration}" if live.docker_iteration is not None else ""
    return f"now: {role}{iteration} running"


def _dated_activity(wt: WorktreeFlow | None, now: datetime) -> list[str]:
    dated: list[tuple[datetime, str]] = []
    if wt and wt.last_commit_time and wt.last_commit_subject:
        ago = format_duration(wt.last_commit_time, now)
        dated.append((wt.last_commit_time, f"commit {ago} ago: {_truncate(wt.last_commit_subject, 70)}"))
    if wt and wt.checkpoint_time and wt.last_log:
        ago = format_duration(wt.checkpoint_time, now)
        dated.append((wt.checkpoint_time, f"checkpoint {ago} ago: {_truncate(wt.last_log, 70)}"))
    return [text for _, text in sorted(dated, key=lambda item: item[0], reverse=True)]


def _derive_last_activity(wt: WorktreeFlow | None, live: LiveFlowTree | None, now: datetime) -> str:
    live_activity = _live_activity(live)
    parts = ([live_activity] if live_activity else []) + _dated_activity(wt, now)
    return "; ".join(parts) if parts else "—"


def _derive_live_runner(wt: WorktreeFlow | None, live: LiveFlowTree | None) -> str:
    if live:
        model = "live"
        elapsed = format_etime(live.etime)
        if live.kind == "polling":
            blockers = (wt.admission.get("blocked_by") or []) if wt else []
            nums = [f"#{b['number']}" for b in blockers if isinstance(b, dict) and b.get("number") is not None]
            target_pr = ", ".join(nums) if nums else "PR"
            return f"polling {target_pr}: {model} · {elapsed} (PID {live.root_pid}, {live.session_owner})"
        if live.kind == "waiter":
            return f"waiter · {elapsed} (PID {live.root_pid}, {live.session_owner})"
        return f"{model} · {elapsed} (PID {live.root_pid}, {live.session_owner})"

    return "idle"


def _derive_pr_ci(pr: PullRequestInfo | None, merged_children: list[int] | None = None) -> str:
    merged = f"merged {' '.join(f'#{n}' for n in merged_children)}" if merged_children else ""
    if pr is None:
        return merged or "—"
    parts = [f"[#{pr.number}]({pr.url})", pr.ci_summary, f"{pr.reviews_count} rev"]
    if pr.mergeable == "CONFLICTING":
        parts.append("CONFLICTING")
    if pr.is_draft:
        parts.append("DRAFT")
    if merged:
        parts.append(merged)
    return " · ".join(parts)


def _overlap_note(admission: dict[str, Any]) -> str:
    files = [
        Path(str(f)).name
        for blk in admission.get("blocked_by") or []
        if isinstance(blk, dict)
        for f in blk.get("files") or []
    ]
    return f"Overlap on {', '.join(files[:3])}" if files else ""


def _running_note(live: LiveFlowTree) -> str:
    if live.docker_role == "review-loop":
        return "Resolving review findings" if live.docker_resolve else "Ensemble reviewing PR"
    return "Executing plan in Docker" if live.docker_role == "executor" else "Flow active"


def _worktree_progress_note(wt: WorktreeFlow, live: LiveFlowTree | None) -> str:
    sr = wt.stage_results
    rev_stage = _dict_field(sr, "review")
    rev_status = rev_stage.get("status")
    if _dict_field(sr, "calibrate").get("status") == "success":
        if independent_check.flow_waits(wt.path.parent.parent.parent, wt.slug):
            return f"Finished, {independent_check.WAITS}"
        if rev_status == "skipped":
            return "Ready for review (Stage 4 skipped via --skip-review)"
        return "Ready for maintainer merge"
    if wt.admission.get("state") == "blocked" and (sr.get("execute") or {}).get("status") != "success":
        return _overlap_note(wt.admission)
    if live and live.kind == "running":
        return _running_note(live)
    if rev_status == "failed":
        return _clean_halt_error(str(rev_stage.get("error") or ""))
    return ""


def _held_note(note: str, pr: PullRequestInfo | None) -> str:
    broken = pr is not None and (pr.mergeable == "CONFLICTING" or " fail" in pr.ci_summary)
    if broken and note.endswith(independent_check.WAITS):
        return "Not ready: CI fails or merge conflict"
    return note


def _worktree_notes(wt: WorktreeFlow, live: LiveFlowTree | None, pr: PullRequestInfo | None) -> list[str]:
    notes = [note for note in [_held_note(_worktree_progress_note(wt, live), pr)] if note]
    if wt.dirty_count and not (live and live.kind == "running"):
        notes.append(f"dirty: {wt.dirty_count} file(s)")
    return notes


def _card_fallback_note(card: ProjectCard) -> str:
    parts = [f"host: {card.host}"] if card.host else []
    if card.status:
        parts.append(f"status: {card.status}")
    return "; ".join(parts) or "—"


def _attention_notes(
    group_cards: list[ProjectCard],
    wt: WorktreeFlow | None,
    pr: PullRequestInfo | None,
    live: LiveFlowTree | None,
) -> list[str]:
    notes: list[str] = []
    if live and live.duplicate_trees > 1:
        notes.append(f"⚠️ {live.duplicate_trees} processes on worktree")
    non_active = [c.status for c in group_cards if c.status and c.status not in ACTIVE_CARD_STATUSES]
    if non_active and (wt is not None or pr is not None or live is not None):
        notes.append(f"card status: {non_active[0]}")
    return notes


def _derive_notes(
    group_cards: list[ProjectCard],
    wt: WorktreeFlow | None,
    pr: PullRequestInfo | None,
    live: LiveFlowTree | None,
) -> str:
    notes = _attention_notes(group_cards, wt, pr, live)
    if wt:
        notes.extend(_worktree_notes(wt, live, pr))

    if not notes and group_cards:
        notes.append(_card_fallback_note(group_cards[0]))

    if pr and pr.reviews_count == 0 and wt is None:
        notes.append("PR open; no local flow worktree")

    return "; ".join(notes) if notes else "—"


def _prefix_note(note: str, notes: str) -> str:
    return note if notes == "—" else f"{note}; {notes}"
