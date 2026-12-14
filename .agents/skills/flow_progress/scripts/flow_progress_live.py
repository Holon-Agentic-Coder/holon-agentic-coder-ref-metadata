from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from flow_progress_models import INTENT_FILE_RE, IntentMapping, LiveFlowTree, ProcessInfo, WorktreeFlow
from flow_progress_processes import (
    _command_tokens,
    _extract_flag_value,
    _find_root_pid,
    _is_flow_process,
    _parse_docker_flow_info,
    detect_session_owner,
)
from flow_progress_project import normalize_issue_num
from flow_progress_timing import slug_aliases

AGENT_TOKENS = frozenset({"claude-agent", "antigravity-agent", "codex-agent"})


WAITER_SLUG_RE = re.compile(r"(?:flow-|intent-(?:\d+-)+)([a-z0-9-]+)")


@dataclass
class _LiveFlowFacts:
    wt_path: str | None = None
    slug: str | None = None
    issue_nums: list[str] = field(default_factory=list)
    agent: str | None = None
    model: str | None = None
    docker_role: str | None = None
    docker_resolve: bool = False
    docker_iteration: int | None = None
    has_docker: bool = False


def _absorb_intent_token(facts: _LiveFlowFacts, base: str, intent_by_name: dict[str, IntentMapping]) -> None:
    if base in intent_by_name:
        facts.slug = intent_by_name[base].slug
        facts.issue_nums.extend(intent_by_name[base].issue_nums)
        return
    im = INTENT_FILE_RE.match(base)
    if im:
        for raw in re.findall(r"\d+", im.group(1)):
            if (norm := normalize_issue_num(raw)) is not None:
                facts.issue_nums.append(norm)
        facts.slug = facts.slug or im.group(2)


def _absorb_flow_member(facts: _LiveFlowFacts, proc: ProcessInfo, intent_by_name: dict[str, IntentMapping]) -> None:
    tokens = _command_tokens(proc.command)
    raw_wt = _extract_flag_value(tokens, "--target-worktree")
    if raw_wt:
        facts.wt_path = os.path.realpath(raw_wt)
    facts.agent = _extract_flag_value(tokens, "--agent") or facts.agent
    facts.model = _extract_flag_value(tokens, "--model") or facts.model
    raw_issue = _extract_flag_value(tokens, "--issue")
    if raw_issue and (norm := normalize_issue_num(raw_issue.rsplit("#", 1)[-1])) is not None:
        facts.issue_nums.append(norm)
    for tok in tokens:
        _absorb_intent_token(facts, Path(tok).name, intent_by_name)


def _absorb_docker_member(facts: _LiveFlowFacts, proc: ProcessInfo, intent_by_name: dict[str, IntentMapping]) -> None:
    tokens = _command_tokens(proc.command)
    facts.has_docker = True
    d_wt, d_role, d_res, d_iter = _parse_docker_flow_info(tokens)
    facts.wt_path = facts.wt_path or d_wt
    facts.docker_role = d_role or facts.docker_role
    facts.docker_resolve = facts.docker_resolve or d_res
    facts.docker_iteration = d_iter if d_iter is not None else facts.docker_iteration
    if not facts.agent:
        facts.agent = next((tok for tok in tokens if tok in AGENT_TOKENS), facts.agent)


def _absorb_waiter_member(facts: _LiveFlowFacts, proc: ProcessInfo, intent_by_name: dict[str, IntentMapping]) -> None:
    m_slug = WAITER_SLUG_RE.search(proc.command)
    if m_slug:
        facts.slug = facts.slug or m_slug.group(1)


MEMBER_ABSORBERS: dict[str, Callable[[_LiveFlowFacts, ProcessInfo, dict[str, IntentMapping]], None]] = {
    "flow": _absorb_flow_member,
    "docker": _absorb_docker_member,
    "waiter": _absorb_waiter_member,
}


def _link_worktree(
    facts: _LiveFlowFacts, wt_by_path: dict[str, WorktreeFlow], wt_by_slug: dict[str, WorktreeFlow]
) -> None:
    if facts.wt_path and facts.wt_path in wt_by_path:
        facts.slug = facts.slug or wt_by_path[facts.wt_path].slug
    elif not facts.wt_path and facts.slug:
        for alias in slug_aliases(facts.slug):
            if alias in wt_by_slug:
                facts.wt_path = str(wt_by_slug[alias].path)
                break


def _live_flow_kind(
    facts: _LiveFlowFacts, members: list[tuple[ProcessInfo, str]], wt_by_path: dict[str, WorktreeFlow]
) -> str:
    if facts.has_docker:
        return "running"
    if all(k == "waiter" for _, k in members):
        return "waiter"
    wt_obj = wt_by_path.get(facts.wt_path) if facts.wt_path else None
    return "polling" if wt_obj and wt_obj.admission.get("state") == "blocked" else "running"


def _record_live_tree(result: dict[str, LiveFlowTree], key: str, new_tree: LiveFlowTree) -> None:
    existing = result.get(key)
    if existing is None:
        result[key] = new_tree
        return
    existing.duplicate_trees += 1
    if new_tree.kind == "running" and existing.kind != "running":
        new_tree.duplicate_trees = existing.duplicate_trees
        result[key] = new_tree


def match_live_flows(
    processes: list[ProcessInfo],
    worktrees: list[WorktreeFlow],
    intents: list[IntentMapping],
) -> dict[str, LiveFlowTree]:
    by_pid = {p.pid: p for p in processes}
    wt_by_path = {str(w.path): w for w in worktrees}
    wt_by_slug = {w.slug: w for w in worktrees}
    for wt in worktrees:
        for alias in slug_aliases(wt.slug):
            wt_by_slug.setdefault(alias, wt)
    intent_by_name = {i.path.name: i for i in intents}

    flow_procs: dict[int, tuple[ProcessInfo, str]] = {}
    for proc in processes:
        kind = _is_flow_process(proc.command)
        if kind:
            flow_procs[proc.pid] = (proc, kind)

    flow_pids = set(flow_procs)
    trees_by_root: dict[int, list[tuple[ProcessInfo, str]]] = {}
    for pid, entry in flow_procs.items():
        trees_by_root.setdefault(_find_root_pid(pid, by_pid, flow_pids), []).append(entry)

    result: dict[str, LiveFlowTree] = {}
    for root_pid, members in trees_by_root.items():
        facts = _LiveFlowFacts()
        for proc, kind in sorted(members, key=lambda m: m[0].pid):
            MEMBER_ABSORBERS[kind](facts, proc, intent_by_name)
        _link_worktree(facts, wt_by_path, wt_by_slug)
        key = facts.wt_path or (f"slug:{facts.slug}" if facts.slug else f"pid:{root_pid}")
        new_tree = LiveFlowTree(
            root_pid=root_pid,
            etime=by_pid[root_pid].etime,
            kind=_live_flow_kind(facts, members, wt_by_path),
            session_owner=detect_session_owner(root_pid, by_pid),
            worktree_path=facts.wt_path,
            slug=facts.slug,
            issue_nums=sorted(set(facts.issue_nums)),
            agent=facts.agent,
            model=facts.model,
            docker_role=facts.docker_role,
            docker_resolve=facts.docker_resolve,
            docker_iteration=facts.docker_iteration,
            duplicate_trees=1,
        )
        _record_live_tree(result, key, new_tree)

    return result
