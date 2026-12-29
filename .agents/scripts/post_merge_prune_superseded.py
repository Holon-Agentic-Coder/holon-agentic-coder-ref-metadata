from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol, runtime_checkable

import clean_workspace
from cleanup_guard import CleanupGuard
from post_merge_prune_intents import (
    INTENT_SEGMENT,
    Intent,
    PullSource,
    _attach_branches_and_worktrees,
    base_slug,
    intent_segment,
    local_branches,
    merged_prefix_for_pull,
    origin_branches,
)

SUPERSEDED_BY_MARKER = re.compile(r"<!--\s*holon-pr-superseded-by:\s*#?(\d+)\s*-->")
CODE_FENCE = re.compile(r"(```|~~~).*?(?:\1|\Z)", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
BODY_SUPERSEDES_CLAUSE = re.compile(
    r"^[ \t]*supersedes\b[ \t]*:?[ \t]*((?:(?:PR[ \t]*)?#\d+(?:[ \t]*(?:,|and)[ \t]*)?)+)",
    re.IGNORECASE | re.MULTILINE,
)
HTML_SUPERSEDES_MARKER = re.compile(r"<!--\s*holon-pr-supersedes:\s*#?(\d+)\s*-->")
HASH_NUMBER = re.compile(r"#(\d+)")


@runtime_checkable
class _OpenPullsSource(Protocol):
    def open_pulls(self) -> list[dict[str, Any]]:
        raise NotImplementedError


@runtime_checkable
class _ClosePullSource(Protocol):
    def close_pull(self, number: int, comment: str) -> None:
        raise NotImplementedError


@runtime_checkable
class _HeadPullsSource(Protocol):
    def pulls_of_head(self, branch: str) -> list[dict[str, Any]] | None:
        raise NotImplementedError


def fetch_open_pulls(github: PullSource) -> list[dict[str, Any]]:
    if isinstance(github, _OpenPullsSource):
        return list(github.open_pulls())
    return [{"headRefName": ref} for ref in sorted(github.open_head_refs())]


def close_pull_request(github: PullSource, number: int, comment: str) -> None:
    if not isinstance(github, _ClosePullSource):
        raise RuntimeError(f"GitHub client does not support closing PR #{number}")
    github.close_pull(number, comment)


def dedup_positive_ints(raw: Iterable[Any]) -> list[int]:
    seen: set[int] = set()
    result: list[int] = []
    for item in raw:
        if isinstance(item, bool):
            continue
        try:
            num = int(item)
        except (TypeError, ValueError):
            continue
        if num > 0 and num not in seen:
            seen.add(num)
            result.append(num)
    return result


def structured_text(text: str) -> str:
    return INLINE_CODE.sub("", CODE_FENCE.sub("", text))


def extract_superseded_numbers(text: str) -> list[int]:
    if not text:
        return []
    text = structured_text(text)
    found: list[int] = []
    found.extend(int(m.group(1)) for m in HTML_SUPERSEDES_MARKER.finditer(text))
    for clause in BODY_SUPERSEDES_CLAUSE.finditer(text):
        found.extend(int(m.group(1)) for m in HASH_NUMBER.finditer(clause.group(1)))
    return dedup_positive_ints(found)


def extract_superseded_by_numbers(text: str) -> list[int]:
    if not text:
        return []
    return dedup_positive_ints(int(m.group(1)) for m in SUPERSEDED_BY_MARKER.finditer(text))


def pull_superseded_by(pull: dict[str, Any]) -> list[int]:
    found = extract_superseded_by_numbers(str(pull.get("body") or ""))
    comments = pull.get("comments")
    if isinstance(comments, list):
        for item in comments:
            if isinstance(item, dict):
                found.extend(extract_superseded_by_numbers(str(item.get("body") or "")))
    return dedup_positive_ints(found)


def checkpoint_superseded_numbers(worktree_paths: Iterable[Path]) -> list[int]:
    found: list[int] = []
    for place in worktree_paths:
        flow_dir = place / ".holon" / "flow"
        if not flow_dir.is_dir():
            continue
        for cp in sorted(flow_dir.glob("checkpoint-*.json")):
            try:
                data = json.loads(cp.read_text(encoding="utf-8"))
            except (OSError, ValueError, TypeError):
                continue
            if not isinstance(data, dict):
                continue
            found.extend(dedup_positive_ints(data.get("superseded_pull_requests") or []))
            ctx = data.get("context")
            if isinstance(ctx, dict):
                found.extend(dedup_positive_ints(ctx.get("superseded_pull_requests") or []))
    return dedup_positive_ints(found)


def gather_superseded_intents(repo: Path | str, superseded_prefix: str, *, include_empty: bool) -> list[Intent]:
    parsed = INTENT_SEGMENT.match(superseded_prefix.rstrip("/"))
    if parsed is None:
        raise ValueError(f"{superseded_prefix!r} is not a flow intent prefix")
    target_ts, target_slug = int(parsed.group(1)), parsed.group(2)
    locals_, remotes = local_branches(repo), origin_branches(repo)
    intents: dict[str, Intent] = {}
    for branch in {*locals_, *remotes}:
        prefix = intent_segment(branch)
        match = INTENT_SEGMENT.match(prefix.rstrip("/")) if prefix else None
        if prefix is None or match is None:
            continue
        ts, slug = int(match.group(1)), match.group(2)
        if prefix == superseded_prefix or (base_slug(slug) == base_slug(target_slug) and ts < target_ts):
            intents.setdefault(prefix, Intent(prefix, ts, slug, superseded_attempt=True))
    if include_empty and superseded_prefix not in intents:
        intents[superseded_prefix] = Intent(superseded_prefix, target_ts, target_slug, superseded_attempt=True)
    for intent in intents.values():
        _attach_branches_and_worktrees(repo, intent, locals_, remotes)
    return sorted(intents.values(), key=lambda intent: intent.timestamp)


def _fill_pull_number(entry: dict[str, Any], ref: str, known_pulls: dict[int, dict[str, Any]]) -> None:
    num = entry.get("number")
    if isinstance(num, int) and not isinstance(num, bool):
        return
    for known_num, known in known_pulls.items():
        if known.get("state") == "OPEN" and str(known.get("headRefName") or "") == ref:
            entry["number"] = known_num
            return


def matching_open_pulls_for_intent(
    intent: Intent,
    open_pulls: Sequence[dict[str, Any]],
    known_pulls: dict[int, dict[str, Any]],
) -> list[dict[str, Any]]:
    matches: list[dict[str, Any]] = []
    seen_nums: set[int] = set()
    seen_refs: set[str] = set()
    for pull in open_pulls:
        ref = str(pull.get("headRefName") or "")
        if not ref.startswith(intent.prefix):
            continue
        entry = dict(pull)
        _fill_pull_number(entry, ref, known_pulls)
        num = entry.get("number")
        if isinstance(num, int) and not isinstance(num, bool):
            seen_nums.add(num)
        seen_refs.add(ref)
        matches.append(entry)
    for num, known in sorted(known_pulls.items()):
        ref = str(known.get("headRefName") or "")
        if (
            known.get("state") == "OPEN"
            and ref.startswith(intent.prefix)
            and num not in seen_nums
            and ref not in seen_refs
        ):
            matches.append({**known, "number": num})
            seen_nums.add(num)
    return matches


def superseding_comment(superseding_numbers: Sequence[int]) -> str:
    unique = dedup_positive_ints(superseding_numbers)
    if len(unique) == 1:
        return f"Superseded by merged PR #{unique[0]}"
    joined = ", ".join(f"#{num}" for num in unique)
    return f"Superseded by merged PRs {joined}"


PruneIntentFn = Callable[[Path | str, Intent, Path, Iterable[str]], None]


@dataclass(frozen=True)
class PrimaryPull:
    number: int
    pull: dict[str, Any]
    prefix: str
    is_merged: bool


@dataclass
class PruneContext:
    args: argparse.Namespace
    repo: Path
    github: PullSource
    open_pulls: list[dict[str, Any]]
    processes: list[str]
    repo_key: str
    prune_fn: PruneIntentFn
    guard: CleanupGuard
    pull_cache: dict[int, dict[str, Any]] = field(default_factory=dict)
    handled_prefix_ok: dict[str, bool] = field(default_factory=dict)
    pulls_unreadable: bool = False

    def cached_pull(self, number: int) -> dict[str, Any]:
        if number in self.pull_cache:
            return self.pull_cache[number]
        for pull in self.open_pulls:
            if pull.get("number") == number:
                entry = {"state": "OPEN", **pull}
                self.pull_cache[number] = entry
                return entry
        fetched = self.github.pull(number)
        self.pull_cache[number] = fetched
        return fetched

    def open_card(self, number: int, prefix: str | None = None) -> str | None:
        gh_repo = str(self.args.gh_repo or getattr(self.github, "gh_repo", None) or self.repo_key)
        pulls = [self.cached_pull(number)]
        head = prefix or str(pulls[0].get("headRefName") or "")
        slug = _slug_of_prefix(intent_segment(head))
        if slug is not None:
            segment = str(intent_segment(head))
            known = [*self.pull_cache.values(), *self.open_pulls]
            pulls += [pull for pull in known if str(pull.get("headRefName") or "").startswith(segment)]
        if isinstance(self.github, _HeadPullsSource):
            listed = self.github.pulls_of_head(head)
            if listed is None:
                self.pulls_unreadable = True
                return "the pull requests of the repository cannot be read"
            pulls += listed
        slugs = clean_workspace._expand_slugs({slug}) if slug else set()
        cards = clean_workspace.cards_of_slugs(self.args.harness_root, slugs, gh_repo)
        for pull in pulls:
            cards |= clean_workspace.cards_of_pull(str(pull.get("body") or ""), gh_repo)
        return clean_workspace.open_card(cards)


@dataclass
class PruneOutcome:
    failed: bool = False
    sweep_blocked: bool = False
    targets: list[Intent] = field(default_factory=list)
    preserved_by_prefix: dict[str, set[str]] = field(default_factory=dict)
    pr_states: dict[tuple[str, str], str] = field(default_factory=dict)
    cleared_slugs: set[str] = field(default_factory=set)
    kept_prefixes: set[str] = field(default_factory=set)


def collect_primaries(context: PruneContext, outcome: PruneOutcome) -> list[PrimaryPull]:
    primaries: list[PrimaryPull] = []
    for number in dedup_positive_ints(context.args.prs):
        pull = context.cached_pull(number)
        head_ref = str(pull.get("headRefName") or "")
        prefix_of_head = intent_segment(head_ref)
        if pull.get("state") == "MERGED" and not (prefix_of_head and INTENT_SEGMENT.match(prefix_of_head.rstrip("/"))):
            print(f"PLAIN HEAD: PR #{number} head {head_ref!r} is not a flow branch; only its head branch is pruned")
            continue
        prefix, problem = merged_prefix_for_pull(pull, number)
        if problem or prefix is None:
            print(f"REFUSED: {problem}")
            outcome.failed = True
            outcome.sweep_blocked = True
            continue
        primaries.append(PrimaryPull(number, pull, prefix, pull["state"] == "MERGED"))
    return primaries


def linked_superseded_numbers(context: PruneContext, primary: PrimaryPull, base_intents: Sequence[Intent]) -> list[int]:
    merged_wts = [place for intent in base_intents if not intent.superseded_attempt for place in intent.worktrees]
    nums = extract_superseded_numbers(str(primary.pull.get("body") or ""))
    nums += checkpoint_superseded_numbers(merged_wts)
    for pull in context.open_pulls:
        num = pull.get("number")
        if isinstance(num, int) and not isinstance(num, bool) and primary.number in pull_superseded_by(pull):
            nums.append(num)
    return dedup_positive_ints(nums)


def _slug_of_prefix(prefix: str | None) -> str | None:
    if not prefix:
        return None
    match = INTENT_SEGMENT.match(prefix.rstrip("/"))
    return match.group(2) if match else None


def assign_explicit_supersedes(
    context: PruneContext,
    plans: Sequence[tuple[PrimaryPull, list[Intent], list[int]]],
    primary_numbers: set[int],
    claimed: set[int],
) -> list[int]:
    unclaimed: list[int] = []
    for s_num in dedup_positive_ints(context.args.supersedes):
        if s_num in primary_numbers or s_num in claimed:
            continue
        s_slug = _slug_of_prefix(intent_segment(str(context.cached_pull(s_num).get("headRefName") or "")))
        matched = next(
            (
                plan
                for plan in plans
                if s_slug and base_slug(s_slug) == base_slug(_slug_of_prefix(plan[0].prefix) or "")
            ),
            None,
        )
        if matched is not None:
            matched[2].append(s_num)
            claimed.add(s_num)
        else:
            unclaimed.append(s_num)
    return unclaimed
