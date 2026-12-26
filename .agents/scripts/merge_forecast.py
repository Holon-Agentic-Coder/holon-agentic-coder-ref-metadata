#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import harness_bootstrap
from combined_check_ci import github_repo_from_remote
from flow_registry import list_live_claims
from harness_shell import Runner, gh, git_checked, git_stdout, utc_stamp
from merge_forecast_git import ScratchRepo
from merge_forecast_order import conflict_free_first

BASE_BRANCH = "main"
PR_FIELDS = "number,title,isDraft,headRefName,baseRefName"
PR_LIMIT = "200"


@dataclass(frozen=True)
class PullRequest:
    number: int
    title: str
    branch: str
    draft: bool

    @property
    def label(self) -> str:
        return f"PR #{self.number}{' (draft)' if self.draft else ''} {self.title}"


@dataclass(frozen=True)
class LiveFlow:
    slug: str
    issue: str
    branch: str
    tip: str

    @property
    def label(self) -> str:
        return f"flow {self.slug}{f' ({self.issue})' if self.issue else ''}"


Conflicts = dict[str, list[str]]


@dataclass(frozen=True)
class OrderStep:
    pull_request: int
    conflicts: list[str]


@dataclass(frozen=True)
class Forecast:
    main: str
    pull_requests: dict[int, PullRequest]
    flows: dict[str, LiveFlow]
    with_main: Conflicts
    flows_broken_by: dict[int, Conflicts]
    pull_requests_broken_by: dict[int, Conflicts]
    order: list[OrderStep]
    not_checked: list[str]


def open_pull_requests(repo: str, runner: Runner = subprocess.run) -> list[PullRequest]:
    listed = json.loads(
        gh(
            *("pr", "list", "--repo", repo, "--state", "open", "--base", BASE_BRANCH),
            *("--limit", PR_LIMIT, "--json", PR_FIELDS),
            runner=runner,
        )
    )
    return [PullRequest(pr["number"], pr["title"], pr["headRefName"], bool(pr["isDraft"])) for pr in listed]


def _checkpoint_branch(worktree: Path, slug: str) -> str:
    try:
        saved = json.loads((worktree / ".holon" / "flow" / f"checkpoint-{slug}.json").read_text(encoding="utf-8"))
        return str(saved["context"].get("execution_branch") or "")
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ""


