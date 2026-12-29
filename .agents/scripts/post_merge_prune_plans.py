from __future__ import annotations

import subprocess
from collections.abc import Sequence
from typing import Any

from cleanup_backup import BackupFailed
from post_merge_prune_intents import (
    INTENT_SEGMENT,
    Intent,
    gather_intents,
    intent_segment,
    local_refusal,
    unmerged_calibrated_branches,
)
from post_merge_prune_superseded import (
    PrimaryPull,
    PruneContext,
    PruneOutcome,
    assign_explicit_supersedes,
    close_pull_request,
    collect_primaries,
    gather_superseded_intents,
    linked_superseded_numbers,
    matching_open_pulls_for_intent,
    superseding_comment,
)


def print_dry_run(intent: Intent, preserved: set[str]) -> None:
    kind = "earlier attempt" if intent.superseded_attempt else "merged intent"
    for branch in sorted(preserved):
        print(f"PRESERVED CALIBRATED: {branch} (calibration report not on origin/main)")
    local_del = [b for b in intent.local if b not in preserved]
    origin_del = [b for b in intent.remote if b not in preserved]
    print(f"would delete {kind} {intent.prefix}: local={local_del} origin={origin_del}")
    print(f"would remove worktrees {[str(place) for place in intent.worktrees]}")


def _prune_unless_kept(
    context: PruneContext, outcome: PruneOutcome, owner_number: int, intent: Intent, preserved: set[str]
) -> bool:
    if intent.prefix in outcome.kept_prefixes or not (intent.local or intent.remote or intent.worktrees):
        return True
    if context.args.dry_run:
        print_dry_run(intent, preserved)
        return True
    try:
        context.prune_fn(context.repo, intent, context.args.backup_dir, preserved)
    except BackupFailed as error:
        print(f"BACKUP FAILED: {intent.prefix} (PR #{owner_number}): {error}; nothing of it is deleted")
        outcome.failed = True
        outcome.sweep_blocked = True
        return False
    return True


def _close_superseded_open_prs(
    context: PruneContext,
    outcome: PruneOutcome,
    owner_number: int,
    intent: Intent,
    superseding: Sequence[PrimaryPull],
    open_matches: Sequence[dict[str, Any]],
    preserved: set[str],
) -> bool:
    comment = superseding_comment([item.number for item in superseding])
    open_nums = [int(item["number"]) for item in open_matches]
    if context.args.dry_run:
        for num in open_nums:
            print(f"would close superseded PR #{num}: {comment}")
            outcome.pr_states[(context.repo_key, str(num))] = "CLOSED"
        return _prune_unless_kept(context, outcome, owner_number, intent, preserved)
    for num in open_nums:
        try:
            close_pull_request(context.github, num, comment)
        except (subprocess.CalledProcessError, OSError, RuntimeError) as exc:
            print(f"REFUSED: {intent.prefix} (PR #{owner_number}): failed to close superseded PR #{num}: {exc}")
            outcome.failed = True
            outcome.sweep_blocked = True
            return False
        print(f"CLOSED SUPERSEDED PR: #{num} ({comment})")
        outcome.pr_states[(context.repo_key, str(num))] = "CLOSED"
    closed_set = set(open_nums)
    context.open_pulls = [pull for pull in context.open_pulls if pull.get("number") not in closed_set]
    return _prune_unless_kept(context, outcome, owner_number, intent, preserved)


def _refuse_open_pr(
    context: PruneContext,
    outcome: PruneOutcome,
    owner_number: int,
    intent: Intent,
    superseding: Sequence[PrimaryPull],
    open_matches: Sequence[dict[str, Any]],
) -> bool:
    open_ref = str(open_matches[0].get("headRefName") or "")
    detail = f"open pull request on {open_ref}"
    if intent.superseded_attempt and context.args.close_superseded:
        unmerged = [item for item in superseding if not item.is_merged]
        if unmerged:
            detail = f"{detail} (PR #{unmerged[0].number} is {unmerged[0].pull['state']}, not MERGED)"
        else:
            detail = f"{detail} (PR number unknown; pass --supersedes)"
    print(f"REFUSED: {intent.prefix} (PR #{owner_number}): {detail}")
    outcome.failed = True
    if not intent.superseded_attempt:
        outcome.sweep_blocked = True
    return False


