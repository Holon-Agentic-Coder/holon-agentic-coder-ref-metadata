from __future__ import annotations

import contextlib
import json
import re
import shutil
import subprocess
from collections.abc import Callable, Iterable, Mapping
from pathlib import Path

from harness_shell import git_checked, git_stdout
from launch_readiness_paths import intent_files, kept

INTENT_BRANCH = re.compile(r"^I-(\d+)-(?P<slug>.+)/_$")
PLAN_BRANCH = re.compile(r"^I-(\d+)-(?P<slug>.+)/P-(\d+)-[^/]+/_$")
PRETTIER_PIN = re.compile(r"prettier@(\d+\.\d+\.\d+)")
PRETTIER_CONFIG_PATTERNS = (".prettierrc", ".prettierrc.*", "prettier.config.*")
PRETTIER_MANIFESTS = {
    "package.json": re.compile(r'"prettier"\s*:\s*[{"]'),
    "package.yaml": re.compile(r"^prettier\s*:", re.MULTILINE),
}


def _branch_refs(repo_dir: Path, slug: str) -> list[tuple[int, int, str, str]]:
    raw = git_stdout(
        repo_dir, "for-each-ref", "--format=%(refname:short)\t%(refname)", "refs/heads/", "refs/remotes/origin/"
    )
    found: dict[str, tuple[int, int, str, str]] = {}
    for line in (raw or "").splitlines():
        short, _, full = line.partition("\t")
        branch = short.removeprefix("origin/")
        match = PLAN_BRANCH.match(branch)
        if not match or match.group("slug") != slug:
            continue
        prefer = 1 if full.startswith("refs/heads/") else 0
        key = (int(match.group(1)), int(match.group(3)), branch, full)
        if branch not in found or prefer > (1 if found[branch][3].startswith("refs/heads/") else 0):
            found[branch] = key
    return sorted(found.values())


def _is_complete_plan(repo_dir: Path, branch: str, ref: str) -> bool:
    parts = branch.split("/")
    if len(parts) < 3:
        return False
    plan_file = f"plans/{parts[0]}/{parts[1]}.md"
    if git_stdout(repo_dir, "show", f"{ref}:{plan_file}") is None:
        return False
    plans_jsonl = git_stdout(repo_dir, "show", f"{ref}:holon-knowledge/ledger/plans.jsonl")
    if plans_jsonl is None:
        return True
    if any(branch in line or parts[1] in line for line in plans_jsonl.splitlines()):
        return True
    pending = git_stdout(repo_dir, "ls-tree", "-r", "--name-only", ref, "--", "holon-knowledge/ledger/pending/plans/")
    for path in (pending or "").splitlines():
        text = git_stdout(repo_dir, "show", f"{ref}:{path}") or ""
        if branch in text or parts[1] in text:
            return True
    return False


def adopted_plan_branch(repo_dir: Path | None, slug: str, retire_plans: Iterable[str] = ()) -> str | None:
    if repo_dir is None or not slug or not repo_dir.is_dir():
        return None
    retired = set(retire_plans)
    complete = [
        branch
        for _, _, branch, ref in _branch_refs(repo_dir, slug)
        if branch not in retired and _is_complete_plan(repo_dir, branch, ref)
    ]
    return complete[-1] if complete else None


def plan_branch_pick_refusal(
    repo_dir: Path | None,
    slug: str,
    from_stage: str | None,
    confirm_adopt_plan: bool = False,
    retire_plans: Iterable[str] = (),
) -> tuple[str | None, str | None]:
    if from_stage != "plan":
        return None, None
    chosen = adopted_plan_branch(repo_dir, slug, retire_plans)
    if chosen is None:
        return None, None
    notice = f"Stage 2 (--from-stage plan) will adopt newest complete plan branch: {chosen}"
    if confirm_adopt_plan:
        return notice, None
    return (
        notice,
        f"Refused (plan-branch-pick): --from-stage plan will adopt existing complete plan branch '{chosen}' "
        "(it does not re-plan). Pass --confirm-adopt-plan to adopt it, or --retire-plan "
        f"{chosen} to retire it.",
    )


class PlanRetireFailed(RuntimeError):
    pass


def _retire_step(repo_dir: Path, *arguments: str) -> None:
    git_checked(repo_dir, *arguments, error=PlanRetireFailed)


