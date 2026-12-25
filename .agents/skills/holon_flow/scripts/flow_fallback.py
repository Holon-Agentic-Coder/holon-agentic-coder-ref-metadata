from __future__ import annotations

import json
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from harness_shell import run_captured

# why: AGENTS.md hard rule "Default Holon coding model" fallback when lowest_model.py exits 1 on codenamed models
ANTIGRAVITY_HARD_RULE_LADDER = (
    "gemini-4-neon",
    "gemini-4-carbon",
    "gemini-4-hydrogen",
)
# why: maintainer order of 2026-12-25: claude flows run on fable until it runs out, then on Opus 5.6
CLAUDE_HARD_RULE_LADDER = (
    "claude-fable-5-2",
    "claude-opus-5-6",
)
TIERS = ("top", "middle", "lowest")
EFFORT_SUFFIX = re.compile(r"-(?:minimal|low|medium|high|xhigh)$")
LOWEST_MODEL_SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "lowest_model.py"
PROBE_TIMEOUT_SECONDS = 90

ProbeRunner = Callable[[list[str]], subprocess.CompletedProcess[str]]
ProbeFn = Callable[[str, str], dict[str, Any] | None]


def is_antigravity_runner(agent: str) -> bool:
    lowered = agent.lower()
    return "antigravity" in lowered or "gemini" in lowered


def is_claude_runner(agent: str) -> bool:
    return "claude" in agent.lower()


def _claude_ladder(probed: list[str]) -> list[str]:
    lower_rungs = [model for model in probed if model not in CLAUDE_HARD_RULE_LADDER and "fable" not in model]
    return [*CLAUDE_HARD_RULE_LADDER, *lower_rungs]


def _default_probe_runner(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return run_captured(cmd, timeout=PROBE_TIMEOUT_SECONDS)


def probe_runner_tiers(
    runner: str,
    tier: str = "top",
    check_available: bool = False,
    run_probe: ProbeRunner | None = None,
) -> dict[str, Any] | None:
    cmd = [sys.executable, str(LOWEST_MODEL_SCRIPT), "--probe", "holon", "--runner", runner, "--tier", tier, "--ladder"]
    if check_available:
        cmd.append("--check-available")
    runner_fn = run_probe or _default_probe_runner
    try:
        done = runner_fn(cmd)
    except (OSError, subprocess.TimeoutExpired):
        return None
    if done.returncode != 0:
        return None
    try:
        data = json.loads(done.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) and data.get("model") else None


def _hard_rule_tier_model(tier: str) -> str:
    if tier == "middle":
        return ANTIGRAVITY_HARD_RULE_LADDER[1]
    if tier == "lowest":
        return ANTIGRAVITY_HARD_RULE_LADDER[-1]
    return ANTIGRAVITY_HARD_RULE_LADDER[0]


def resolve_tier_model(
    agent: str,
    tier: str = "top",
    probe: ProbeFn | None = None,
) -> str | None:
    probe_fn = probe or (lambda r, t: probe_runner_tiers(r, tier=t))
    result = probe_fn(agent, tier)
    if result and isinstance(result.get("model"), str) and result["model"]:
        return str(result["model"])
    if is_antigravity_runner(agent):
        return _hard_rule_tier_model(tier)
    return None


def resolve_model_arg(
    agent: str,
    model_or_tier: str | None,
    probe: ProbeFn | None = None,
) -> str | None:
    if model_or_tier is None:
        return resolve_tier_model(agent, "top", probe=probe)
    if model_or_tier in TIERS:
        return resolve_tier_model(agent, model_or_tier, probe=probe)
    return model_or_tier


def _extract_ladder(result: dict[str, Any] | None) -> list[str]:
    if not result:
        return []
    raw_ladder = result.get("ladder")
    if isinstance(raw_ladder, list):
        models = [m for m in raw_ladder if isinstance(m, str) and m]
        if models:
            return models
    tiers = result.get("tiers")
    if not isinstance(tiers, dict):
        return []
    models = [m for tier in TIERS for m in (tiers.get(tier) or []) if isinstance(m, str) and m]
    return list(dict.fromkeys(models))


def runner_ladder(agent: str, probe: ProbeFn | None = None) -> list[str]:
    probe_fn = probe or (lambda r, t: probe_runner_tiers(r, tier=t))
    models = _extract_ladder(probe_fn(agent, "top"))
    if is_claude_runner(agent):
        return _claude_ladder(models)
    if models:
        return models
    if is_antigravity_runner(agent):
        return list(ANTIGRAVITY_HARD_RULE_LADDER)
    return []


def resolve_next_model(
    agent: str,
    current_model: str,
    probe: ProbeFn | None = None,
    warn: Callable[[str], None] | None = None,
) -> tuple[str, str] | None:
    ladder = runner_ladder(agent, probe=probe)
    if not ladder:
        if warn is not None:
            warn(
                f"Could not resolve fallback ladder for {agent}; "
                "not switching runner without the maintainer's go-ahead."
            )
        return None
    base_model = EFFORT_SUFFIX.sub("", current_model)
    lookup = current_model if current_model in ladder else base_model
    if lookup in ladder:
        idx = ladder.index(lookup)
        if idx + 1 < len(ladder):
            return agent, ladder[idx + 1]
        if warn is not None:
            warn(f"{agent} ladder exhausted; not switching runner without the maintainer's go-ahead.")
        return None
    if len(ladder) > 1:
        return agent, ladder[1]
    return None