def _handle_open_matches(
    context: PruneContext,
    outcome: PruneOutcome,
    owner_number: int,
    intent: Intent,
    superseding: Sequence[PrimaryPull],
    open_matches: Sequence[dict[str, Any]],
    preserved: set[str],
) -> bool:
    all_merged = bool(superseding) and all(item.is_merged for item in superseding)
    all_numbered = all(isinstance(p.get("number"), int) and not isinstance(p.get("number"), bool) for p in open_matches)
    if intent.superseded_attempt and context.args.close_superseded and all_merged and all_numbered:
        return _close_superseded_open_prs(context, outcome, owner_number, intent, superseding, open_matches, preserved)
    return _refuse_open_pr(context, outcome, owner_number, intent, superseding, open_matches)


def _handle_intent(
    context: PruneContext,
    outcome: PruneOutcome,
    owner_number: int,
    intent: Intent,
    superseding: Sequence[PrimaryPull],
) -> bool:
    if intent.prefix in context.handled_prefix_ok:
        return context.handled_prefix_ok[intent.prefix]
    args, repo = context.args, context.repo
    open_card = context.open_card(owner_number, intent.prefix)
    if open_card is None:
        outcome.targets.append(intent)
    else:
        print(f"KEPT: {intent.prefix} (PR #{owner_number}): {open_card}; its worktrees and branches stay")
        outcome.kept_prefixes.add(intent.prefix)
    preserved = set() if args.force_delete_calibrated else unmerged_calibrated_branches(repo, intent)
    if preserved:
        outcome.preserved_by_prefix[intent.prefix] = preserved
    local_reason = local_refusal(repo, intent, context.processes)
    if local_reason is not None:
        print(f"REFUSED: {intent.prefix} (PR #{owner_number}): {local_reason}")
        outcome.failed = True
        outcome.sweep_blocked = True
        context.handled_prefix_ok[intent.prefix] = False
        return False
    open_matches = matching_open_pulls_for_intent(intent, context.open_pulls, context.pull_cache)
    if open_matches:
        ok = _handle_open_matches(context, outcome, owner_number, intent, superseding, open_matches, preserved)
        context.handled_prefix_ok[intent.prefix] = ok
        return ok
    ok = _prune_unless_kept(context, outcome, owner_number, intent, preserved)
    context.handled_prefix_ok[intent.prefix] = ok
    return ok


def _expand_superseded(
    context: PruneContext,
    outcome: PruneOutcome,
    owner_number: int,
    superseded_nums: Sequence[int],
    superseding: Sequence[PrimaryPull],
    primary_numbers: set[int],
    primary_prefixes: set[str],
    intents_by_prefix: dict[str, Intent],
    superseding_by_prefix: dict[str, list[PrimaryPull]],
) -> list[tuple[int, str, str]]:
    closed_pulls: list[tuple[int, str, str]] = []
    for s_num in superseded_nums:
        if s_num in primary_numbers:
            continue
        s_pull = context.cached_pull(s_num)
        if s_pull.get("state") == "MERGED" and s_num not in set(context.args.supersedes):
            print(
                f"WARNING: PR #{s_num} (referenced by PR #{owner_number}) is already MERGED, "
                "not superseded by this flow; skipped"
            )
            continue
        if s_pull.get("state") == "MERGED":
            print(f"REFUSED: superseded PR #{s_num} (referenced by PR #{owner_number}) is MERGED, not OPEN/CLOSED")
            outcome.failed = True
            outcome.sweep_blocked = True
            continue
        s_prefix = intent_segment(str(s_pull.get("headRefName") or ""))
        match = INTENT_SEGMENT.match(s_prefix.rstrip("/")) if s_prefix else None
        if not s_prefix or match is None:
            print(f"REFUSED: PR #{s_num} head {s_pull.get('headRefName')!r} is not a flow intent branch")
            outcome.failed = True
            outcome.sweep_blocked = True
            continue
        is_open = s_pull.get("state") == "OPEN"
        for intent in gather_superseded_intents(context.repo, s_prefix, include_empty=is_open):
            if intent.prefix in primary_prefixes:
                continue
            intents_by_prefix.setdefault(intent.prefix, intent)
            group = superseding_by_prefix.setdefault(intent.prefix, [])
            group.extend(item for item in superseding if item not in group)
        if not is_open:
            closed_pulls.append((s_num, s_prefix, match.group(2)))
    return closed_pulls


