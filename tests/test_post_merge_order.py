import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / ".agents" / "skills"
SYNC = "uv run python .agents/scripts/sync_main.py"
HAC, COH = "apps/holon-agentic-coder/main", "apps/holon-coherence/main"
HOLON = "uv run python .agents/skills/install_holon/scripts/install_holon.py"
COHERENCE = "uv run python .agents/skills/install_coherence/scripts/install_coherence.py"


def text_of(skill: str) -> str:
    return (SKILLS / skill / "SKILL.md").read_text(encoding="utf-8")


def commands_of(skill: str) -> list[str]:
    blocks = re.findall(r"```bash\n(.*?)```", text_of(skill), re.DOTALL)
    return [line.strip() for block in blocks for line in block.splitlines() if not line.startswith("#")]


def moving(commands: list[str]) -> list[str]:
    return [line for line in commands if "sync_main.py" in line or "/install_" in line]


def test_fast_forward_and_installation_are_one_line_for_every_kind_of_batch() -> None:
    assert moving(commands_of("post_pr_merge")) == [
        f"{SYNC} {HAC} && {HOLON} --holon-only --no-sync",
        f"{SYNC} {COH} && {COHERENCE} --no-sync",
        f"{SYNC} {HAC} {COH} && {HOLON} --all --no-sync",
    ]


def test_they_come_after_the_ci_check() -> None:
    commands = commands_of("post_pr_merge")
    ci = next(index for index, line in enumerate(commands) if "main_ci_check.py" in line)
    assert all(commands.index(line) > ci for line in moving(commands))


def test_no_command_moves_a_main_worktree_past_the_check() -> None:
    for skill in ("post_pr_merge", "clean_workspace", "clean_branches"):
        assert not [line for line in commands_of(skill) if re.search(r"\bgit (-C \S+ )?(pull|merge)\b", line)]


def test_the_cleanup_skills_move_only_the_harness_checkout() -> None:
    for skill in ("clean_workspace", "clean_branches"):
        assert moving(commands_of(skill)) == [f"{SYNC} ."]


def test_a_postponed_batch_is_neither_installed_by_hand_nor_reported_done() -> None:
    skill = " ".join(text_of("post_pr_merge").split())
    for rule in (
        "do not fast-forward by hand and do not install",
        "Do not report the queue entry with `--done`",
        "when Step 2 is postponed, wait with it",
        "**Who runs the line again**",
    ):
        assert rule in skill


def git(folder: Path, *arguments: str) -> str:
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *arguments]
    return subprocess.run(command, cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


def test_the_cleanup_leaves_the_main_worktrees_where_they_are(tmp_path: Path) -> None:
    root, programs = tmp_path / "root", tmp_path / "bin"
    scripts = root / ".agents"
    root.mkdir()
    subprocess.run(["cp", "-R", str(ROOT / ".agents"), str(scripts)], check=True)
    git(root, "init", "-q", "-b", "main")
    before = {}
    for name in ("holon-agentic-coder", "holon-coherence"):
        origin, target = tmp_path / "origin" / name, root / "apps" / name
        origin.mkdir(parents=True)
        target.mkdir(parents=True)
        git(origin, "init", "-q", "-b", "main")
        git(origin, "commit", "-q", "--allow-empty", "-m", "first")
        git(target, "clone", "-q", "--bare", str(origin), ".git")
        git(target / ".git", "config", "remote.origin.fetch", "+refs/heads/*:refs/remotes/origin/*")
        git(target / ".git", "worktree", "add", "-q", str(target / "main"), "main")
        git(origin, "commit", "-q", "--allow-empty", "-m", "second")
        before[target / "main"] = git(target / "main", "rev-parse", "HEAD")
    programs.mkdir()
    (programs / "gh").write_text("#!/bin/sh\necho '[]'\n")
    (programs / "gh").chmod(0o755)
    environment = {**os.environ, "HOME": str(tmp_path), "PATH": f"{programs}{os.pathsep}{os.environ['PATH']}"}
    command = [sys.executable, str(scripts / "skills/clean_workspace/scripts/clean_workspace.py"), "--git-only"]
    done = subprocess.run(command, cwd=root, env=environment, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr
    assert done.stdout.count("Auditing holon-") == 2 and "FETCH FAILED" not in done.stdout
    for worktree, head in before.items():
        assert git(worktree, "rev-parse", "HEAD") == head != git(worktree, "rev-parse", "origin/main")
