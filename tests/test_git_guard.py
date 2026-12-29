import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import git_guard
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = REPO_ROOT / ".agents" / "scripts"
WRAPPER = REPO_ROOT / ".agents" / "bin" / "git"
HARNESS = "/work/harness"
MAIN_CODER = "/work/harness/apps/holon-agentic-coder/main"
MAIN_COHERENCE = "/work/harness/apps/holon-coherence/main"
FLOW = "/work/harness/apps/holon-agentic-coder/flow-some-slug"

BLOCKED = [
    "git stash",
    "git stash pop",
    "git -C apps/x stash list",
    "cd /tmp && git stash push -m wip",
    "git commit --no-verify -m msg",
    "git push --no-verify",
    "git commit -n -m msg",
    "git add -A",
    "git add --all",
    "git add .",
    "git add -- .",
    "git add a.md && git add .",
    "git push --force origin branch",
    "git push -f origin branch",
    "git push --force-with-lease origin branch",
    "git push --force-with-lease=branch origin branch",
    "git push origin +branch",
    "git push -fu origin branch",
    "git push --force-with-lease origin I-a/E-b/calibrated",
    "git push --force-with-lease=I-a/E-b/calibrated origin I-a/E-b/calibrated",
    "git push --force-with-lease=I-a/E-b/calibrated: origin I-a/E-b/calibrated",
    "git push --force-with-lease=I-a/E-b/other:113e893fdc1d origin I-a/E-b/other",
    "git push --force-with-lease=calibrated:113e893fdc1d origin calibrated",
    "git push --force-with-lease=main:113e893fdc1d origin main",
    "git push --force-with-lease=feature/calibrated:113e893fdc1d origin feature/calibrated",
    "git push --force-with-lease=I-a/E-b/calibrated:113e893fdc1d --force origin I-a/E-b/calibrated",
    "git push -f --force-with-lease=I-a/E-b/calibrated:113e893fdc1d origin I-a/E-b/calibrated",
    "git push --force-with-lease=I-a/E-b/calibrated:113e893fdc1d origin +I-a/E-b/calibrated",
    "git push --force-with-lease=I-a/E-b/calibrated:113e893fdc1d origin HEAD:main",
    "git push --force-with-lease=I-a/E-b/calibrated:113e893fdc1d origin main",
    "bash -c 'git stash'",
    "echo ok; git stash",
    "echo $(git stash)",
    "GIT_EDITOR=true git stash",
    "git -C /work/harness/apps/holon-agentic-coder/main commit -m x",
    "git -C /work/harness/apps/holon-coherence/main checkout -b other",
    "git -C apps/holon-agentic-coder/main switch other",
    "git -C apps/holon-agentic-coder/main reset --hard origin/main",
    "git -C apps/holon-coherence/main merge origin/main",
    "git -C apps/holon-coherence/main rebase origin/main",
    "git -C apps/holon-agentic-coder/main add file.py",
    "git -C apps/holon-agentic-coder/main pull origin main",
    "cd apps/holon-agentic-coder/main && git commit -m x",
]

ALLOWED = [
    "git push --force-with-lease=I-a/E-b/calibrated:113e893fdc1d origin HEAD:I-a/E-b/calibrated",
    "git push --force-with-lease=refs/heads/P-a/E-b/calibrated:113e893fdc1d12 origin HEAD:P-a/E-b/calibrated",
    "git push --force-with-lease=origin/I-a/E-b/calibrated:113e893 origin 206248c67eb8:I-a/E-b/calibrated",
    "git status",
    "git diff --stat",
    "git add .agents/scripts/git_guard.py tests/test_git_guard.py",
    "git add -u",
    "git add apps/foo/.",
    "git commit -m 'fix: block git stash and --no-verify'",
    "git commit -m \"$(cat <<'EOF'\nfeat: x\n\nnever git stash, never git add . or --no-verify\nEOF\n)\"",
    "echo 'git stash is banned'",
    "git push origin branch",
    "git push -u origin branch",
    "git fetch origin",
    "git stash-list-is-not-a-command-but-a-path",
    "git -C /work/harness/apps/holon-agentic-coder/flow-x commit -m x",
    "git -C /work/harness/apps/holon-agentic-coder/flow-x push origin HEAD",
    "git -C /work/harness/apps/holon-agentic-coder/flow-x merge origin/main",
    "git -C /work/harness/apps/holon-agentic-coder/flow-x fetch origin",
    "git -C apps/holon-agentic-coder/main worktree add ../flow-new -b flow-new origin/main",
    "git -C apps/holon-agentic-coder/main worktree remove ../flow-old",
    "git -C apps/holon-agentic-coder/main fetch origin",
    "git -C apps/holon-agentic-coder/main merge --ff-only origin/main",
    "git -C apps/holon-coherence/main pull --ff-only origin main",
    "git -C apps/holon-agentic-coder/main rev-parse HEAD",
    "git -C apps/holon-agentic-coder/main status --porcelain",
    "git -C apps/holon-agentic-coder/main log --oneline",
    "git pull --rebase origin docs/harness-20261127",
    "git rebase origin/main",
    "cd apps/holon-agentic-coder/flow-x && git commit -m x",
]

