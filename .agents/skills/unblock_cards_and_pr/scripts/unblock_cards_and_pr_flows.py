from __future__ import annotations

import json
import os
import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import flow_state
from flow_progress_intents import scan_intents
from flow_progress_live import match_live_flows
from flow_progress_models import LiveFlowTree, WorktreeFlow
from flow_progress_processes import scan_processes
from flow_progress_stages import _derive_stage
from flow_progress_worktrees import discover_repos, scan_worktrees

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


@dataclass(frozen=True)
class Host:
    states: Sequence[Mapping[str, Any]]
    worktrees: Sequence[WorktreeFlow]
    live_trees: Mapping[str, LiveFlowTree]
    repository_of: Mapping[str, str]
    alive: Callable[[int], bool]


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
    live_trees = match_live_flows(scan_processes(), worktrees, scan_intents(repo_root / "todo"))
    repository_of = {repo.name: repo.github_repo.rsplit("/", 1)[-1] for repo in repos if repo.github_repo}
    return Host(read_states(repo_root / ".subagent"), worktrees, live_trees, repository_of, process_alive)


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


def flow_of(host: Host, repository: str, url: str, head: str) -> Flow | None:
    worktree = _worktree_of(host, repository, head)
    state = _state_of(host, url, head)
    if worktree is None and not state:
        return None
    slug = str(state.get("slug") or (worktree.slug if worktree else ""))
    tree = _live_tree(host, worktree, state, slug)
    live = tree is not None or _wrapper_is_live(host, state)
    log_path = str(state.get("log_path") or "")
    return Flow(
        slug=slug,
        live=live,
        stage=_stage(worktree, tree, state),
        agent=_runner_field("agent", tree, state, worktree),
        model=_runner_field("model", tree, state, worktree),
        status=str(state.get("status") or "not recorded"),
        halt_line="" if live else last_halt_line(log_path),
        log_path=log_path,
        intent_issue=_intent_issue(state),
    )