def live_flows(state_dir: Path, target: Path) -> tuple[list[LiveFlow], list[str]]:
    flows: list[LiveFlow] = []
    skipped: list[str] = []
    for claim in list_live_claims(state_dir):
        slug, worktree = str(claim.get("slug") or ""), Path(str(claim.get("worktree") or ""))
        if worktree.parent.resolve() != target.resolve():
            continue
        branch = _checkpoint_branch(worktree, slug)
        for ref in (f"refs/heads/{branch}" if branch else "HEAD", "HEAD"):
            tip = (git_stdout(worktree, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()
            if tip:
                flows.append(LiveFlow(slug, str(claim.get("issue") or ""), branch, tip))
                break
        else:
            skipped.append(f"flow {slug}: no commit could be read in {worktree}")
    return flows, skipped


def _broken_by_merge(scratch: ScratchRepo, merged: str, tips: Mapping[str, str], known: Conflicts) -> Conflicts:
    broken = {}
    for name, tip in tips.items():
        already = set(known.get(name, []))
        if files := [path for path in scratch.merge(merged, tip).conflicts if path not in already]:
            broken[name] = files
    return broken


def _merge_order(
    scratch: ScratchRepo, main: str, pulls: Mapping[int, PullRequest], heads: Mapping[str, str], forecast: Forecast
) -> list[OrderStep]:
    edges = {
        frozenset((number, int(other)))
        for number, broken in forecast.pull_requests_broken_by.items()
        for other in broken
    }
    flows_hit = {number: len(forecast.flows_broken_by.get(number, {})) for number in pulls}
    needs_work = {number for number in pulls if str(number) in forecast.with_main}
    steps = []
    ready = [number for number, pull in pulls.items() if not pull.draft]
    drafts = [number for number, pull in pulls.items() if pull.draft]
    ordered = [
        number for group in (ready, drafts) for number in conflict_free_first(group, edges, needs_work, flows_hit)
    ]
    for number in ordered:
        merged = scratch.merge(main, heads[str(number)])
        steps.append(OrderStep(number, merged.conflicts))
        main = scratch.commit_merge(merged.tree, main, heads[str(number)])
    return steps


def build_forecast(
    scratch: ScratchRepo, main: str, pulls: Sequence[PullRequest], flows: Sequence[LiveFlow], skipped: Sequence[str]
) -> Forecast:
    heads = {str(pull.number): scratch.pull_request_head(pull.number) for pull in pulls}
    tips = {flow.slug: flow.tip for flow in flows}
    with_main: Conflicts = {}
    merged_with_main: dict[int, str] = {}
    for name, tip in {**heads, **tips}.items():
        merged = scratch.merge(main, tip)
        if merged.conflicts:
            with_main[name] = merged.conflicts
        if name in heads:
            merged_with_main[int(name)] = scratch.commit_merge(merged.tree, main, tip)
    forecast = Forecast(
        main,
        {pull.number: pull for pull in pulls},
        {flow.slug: flow for flow in flows},
        with_main,
        {},
        {},
        [],
        list(skipped),
    )
    for pull in pulls:
        merged_main = merged_with_main[pull.number]
        others = {name: head for name, head in heads.items() if name != str(pull.number)}
        foreign = {flow.slug: flow.tip for flow in flows if flow.branch != pull.branch}
        if broken := _broken_by_merge(scratch, merged_main, foreign, with_main):
            forecast.flows_broken_by[pull.number] = broken
        if broken := _broken_by_merge(scratch, merged_main, others, with_main):
            forecast.pull_requests_broken_by[pull.number] = broken
    forecast.order.extend(_merge_order(scratch, main, forecast.pull_requests, heads, forecast))
    return forecast


def as_json(repo: str, forecast: Forecast) -> dict[str, object]:
    return {
        "repository": repo,
        "main": forecast.main,
        "checked_at": utc_stamp(),
        "pull_requests": {
            str(pull.number): {"title": pull.title, "branch": pull.branch, "draft": pull.draft}
            for pull in forecast.pull_requests.values()
        },
        "flows": {
            flow.slug: {"issue": flow.issue, "branch": flow.branch, "tip": flow.tip} for flow in forecast.flows.values()
        },
        "conflicts_with_main": forecast.with_main,
        "merge_breaks_flows": {str(number): broken for number, broken in forecast.flows_broken_by.items()},
        "merge_breaks_pull_requests": {
            str(number): broken for number, broken in forecast.pull_requests_broken_by.items()
        },
        "merge_order": [{"pull_request": step.pull_request, "conflicts": step.conflicts} for step in forecast.order],
        "not_checked": forecast.not_checked,
    }


def _label(forecast: Forecast, name: str) -> str:
    return forecast.pull_requests[int(name)].label if name.isdecimal() else forecast.flows[name].label


def render(repo: str, forecast: Forecast) -> str:
    lines = [f"MERGE FORECAST {repo}, main {forecast.main[:9]}", "", "CONFLICTS WITH MAIN NOW:"]
    lines += [f"- {_label(forecast, name)}: {', '.join(files)}" for name, files in forecast.with_main.items()] or [
        "- none"
    ]
    lines += ["", "A MERGE OF THIS PR PUTS INTO CONFLICT:"]
    broken_lines = []
    for number, pull in forecast.pull_requests.items():
        broken = {
            **forecast.flows_broken_by.get(number, {}),
            **forecast.pull_requests_broken_by.get(number, {}),
        }
        if broken:
            broken_lines.append(f"- {pull.label}")
            broken_lines += [f"  - {_label(forecast, name)}: {', '.join(files)}" for name, files in broken.items()]
    lines += broken_lines or ["- none"]
    lines += ["", "MERGE ORDER WITH THE FEWEST CONFLICTS (drafts last):"]
    lines += [
        f"{place}. {forecast.pull_requests[step.pull_request].label}: "
        + (f"resolve first: {', '.join(step.conflicts)}" if step.conflicts else "clean")
        for place, step in enumerate(forecast.order, start=1)
    ] or ["- no open pull request"]
    if forecast.not_checked:
        lines += ["", "NOT CHECKED:", *(f"- {item}" for item in forecast.not_checked)]
    return "\n".join(lines)


def forecast_target(repo: str, target: Path, state_dir: Path, runner: Runner = subprocess.run) -> Forecast:
    pulls = open_pull_requests(repo, runner)
    flows, skipped = live_flows(state_dir, target)
    source = target / BASE_BRANCH
    origin = git_checked(source, "remote", "get-url", "origin").stdout.strip()
    with tempfile.TemporaryDirectory(prefix="merge-forecast-") as scratch_dir:
        scratch = ScratchRepo.create(Path(scratch_dir), source)
        main = scratch.fetch(origin, BASE_BRANCH, [pull.number for pull in pulls])
        return build_forecast(scratch, main, pulls, flows, skipped)


def main(argv: Sequence[str] | None = None, runner: Runner = subprocess.run) -> int:
    parser = argparse.ArgumentParser(description="Forecast merge conflicts of open PRs and live flows; read-only.")
    parser.add_argument("--target", type=Path, default=Path("apps/holon-agentic-coder"), help="apps/<repo> directory.")
    parser.add_argument("--repo", help="owner/name; defaults to the origin of the target's main worktree.")
    parser.add_argument("--harness-root", type=Path, default=harness_bootstrap.ROOT)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    target = args.harness_root / args.target
    repo = args.repo or github_repo_from_remote(target / BASE_BRANCH)
    if repo is None:
        print(f"merge_forecast: no GitHub origin in {target / BASE_BRANCH}; pass --repo", file=sys.stderr)
        return 2
    try:
        forecast = forecast_target(repo, target, args.harness_root / ".subagent", runner)
    except (RuntimeError, OSError, ValueError) as error:
        print(f"merge_forecast: {error}", file=sys.stderr)
        return 2
    print(json.dumps(as_json(repo, forecast), indent=2) if args.json else render(repo, forecast))
    return 0


if __name__ == "__main__":
    sys.exit(main())