RUNS_IN_MAIN = [
    "cd apps/holon-agentic-coder/main && python scripts/check_shallow_wrappers.py",
    "cd apps/holon-agentic-coder/main && python3 -c 'print(1)'",
    "cd apps/holon-agentic-coder/main; uv run pytest",
    "cd apps/holon-coherence/main && uv run python -m holon_coherence.benchmark",
    "cd apps/holon-coherence/main/tests && pytest -q",
    "cd apps/holon-agentic-coder/main && make lint",
    "cd apps/holon-agentic-coder/main && uv sync",
    "cd apps/holon-agentic-coder/main && ./scripts/pre_commit_check.py",
    "cd apps/holon-agentic-coder/main && bash scripts/build.sh",
    "pushd apps/holon-agentic-coder/main && uv run pytest",
    "cd apps && cd holon-agentic-coder/main && python3 scripts/x.py",
    "cd /work/harness/apps/holon-agentic-coder/flow-x && cd ../main && uv run pytest",
    "uv --project apps/holon-agentic-coder/main run python scripts/check_shallow_wrappers.py",
    "uv run --project apps/holon-agentic-coder/main python scripts/check_shallow_wrappers.py",
    "uv run --project=apps/holon-coherence/main pytest",
    "uv --directory /work/harness/apps/holon-coherence/main run pytest",
    "uv run --directory apps/holon-coherence/main pytest",
    "uv sync --project apps/holon-agentic-coder/main",
    "uv run python apps/holon-agentic-coder/main/scripts/check_shallow_wrappers.py",
    "uv run --no-sync python3 apps/holon-agentic-coder/main/scripts/check_shallow_wrappers.py --json",
    "uv run --script apps/holon-agentic-coder/main/scripts/x.py",
    "python3 apps/holon-agentic-coder/main/scripts/check_shallow_wrappers.py",
    "python3.13 -u /work/harness/apps/holon-coherence/main/scripts/measure.py",
    "uv run pytest apps/holon-agentic-coder/main/apps/sandbox-executor/tests",
    "uv run pytest -q apps/holon-coherence/main/tests/test_x.py::test_y",
    "uv run pytest --rootdir=apps/holon-coherence/main",
    "python -m pytest apps/holon-coherence/main/tests",
    "uv run python -m pytest apps/holon-coherence/main/tests",
    "make -C apps/holon-agentic-coder/main lint",
    "make -Capps/holon-agentic-coder/main lint",
    "make --directory=apps/holon-agentic-coder/main lint",
    "apps/holon-agentic-coder/main/scripts/check_shallow_wrappers.py",
    "/work/harness/apps/holon-agentic-coder/main/.venv/bin/python -c 'print(1)'",
    "bash apps/holon-agentic-coder/main/scripts/build.sh",
    "sh -e apps/holon-coherence/main/scripts/build.sh",
    "timeout 60 uv run pytest apps/holon-coherence/main/tests",
    "timeout -k 5 60 python3 apps/holon-coherence/main/scripts/measure.py",
    "env FOO=1 python3 apps/holon-coherence/main/scripts/measure.py",
    "FOO=1 uv run --project apps/holon-coherence/main pytest",
    "git status && uv run --project apps/holon-coherence/main pytest",
    "echo $(python3 apps/holon-coherence/main/scripts/count.py)",
    "bash -c 'cd apps/holon-coherence/main && uv run pytest'",
    "git -C apps/holon-agentic-coder/main log --oneline | python3 apps/holon-agentic-coder/main/scripts/count.py",
]

