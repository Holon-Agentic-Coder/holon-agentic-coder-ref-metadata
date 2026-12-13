#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import harness_bootstrap
import prototype_patch
from harness_shell import Runner, run_captured

ROOT = harness_bootstrap.ROOT
DEFAULT_AGENT = "pi-agent"
RUNNER_MODES = ("holon-execute", "pi")


def resolve_local_model(
    model: str | None = None,
    *,
    agent: str = DEFAULT_AGENT,
    env: Mapping[str, str] | None = None,
    runner: Runner | None = None,
) -> str:
    if model and model.strip():
        return model.strip()
    active_env = os.environ if env is None else env
    for key in ("HOLON_LOCAL_MODEL", "PI_MODEL"):
        if value := active_env.get(key, "").strip():
            return value
    cmd = ["holon", "models", "--json", "--agent", agent]
    done = runner(cmd, capture_output=True, text=True, check=False) if runner else run_captured(cmd, timeout=30)
    if done.returncode == 0 and done.stdout.strip():
        entries = json.loads(done.stdout)
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict) and (name := str(entry.get("canonical_model") or "").strip()):
                    return name
    raise RuntimeError(f"no local model configured for {agent}; pass --model or set HOLON_LOCAL_MODEL / PI_MODEL")


def build_prototype_prompt(intent: Mapping[str, object], patch_out: Path) -> str:
    slug = str(intent.get("slug") or "draft")
    goal = str(intent.get("goal") or "")
    raw_scope = intent.get("scope")
    raw_criteria = intent.get("acceptance_criteria")
    scope = ", ".join(item for item in (raw_scope if isinstance(raw_scope, list) else []) if isinstance(item, str))
    criteria = "; ".join(
        item for item in (raw_criteria if isinstance(raw_criteria, list) else []) if isinstance(item, str)
    )
    return (
        f"Draft a minimal prototype unified git diff for intent '{slug}' and write it to {patch_out}.\n"
        f"Do not commit or modify main. Scope: {scope}\nGoal: {goal}\nAcceptance: {criteria}\n"
        "Code must be self-explaining: no docstrings and no prose comments except '# why:'."
    )


def build_runner_command(
    worktree: Path,
    prompt: str,
    *,
    agent: str = DEFAULT_AGENT,
    model: str,
    mode: str = "holon-execute",
) -> list[str]:
    if mode == "pi":
        return ["pi", "--model", model, "-p", prompt]
    if mode == "holon-execute":
        return ["holon", "execute", "--target-worktree", str(worktree), "--agent", agent, "--model", model]
    raise ValueError(f"unsupported runner mode {mode!r}; expected one of {RUNNER_MODES}")


def build_runner_env(agent: str, env: Mapping[str, str] | None = None) -> dict[str, str]:
    merged = dict(os.environ if env is None else env)
    if agent.strip().lower() == DEFAULT_AGENT:
        merged.setdefault("HOLON_LOCAL_LLM", "1")
    return merged


def default_patch_path(slug: str, root: Path = ROOT) -> Path:
    return root / "todo" / f"prototype-{slug}.patch"


def generate_prototype(
    intent_path: Path,
    worktree: Path,
    patch_out: Path | None = None,
    *,
    agent: str = DEFAULT_AGENT,
    model: str | None = None,
    mode: str = "holon-execute",
    dry_run: bool = False,
    runner: Runner | None = None,
    env: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    resolved_wt = worktree.resolve()
    if resolved_wt.name == "main":
        raise ValueError(f"refusing to run prototype generation inside main worktree: {resolved_wt}")
    intent = json.loads(intent_path.read_text(encoding="utf-8"))
    slug = str(intent.get("slug") or intent_path.stem)
    out_path = patch_out or default_patch_path(slug)
    chosen_model = resolve_local_model(model, agent=agent, env=env, runner=runner)
    prompt = build_prototype_prompt(intent, out_path)
    cmd = build_runner_command(resolved_wt, prompt, agent=agent, model=chosen_model, mode=mode)
    run_env = build_runner_env(agent, env=env)
    if dry_run:
        return {"dry_run": True, "agent": agent, "model": chosen_model, "command": cmd, "patch_out": str(out_path)}
    out_path.parent.mkdir(parents=True, exist_ok=True)
    exec_fn = runner or subprocess.run
    done = exec_fn(cmd, cwd=resolved_wt, env=run_env, capture_output=True, text=True, check=False)
    if done.returncode != 0:
        raise RuntimeError(f"local prototype runner failed ({done.returncode}): {(done.stderr or done.stdout).strip()}")
    if not out_path.is_file() and done.stdout.strip():
        out_path.write_text(done.stdout, encoding="utf-8")
    patch_text = out_path.read_text(encoding="utf-8") if out_path.is_file() else ""
    if not prototype_patch.parse_patch(patch_text):
        raise RuntimeError(f"local prototype runner produced no valid unified diff at {out_path}")
    return {"dry_run": False, "agent": agent, "model": chosen_model, "command": cmd, "patch_out": str(out_path)}


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Delegate optional prototype patch generation to the local runner.")
    parser.add_argument("--intent", type=Path, required=True)
    parser.add_argument("--worktree", type=Path, required=True)
    parser.add_argument("--out", type=Path, default=None)
    parser.add_argument("--agent", default=DEFAULT_AGENT)
    parser.add_argument("--model", default=None)
    parser.add_argument("--mode", choices=RUNNER_MODES, default="holon-execute")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(list(argv) if argv is not None else None)
    result = generate_prototype(
        args.intent, args.worktree, args.out, agent=args.agent, model=args.model, mode=args.mode, dry_run=args.dry_run
    )
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
