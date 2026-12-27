from __future__ import annotations

import contextlib
import json
import re
import socket
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path
from typing import Any

import flow_card
import harness_shell
import independent_check
import issue_ref
from pr_readiness_evaluate import DEFAULT_REPO, PR_URL_RE
from slot_keeper_queue import Entry, Environment, stamp

WORKTREE_REPO_RE = re.compile(r"/apps/([^/]+)/")
ON_HOLD_MARKER_PREFIX = "<!-- holon-pr-on-hold:"
HOLD_CLEARED_MARKER_PREFIX = "<!-- holon-pr-hold-cleared:"
READY_MARKER_PREFIX = "<!-- holon-pr-ready-to-merge:"
SUPERSEDED_MARKER_PREFIX = "<!-- holon-pr-superseded-by:"
ON_HOLD_PROSE_RE = re.compile(r"\bon[- ]hold\b", re.IGNORECASE)
CLEARED_MARKERS = (HOLD_CLEARED_MARKER_PREFIX, READY_MARKER_PREFIX, "supersedes the earlier on-hold")
PARKED_STATUSES = frozenset({"parked", "parked_outage", "parked_quota"})

CmdRunner = Callable[[Sequence[str], Path], tuple[int, str, str]]


@dataclass(frozen=True)
class LifecycleAction:
    slug: str
    outcome: str
    pr_number: int | None = None
    issue: str | None = None
    reverted_to_draft: bool = False
    posted_on_hold: bool = False
    posted_ready_to_merge: bool = False
    readiness_ready: bool | None = None
    errors: list[str] = field(default_factory=list)


@dataclass
class _FlowCtx:
    root: Path
    repo: str
    runner: CmdRunner
    pr_number: int | None
    issue: str | None
    errors: list[str] = field(default_factory=list)


def _uv_py(script: str, *args: str) -> list[str]:
    return ["uv", "run", "python", script, *args]


def _read_state(path: Path) -> dict[str, Any] | None:
    with contextlib.suppress(OSError):
        return _parse_json_dict(path.read_text(encoding="utf-8"))
    return None


def _write_state(path: Path, state: Mapping[str, Any]) -> None:
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def _exit_outcome(state: Mapping[str, Any]) -> str | None:
    status, exit_code = str(state.get("status") or ""), state.get("exit_code")
    if status == "running" or exit_code is None or status in PARKED_STATUSES:
        return None
    if status == independent_check.STATUS:
        return status
    if status == "completed" or exit_code == 0:
        return "completed"
    return "halted" if isinstance(exit_code, int) and not isinstance(exit_code, bool) else None


def _resolve_repo(state: Mapping[str, Any]) -> str:
    if match := PR_URL_RE.match(str(state.get("pr_url") or "")):
        return match.group(1)
    if wt_match := WORKTREE_REPO_RE.search(str(state.get("worktree") or "")):
        return f"Holon-Agentic-Coder/{wt_match.group(1)}"
    return DEFAULT_REPO


def _resolve_issue(state: Mapping[str, Any]) -> str | None:
    raw_issue = state.get("issue")
    if isinstance(raw_issue, str) and raw_issue.strip():
        return raw_issue.strip()
    intent_path = str(state.get("intent_path") or "")
    return issue_ref.issue_ref_from_intent_name(Path(intent_path).name) if intent_path else None


def _resolve_pr_number(state: Mapping[str, Any]) -> int | None:
    raw = state.get("pr_number")
    if isinstance(raw, int) and not isinstance(raw, bool) and raw > 0:
        return raw
    if match := PR_URL_RE.match(str(state.get("pr_url") or "")):
        return int(match.group(2))
    return None


def _parse_json_dict(text: str) -> dict[str, Any] | None:
    if not text.strip():
        return None
    with contextlib.suppress(ValueError):
        data = json.loads(text)
        return data if isinstance(data, dict) else None
    return None


def _comment_flags(comments: object) -> tuple[bool, bool]:
    if not isinstance(comments, list):
        return False, False
    last_on_hold = -1
    last_cleared = -1
    for idx, item in enumerate(comments):
        if not isinstance(item, dict):
            continue
        body = str(item.get("body") or "")
        if SUPERSEDED_MARKER_PREFIX in body:
            return False, True
        if any(marker in body for marker in CLEARED_MARKERS):
            last_cleared = idx
        elif ON_HOLD_MARKER_PREFIX in body or ON_HOLD_PROSE_RE.search(body):
            last_on_hold = idx
    return last_on_hold > last_cleared, False