ALLOWED_AROUND_MAIN = [
    "uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main",
    "uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main apps/holon-coherence/main",
    "uv run python .agents/scripts/check_main_worktrees.py",
    "python3 .agents/scripts/check_main_worktrees.py apps/holon-agentic-coder/main",
    "uv run python .agents/scripts/main_ci_check.py --repo Holon-Agentic-Coder/holon-coherence --pr 159",
    "uv run python .agents/scripts/post_merge_prune.py --repo apps/holon-agentic-coder --pr 690 --no-sweep",
    "uv run python .agents/scripts/pr_readiness.py --target-dir apps/holon-agentic-coder/main 690",
    "uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py todo/intent.json "
    "--target-worktree apps/holon-agentic-coder/main",
    "uv run python tool.py --project apps/holon-agentic-coder/main",
    "uv tool install --force --reinstall --editable apps/holon-agentic-coder/main/apps/sandbox-executor",
    "uv tool install --force --reinstall --editable apps/holon-coherence/main",
    "cd apps/holon-coherence/main && uv tool install --force --reinstall --editable .",
    "git -C apps/holon-agentic-coder/main fetch --no-write-fetch-head origin +refs/heads/main:refs/remotes/origin/main",
    "git -C apps/holon-agentic-coder/main merge --ff-only origin/main",
    "git -C apps/holon-coherence/main pull --ff-only origin main",
    "cd apps/holon-coherence/main && git pull --ff-only origin main",
    "cd apps/holon-agentic-coder/main && git fetch origin && git merge --ff-only origin/main",
    "git -C apps/holon-agentic-coder/main worktree add --detach ../measure-wrappers origin/main",
    "git -C apps/holon-agentic-coder/main worktree list",
    "git -C apps/holon-agentic-coder/main show HEAD:scripts/check_shallow_wrappers.py",
    "git -C apps/holon-agentic-coder/main log --oneline -5",
    "git -C apps/holon-agentic-coder/main status --porcelain",
    "git -C apps/holon-agentic-coder/main rev-parse HEAD",
    "cd apps/holon-agentic-coder/main && git log -1 && git status && git rev-parse HEAD && git show --stat",
    "cat apps/holon-agentic-coder/main/pyproject.toml",
    "ls apps/holon-agentic-coder/main",
    "cd apps/holon-agentic-coder/main && ls && wc -l scripts/*.py",
    "rg -n pattern apps/holon-agentic-coder/main/apps",
    "grep -c python apps/holon-coherence/main/README.md",
    "echo 'cd apps/holon-agentic-coder/main && uv run pytest'",
    "git commit -m 'never run uv run --project apps/holon-agentic-coder/main pytest'",
    "cd apps/holon-agentic-coder/measure-wrappers && uv run python scripts/check_shallow_wrappers.py",
    "cd apps/holon-agentic-coder/flow-some-slug && uv run pytest apps/sandbox-executor/tests",
    "uv run --project apps/holon-agentic-coder/flow-some-slug pytest",
    "uv run pytest tests/test_git_guard.py tests/test_invariant_registry.py",
    "uv run pytest -k main tests/test_sync_main.py",
    "uv run python -m pytest tests -q",
    "uv run python -c 'print(\"apps/holon-agentic-coder/main\")'",
    "uv run python .agents/scripts/harness_commit.py 'harness: guard' .agents/scripts/git_guard.py",
    "uv run python .agents/scripts/stamp.py note 0839 'ran in apps/holon-agentic-coder/main'",
    "python3 .agents/scripts/install_git_hooks.py",
    "npx prettier --write .agents/rules.md",
    "make -C docs html",
    "timeout 600 uv run pytest tests",
    "cd /work/harness && uv run pytest",
    "holon flow todo/intent.json",
    "docker buildx bake -f apps/holon-agentic-coder/main/docker-bake.hcl",
    "gh pr view 690 --repo Holon-Agentic-Coder/holon-agentic-coder",
]


