from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

import harness_bootstrap
import check_beans
import harness_lock
import harness_root_guard
import harness_shell
import merge_queue_watcher_post as post_helper
import post_merge_prune
import stamp
from merge_queue_watcher_post import BeanUpdate, MergedPull, RepoApplyResult

HARNESS_ROOT = harness_bootstrap.ROOT
INSTALL_LOCK_NAME = "post-merge-install.lock"
INSTALL_LOCK_TIMEOUT = 3600.0
COVERAGE_FILE_RE = re.compile(r"^intent-coverage-(\d{4})-(.+)\.json$")
CI_RED_BEAN_RE = re.compile(r";\s*bean\s+(\S+)")

CmdRunner = Callable[[Sequence[str], Path], tuple[int, str, str]]


@dataclass
class _BatchCtx:
    root: Path
    repo: str
    runner: CmdRunner
    steps: list[str] = field(default_factory=list)
    alerts: list[str] = field(default_factory=list)
    touched: list[Path] = field(default_factory=list)

    @property
    def repo_name(self) -> str:
        return self.repo.rsplit("/", 1)[-1]


def _uv_py(script: str, *args: str) -> list[str]:
    return ["uv", "run", "python", script, *args]


def _lines(out: str, err: str) -> list[str]:
    return [line.strip() for line in f"{out}\n{err}".splitlines() if line.strip()]


def _first_detail(out: str, err: str, fallback: str) -> str:
    found = _lines(out, err)
    return found[0] if found else fallback


def _rel_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return str(path)


def _bean_ids_from_coverage(root: Path, slug: str) -> list[str]:
    todo_dir = root / "todo"
    if not todo_dir.is_dir():
        return []
    target_base = post_helper.base_slug(slug)
    found: list[str] = []
    for path in sorted(todo_dir.glob("intent-coverage-[0-9][0-9][0-9][0-9]-*.json")):
        match = COVERAGE_FILE_RE.match(path.name)
        if match and (match.group(2) == slug or post_helper.base_slug(match.group(2)) == target_base):
            found.append(match.group(1))
    return found


def find_beans_for_pr_and_coverage(root: Path, pr: MergedPull) -> list[Path]:
    paths = post_helper.find_beans_for_pr(root, pr)
    if paths:
        return paths
    beans_dir = root / ".beans"
    slug = post_helper.flow_slug(pr.head_ref)
    if not beans_dir.is_dir() or not slug:
        return []
    seen: set[Path] = set()
    for bean_id in _bean_ids_from_coverage(root, slug):
        for match in sorted(beans_dir.glob(f"*-{bean_id.zfill(4)}--*.md")):
            if match not in seen:
                seen.add(match)
                paths.append(match)
    return paths


def _run_gate(ctx: _BatchCtx, label: str, cmd: list[str], prefix: str, fallback: str) -> None:
    rc, out, err = ctx.runner(cmd, ctx.root)
    if rc == 0:
        ctx.steps.append(f"{label}:ok")
        return
    ctx.steps.append(f"{label}:exit-{rc}")
    matched = [line for line in _lines(out, err) if line.startswith(prefix)]
    ctx.alerts.extend(matched or [fallback.format(rc=rc)])


def _main_ci_step(ctx: _BatchCtx, prs: Sequence[MergedPull]) -> tuple[bool, str]:
    pr_args = [arg for pr in prs for arg in ("--pr", str(pr.number))]
    rc, out, err = ctx.runner(_uv_py(".agents/scripts/main_ci_check.py", "--repo", ctx.repo, *pr_args), ctx.root)
    found = _lines(out, err)
    if rc == 0:
        ctx.steps.append("main_ci_check:green")
        return True, "MAIN GREEN"
    if rc == 1 or any("MAIN RED" in line for line in found):
        ctx.steps.append("main_ci_check:red")
        red_lines = [line for line in found if line.startswith(("MAIN RED:", "HOLD LAUNCHES:"))]
        ctx.alerts.extend(red_lines or [f"MAIN RED: {ctx.repo} CI check failed (exit {rc})"])
        for line in red_lines:
            if (m := CI_RED_BEAN_RE.search(line)) and (cand := ctx.root / ".beans" / m.group(1)).is_file():
                ctx.touched.append(cand)
        return False, "MAIN RED"
    ctx.steps.append(f"main_ci_check:exit-{rc}")
    ctx.alerts.append(f"main CI unconfirmed for {ctx.repo}: {_first_detail(out, err, f'exit {rc}')}")
    return False, f"MAIN CI UNCONFIRMED (exit {rc})"


