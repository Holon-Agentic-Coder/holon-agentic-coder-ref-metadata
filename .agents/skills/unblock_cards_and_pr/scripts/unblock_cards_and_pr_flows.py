from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

import flow_state
import independent_check
from flow_progress_intents import scan_intents
from flow_progress_live import match_live_flows
from flow_progress_models import LiveFlowTree, WorktreeFlow
from flow_progress_processes import scan_processes
from flow_progress_stages import _derive_stage
from flow_progress_worktrees import discover_repos, scan_worktrees
from unblock_cards_and_pr_wrappers import (
    Wrapper,
    attempt_text,
    current_step,
    read_log,
    read_wrappers,
    stepped_down_model,
)

LOG_TAIL_BYTES = 200_000
HALT_LINE_CHARS = 300
HALT_LINE_RE = re.compile(r"❌|\bhalt|\bparked\b|\brefus|\bquota\b|\bfailed\b|\berror\b", re.IGNORECASE)
NOISE_LINE_RE = re.compile(
    r"step (?:start|end)|holon flow |To resume this flow|Reusing flow worktree|exited with non-zero code"
)
PATH_RE = re.compile(r"\S*/\S*")
INTENT_ISSUE_RE = re.compile(r"intent-(\d+)-")


@dataclass(frozen=True)
class Flow:
    slug: str
    live: bool
    stage: str
    agent: str
    model: str
    status: str
    halt_line: str
    log_path: str
    intent_issue: int | None
    limit: str = ""


@dataclass(frozen=True)
class Host:
    states: Sequence[Mapping[str, Any]]
    worktrees: Sequence[WorktreeFlow]
    live_trees: Mapping[str, LiveFlowTree]
    repository_of: Mapping[str, str]
    alive: Callable[[int], bool]
    wrappers: Sequence[Wrapper] = ()
    state_dir: str = ""


def process_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def read_states(state_dir: Path) -> list[dict[str, Any]]:
    states = []
    for path in sorted(state_dir.glob("flow_*_state.json")):
        try:
            state = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            continue
        if isinstance(state, dict):
            states.append(state)
    return states


def read_host(repo_root: Path) -> Host:
    repos = discover_repos(repo_root)
    worktrees = scan_worktrees(repos)
    processes = scan_processes()
    live_trees = match_live_flows(processes, worktrees, scan_intents(repo_root / "todo"))
    repository_of = {repo.name: repo.github_repo.rsplit("/", 1)[-1] for repo in repos if repo.github_repo}
    state_dir = repo_root / ".subagent"
    return Host(
        read_states(state_dir),
        worktrees,
        live_trees,
        repository_of,
        process_alive,
        read_wrappers(processes, repo_root),
        str(state_dir),
    )


def last_halt_line(log_path: str) -> str:
    if not log_path:
        return ""
    try:
        with open(log_path, "rb") as stream:
            stream.seek(max(0, os.fstat(stream.fileno()).st_size - LOG_TAIL_BYTES))
            text = stream.read().decode("utf-8", errors="replace")
    except FileNotFoundError:
        return ""
    for line in reversed(text.splitlines()):
        # why: a flow slug inside a path may itself hold a halt word
        if HALT_LINE_RE.search(PATH_RE.sub("", line)) and not NOISE_LINE_RE.search(line):
            return " ".join(line.split())[:HALT_LINE_CHARS]
    return ""


def _halt_line(state: Mapping[str, Any], log_path: str) -> str:
    if state.get("status") == independent_check.STATUS:
        return f"none: the flow finished and {independent_check.WAITS}"
    return last_halt_line(log_path)


def _worktree_of(host: Host, repository: str, head: str) -> WorktreeFlow | None:
    return next(
        (
            worktree
            for worktree in host.worktrees
            if host.repository_of.get(worktree.repo_name) == repository
            and (worktree.execution_branch == head or flow_state.branch_matches_flow_slug(head, worktree.slug))
        ),
        None,
    )


def _state_of(host: Host, url: str, head: str) -> Mapping[str, Any]:
    found = [state for state in host.states if state.get("pr_url") == url] or [
        state for state in host.states if flow_state.branch_matches_flow_slug(head, str(state.get("slug") or ""))
    ]
    return max(found, key=lambda state: str(state.get("start_time") or ""), default={})


