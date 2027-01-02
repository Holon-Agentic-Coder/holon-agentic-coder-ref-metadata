#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SUBAGENTS_DOC = ROOT / ".agents" / "subagents.md"
WRAPPER = ROOT / ".agents" / "skills" / "holon_flow" / "scripts" / "run_holon_flow.py"
WRAPPER_COMMAND = "uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py"
PREAMBLE_HEADING = "## Standing git-safety preamble"
DEFAULT_REPO = "Holon-Agentic-Coder/holon-agentic-coder"
PR_FIELDS = "number,url,title,headRefName,state,mergedAt,isDraft,autoMergeRequest"
FLOW_HEAD = re.compile(r"^I-\d+-(?P<slug>[^/]+)/")
REFUSAL_CALL = re.compile(r"(?<![\w.])(?P<name>\w+_refusal)\(")
LOCAL_DEF = re.compile(r"^def (\w+)\(", re.MULTILINE)
PR_KINDS = ("post-merge", "resume", "review")
KINDS = (*PR_KINDS, "launch", "audit")
CAPACITY_RULE = (
    "Runner capacity never blocks: a main CI job that is queued, or that failed with 'not acquired by Runner' or was "
    "cancelled with no steps run, is capacity, not a test failure (ledger CF-0176, CF-0179)."
)
AWAIT_RULE = (
    "Start the wrapper as an awaited shell command with a 30 s timeout so it moves to a background task; never as an "
    "unawaited promise or in a script that may throw after launch (ledger CF-0177, CF-0181)."
)
AUDIT_RULE = (
    "This is a self-improvement audit: follow .agents/self-improvement-audit.md and log one issue per suggestion."
)
AUDIT_PR_RULE = (
    "If this audit opens a harness pull request, open it ready for review (isDraft: false) after local checks "
    "or wait for CI to pass and run gh pr ready before reporting done; never finish with a draft PR."
)
PR_TITLE_RULE = (
    "Before running gh pr ready (and during any independent acceptance check), verify the PR title is "
    "intention-revealing (not a slot slug like 'feat(agy): 4 c2356' or a bare card number)."
)
WRAPPER_CHECKS = {
    "forbidden_flag_refusal": "--skip-review is always refused; --skip-preflight and --allow-overlap need the "
    "maintainer's recorded authorisation",
    "foreground_run_refusal": "refuses a foreground TTY flow run unless --foreground or --detach is passed "
    "(preserving non-TTY/background launches and --dry-run)",
    "target_mismatch_refusal": "the intent scope belongs to the --target-worktree repository",
    "budget_change_refusal": "an intent touching the module budget file carries the maintainer's instruction",
    "coverage_refusal": "every issue acceptance item is covered, mapped or excluded in todo/intent-coverage-<issue>"
    "[-<slug>].json (new launches with --issue)",
    "full_suite_constraint_refusal": "a new intent's constraints carry the sentence that no step runs the complete "
    "unit test task (a resume only warns)",
    "full_suite_refusal": "the coverage file records a passing full-suite run on the base (new launches with "
    "--issue and HOLON_LAUNCH_FULL_SUITE=1; skipped by default since meta#374)",
    "maintainer_only_acceptance_refusal": "no unchecked acceptance item names module_budgets.json without a "
    "recorded maintainer instruction (new launches with --issue)",
    "assumption_schema_refusal": "every declared assumption has validation and risk entries matching the schema "
    "(new launches)",
    "compatibility_refusal": "new tools, gates, workflows, pins, tasks or steps state a compatibility plan and "
    "retirement condition and never remove the old one in the same slice (new launches)",
    "plan_branch_pick_refusal": "--from-stage plan prints the newest complete plan branch and requires "
    "--confirm-adopt-plan or --retire-plan",
    "intent_branch_scope_refusal": "--from-stage plan refuses when the intent JSON scope differs from the I-branch "
    "intents row scope",
    "prettier_check_refusal": "checks the flow's own plans/ and executions/ files with the target's pinned Prettier "
    "after Stage 2 and Stage 3",
    "launch_admission_refusal": "refuses when every slot holds a live flow (CF-0187) or the same "
    "intent is already live",
    "registry_admission_refusal": "refuses when every slot holds a live non-waiting engine or an exclusive timing "
    "flow holds the workspace-wide "
    ".subagent/flows registry",
    "active_runner_refusal": "refuses before preflight or log write when the slug already has a live runner claim or "
    "engine lock",
    "quota_probe_refusal": "honours any active quota marker under ~/.holon/ without probing, else runs a one-turn "
    "runner probe and refuses when quota is exhausted",
    "non_default_runner_refusal": "refuses non-antigravity-agent runners while the default runner and top-tier coding "
    "model pass run_preflight_probe unless HOLON_MAINTAINER_AUTH authorises the override",
    "launch_refusal": "the intent scope shares no file with an open pull request, local flow or parked checkpoint "
    "(new launches and pre-review resumes)",
    "reserved_path_refusal": "neither the intent scope nor an explicitly passed patch touches a maintainer-reserved "
    "path in .agents/reserved_paths.json (new launches, even with --allow-overlap)",
    "stale_runner_image_refusal": "the runner image is rebuilt when it is older than the installed engine; "
    "refuses instead while another flow lives",
    "base_ci_refusal": "on repair launches and resumes entering at review or calibrate only, waits for the base branch "
    "CI to be green, then refuses a base still red after HOLON_BASE_CI_RED_WAIT_SECONDS or still pending after "
    "HOLON_BASE_CI_PENDING_SECONDS (the engine gates Stage 3)",
    "unproven_repair_refusal": "refuses an intent that declares repairs_base without --repairs-base or a checkpoint "
    "that already carries the mark",
    "catch_up_refusal": "on resume, fast-forwards a flow branch that is only behind origin, and refuses one that moved "
    "on both sides, one that is behind with uncommitted changes or a file the fast-forward would overwrite, and a "
    "worktree with a detached head or a branch of another flow",
    "resume_preflight_refusal": "on resume, refuses a recorded branch missing on origin, refuses a plan behind "
    "origin/main before Stage 3 only when main changed one of its files or cannot be fetched, and checks "
    "ruff and Prettier on branch-changed files outside scope and touch set",
    "dropped_fields_refusal": "with --amend-intent, refuses before any wait an intent that leaves out a field the "
    "checkpoint records, naming it",
    "narrowing_amendment_refusal": "with --amend-intent, refuses before any wait an amendment that changes a "
    "replanning field and also narrows the scope, as the engine would",
    "slug_length_refusal": "refuses new intents whose slug exceeds 32 characters (CF-0104)",
    "harness_reference_refusal": "refuses new intents whose fields mention harness issue references or harness paths "
    "(todo/, .agents/)",
    "budget_headroom_refusal": "checks scoped .py files against module_budgets.json (40L source / 120L test headroom) "
    "when no (new) sibling module is declared",
    "unverified_ratchet_refusal": "refuses intents naming numeric ratchet thresholds without a verified origin/main "
    "post-expansion baseline",
}