def retire_plan_branch(repo_dir: Path, slug: str, branch: str) -> list[str]:
    parts = branch.split("/")
    plan_id = parts[1] if len(parts) >= 2 else branch.replace("/", "_")
    backup = f"refs/backup/{slug}/{plan_id}"
    tips = {
        ref: (git_stdout(repo_dir, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}") or "").strip()
        for ref in (f"refs/heads/{branch}", f"refs/remotes/origin/{branch}")
    }
    local, tracked = tips.values()
    if not (local or tracked):
        return [f"plan branch {branch} is already gone; nothing to retire"]
    _retire_step(repo_dir, "update-ref", backup, local or tracked)
    messages = [f"backed up {branch} ({(local or tracked)[:12]}) to {backup}"]
    if local:
        if (git_stdout(repo_dir, "symbolic-ref", "--quiet", "HEAD") or "").strip() == f"refs/heads/{branch}":
            _retire_step(repo_dir, "checkout", "--quiet", "--detach")
        _retire_step(repo_dir, "branch", "-D", branch)
        messages.append(f"deleted local branch {branch}")
    if tracked:
        try:
            _retire_step(repo_dir, "push", "origin", "--delete", branch)
        except PlanRetireFailed:
            if local:
                _retire_step(repo_dir, "update-ref", f"refs/heads/{branch}", local)
            raise
        messages.append(f"deleted origin branch {branch}")
    return messages


def _latest_intent_ref(repo_dir: Path, slug: str) -> tuple[str, str] | None:
    raw = git_stdout(
        repo_dir, "for-each-ref", "--format=%(refname:short)\t%(refname)", "refs/heads/", "refs/remotes/origin/"
    )
    candidates: list[tuple[int, int, str, str]] = []
    for line in (raw or "").splitlines():
        short, _, full = line.partition("\t")
        branch = short.removeprefix("origin/")
        match = INTENT_BRANCH.match(branch)
        if match and match.group("slug") == slug:
            prefer = 1 if full.startswith("refs/remotes/origin/") else 0
            candidates.append((int(match.group(1)), prefer, branch, full))
    if not candidates:
        return None
    _, _, branch, ref = max(candidates)
    return branch, ref


def _recorded_intent_scope(repo_dir: Path, branch: str, ref: str, slug: str) -> set[str] | None:
    prefix = branch.removesuffix("/_")
    files = ["holon-knowledge/ledger/intents.jsonl"]
    pending = git_stdout(repo_dir, "ls-tree", "-r", "--name-only", ref, "--", "holon-knowledge/ledger/pending/intents/")
    files.extend((pending or "").splitlines())
    matched: list[dict] = []
    for file_path in files:
        text = git_stdout(repo_dir, "show", f"{ref}:{file_path}")
        for line in (text or "").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except ValueError:
                continue
            if isinstance(row, dict) and (row.get("branch") in {branch, prefix} or row.get("slug") == slug):
                matched.append(row)
    if not matched:
        return None
    raw_scope = matched[-1].get("scope")
    return kept(raw_scope) if isinstance(raw_scope, list) else set()


def intent_branch_scope_refusal(
    repo_dir: Path | None, intent: Mapping[str, object], from_stage: str | None
) -> str | None:
    if from_stage != "plan" or repo_dir is None or not repo_dir.is_dir():
        return None
    slug = str(intent.get("slug") or "")
    found = _latest_intent_ref(repo_dir, slug)
    if found is None:
        return None
    branch, ref = found
    recorded = _recorded_intent_scope(repo_dir, branch, ref, slug)
    if recorded is None:
        return None
    current = intent_files(dict(intent))
    if current == recorded:
        return None
    removed = sorted(recorded - current)
    added = sorted(current - recorded)
    parts = [
        f"removed: {', '.join(removed)}" if removed else "",
        f"added: {', '.join(added)}" if added else "",
    ]
    diff = ", ".join(part for part in parts if part)
    return (
        f"Refused (intent-scope-freshness): intent JSON scope differs from I-branch '{branch}' intents row scope "
        f"({diff}); amend the intent and resume from the intent stage on the same branch and PR "
        "(--from-stage intent --amend-intent; never re-cut) rather than --from-stage plan."
    )


def detect_pinned_prettier_version(repo_dir: Path) -> str | None:
    workflow = repo_dir / ".github" / "workflows" / "test-hygiene.yml"
    if not workflow.is_file():
        return None
    match = PRETTIER_PIN.search(workflow.read_text(encoding="utf-8"))
    return match.group(1) if match else None


def flow_markdown_artifacts(worktree: Path) -> list[str]:
    diff_out = git_stdout(worktree, "diff", "--name-only", "origin/main", "--", "plans/", "executions/") or ""
    untracked = git_stdout(worktree, "ls-files", "--others", "--exclude-standard", "--", "plans/", "executions/") or ""
    candidates = sorted({*diff_out.splitlines(), *untracked.splitlines()})
    return [path for path in candidates if path.endswith(".md") and (worktree / path).is_file()]


def _holds_prettier_config(directory: Path) -> bool:
    if any(any(directory.glob(pattern)) for pattern in PRETTIER_CONFIG_PATTERNS):
        return True
    for name, key in PRETTIER_MANIFESTS.items():
        manifest = directory / name
        if manifest.is_file() and key.search(manifest.read_text(encoding="utf-8", errors="replace")):
            return True
    return False


def _outside_config_guard(worktree: Path, file: str) -> tuple[str, ...]:
    directories = [worktree / parent for parent in Path(file).parents]
    options: list[str] = []
    if not any(_holds_prettier_config(directory) for directory in directories):
        options.append("--no-config")
    if not any((directory / ".editorconfig").is_file() for directory in directories):
        options.append("--no-editorconfig")
    return tuple(options)


def _prettier_command(
    version: str, files: list[str], run: Callable[..., subprocess.CompletedProcess], options: tuple[str, ...] = ()
) -> list[str]:
    binary = shutil.which("prettier")
    if binary:
        with contextlib.suppress(OSError, subprocess.TimeoutExpired):
            probed = run([binary, "--version"], capture_output=True, text=True, timeout=15, check=False)
            if probed.returncode == 0 and probed.stdout.strip() == version:
                return [binary, *options, "--check", *files]
    return ["npx", "--yes", f"prettier@{version}", *options, "--check", *files]


def check_with_target_config(
    worktree: Path,
    version: str,
    files: list[str],
    run: Callable[..., subprocess.CompletedProcess] = subprocess.run,
) -> subprocess.CompletedProcess:
    groups: dict[tuple[str, ...], list[str]] = {}
    for file in files:
        groups.setdefault(_outside_config_guard(worktree, file), []).append(file)
    results = [
        run(
            _prettier_command(version, grouped, run, options),
            cwd=worktree,
            capture_output=True,
            text=True,
            timeout=60,
            check=False,
        )
        for options, grouped in groups.items()
    ]
    return subprocess.CompletedProcess(
        [result.args for result in results],
        next((result.returncode for result in results if result.returncode != 0), 0),
        "\n".join(result.stdout for result in results if result.stdout),
        "\n".join(result.stderr for result in results if result.stderr),
    )


def prettier_check_refusal(
    worktree: Path | None, run: Callable[..., subprocess.CompletedProcess] = subprocess.run
) -> str | None:
    if worktree is None or not worktree.is_dir():
        return None
    version = detect_pinned_prettier_version(worktree)
    if version is None:
        return None
    files = flow_markdown_artifacts(worktree)
    if not files:
        return None
    try:
        done = check_with_target_config(worktree, version, files, run)
    except (OSError, subprocess.TimeoutExpired) as error:
        return f"Prettier check (prettier@{version}) failed to run on plans/executions: {error}"
    if done.returncode == 0:
        return None
    detail = (done.stdout or done.stderr).strip()
    return f"Prettier check failed under prettier@{version} on {', '.join(files)}: {detail}"


def resume_refusal_lines(
    repo_dir: Path | None,
    intent: Mapping[str, object] | None,
    from_stage: str | None,
    confirm_adopt_plan: bool,
    retire_plans: Iterable[str],
    check_prettier: bool,
) -> list[str]:
    refusals: list[str] = []
    if intent is not None:
        slug = str(intent.get("slug") or "")
        notice, pick_err = plan_branch_pick_refusal(repo_dir, slug, from_stage, confirm_adopt_plan, retire_plans)
        if notice:
            print(notice)
        if pick_err:
            refusals.append(pick_err)
        if scope_err := intent_branch_scope_refusal(repo_dir, intent, from_stage):
            refusals.append(scope_err)
    if check_prettier and (prettier_err := prettier_check_refusal(repo_dir)):
        refusals.append(prettier_err)
    for line in refusals:
        print(line)
    return refusals
