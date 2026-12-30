import json
import os
import socket
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SECOND_FLOW = "4711 /opt/tools/holon/bin/python -m sandbox_executor.cli flow other.json"
OWN_WRAPPER = "4712 uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py mine.json"
SKILLS = ".agents/skills"
INSTALLERS = {
    "holon-agentic-coder": [f"{SKILLS}/install_holon/scripts/install_holon.py", "--holon-only", "--skip-images"],
    "holon-coherence": [f"{SKILLS}/install_coherence/scripts/install_coherence.py", "--skip-image"],
}
LAUNCH = """
import sys
from pathlib import Path
sys.path[:0] = [".agents/scripts", ".agents/skills/holon_flow/scripts"]
import runner_image
stale = [True, True, False]
print(runner_image.stale_runner_image_refusal(
    "claude-agent",
    check=lambda image: runner_image.RunnerImageState(image, "a" * 40, "b" * 40, stale.pop(0)),
    probe=lambda: True,
    lock_path=Path("rebuild.lock"),
))
"""


def git(folder: Path, *arguments: str) -> str:
    command = ["git", "-c", "user.name=t", "-c", "user.email=t@t", *arguments]
    return subprocess.run(command, cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


class Host:
    def __init__(self, folder: Path) -> None:
        self.folder, self.root, self.calls = folder, folder / "root", folder / "uv.log"
        self.root.mkdir()
        subprocess.run(["cp", "-R", str(ROOT / ".agents"), str(self.root / ".agents")], check=True)
        git(self.root, "init", "-q", "-b", "main")
        for name in INSTALLERS:
            origin = folder / "origin" / name
            origin.mkdir(parents=True)
            git(origin, "init", "-q", "-b", "main")
            (origin / "apps" / "sandbox-executor").mkdir(parents=True)
            (origin / "apps" / "sandbox-executor" / "pyproject.toml").touch()
            git(origin, "add", "apps/sandbox-executor/pyproject.toml")
            git(origin, "commit", "-q", "-m", "first")
            git(folder, "clone", "-q", str(origin), str(self.main(name)))
            git(origin, "commit", "-q", "--allow-empty", "-m", "second")
        programs = folder / "bin"
        programs.mkdir()
        for name, text in (("ps", f"cat '{folder}/ps'"), ("docker", "true"), ("uv", f"echo \"$@\" >> '{self.calls}'")):
            (programs / name).write_text(f"#!/bin/sh\n{text}\n")
            (programs / name).chmod(0o755)
        self.env = {**os.environ, "HOME": str(folder), "PATH": f"{programs}{os.pathsep}{os.environ['PATH']}"}
        self.lives()

    def main(self, name: str) -> Path:
        return self.root / "apps" / name / "main"

    def lives(self, *processes: str) -> None:
        (self.folder / "ps").write_text("".join(f"{line}\n" for line in processes))

    def run(self, *arguments: str, **more: str) -> subprocess.CompletedProcess[str]:
        command = [sys.executable, *arguments]
        env = {**self.env, **more}
        return subprocess.run(command, cwd=self.root, env=env, capture_output=True, text=True, check=False)

    def is_moved(self, name: str) -> bool:
        return git(self.main(name), "rev-parse", "HEAD") == git(self.folder / "origin" / name, "rev-parse", "main")


@pytest.fixture
def host(tmp_path: Path) -> Host:
    return Host(tmp_path)


def test_a_launch_beside_a_live_flow_refuses_instead_of_installing(host: Host) -> None:
    host.lives(SECOND_FLOW, OWN_WRAPPER)
    refused = host.run("-c", LAUNCH)
    assert "Refusing launch" in refused.stdout, refused.stderr
    assert "holon is in use: flow process 4711." in refused.stdout
    assert "launch again when none of them lives" in refused.stdout
    assert not host.calls.exists()
    assert not any(host.is_moved(name) for name in INSTALLERS)


def test_a_flow_that_died_hard_twice_does_not_block_its_own_resume(host: Host) -> None:
    host.lives(OWN_WRAPPER)
    (host.folder / "bin" / "docker").write_text("#!/bin/sh\necho left-behind run2\n")
    runs, lock = host.root / ".subagent" / "runs", host.root / "apps/holon-agentic-coder/.git"
    runs.mkdir(parents=True)
    lock.mkdir()
    (runs / "run-mine.json").write_text(json.dumps({"pid": 2**22 + 1, "run_id": "run1"}))
    holder = {"pid": 2**22 + 2, "run_id": "run2", "host": socket.gethostname()}
    (lock / "holon-flow-run-mine.lock").write_text(json.dumps(holder))
    launched = host.run("-c", LAUNCH)
    assert launched.stdout.splitlines()[-1] == "None", launched.stdout


def test_a_launch_with_nothing_but_its_own_wrapper_rebuilds(host: Host) -> None:
    host.lives(OWN_WRAPPER)
    launched = host.run("-c", LAUNCH)
    assert launched.stdout.splitlines()[-1] == "None", launched.stderr
    assert "install_holon.py --holon-only" in host.calls.read_text()


@pytest.mark.parametrize("name", INSTALLERS)
def test_an_installer_moves_and_installs_nothing_beside_a_live_flow(host: Host, name: str) -> None:
    host.lives(SECOND_FLOW)
    refused = host.run(*INSTALLERS[name])
    assert refused.returncode == 4
    assert "POSTPONED" in refused.stderr and "flow process 4711" in refused.stderr
    assert not host.is_moved(name)
    assert not host.calls.exists() or "tool install" not in host.calls.read_text()
    host.lives()
    host.run(*INSTALLERS[name])
    assert host.is_moved(name)
    assert "tool install" in host.calls.read_text()


@pytest.mark.parametrize(("held", "moves"), [("1", True), ("", False)])
def test_only_the_installer_of_a_launch_passes_the_launching_wrapper(host: Host, held: str, moves: bool) -> None:
    host.lives(OWN_WRAPPER)
    host.run(*INSTALLERS["holon-agentic-coder"], HOLON_RUNNER_IMAGE_LOCK_HELD=held)
    assert host.is_moved("holon-agentic-coder") is moves


def test_the_installer_of_a_launch_still_sees_a_flow_that_started_meanwhile(host: Host) -> None:
    host.lives(OWN_WRAPPER, SECOND_FLOW)
    assert host.run(*INSTALLERS["holon-agentic-coder"], HOLON_RUNNER_IMAGE_LOCK_HELD="1").returncode == 4
    assert not host.is_moved("holon-agentic-coder")