def _install_step(ctx: _BatchCtx) -> None:
    holon_cmd = _uv_py(".agents/skills/install_holon/scripts/install_holon.py", "--holon-only", "--no-sync")
    coh_cmd = _uv_py(".agents/skills/install_coherence/scripts/install_coherence.py", "--no-sync")
    cmd = {"holon-agentic-coder": holon_cmd, "holon-coherence": coh_cmd}.get(ctx.repo_name)
    if cmd is None:
        return
    lock_file = ctx.root / ".subagent" / INSTALL_LOCK_NAME
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    with harness_lock.exclusive_file_lock(lock_file, INSTALL_LOCK_TIMEOUT):
        rc, out, err = ctx.runner(cmd, ctx.root)
    ctx.steps.append(f"install_{ctx.repo_name}:ok" if rc == 0 else f"install_{ctx.repo_name}:exit-{rc}")
    if rc != 0:
        ctx.alerts.append(f"install failed for {ctx.repo_name}: {_first_detail(out, err, f'exit {rc}')}")


def _note_bean(ctx: _BatchCtx, bean_id: str, bean_path: Path, msg: str) -> BeanUpdate:
    rc, out, err = ctx.runner(_uv_py(".agents/scripts/stamp.py", "note", bean_id, msg), ctx.root)
    if rc != 0:
        ctx.alerts.append(f"stamp.py note failed for bean {bean_id}: {_first_detail(out, err, f'exit {rc}')}")
    ctx.touched.append(bean_path)
    return BeanUpdate(bean_id, "noted", bean_path)


def _process_bean(ctx: _BatchCtx, bean_path: Path, pr: MergedPull, ci_green: bool, ci_status: str) -> BeanUpdate:
    match = post_helper.BEAN_ID_FILE_RE.search(bean_path.name)
    bean_id = match.group(1) if match else bean_path.stem
    text = bean_path.read_text(encoding="utf-8")
    parsed = check_beans.parse_frontmatter(text)
    if parsed and parsed["fields"].get("status") in ("completed", "scrapped"):
        return BeanUpdate(bean_id, "already-closed", bean_path)
    slug = post_helper.flow_slug(pr.head_ref) or ""
    short_sha = pr.merge_commit[:7] if pr.merge_commit else "unknown"
    cov_cmd = _uv_py(
        ".agents/skills/holon_flow/scripts/intent_coverage.py",
        "--bean",
        bean_id,
        "--check-closure",
        "--pr",
        str(pr.number),
        "--root",
        str(ctx.root),
        *(["--slug", slug] if slug else []),
    )
    cov_rc, cov_out, cov_err = ctx.runner(cov_cmd, ctx.root)
    unticked, _ = post_helper.acceptance_checkbox_counts(text)
    if not ci_green:
        msg = f"PR #{pr.number} merged ({short_sha}); {ci_status}; bean kept open."
        return _note_bean(ctx, bean_id, bean_path, msg)
    if unticked > 0:
        msg = f"PR #{pr.number} merged ({short_sha}); {unticked} acceptance item(s) remain open."
        return _note_bean(ctx, bean_id, bean_path, msg)
    if cov_rc != 0:
        detail = _first_detail(cov_out, cov_err, f"intent_coverage exit {cov_rc}")
        ctx.alerts.append(f"bean {bean_id} kept open after PR #{pr.number}: {detail}")
        msg = f"PR #{pr.number} merged ({short_sha}); closure unverified ({detail})."
        return _note_bean(ctx, bean_id, bean_path, msg)
    res_line = f"Delivered via PR #{pr.number} (`{short_sha}`, `{pr.head_ref}`); coverage ledger verified."
    post_helper.set_resolution(bean_path, res_line)
    rc, out, err = ctx.runner(_uv_py(".agents/scripts/stamp.py", "status", bean_id, "completed"), ctx.root)
    if rc != 0:
        ctx.alerts.append(f"stamp.py status failed for bean {bean_id}: {_first_detail(out, err, f'exit {rc}')}")
        return BeanUpdate(bean_id, "noted", bean_path)
    ctx.touched.append(bean_path)
    return BeanUpdate(bean_id, "closed", bean_path)


def _prune_step(
    ctx: _BatchCtx,
    prs: Sequence[MergedPull],
    github: post_merge_prune.PullSource | None,
    processes: list[str] | None,
) -> tuple[bool, int]:
    if not prs:
        return False, 0
    if github is not None or processes is not None:
        rc = post_helper.prune_merged_prs(ctx.root, ctx.repo, prs, dry_run=False, github=github, processes=processes)
        ctx.steps.append("post_merge_prune:ok" if rc == 0 else f"post_merge_prune:exit-{rc}")
        return True, rc
    pr_args = [arg for pr in prs for arg in ("--pr", str(pr.number))]
    cmd = _uv_py(
        ".agents/scripts/post_merge_prune.py",
        "--repo",
        f"apps/{ctx.repo_name}",
        *pr_args,
        "--gh-repo",
        ctx.repo,
        "--harness-root",
        str(ctx.root),
        "--backup-dir",
        str(ctx.root / "todo" / "stale-worktree-backups"),
        "--no-sweep",
    )
    rc, out, err = ctx.runner(cmd, ctx.root)
    ctx.steps.append("post_merge_prune:ok" if rc == 0 else f"post_merge_prune:exit-{rc}")
    if rc != 0:
        ctx.alerts.append(f"post_merge_prune failed for {ctx.repo}: {_first_detail(out, err, f'exit {rc}')}")
    return True, rc