@pytest.mark.parametrize("command", RUNS_IN_MAIN)
def test_running_a_script_in_a_main_worktree_is_refused_and_names_a_detached_worktree(command) -> None:
    reason = git_guard.check_command(command, HARNESS)
    assert reason is not None
    assert "throwaway detached worktree" in reason
    assert "worktree add --detach" in reason


@pytest.mark.parametrize("command", ALLOWED_AROUND_MAIN)
def test_read_only_fast_forward_and_install_commands_around_main_still_pass(command) -> None:
    assert git_guard.check_command(command, HARNESS) is None


@pytest.mark.parametrize(
    "command", ["python3 scripts/x.py", "uv run pytest", "pytest", "make lint", "./scripts/x.py", "uv sync"]
)
def test_a_runner_with_a_main_worktree_as_cwd_is_refused(command) -> None:
    assert git_guard.check_command(command, MAIN_CODER) is not None
    assert git_guard.check_command(command, MAIN_COHERENCE + "/tests") is not None
    assert git_guard.check_command(command, FLOW) is None
    assert git_guard.check_command(f"cd {FLOW} && {command}", MAIN_CODER) is None


def test_the_post_merge_skill_commands_pass_from_the_harness_root() -> None:
    skill = (REPO_ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    fenced = [block.split("\n", 1)[1] for block in skill.split("```bash")[1:]]
    commands = [line for block in fenced for line in block.split("```", 1)[0].splitlines() if line.strip()]
    assert any("sync_main.py apps/holon-agentic-coder/main" in command for command in commands)
    refused = [command for command in commands if git_guard.check_command(command, str(REPO_ROOT)) is not None]
    assert refused == []


def test_the_post_merge_skill_names_the_sources_of_an_issue_note_figure() -> None:
    skill = (REPO_ROOT / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    assert "execution or calibration record" in " ".join(skill.split())
    assert "audit snapshot" in skill
    assert "never a fresh run in a `main` worktree" in " ".join(skill.split())


def test_hook_refuses_a_script_run_in_a_main_worktree() -> None:
    result = run_hook("uv run --project apps/holon-agentic-coder/main pytest", HARNESS)
    assert result.returncode == 2
    assert "throwaway detached worktree" in result.stderr
    assert run_hook("uv run python .agents/scripts/sync_main.py apps/holon-agentic-coder/main", HARNESS).returncode == 0


@pytest.mark.parametrize("command", BLOCKED)
def test_blocked_forms(command) -> None:
    assert git_guard.check_command(command, HARNESS) is not None


@pytest.mark.parametrize("command", ALLOWED)
def test_allowed_forms(command) -> None:
    assert git_guard.check_command(command, HARNESS) is None


LINKED_CLONES = [
    "git clone apps/holon-agentic-coder /tmp/x",
    "git clone -q --no-checkout apps/holon-coherence /tmp/x",
    "git clone /work/harness/apps/holon-agentic-coder/main /tmp/x",
    "git clone apps/holon-agentic-coder/.git /tmp/x",
    "git clone --local apps/holon-agentic-coder /tmp/x",
    "git clone --bare apps/holon-agentic-coder /tmp/x",
    "git clone --mirror apps/holon-agentic-coder /tmp/x",
    "git clone --depth 1 apps/holon-agentic-coder /tmp/x",
    "git clone --reference /tmp/other apps/holon-agentic-coder /tmp/x",
    "git clone -b main --depth 1 apps/holon-agentic-coder /tmp/x",
    "git clone -bs apps/holon-agentic-coder /tmp/x",
    "git clone --reference apps/holon-coherence apps/holon-agentic-coder /tmp/x",
    "git -C apps/holon-agentic-coder/main clone . /tmp/x",
    "git -C /work/harness/apps/holon-agentic-coder/main clone . /tmp/x",
    "cd apps/holon-agentic-coder/main && git clone . /tmp/x",
    "cd apps && git clone ./holon-coherence /tmp/x",
    "cd /tmp && git clone ../work/harness/apps/holon-agentic-coder x",
]

UNLINKED_CLONES = [
    "git clone --shared apps/holon-agentic-coder /tmp/x",
    "git clone -s apps/holon-agentic-coder /tmp/x",
    "git clone -qs apps/holon-agentic-coder /tmp/x",
    "git clone --no-hardlinks apps/holon-agentic-coder /tmp/x",
    "git clone --no-local apps/holon-agentic-coder /tmp/x",
    "git clone file:///work/harness/apps/holon-agentic-coder /tmp/x",
    "git clone https://github.com/Holon-Agentic-Coder/holon-agentic-coder.git /tmp/x",
    "git clone --bare git@github.com:Holon-Agentic-Coder/holon-agentic-coder.git apps/holon-agentic-coder/.git",
    "git clone apps/holon-agentic-coder-ref-metadata/docs-x /tmp/x",
    "git clone /tmp/origin /tmp/x",
]


@pytest.mark.parametrize("command", LINKED_CLONES)
def test_a_clone_that_links_the_objects_of_a_target_repository_is_refused(command) -> None:
    reason = git_guard.check_command(command, HARNESS)
    assert reason is not None
    assert "--shared or --no-hardlinks" in reason


@pytest.mark.parametrize("command", UNLINKED_CLONES)
def test_a_clone_that_links_no_object_of_a_target_repository_passes(command) -> None:
    assert git_guard.check_command(command, HARNESS) is None


def test_the_wrapper_refuses_a_linked_clone_through_a_symbolic_link(tmp_path: Path) -> None:
    target = tmp_path / "apps" / "holon-agentic-coder"
    target.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(target)], check=True)
    (tmp_path / "short").symlink_to(target)
    refused = run_wrapper(["clone", "-q", "short", "copy"], tmp_path)
    assert refused.returncode == 1
    assert "--shared or --no-hardlinks" in refused.stderr
    assert not (tmp_path / "copy").exists()
    assert run_wrapper(["clone", "-q", "--shared", "short", "copy"], tmp_path).returncode == 0