def _wrapper_is_live(host: Host, state: Mapping[str, Any]) -> bool:
    pid = str(state.get("pid") or "")
    return state.get("status") == "running" and pid.isdigit() and host.alive(int(pid))


def _stage(worktree: WorktreeFlow | None, tree: LiveFlowTree | None, state: Mapping[str, Any]) -> str:
    if tree is not None and tree.docker_role:
        return _derive_stage(worktree, tree, True)
    recorded = state.get("current_stage") or state.get("stage_reached")
    return str(recorded or (worktree.current_stage if worktree else "") or "not recorded")


def _live_tree(host: Host, worktree: WorktreeFlow | None, state: Mapping[str, Any], slug: str) -> LiveFlowTree | None:
    path = str(worktree.path) if worktree else str(state.get("worktree") or "")
    return host.live_trees.get(path) or host.live_trees.get(f"slug:{slug}")


def _runner_field(name: str, tree: LiveFlowTree | None, state: Mapping[str, Any], worktree: WorktreeFlow | None) -> str:
    sources = (getattr(tree, name, None), state.get(name), getattr(worktree, name, None))
    return str(next((value for value in sources if value), ""))


def _intent_issue(state: Mapping[str, Any]) -> int | None:
    found = INTENT_ISSUE_RE.search(str(state.get("intent_path") or ""))
    return int(found.group(1)) if found else None


def _wrapper_of(host: Host, slug: str, head: str) -> Wrapper | None:
    found = [
        wrapper
        for wrapper in host.wrappers
        if wrapper.slug and (wrapper.slug == slug or flow_state.branch_matches_flow_slug(head, wrapper.slug))
    ]
    return max(found, key=lambda wrapper: wrapper.started, default=None)


def _state_is_of(state: Mapping[str, Any], wrapper: Wrapper) -> bool:
    return str(state.get("pid") or "") == str(wrapper.pid) and state.get("status") == "running"


def wrapper_flow(wrapper: Wrapper, state: Mapping[str, Any]) -> Flow:
    log_path = str(state.get("log_path") or wrapper.log_path)
    attempt = attempt_text(read_log(log_path), wrapper.started)
    current = state if _state_is_of(state, wrapper) else {}
    step = current.get("current_stage") or current_step(attempt)
    return Flow(
        slug=wrapper.slug,
        live=True,
        stage=str(step),
        agent=str(current.get("agent") or wrapper.agent),
        model=stepped_down_model(attempt) or str(current.get("model") or wrapper.model),
        status="running",
        halt_line="",
        log_path=log_path,
        intent_issue=_intent_issue(state),
    )


def card_flow(host: Host, issue: str) -> Flow | None:
    found = [wrapper for wrapper in host.wrappers if wrapper.issue == issue]
    if not found:
        return None
    wrapper = max(found, key=lambda candidate: candidate.started)
    state = next((state for state in host.states if state.get("slug") == wrapper.slug), {})
    return wrapper_flow(wrapper, state)


def flow_of(host: Host, repository: str, url: str, head: str) -> Flow | None:
    worktree = _worktree_of(host, repository, head)
    state = _state_of(host, url, head)
    slug = str(state.get("slug") or (worktree.slug if worktree else ""))
    wrapper = _wrapper_of(host, slug, head)
    tree = _live_tree(host, worktree, state, slug)
    if wrapper is not None:
        flow = wrapper_flow(wrapper, state)
        if tree is not None and tree.docker_role and _state_is_of(state, wrapper):
            return replace(flow, stage=_derive_stage(worktree, tree, True))
        return flow
    if worktree is None and not state:
        return None
    live = tree is not None or _wrapper_is_live(host, state)
    log_path = str(state.get("log_path") or "")
    stepped = stepped_down_model(attempt_text(read_log(log_path)))
    return Flow(
        slug=slug,
        live=live,
        stage=_stage(worktree, tree, state),
        agent=_runner_field("agent", tree, state, worktree),
        model=stepped or _runner_field("model", tree, state, worktree),
        status=str(state.get("status") or "not recorded"),
        halt_line="" if live else _halt_line(state, log_path),
        log_path=log_path,
        intent_issue=_intent_issue(state),
    )
