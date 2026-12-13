#!/usr/bin/env python3
from __future__ import annotations

import re
import sys
from collections.abc import Sequence
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCRIPT_DIR = Path(__file__).resolve().parent
FLOW_SCRIPTS_DIR = SCRIPT_DIR.parent / "skills" / "holon_flow" / "scripts"
for _path in (SCRIPT_DIR, FLOW_SCRIPTS_DIR):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))

import flow_fallback  # noqa: E402
import slot_keeper_queue  # noqa: E402

HARD_RULE_PREFIX = "- **Default Holon coding model**:"
BACKTICK_RE = re.compile(r"`([^`]+)`")
EFFORT_SUFFIX_RE = re.compile(r"-(?:minimal|low|medium|high|xhigh)$")
RUNNER_DEFAULT_RE = re.compile(r'"--agent"\s*,\s*\n\s*type=str,\s*\n\s*default="([^"]+)"')


def parse_agents_coding_model_rule(agents_text: str) -> tuple[str | None, tuple[str, ...]]:
    lines = agents_text.splitlines()
    collected: list[str] = []
    in_rule = False
    for line in lines:
        if line.startswith(HARD_RULE_PREFIX):
            in_rule = True
            collected.append(line)
        elif in_rule and (line.startswith("  ") or not line.strip()):
            if not line.strip():
                break
            collected.append(line)
        elif in_rule:
            break
    if not collected:
        return None, ()
    tokens = BACKTICK_RE.findall(" ".join(collected))
    if not tokens:
        return None, ()
    return tokens[0], tuple(tokens[1:])


def check_launch_model(
    agent: str,
    model: str,
    *,
    expected_runner: str,
    ladder: Sequence[str],
    allow_other_runner: bool = False,
) -> str | None:
    if not allow_other_runner and agent != expected_runner:
        return f"launch agent {agent!r} is not default runner {expected_runner!r}"
    if agent == expected_runner:
        base = EFFORT_SUFFIX_RE.sub("", model)
        if model not in ladder and base not in ladder:
            return f"model {model!r} is not on the {expected_runner} ladder {list(ladder)}"
    return None


def tree_problems(root: Path = ROOT) -> list[str]:
    agents_path = root / "AGENTS.md"
    if not agents_path.is_file():
        return [f"AGENTS.md missing under {root}"]
    runner, ladder = parse_agents_coding_model_rule(agents_path.read_text(encoding="utf-8"))
    problems: list[str] = []
    if not runner or not ladder:
        return ["AGENTS.md: could not parse 'Default Holon coding model' runner and ladder"]
    if tuple(flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER) != ladder:
        problems.append(
            f"flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER {flow_fallback.ANTIGRAVITY_HARD_RULE_LADDER!r} "
            f"differs from AGENTS.md ladder {ladder!r}"
        )
    if runner != slot_keeper_queue.DEFAULT_AGENT:
        problems.append(f"slot_keeper_queue.DEFAULT_AGENT {slot_keeper_queue.DEFAULT_AGENT!r} != {runner!r}")
    if slot_keeper_queue.DEFAULT_TIER != "top":
        problems.append(f"slot_keeper_queue.DEFAULT_TIER {slot_keeper_queue.DEFAULT_TIER!r} != 'top'")
    wrapper = root / ".agents" / "skills" / "holon_flow" / "scripts" / "run_holon_flow.py"
    if wrapper.is_file():
        match = RUNNER_DEFAULT_RE.search(wrapper.read_text(encoding="utf-8"))
        if match and match.group(1) != runner:
            problems.append(f"run_holon_flow.py default --agent {match.group(1)!r} != {runner!r}")
    return problems


def main(argv: Sequence[str] | None = None) -> int:
    root = Path(argv[0]).resolve() if argv else ROOT
    problems = tree_problems(root)
    for problem in problems:
        print(problem, file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
