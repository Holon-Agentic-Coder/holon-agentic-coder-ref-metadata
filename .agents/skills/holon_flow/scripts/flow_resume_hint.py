from __future__ import annotations

from flow_targeted_tests import stored_targeted_flags

HALTED_NEEDS_RECUT = "halted-needs-recut"


def is_halted_needs_recut(checkpoint: dict) -> bool:
    if checkpoint.get("status") == HALTED_NEEDS_RECUT:
        return True
    stage_results = (checkpoint.get("context") or {}).get("stage_results") or {}
    return any(
        isinstance(result, dict) and result.get("status") == HALTED_NEEDS_RECUT for result in stage_results.values()
    )


def stop_hint_lines(
    checkpoint: dict,
    intent_path: object,
    target_worktree: object,
    agent: str,
    model: str,
    checkpoint_path: object,
    checkpoint_exists: bool,
) -> tuple[str, str]:
    targeted = "".join(f" {flag}" for flag in stored_targeted_flags(checkpoint))
    if is_halted_needs_recut(checkpoint):
        return (
            "Flow halted and resume is refused for an unchanged intent and plan. "
            "Never re-cut: amend the git-ignored intent, then resume on the existing branch and PR:",
            f"\n  holon flow {intent_path} --target-worktree {target_worktree} "
            f"--agent {agent} --model {model} --checkpoint {checkpoint_path} --amend-intent{targeted}\n",
        )
    base = f"holon flow {intent_path} --target-worktree {target_worktree} --agent {agent} --model {model}"
    tail = f"--checkpoint {checkpoint_path}" if checkpoint_exists else "--from-stage <stage>"
    return ("Flow execution stopped. To resume this flow manually, use:", f"\n  {base} {tail}{targeted}\n")