def test_cwd_inside_main_worktree_blocks_mutation() -> None:
    assert git_guard.check_command("git commit -m x", MAIN_CODER) is not None
    assert git_guard.check_command("git checkout other", MAIN_COHERENCE + "/src") is not None
    assert git_guard.check_command("git pull --ff-only origin main", MAIN_CODER) is None
    assert git_guard.check_command("git merge --ff-only origin/main", MAIN_COHERENCE) is None
    assert git_guard.check_command("git status", MAIN_CODER) is None


def test_cd_out_of_main_worktree_allows_mutation() -> None:
    assert git_guard.check_command("cd /work/harness && git commit -m x", MAIN_CODER) is None


def test_rebase_blocked_in_flow_worktree_by_path() -> None:
    assert git_guard.check_command("git rebase origin/main", FLOW) is not None
    assert git_guard.check_command("git pull --rebase", FLOW) is not None
    assert git_guard.check_command("git -C " + FLOW + " rebase origin/main", HARNESS) is not None
    assert git_guard.check_command("git merge origin/main", FLOW) is None


@pytest.fixture
def repository(tmp_path: Path) -> Callable[[str], str]:
    def create(branch: str) -> str:
        path = tmp_path / branch.replace("/", "_")
        path.mkdir()
        subprocess.run(["git", "init", "-q", "-b", branch, str(path)], check=True)
        return str(path)

    return create


@pytest.mark.parametrize("branch", ["I-1795-slug/P-1795-X/_", "I-1795-slug/_", "flow-slug"])
def test_rebase_blocked_on_flow_branch_by_name(repository, branch) -> None:
    path = repository(branch)
    assert git_guard.check_command("git rebase origin/main", path) is not None


def test_rebase_allowed_on_harness_branch(repository) -> None:
    path = repository("docs/harness-20261127")
    assert git_guard.check_command("git rebase origin/main", path) is None


