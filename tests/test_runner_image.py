import subprocess
import threading
import time
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import harness_lock
import pytest
import run_holon_flow
import runner_image

ROOT = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"

IMAGE_SHA = "a" * 40
HOST_SHA = "b" * 40


def state(stale: bool, image_commit: str = IMAGE_SHA) -> runner_image.RunnerImageState:
    return runner_image.RunnerImageState("holon/agent-claude", image_commit, HOST_SHA, stale)


class FakeGit:
    def __init__(self, labels: str, changed: bool, head: str, checkout: bool, inspected: bool) -> None:
        self.labels, self.changed, self.head = labels, changed, head
        self.checkout, self.inspected = checkout, inspected
        self.calls: list[list[str]] = []

    def __call__(self, cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        self.calls.append(cmd)
        if cmd[0] == "docker":
            return subprocess.CompletedProcess(cmd, 0 if self.inspected else 1, stdout=self.labels)
        verb = cmd[3]
        if verb == "ls-files" and "--error-unmatch" in cmd:
            return subprocess.CompletedProcess(cmd, 0 if self.checkout else 1, stdout="")
        if verb == "rev-parse":
            return subprocess.CompletedProcess(cmd, 0, stdout=self.head + "\n")
        if verb == "diff":
            return subprocess.CompletedProcess(cmd, 1 if self.changed else 0, stdout="")
        return subprocess.CompletedProcess(cmd, 0, stdout="")


def fake_git(
    labels: str, changed: bool = False, head: str = HOST_SHA, checkout: bool = True, inspected: bool = True
) -> FakeGit:
    return FakeGit(labels, changed, head, checkout, inspected)


def labelled(commit: str) -> str:
    return '{"org.holon.source-commit": "' + commit + '"}'


class Recorder:
    def __init__(self, fresh_after_rebuild: bool = True, rebuild_seconds: float = 0.0, reachable: bool = True) -> None:
        self.fresh = False
        self.fresh_after_rebuild = fresh_after_rebuild
        self.rebuild_seconds = rebuild_seconds
        self.reachable = reachable
        self.users: list[str] = []
        self.rebuilds = 0
        self.probes = 0
        self.checks = 0
        self.lines: list[str] = []
        self.mutex = threading.Lock()

    def check(self, image: str) -> runner_image.RunnerImageState:
        with self.mutex:
            self.checks += 1
        return state(stale=not self.fresh)

    def probe(self) -> bool:
        self.probes += 1
        return self.reachable

    def rebuild(self) -> int:
        with self.mutex:
            self.rebuilds += 1
        time.sleep(self.rebuild_seconds)
        self.fresh = self.fresh_after_rebuild
        return 0 if self.fresh_after_rebuild else 1

    def refusal(self, lock_path: Path, wait_seconds: float = 5.0) -> str | None:
        return runner_image.stale_runner_image_refusal(
            "claude-agent",
            log=self.lines.append,
            check=self.check,
            probe=self.probe,
            rebuild=self.rebuild,
            lock_path=lock_path,
            wait_seconds=wait_seconds,
            in_use=lambda: self.users,
        )


def test_the_runner_image_follows_the_engine_agent_mapping() -> None:
    assert runner_image.runner_image("claude-agent") == "holon/agent-claude"
    assert runner_image.runner_image("antigravity-agent") == "holon/agent-antigravity"


def test_a_label_equal_to_the_host_head_matches(tmp_path: Path) -> None:
    run = fake_git(labelled(HOST_SHA))
    checked = runner_image.inspect_runner_image("holon/agent-claude", run, tmp_path)
    assert checked == runner_image.RunnerImageState("holon/agent-claude", HOST_SHA, HOST_SHA, False)


def test_an_older_label_with_unchanged_build_inputs_matches_like_the_engine(tmp_path: Path) -> None:
    run = fake_git(labelled(IMAGE_SHA))
    checked = runner_image.inspect_runner_image("holon/agent-claude", run, tmp_path)
    assert checked is not None
    assert checked.stale is False
    diff = next(cmd for cmd in run.calls if "diff" in cmd)
    assert diff[-4:] == ["--", "src", "entrypoint", "Dockerfile"]
    assert IMAGE_SHA in diff


def test_changed_build_inputs_since_the_label_are_stale(tmp_path: Path) -> None:
    checked = runner_image.inspect_runner_image("holon/agent-claude", fake_git(labelled(IMAGE_SHA), True), tmp_path)
    assert checked is not None
    assert checked.stale is True
    assert checked.describe() == f"image holon/agent-claude built from {IMAGE_SHA}; host engine at {HOST_SHA}"


def test_a_missing_label_is_stale(tmp_path: Path) -> None:
    unlabelled = runner_image.inspect_runner_image("holon/agent-claude", fake_git("{}"), tmp_path)
    assert unlabelled is not None
    assert unlabelled.stale is True
    null_labels = runner_image.inspect_runner_image("holon/agent-claude", fake_git("null"), tmp_path)
    assert null_labels is not None
    assert null_labels.stale is True


def test_an_uninspectable_image_or_engine_checkout_is_left_to_the_engine(tmp_path: Path) -> None:
    assert runner_image.inspect_runner_image("x", fake_git("", inspected=False), tmp_path) is None
    assert runner_image.inspect_runner_image("x", fake_git(labelled(HOST_SHA), checkout=False), tmp_path) is None


def test_a_matching_image_takes_no_lock_probe_or_rebuild(tmp_path: Path) -> None:
    recorder = Recorder()
    recorder.fresh = True
    lock_path = tmp_path / "locks" / "rebuild.lock"
    assert recorder.refusal(lock_path) is None
    assert (recorder.checks, recorder.probes, recorder.rebuilds) == (1, 0, 0)
    assert not lock_path.parent.exists()
    assert any("took" in line for line in recorder.lines)


def test_an_unreachable_registry_refuses_at_once_without_a_rebuild(tmp_path: Path) -> None:
    recorder = Recorder(reachable=False)
    refusal = recorder.refusal(tmp_path / "rebuild.lock")
    assert recorder.rebuilds == 0
    assert refusal is not None
    assert IMAGE_SHA in refusal and HOST_SHA in refusal
    assert "registry" in refusal and "unreachable" in refusal


def test_a_stale_image_is_rebuilt_once_and_rechecked(tmp_path: Path) -> None:
    recorder = Recorder()
    assert recorder.refusal(tmp_path / "rebuild.lock") is None
    assert (recorder.probes, recorder.rebuilds) == (1, 1)
    timed_steps = [line for line in recorder.lines if " took " in line]
    assert [line.split(" took ")[0] for line in timed_steps] == [
        "runner-image: label check of holon/agent-claude",
        "runner-image: re-check under the rebuild lock",
        f"runner-image: registry probe {runner_image.REGISTRY_PROBE_URL}",
        "runner-image: rebuild via install_holon.py --holon-only",
        "runner-image: re-check after the rebuild",
    ]


def test_a_rebuild_that_leaves_the_image_stale_refuses_with_both_commits(tmp_path: Path) -> None:
    recorder = Recorder(fresh_after_rebuild=False)
    refusal = recorder.refusal(tmp_path / "rebuild.lock")
    assert recorder.rebuilds == 1
    assert refusal is not None
    assert IMAGE_SHA in refusal and HOST_SHA in refusal and "exit 1" in refusal


def run_concurrently(recorder: Recorder, lock_path: Path, launches: int = 8) -> list[str | None]:
    results: list[str | None] = [None] * launches

    def launch(index: int) -> None:
        results[index] = recorder.refusal(lock_path)

    threads = [threading.Thread(target=launch, args=(index,)) for index in range(launches)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    return results


def test_eight_concurrent_launches_share_exactly_one_rebuild(tmp_path: Path) -> None:
    recorder = Recorder(rebuild_seconds=0.5)
    assert run_concurrently(recorder, tmp_path / "rebuild.lock") == [None] * 8
    assert recorder.rebuilds == 1


def test_waiters_on_a_failed_rebuild_refuse_instead_of_rebuilding_again(tmp_path: Path) -> None:
    recorder = Recorder(fresh_after_rebuild=False, rebuild_seconds=0.5)
    results = run_concurrently(recorder, tmp_path / "rebuild.lock")
    assert recorder.rebuilds == 1
    assert all(result and HOST_SHA in result for result in results)


def test_a_stale_image_beside_a_live_flow_refuses_and_names_cause_and_way_out(tmp_path: Path) -> None:
    recorder = Recorder()
    recorder.users = ["flow slug-b (pid 4711)", "lease flow-b.lease.json"]
    refusal = recorder.refusal(tmp_path / "rebuild.lock")
    assert (recorder.probes, recorder.rebuilds) == (0, 0)
    assert refusal is not None
    assert "is stale" in refusal and "flow slug-b (pid 4711), lease flow-b.lease.json" in refusal
    assert "launch again when none of them lives" in refusal
    recorder.users = []
    assert recorder.refusal(tmp_path / "rebuild.lock") is None
    assert recorder.rebuilds == 1


def test_a_flow_that_appears_before_the_installer_asks_is_named_as_the_cause(tmp_path: Path) -> None:
    recorder = Recorder()

    def refused_rebuild() -> int:
        recorder.users = ["flow process 4711"]
        return 4

    recorder.rebuild = refused_rebuild
    refusal = recorder.refusal(tmp_path / "rebuild.lock")
    assert refusal is not None and "holon is in use: flow process 4711." in refusal
    assert "only when it is proved that its flow has died" in refusal


def test_an_exit_4_without_a_live_flow_is_a_failed_rebuild(tmp_path: Path) -> None:
    recorder = Recorder()
    recorder.rebuild = lambda: 4
    refusal = recorder.refusal(tmp_path / "rebuild.lock")
    assert refusal is not None and "exit 4) did not refresh it" in refusal and "in use" not in refusal


def test_a_matching_image_launches_beside_a_live_flow(tmp_path: Path) -> None:
    recorder = Recorder()
    recorder.users, recorder.fresh = ["flow slug-b (pid 4711)"], True
    assert recorder.refusal(tmp_path / "rebuild.lock") is None


def test_a_rebuild_held_past_the_wait_bound_refuses(tmp_path: Path) -> None:
    recorder = Recorder()
    lock_path = tmp_path / "rebuild.lock"
    with harness_lock.exclusive_file_lock(lock_path, 1):
        refusal = recorder.refusal(lock_path, wait_seconds=0.3)
    assert recorder.rebuilds == 0
    assert refusal is not None
    assert "another rebuild held" in refusal and HOST_SHA in refusal


def load_install_holon() -> ModuleType:
    import importlib.util

    path = ROOT.parents[1] / "install_holon" / "scripts" / "install_holon.py"
    spec = importlib.util.spec_from_file_location("install_holon_runner_image_lock", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_install_holon_waits_on_the_runner_image_lock_unless_its_caller_holds_it(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    install_holon = load_install_holon()
    lock_path = tmp_path / "locks" / "rebuild.lock"
    monkeypatch.setattr(harness_lock, "RUNNER_IMAGE_LOCK", lock_path)
    monkeypatch.setattr(install_holon, "INSTALL_LOCK_SECONDS", 0.3)
    lock_path.parent.mkdir()
    with harness_lock.exclusive_file_lock(lock_path, 1):
        with pytest.raises(harness_lock.HarnessLockTimeout), install_holon.runner_image_lock(True):
            pass
        with install_holon.runner_image_lock(False):
            pass
        monkeypatch.setenv(harness_lock.RUNNER_IMAGE_LOCK_HELD_ENV, "1")
        with install_holon.runner_image_lock(True):
            pass


Calls = list[list[str] | str]


def stub_launch(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, calls: Calls, image_refusal: Callable[..., str | None]
) -> None:
    def fake_engine(cmd: list[str], **kwargs: object) -> tuple[int, str]:
        calls.append(cmd)
        return 0, ""

    monkeypatch.setattr(run_holon_flow, "stale_runner_image_refusal", image_refusal)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: calls.append("base-ci"))
    monkeypatch.setattr(run_holon_flow, "launch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", lambda *a, **k: tmp_path)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", fake_engine)


def intent(tmp_path: Path) -> Path:
    path = tmp_path / "intent.json"
    path.write_text('{"slug": "demo", "goal": "g", "scope": ["src/a.py (new)"]}')
    return path


def test_run_flow_refuses_a_stale_image_after_the_base_ci_wait(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    calls: Calls = []
    stub_launch(monkeypatch, tmp_path, calls, lambda agent, log: "Refusing launch: runner image stale")
    code = run_holon_flow.run_flow(intent(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", repairs_base="repo#1")
    assert code == 2
    assert calls == ["base-ci"]
    assert "Refusing launch: runner image stale" in capsys.readouterr().err


def test_run_flow_launches_unchanged_when_the_image_matches(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Calls = []
    agents: list[str] = []
    stub_launch(monkeypatch, tmp_path, calls, lambda agent, log: agents.append(agent))
    code = run_holon_flow.run_flow(intent(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", repairs_base="repo#1")
    assert code == 0
    assert agents == ["claude-agent"]
    assert calls[0] == "base-ci" and calls[1][:2] == ["holon", "flow"]


def test_the_image_is_checked_after_base_ci_so_a_wait_cannot_leave_it_stale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    calls: Calls = []
    stub_launch(monkeypatch, tmp_path, calls, lambda agent, log: calls.append("image"))
    code = run_holon_flow.run_flow(intent(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", repairs_base="repo#1")
    assert code == 0
    assert calls[:2] == ["base-ci", "image"]


def test_a_dry_run_never_inspects_the_image(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    calls: Calls = []
    stub_launch(monkeypatch, tmp_path, calls, lambda agent, log: pytest.fail("inspected on a dry run"))
    run_holon_flow.run_flow(intent(tmp_path), tmp_path, "claude-agent", "claude-opus-5-5", dry_run=True)