def _run_plan(
    context: PruneContext,
    outcome: PruneOutcome,
    primary: PrimaryPull,
    base: Sequence[Intent],
    linked: Sequence[int],
    primary_numbers: set[int],
    primary_prefixes: set[str],
) -> None:
    intents_by_prefix: dict[str, Intent] = {intent.prefix: intent for intent in base}
    superseding_by_prefix: dict[str, list[PrimaryPull]] = {
        intent.prefix: [primary] for intent in base if intent.superseded_attempt
    }
    closed_pulls = _expand_superseded(
        context,
        outcome,
        primary.number,
        linked,
        [primary],
        primary_numbers,
        primary_prefixes,
        intents_by_prefix,
        superseding_by_prefix,
    )
    merged_ok = True
    succeeded_slugs: list[str] = []
    for intent in sorted(intents_by_prefix.values(), key=lambda item: item.timestamp):
        ok = _handle_intent(context, outcome, primary.number, intent, superseding_by_prefix.get(intent.prefix, []))
        if ok:
            succeeded_slugs.append(intent.slug)
        elif not intent.superseded_attempt:
            merged_ok = False
    if merged_ok:
        outcome.pr_states[(context.repo_key, str(primary.number))] = primary.pull["state"]
        outcome.cleared_slugs.update(succeeded_slugs)
        for s_num, s_prefix, s_slug in closed_pulls:
            if context.handled_prefix_ok.get(s_prefix, True):
                outcome.pr_states[(context.repo_key, str(s_num))] = "CLOSED"
                outcome.cleared_slugs.add(s_slug)


def _run_unclaimed(
    context: PruneContext,
    outcome: PruneOutcome,
    primaries: Sequence[PrimaryPull],
    unclaimed: Sequence[int],
    primary_numbers: set[int],
    primary_prefixes: set[str],
) -> None:
    if not unclaimed or not primaries:
        return
    superseding = [item for item in primaries if item.is_merged] or list(primaries[:1])
    intents_by_prefix: dict[str, Intent] = {}
    superseding_by_prefix: dict[str, list[PrimaryPull]] = {}
    closed_pulls = _expand_superseded(
        context,
        outcome,
        superseding[0].number,
        unclaimed,
        superseding,
        primary_numbers,
        primary_prefixes,
        intents_by_prefix,
        superseding_by_prefix,
    )
    for intent in sorted(intents_by_prefix.values(), key=lambda item: item.timestamp):
        superseding_list = superseding_by_prefix.get(intent.prefix, [])
        ok = _handle_intent(context, outcome, superseding[0].number, intent, superseding_list)
        if ok and not outcome.sweep_blocked:
            outcome.cleared_slugs.add(intent.slug)
    for s_num, s_prefix, s_slug in closed_pulls:
        if context.handled_prefix_ok.get(s_prefix, True) and not outcome.sweep_blocked:
            outcome.pr_states[(context.repo_key, str(s_num))] = "CLOSED"
            outcome.cleared_slugs.add(s_slug)


def handle_all(context: PruneContext, outcome: PruneOutcome) -> None:
    primaries = collect_primaries(context, outcome)
    primary_numbers = {item.number for item in primaries}
    primary_prefixes = {item.prefix for item in primaries}
    plans: list[tuple[PrimaryPull, list[Intent], list[int]]] = []
    claimed: set[int] = set()
    for primary in primaries:
        base = [
            intent
            for intent in gather_intents(context.repo, primary.prefix)
            if intent.prefix == primary.prefix or intent.prefix not in primary_prefixes
        ]
        linked = linked_superseded_numbers(context, primary, base)
        claimed.update(linked)
        plans.append((primary, base, linked))
    unclaimed = assign_explicit_supersedes(context, plans, primary_numbers, claimed)
    for primary, base, linked in plans:
        _run_plan(context, outcome, primary, base, linked, primary_numbers, primary_prefixes)
    _run_unclaimed(context, outcome, primaries, unclaimed, primary_numbers, primary_prefixes)