def run_hook(
    command: str, cwd: str | Path, environment: dict[str, str] | None = None
) -> subprocess.CompletedProcess[str]:
    payload = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": cwd}
    return subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "git_guard.py"), "--hook"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={**os.environ, **(environment or {})},
        check=False,
    )


def test_hook_exits_two_with_reason_on_violation() -> None:
    result = run_hook("git stash", HARNESS)
    assert result.returncode == 2
    assert "git stash" in result.stderr


def test_hook_exits_zero_on_clean_command_and_other_tools() -> None:
    assert run_hook("git status", HARNESS).returncode == 0
    other = subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "git_guard.py"), "--hook"],
        input=json.dumps({"tool_name": "Read", "tool_input": {"command": "git stash"}}),
        capture_output=True,
        text=True,
        check=False,
    )
    assert other.returncode == 0


def test_hook_bypass_is_environment_only() -> None:
    assert run_hook("git stash", HARNESS, {"HOLON_GIT_GUARD_BYPASS": "1"}).returncode == 0


def test_project_settings_register_the_hook() -> None:
    settings = json.loads((REPO_ROOT / ".claude" / "settings.json").read_text())
    entries = settings["hooks"]["PreToolUse"]
    bash_commands = [
        hook["command"] for entry in entries if re.fullmatch(entry["matcher"], "Bash") for hook in entry["hooks"]
    ]
    repl_commands = [
        hook["command"] for entry in entries if re.fullmatch(entry["matcher"], "REPL") for hook in entry["hooks"]
    ]
    hook_line = re.compile(r"git_guard\.py\" --hook( \|\| exit 2)?$")
    assert any(hook_line.search(command) for command in bash_commands)
    assert any(hook_line.search(command) for command in repl_commands)
    session_commands = [hook["command"] for entry in settings["hooks"]["SessionStart"] for hook in entry["hooks"]]
    assert any("git_guard.py" in command and "--session-env" in command for command in session_commands)


@pytest.fixture
def wrapper_repository(tmp_path: Path) -> Path:
    path = tmp_path / "work"
    path.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "scratch", str(path)], check=True)
    return path


