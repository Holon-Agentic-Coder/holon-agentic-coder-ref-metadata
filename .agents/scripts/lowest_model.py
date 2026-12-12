#!/usr/bin/env python3
import argparse
import json
import re
import subprocess
import sys
from typing import NamedTuple

from harness_shell import run_captured
from harness_shell import stdout_or_raise as run

CLI_DESCRIPTION = """\
Probe a harness for the models behind a tier (lowest, middle or top) right now.

The mapping from a tier to a model changes as each harness ships models, so nothing here names a model. The harness
is asked what it offers (``agy models``, ``holon models --json``, or a list the caller read from its own tool), and
each model is ranked by generic size markers in its name (``nano``, ``lite``, ``flash``, ``haiku``, ...) into
families. The lowest tier is the lowest family, the middle tier the next family up and the top tier the highest
family. Within a family models run newest version first, then by effort suffix (lowest effort first for the lowest
tier, highest first for the others), then in listing order. A model whose name carries no marker is unranked; while
any listed model is unranked no tier is resolved, because an opaque codename could sit anywhere on the ladder.

    lowest_model.py --probe antigravity --tier lowest
    lowest_model.py --probe holon --runner claude-agent --tier top --ladder --check-available
    lowest_model.py --candidates haiku,sonnet,opus --ladder      # Claude Code: the Agent tool's own model options

Prints JSON with the tier's first ``model``, every model of each tier in ``tiers``, the ``ladder`` (with --ladder:
every top model, then every middle model, then every lowest model), ``lowest``, ``ranked`` and ``unranked``.
--check-available asks each candidate (the tier's models, and with --ladder the rest of the ladder below them) for a
one-line reply and returns the first that answers, skipping any that reports a usage or spend limit. Exit 0 with a
model, 1 when the probe fails, no candidate answers or a tier cannot be resolved without guessing.
"""

# why: ranking name tokens, never full names or versions, keeps the probe valid as harnesses ship new models
FAMILY_RANKS = (
    ("nano", "tiny", "lite", "mini"),
    ("flash", "haiku", "small"),
    ("sonnet",),
    ("fable", "ultra", "opus", "pro", "large"),
)
EFFORT_RANKS = ("minimal", "low", "medium", "high", "xhigh")
TIERS = ("lowest", "middle", "top")
LADDER = ("top", "middle", "lowest")
VERSION_PARTS = 8
UNRANKED_ERROR = (
    "unranked models listed: no tier is resolved without guessing; the maintainer's ladder for this runner lives in"
    ' AGENTS.md, hard rule "Default Holon coding model"'
)
CHECK_TIMEOUT_SECONDS = 90
CHECK_PROMPT = "reply ok"
CHECK_COMMANDS = {
    "claude": lambda model: ["claude", "-p", "--model", model, CHECK_PROMPT],
    "agy": lambda model: ["agy", "--print", "--model", model, CHECK_PROMPT],
}
RUNNER_CLIS = {"claude-agent": "claude", "antigravity-agent": "agy"}
LIMIT_MARKERS = (
    "usage limit",
    "spend limit",
    "session limit",
    "rate limit",
    "limit reached",
    "reached your",
    "hit your",
    "insufficient_quota",
    "resource_exhausted",
)


class Placed(NamedTuple):
    family: int
    strength: int
    effort: int
    version: tuple[int, ...]
    position: int
    model: str


def tokens(name: str) -> list[str]:
    return [t for t in re.split(r"[^a-z0-9]+", name.lower()) if t]


def family_rank(name: str) -> int | None:
    parts = tokens(name)
    for rank, markers in enumerate(FAMILY_RANKS):
        if any(marker in parts for marker in markers):
            return rank
    return None


def strength_rank(name: str) -> int:
    parts = tokens(name)
    for markers in FAMILY_RANKS:
        for rank, marker in enumerate(markers):
            if marker in parts:
                return rank
    return 0


def effort_rank(name: str) -> int:
    parts = tokens(name)
    for rank, effort in enumerate(EFFORT_RANKS):
        if effort in parts:
            return rank
    return len(EFFORT_RANKS)


def version(name: str) -> tuple[int, ...]:
    return tuple(int(part) for part in tokens(name) if part.isdigit())