def _fetch_pr_view(ctx: _FlowCtx) -> dict[str, Any] | None:
    assert ctx.pr_number is not None
    fields = "number,state,isDraft,headRefOid,comments"
    rc, out, err = ctx.runner(["gh", "pr", "view", str(ctx.pr_number), "--repo", ctx.repo, "--json", fields], ctx.root)
    if rc != 0:
        ctx.errors.append(f"gh pr view #{ctx.pr_number} failed: {(err or out).strip()}")
        return None
    data = _parse_json_dict(out)
    if data is None:
        ctx.errors.append(f"gh pr view #{ctx.pr_number} returned invalid JSON")
    return data


def _post_pr_comment(ctx: _FlowCtx, body: str) -> bool:
    assert ctx.pr_number is not None
    rc, out, err = ctx.runner(["gh", "pr", "comment", str(ctx.pr_number), "--repo", ctx.repo, "--body", body], ctx.root)
    if rc == 0:
        return True
    ctx.errors.append(f"gh pr comment #{ctx.pr_number} failed: {(err or out).strip()}")
    return False


def _stamp_note(ctx: _FlowCtx, text: str) -> None:
    if not ctx.issue or not issue_ref.is_issue_ref(ctx.issue):
        return
    repo, number = issue_ref.split_issue_ref(ctx.issue)
    command = ["gh", "issue", "comment", str(number), "--repo", f"{issue_ref.GITHUB_OWNER}/{repo}", "--body", text]
    rc, out, err = ctx.runner(command, ctx.root)
    if rc != 0:
        ctx.errors.append(f"gh issue comment {ctx.issue} failed: {(err or out).strip()}")


def _halt_cause(state: Mapping[str, Any]) -> str:
    problems = state.get("problems")
    if isinstance(problems, list) and problems:
        return "; ".join(str(item) for item in problems)
    for key in ("next_action", "halt_kind"):
        val = state.get(key)
        if isinstance(val, str) and val.strip():
            return val.strip()
    return f"flow exited {state.get('exit_code')}"


def _run_readiness_checks(ctx: _FlowCtx) -> tuple[bool, str]:
    assert ctx.pr_number is not None
    rec_cmd = _uv_py(".agents/scripts/pr_readiness.py", str(ctx.pr_number), "--repo", ctx.repo, "--record", "--json")
    rec_rc, rec_out, rec_err = ctx.runner(rec_cmd, ctx.root)
    rec_data = _parse_json_dict(rec_out)
    if rec_data is not None:
        ready, head_sha = bool(rec_data.get("ready")), str(rec_data.get("head_sha") or "")
    else:
        ready, head_sha = rec_rc == 0, ""
        if rec_rc != 0:
            ctx.errors.append(f"pr_readiness --record #{ctx.pr_number} exited {rec_rc}: {(rec_err or rec_out).strip()}")
    all_args = [str(ctx.pr_number)] if ready else []
    all_rc, all_out, all_err = ctx.runner(
        _uv_py(".agents/scripts/pr_readiness.py", *all_args, "--repo", ctx.repo, "--all-ready"), ctx.root
    )
    if all_rc != 0:
        ctx.errors.append(f"pr_readiness --all-ready exited {all_rc}: {(all_err or all_out).strip()}")
    return ready, head_sha


def _maybe_post_ready_comment(ctx: _FlowCtx, ready: bool, fallback_sha: str) -> bool:
    view = _fetch_pr_view(ctx)
    if view is None or not ready:
        return False
    if str(view.get("state") or "").upper() != "OPEN" or bool(view.get("isDraft")):
        return False
    uncleared_hold, superseded = _comment_flags(view.get("comments"))
    if not uncleared_hold or superseded:
        return False
    head_sha = str(view.get("headRefOid") or fallback_sha)
    short_sha = head_sha[:7] if head_sha else "unknown"
    body = (
        "Ready to merge: approved by consensus review, calibrated, CI green and MERGEABLE/CLEAN on head "
        f"{short_sha}. This supersedes the earlier on-hold comment.\n\n"
        f"<!-- holon-pr-ready-to-merge:{short_sha} -->"
    )
    return _post_pr_comment(ctx, body)


def _update_card(environment: Environment, issue: str | None, move: Callable[[Any, str], bool]) -> str | None:
    if environment.card_gh is None or not issue:
        return None
    try:
        move(environment.card_gh, issue)
    except (RuntimeError, ValueError) as failure:
        return f"card update for {issue} failed: {failure}"
    return None


def claim_launched_card(environment: Environment, entry: Entry) -> str | None:
    host = socket.gethostname()
    lease = flow_card.lease_deadline(environment.now())
    return _update_card(environment, entry.issue, lambda gh, issue: flow_card.claim_card(gh, issue, host, lease))