View = Callable[[str, str], dict]


class BriefRefused(RuntimeError):
    pass


class GhFailure(RuntimeError):
    pass


def clock_read() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def standing_preamble(doc: Path = SUBAGENTS_DOC) -> str:
    text = doc.read_text(encoding="utf-8")
    if PREAMBLE_HEADING not in text:
        raise BriefRefused(f"{doc} has no '{PREAMBLE_HEADING}' section; no brief is built without it")
    section = text.split(PREAMBLE_HEADING, 1)[1]
    body = re.split(r"^(?:---|## )", section, maxsplit=1, flags=re.MULTILINE)[0].strip()
    if not body:
        raise BriefRefused(f"{doc} has an empty '{PREAMBLE_HEADING}' section")
    return body


def wrapper_checks(source: str) -> list[str]:
    local = set(LOCAL_DEF.findall(source))
    found = [match.group("name") for match in REFUSAL_CALL.finditer(source)]
    return list(dict.fromkeys(name for name in found if name not in local))


def wrapper_check_lines(source: str) -> list[str]:
    return [f"- {name}: {WRAPPER_CHECKS.get(name, 'check named by the wrapper')}" for name in wrapper_checks(source)]


def gh_pr_view(repo: str, number: str) -> dict:
    try:
        done = subprocess.run(
            ["gh", "pr", "view", number, "--repo", repo, "--json", PR_FIELDS],
            capture_output=True,
            text=True,
            check=False,
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise GhFailure(f"gh pr view {number}: {error}") from error
    if done.returncode != 0:
        raise GhFailure(f"gh pr view {number} --repo {repo} exited {done.returncode}: {done.stderr.strip()}")
    try:
        return json.loads(done.stdout)
    except ValueError as error:
        raise GhFailure(f"gh pr view {number} returned unreadable JSON: {error}") from error


def flow_slug(head: str) -> str | None:
    match = FLOW_HEAD.match(head)
    return match.group("slug") if match else None


def flow_worktree(repo: str, slug: str | None) -> str:
    return f"apps/{repo.split('/')[-1]}/flow-{slug}" if slug else "none (not a flow branch)"


def pr_state_refusal(kind: str, pr: dict) -> str | None:
    state = pr.get("state")
    number = pr.get("number")
    if kind == "post-merge" and state != "MERGED":
        return f"PR #{number} is {state}, not MERGED; a post-merge brief needs a merged pull request"
    if kind in ("resume", "review") and state != "OPEN":
        return f"PR #{number} is {state}; a {kind} brief needs an open pull request (write a post-merge brief instead)"
    if kind == "resume" and pr.get("autoMergeRequest"):
        return f"PR #{number} is queued to merge; never resume a queued pull request"
    return None


def pr_lines(repo: str, pr: dict) -> list[str]:
    head = str(pr.get("headRefName") or "")
    slug = flow_slug(head)
    return [
        f"Pull request: #{pr.get('number')} {pr.get('title', '')} ({pr.get('url', '')})",
        f"State (read live): {pr.get('state')}{', draft' if pr.get('isDraft') else ''}"
        f"{', merged at ' + str(pr['mergedAt']) if pr.get('mergedAt') else ''}",
        f"Head branch: {head}",
        f"Flow slug: {slug or 'none'}",
        f"Flow worktree: {flow_worktree(repo, slug)}",
    ]


def kind_lines(kind: str, args: argparse.Namespace, source: str) -> list[str]:
    if kind == "post-merge":
        return ["Run the post-pr-merge skill for this pull request."]
    if kind == "review":
        return ["Run the pr-review-loop skill on this pull request.", PR_TITLE_RULE]
    if kind == "audit":
        return [AUDIT_RULE, AUDIT_PR_RULE, PR_TITLE_RULE]
    lines = []
    if kind == "launch":
        lines += [
            "Launch command:",
            f"  {WRAPPER_COMMAND} {args.intent} --issue {args.issue} --target-worktree apps/"
            f"{args.repo.split('/')[-1]}/main --agent {args.agent} --model {args.model}",
        ]
    else:
        lines += ["Resume with the wrapper's --checkpoint from the flow worktree; never a fresh launch.", PR_TITLE_RULE]
    lines += [
        AWAIT_RULE,
        "The wrapper runs these checks itself and resolves the base commit at launch; do not check them by hand, do "
        "not stop on them, and report the wrapper's own refusal line if it refuses:",
        *wrapper_check_lines(source),
        CAPACITY_RULE,
        "No other precondition applies.",
    ]
    return lines


def build_brief(
    args: argparse.Namespace,
    view: View = gh_pr_view,
    preamble_doc: Path = SUBAGENTS_DOC,
    wrapper: Path = WRAPPER,
) -> str:
    preamble = standing_preamble(preamble_doc)
    header = [f"Brief: {args.kind}" + (f" for issue {args.issue}" if args.issue else ""), f"Built at: {clock_read()}"]
    if args.kind in PR_KINDS:
        pr = view(args.repo, str(args.pr))
        refusal = pr_state_refusal(args.kind, pr)
        if refusal:
            raise BriefRefused(refusal)
        header += pr_lines(args.repo, pr)
    source = wrapper.read_text(encoding="utf-8")
    return "\n".join([*header, "", *kind_lines(args.kind, args, source), "", preamble]) + "\n"


def parser() -> argparse.ArgumentParser:
    built = argparse.ArgumentParser(
        description="Build a subagent brief from live state: PR state, slug and worktree from gh, the standing "
        "preamble from .agents/subagents.md, wrapper checks from run_holon_flow.py and a clock-read time."
    )
    built.add_argument("kind", choices=KINDS)
    built.add_argument("--pr", type=int, help="Pull request number (post-merge, resume, review).")
    built.add_argument("--repo", default=DEFAULT_REPO, help=f"owner/name (default {DEFAULT_REPO}).")
    built.add_argument("--issue", help="Issue reference <repo>#<number> (required for launch).")
    built.add_argument("--intent", help="Intent JSON path (launch).")
    built.add_argument("--agent", default="claude-agent", help="Runner for the launch command.")
    built.add_argument("--model", help="Model for the launch command (launch).")
    return built


def main(argv: list[str] | None = None, view: View = gh_pr_view) -> int:
    built = parser()
    args = built.parse_args(argv)
    if args.kind in PR_KINDS and args.pr is None:
        built.error(f"{args.kind} needs --pr")
    if args.kind == "launch" and not (args.issue and args.intent and args.model):
        built.error("launch needs --issue, --intent and --model")
    try:
        sys.stdout.write(build_brief(args, view))
    except BriefRefused as error:
        print(f"make_brief: refused: {error}", file=sys.stderr)
        return 1
    except GhFailure as error:
        print(f"make_brief: {error}; failing closed", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