def run_wrapper(arguments: list[str], cwd: str | Path) -> subprocess.CompletedProcess[str]:
    environment = {key: value for key, value in os.environ.items() if key != "HOLON_GIT_GUARD_BYPASS"}
    environment["PATH"] = f"{WRAPPER.parent}:{environment['PATH']}"
    return subprocess.run(
        [str(WRAPPER), *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        env=environment,
        check=False,
        timeout=60,
    )


@pytest.mark.parametrize(
    "arguments",
    [["stash"], ["add", "-A"], ["add", "."], ["commit", "--no-verify", "-m", "x"], ["push", "--force"], ["push", "-f"]],
)
def test_wrapper_refuses_forbidden_forms(wrapper_repository, arguments) -> None:
    result = run_wrapper(arguments, wrapper_repository)
    assert result.returncode == 1
    assert "git-guard blocked" in result.stderr


def test_wrapper_passes_allowed_forms_to_real_git(wrapper_repository) -> None:
    (wrapper_repository / "a.txt").write_text("a")
    assert run_wrapper(["add", "a.txt"], wrapper_repository).returncode == 0
    status = run_wrapper(["status", "--porcelain"], wrapper_repository)
    assert status.returncode == 0
    assert "A  a.txt" in status.stdout


def test_wrapper_passes_over_the_guard_of_another_checkout(
    tmp_path: Path, wrapper_repository: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    other = tmp_path / "other" / ".agents"
    shutil.copytree(WRAPPER.parent, other / "bin")
    shutil.copytree(SCRIPT_DIR, other / "scripts", ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setenv("PATH", f"{other / 'bin'}:{os.environ['PATH']}")
    assert run_wrapper(["status", "--porcelain"], wrapper_repository).returncode == 0


def test_wrapper_refuses_mutation_in_main_worktree(wrapper_repository) -> None:
    result = run_wrapper(["-C", "/work/harness/apps/holon-agentic-coder/main", "commit", "-m", "x"], wrapper_repository)
    assert result.returncode == 1


def run_repl_hook(
    code: str, cwd: str | Path, environment: dict[str, str] | None = None, field: str = "code"
) -> subprocess.CompletedProcess[str]:
    payload = {"tool_name": "REPL", "tool_input": {field: code}, "cwd": str(cwd)}
    return subprocess.run(
        [sys.executable, str(SCRIPT_DIR / "git_guard.py"), "--hook"],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        env={**os.environ, **(environment or {})},
        check=False,
    )


REPL_BLOCKED = [
    "await $`git stash`;",
    "await $`git commit --no-verify -m 'msg'`.text();",
    "await $`git commit -n -m 'msg'`;",
    "await $`git add -A`;",
    "await $`git add .`;",
    "await $`git push --force origin branch`;",
    "await $`git push -f origin branch`;",
    f"await $`git -C {FLOW} rebase origin/main`;",
    'await $("git stash");',
    "await $('git add .');",
    "await $(`git commit --no-verify -m x`);",
    "await $`cd apps/holon-agentic-coder/main && uv run pytest`;",
    "await $`echo ${await $`git stash`}`;",
    'await $`git -C ${"apps/holon-agentic-coder/main"} commit -m x`;',
]

REPL_ALLOWED = [
    "await $`git status`;",
    "await $`git commit -m 'never git stash or --no-verify'`;",
    'const msg = "git stash"; await $`git commit -m ${msg}`;',
    "// await $`git stash`;\nawait $`git diff --stat`;",
    f"await $`git -C {FLOW} merge origin/main`;",
    'await $("git status");',
]


@pytest.mark.parametrize("code", REPL_BLOCKED)
def test_repl_hook_refuses_forbidden_forms(code: str) -> None:
    result = run_repl_hook(code, HARNESS)
    assert result.returncode == 2
    assert "git-guard blocked" in result.stderr


@pytest.mark.parametrize("code", REPL_ALLOWED)
def test_repl_hook_allows_safe_forms(code: str) -> None:
    assert run_repl_hook(code, HARNESS).returncode == 0


def test_repl_hook_blocks_flow_branch_rebase_by_branch_name(repository) -> None:
    path = repository("I-1795-slug/P-1795-X/_")
    result = run_repl_hook("await $`git rebase origin/main`;", path)
    assert result.returncode == 2
    assert "rebasing a flow branch" in result.stderr


def test_session_env_prepends_git_guard_bin_to_path(tmp_path: Path, wrapper_repository: Path) -> None:
    env_file = tmp_path / "claude.env"
    env = {key: value for key, value in os.environ.items() if key != "HOLON_GIT_GUARD_BYPASS"}
    env["CLAUDE_ENV_FILE"] = str(env_file)
    for _ in range(2):
        done = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "git_guard.py"), "--session-env"],
            capture_output=True,
            text=True,
            env=env,
            check=False,
        )
        assert done.returncode == 0
    lines = env_file.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 1
    assert str(WRAPPER.parent) in lines[0]
    shell_check = subprocess.run(
        ["sh", "-c", f'. "{env_file}" && git stash'],
        cwd=wrapper_repository,
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )
    assert shell_check.returncode == 1
    assert "git-guard blocked" in shell_check.stderr


def test_direct_git_commit_on_harness_repo_is_refused_unless_via_harness_commit(tmp_path: Path) -> None:
    repo = tmp_path / "harness"
    (repo / ".agents" / "scripts").mkdir(parents=True)
    (repo / ".agents" / "scripts" / "harness_commit.py").write_text("#!/usr/bin/env python3\n")
    subprocess.run(["git", "init", "-q", "-b", "docs/harness-test", str(repo)], check=True)
    flow_wt = repo / "apps" / "holon-agentic-coder" / "flow-demo"
    flow_wt.mkdir(parents=True)

    assert "harness_commit.py" in (git_guard.check_command("git commit -m direct", str(repo)) or "")
    assert run_hook("git commit -m direct", str(repo)).returncode == 2
    assert run_hook("git commit -m ok", str(repo), {"HOLON_HARNESS_COMMIT": "1"}).returncode == 0
    assert run_wrapper(["commit", "-m", "direct"], str(repo)).returncode == 1
    assert git_guard.check_command("git commit -m flow", str(flow_wt)) is None