def _prioritise_and_commit(ctx: _BatchCtx, prs: Sequence[MergedPull]) -> None:
    triage = ctx.root / ".beans" / "bean-triage-prioritisation.md"
    pri_cmd = _uv_py(
        ".agents/skills/prioritise_beans/scripts/prioritise_beans.py",
        "--beans-dir",
        str(ctx.root / ".beans"),
        "--output",
        str(triage),
    )
    rc, out, err = ctx.runner(pri_cmd, ctx.root)
    ctx.steps.append("prioritise_beans:ok" if rc == 0 else f"prioritise_beans:exit-{rc}")
    if rc == 0:
        ctx.touched.append(triage)
    else:
        ctx.alerts.append(f"prioritise_beans failed: {_first_detail(out, err, f'exit {rc}')}")
    unique_paths = list(dict.fromkeys(_rel_path(ctx.root, p) for p in ctx.touched))
    if not unique_paths:
        ctx.steps.append("harness_commit:skipped")
        return
    msg = f"docs(post-merge): process {ctx.repo_name} {', '.join(f'#{p.number}' for p in prs)}"
    c_rc, c_out, c_err = ctx.runner(_uv_py(".agents/scripts/harness_commit.py", msg, *unique_paths), ctx.root)
    if c_rc == 0:
        ctx.steps.append("harness_commit:ok")
    elif "nothing to commit" in f"{c_out}\n{c_err}".lower():
        ctx.steps.append("harness_commit:noop")
    else:
        ctx.steps.append(f"harness_commit:exit-{c_rc}")
        ctx.alerts.append(f"harness_commit failed: {_first_detail(c_out, c_err, f'exit {c_rc}')}")


def apply_post_merge_batch(
    root: Path,
    repo: str,
    prs: Sequence[MergedPull],
    *,
    dry_run: bool = False,
    github: post_merge_prune.PullSource | None = None,
    processes: list[str] | None = None,
    stamp_fn: Callable[[], str] = stamp.current_stamp,
    cmd_runner: CmdRunner | None = None,
) -> RepoApplyResult:
    if dry_run or (cmd_runner is None and not (root / ".agents" / "scripts").is_dir()):
        return post_helper.apply_repo_batch(
            root, repo, prs, dry_run=dry_run, github=github, processes=processes, stamp_fn=stamp_fn
        )
    if refusal := harness_root_guard.real_workspace_refusal("merge_queue_watcher", "--root", root):
        raise RuntimeError(refusal)
    ctx = _BatchCtx(root=root, repo=repo, runner=cmd_runner or harness_shell.run_cmd)
    sync_cmd = _uv_py(".agents/scripts/sync_main.py", str(root / "apps" / ctx.repo_name / "main"))
    s_rc, s_out, s_err = ctx.runner(sync_cmd, root)
    if s_rc != 0:
        ctx.steps.append(f"sync_main:exit-{s_rc}")
        ctx.alerts.append(f"sync_main failed for {repo}: {_first_detail(s_out, s_err, f'exit {s_rc}')}")
        return RepoApplyResult(repo, [], False, 1, alerts=ctx.alerts, steps=ctx.steps)
    ctx.steps.append("sync_main:ok")
    ci_green, ci_status = _main_ci_step(ctx, prs)
    req_cmd = _uv_py(".agents/scripts/check_required_checks.py", "--repo", repo)
    req_fb = f"REQUIRED CHECKS MISSING: {repo} (exit {{rc}})"
    _run_gate(ctx, "check_required_checks", req_cmd, "REQUIRED CHECKS", req_fb)
    ty_cmd = _uv_py(".agents/scripts/check_ty_pins.py", "--repo", "harness", "--repo", ctx.repo_name)
    _run_gate(ctx, "check_ty_pins", ty_cmd, "TY PIN", f"TY PIN check failed for {ctx.repo_name} (exit {{rc}})")
    _install_step(ctx)
    updates: list[BeanUpdate] = []
    for pr in prs:
        beans = find_beans_for_pr_and_coverage(root, pr)
        if not beans:
            ctx.alerts.append(f"PR #{pr.number} ({pr.head_ref}): no bean identified; skipped bean closure")
            continue
        updates.extend(_process_bean(ctx, b, pr, ci_green, ci_status) for b in beans)
    pruned, prune_exit = _prune_step(ctx, prs, github, processes)
    _prioritise_and_commit(ctx, prs)
    return RepoApplyResult(
        repo, updates, pruned, prune_exit, alerts=ctx.alerts, steps=ctx.steps, main_ci_state=ci_status
    )