def newest_first(parts: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(-part for part in (parts + (0,) * VERSION_PARTS)[:VERSION_PARTS])


def family_order(members: list[Placed], tier: str) -> list[str]:
    effort_sign = 1 if tier == "lowest" else -1
    ordered = sorted(members, key=lambda p: (p.strength, newest_first(p.version), effort_sign * p.effort, p.position))
    return [placed.model for placed in ordered]


def resolve_tiers(placed: list[Placed]) -> dict[str, list[str]]:
    families = sorted({p.family for p in placed})
    if not families:
        return {tier: [] for tier in TIERS}
    chosen = {"lowest": families[0], "middle": families[min(1, len(families) - 1)], "top": families[-1]}
    return {tier: family_order([p for p in placed if p.family == family], tier) for tier, family in chosen.items()}


def ladder(tiers: dict[str, list[str]]) -> list[str]:
    return list(dict.fromkeys(model for tier in LADDER for model in tiers[tier]))


def rank(models: list[str]) -> dict:
    listed = list(dict.fromkeys(models))
    scored = [
        (family_rank(m), strength_rank(m), effort_rank(m), version(m), index, m) for index, m in enumerate(listed)
    ]
    placed = [Placed(f, s, e, v, i, m) for f, s, e, v, i, m in scored if f is not None]
    unranked = [m for f, _, _, _, _, m in scored if f is None]
    tiers = {tier: [] for tier in TIERS} if unranked else resolve_tiers(placed)
    ordered = sorted(placed, key=lambda p: (p.family, p.strength, newest_first(p.version), p.effort, p.position))
    return {
        "lowest": tiers["lowest"][0] if tiers["lowest"] else None,
        "tiers": tiers,
        "ranked": [{"model": p.model, "family_rank": p.family, "effort_rank": p.effort} for p in ordered],
        "unranked": unranked,
    }


def availability(model: str, cli: str) -> str:
    try:
        done = run_captured(CHECK_COMMANDS[cli](model), timeout=CHECK_TIMEOUT_SECONDS)
    except (OSError, subprocess.TimeoutExpired):
        return "failed"
    text = f"{done.stdout}\n{done.stderr}".lower()
    last_line = next((line for line in reversed(text.splitlines()) if line.strip()), "")
    limit_in = last_line if done.returncode == 0 else text
    if any(marker in limit_in for marker in LIMIT_MARKERS):
        return "limited"
    return "answered" if done.returncode == 0 else "failed"


def first_available(candidates: list[str], cli: str) -> tuple[str | None, list[dict[str, str]]]:
    checked = []
    for model in candidates:
        status = availability(model, cli)
        checked.append({"model": model, "status": status})
        if status == "answered":
            return model, checked
    return None, checked


def check_cli(args: argparse.Namespace) -> str | None:
    if args.candidates:
        return "claude"
    if args.probe == "antigravity":
        return "agy"
    return RUNNER_CLIS.get(args.runner or "")


def candidates_for(tiers: dict[str, list[str]], args: argparse.Namespace) -> list[str]:
    if not args.ladder:
        return tiers[args.tier]
    full = ladder(tiers)
    return full[full.index(tiers[args.tier][0]) :]


def probe_antigravity() -> list[str]:
    return [line.split("\t")[0] for line in run(["agy", "models"]).splitlines() if "\t" in line]


def probe_holon(runner: str | None) -> list[str]:
    cmd = ["holon", "models", "--json"] + (["--agent", runner] if runner else [])
    return list(dict.fromkeys(entry["canonical_model"] for entry in json.loads(run(cmd))))


def listed_models(args: argparse.Namespace) -> list[str]:
    if args.candidates:
        return [m.strip() for m in args.candidates.split(",") if m.strip()]
    if args.probe == "antigravity":
        return probe_antigravity()
    return probe_holon(args.runner)


def report(result: dict, args: argparse.Namespace) -> dict:
    models = result["tiers"][args.tier]
    chosen: dict = {"tier": args.tier, "model": models[0] if models else None}
    if args.ladder:
        chosen["ladder"] = ladder(result["tiers"])
    if result["unranked"]:
        chosen["error"] = UNRANKED_ERROR
    return chosen | result


def with_availability(chosen: dict, args: argparse.Namespace) -> dict:
    cli = check_cli(args)
    if cli is None:
        return chosen | {"model": None, "error": f"no availability check for runner {args.runner!r}"}
    model, checked = first_available(candidates_for(chosen["tiers"], args), cli)
    return chosen | {"model": model, "checked": checked}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=CLI_DESCRIPTION, formatter_class=argparse.RawDescriptionHelpFormatter)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--probe", choices=("antigravity", "holon"), help="ask this harness what it offers")
    source.add_argument("--candidates", help="comma-separated models the caller read from its own harness")
    parser.add_argument("--runner", help="with --probe holon: restrict to one runner, e.g. claude-agent")
    parser.add_argument("--tier", choices=TIERS, default="lowest", help="the tier to resolve (default: lowest)")
    parser.add_argument("--ladder", action="store_true", help="also print every model from top to lowest")
    parser.add_argument("--check-available", action="store_true", help="return the first candidate that answers")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        models = listed_models(args)
    except (OSError, RuntimeError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        print(json.dumps({"tier": args.tier, "model": None, "lowest": None, "error": str(error)}))
        return 1
    chosen = report(rank(models), args)
    if args.check_available and chosen["model"]:
        chosen = with_availability(chosen, args)
    print(json.dumps(chosen, indent=2))
    return 0 if chosen["model"] else 1


if __name__ == "__main__":
    sys.exit(main())