def _handle_completed(ctx: _FlowCtx, slug: str) -> LifecycleAction:
    ready: bool | None = None
    posted_ready = False
    if ctx.pr_number is not None:
        ready, head_sha = _run_readiness_checks(ctx)
        posted_ready = _maybe_post_ready_comment(ctx, ready, head_sha)
    if ctx.pr_number is not None:
        note = f"Flow {slug} completed (PR #{ctx.pr_number}, {'ready' if ready else 'not-ready'})."
    else:
        note = f"Flow {slug} completed with no PR."
    _stamp_note(ctx, note)
    kw: dict[str, Any] = {"posted_ready_to_merge": posted_ready, "readiness_ready": ready, "errors": ctx.errors}
    return LifecycleAction(slug, "completed", ctx.pr_number, ctx.issue, **kw)


def _handle_halted(ctx: _FlowCtx, slug: str, state: Mapping[str, Any]) -> LifecycleAction:
    reverted = False
    posted_hold = False
    cause = _halt_cause(state)
    if ctx.pr_number is not None:
        view = _fetch_pr_view(ctx)
        if view is not None and str(view.get("state") or "").upper() == "OPEN":
            if not bool(view.get("isDraft")):
                undo_rc, undo_out, undo_err = ctx.runner(
                    ["gh", "pr", "ready", "--undo", str(ctx.pr_number), "--repo", ctx.repo], ctx.root
                )
                reverted = undo_rc == 0
                if not reverted:
                    ctx.errors.append(f"gh pr ready --undo #{ctx.pr_number} failed: {(undo_err or undo_out).strip()}")
            uncleared_hold, superseded = _comment_flags(view.get("comments"))
            if not uncleared_hold and not superseded:
                body = (
                    "**On Hold (Holon Flow Halted)**\n\n"
                    f"This PR was reverted to draft because `holon flow` halted (exit {state.get('exit_code')}).\n\n"
                    f"- **Cause:** {cause}\n\n{ON_HOLD_MARKER_PREFIX}flow-halted -->"
                )
                posted_hold = _post_pr_comment(ctx, body)
    note = (
        f"Flow {slug} halted (PR #{ctx.pr_number} on hold): {cause}"
        if ctx.pr_number
        else f"Flow {slug} halted: {cause}"
    )
    _stamp_note(ctx, note)
    kw: dict[str, Any] = {"reverted_to_draft": reverted, "posted_on_hold": posted_hold, "errors": ctx.errors}
    return LifecycleAction(slug, "halted", ctx.pr_number, ctx.issue, **kw)


def _handle_waiting(ctx: _FlowCtx, slug: str) -> LifecycleAction:
    pr = f" (PR #{ctx.pr_number})" if ctx.pr_number is not None else ""
    _stamp_note(ctx, f"Flow {slug} finished{pr} and {independent_check.WAITS}.")
    return LifecycleAction(slug, independent_check.STATUS, ctx.pr_number, ctx.issue, errors=ctx.errors)


def _settle_exit(
    environment: Environment, ctx: _FlowCtx, slug: str, outcome: str, state: Mapping[str, Any]
) -> tuple[LifecycleAction, str | None]:
    if outcome == independent_check.STATUS:
        return _handle_waiting(ctx, slug), None
    if outcome != "completed":
        action = _handle_halted(ctx, slug, state)
        blocked = partial(flow_card.mark_blocked, reason=_halt_cause(state))
        return action, _update_card(environment, ctx.issue, blocked)
    action = _handle_completed(ctx, slug)
    if ctx.pr_number is None:
        return action, None
    return action, _update_card(environment, ctx.issue, flow_card.mark_in_review)


def process_exited_flows(environment: Environment) -> list[LifecycleAction]:
    state_dir = environment.root / ".subagent"
    if not state_dir.is_dir():
        return []
    runner = environment.run_command or harness_shell.run_cmd
    actions: list[LifecycleAction] = []
    for path in sorted(state_dir.glob("flow_*_state.json")):
        state = _read_state(path)
        if state is None:
            continue
        outcome = _exit_outcome(state)
        already = (
            state.get("lifecycle_handled_at") is not None
            and state.get("lifecycle_pid") == state.get("pid")
            and state.get("lifecycle_outcome") == outcome
        )
        if outcome is None or already:
            continue
        slug = str(state.get("slug") or path.name.removeprefix("flow_").removesuffix("_state.json"))
        issue = _resolve_issue(state)
        ctx = _FlowCtx(environment.root, _resolve_repo(state), runner, _resolve_pr_number(state), issue)
        action, card_error = _settle_exit(environment, ctx, slug, outcome, state)
        if card_error:
            action.errors.append(card_error)
        updated = dict(state)
        updated["lifecycle_handled_at"] = stamp(environment.now())
        updated["lifecycle_pid"] = state.get("pid")
        updated["lifecycle_outcome"] = outcome
        _write_state(path, updated)
        actions.append(action)
    return actions
