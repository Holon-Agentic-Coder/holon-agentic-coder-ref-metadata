import importlib.util
import os
import subprocess
import sys
import threading
from pathlib import Path
from types import ModuleType

import pytest

_scripts = Path(__file__).resolve().parents[1] / ".agents" / "scripts"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


sync_main = _load("sync_main_under_test", _scripts / "sync_main.py")
harness_lock = _load("harness_lock_under_test", _scripts / "harness_lock.py")
install_holon = _load(
    "install_holon_under_test",
    _scripts.parent / "skills" / "install_holon" / "scripts" / "install_holon.py",
)
install_coherence = _load(
    "install_coherence_under_test",
    _scripts.parent / "skills" / "install_coherence" / "scripts" / "install_coherence.py",
)


def git(cwd: Path, *arguments: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *arguments],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def commit(repo: Path, message: str) -> None:
    git(repo, "commit", "-q", "--allow-empty", "-m", message)


@pytest.fixture
def repos(tmp_path: Path) -> tuple[Path, Path]:
    origin = tmp_path / "origin"
    origin.mkdir()
    git(origin, "init", "-q", "-b", "main")
    commit(origin, "first")
    git(origin, "branch", "other")
    clone = tmp_path / "clone" / "main"
    git(tmp_path, "clone", "-q", str(origin), str(clone))
    commit(origin, "second on main")
    git(origin, "checkout", "-q", "other")
    commit(origin, "on other")
    git(origin, "checkout", "-q", "main")
    return origin, clone


def for_merge_heads(repo: Path) -> list[str]:
    fetch_head = repo / git(repo, "rev-parse", "--git-path", "FETCH_HEAD")
    return [line.split()[0] for line in fetch_head.read_text().splitlines() if "not-for-merge" not in line]


def install_concurrent_fetch_hook(origin: Path, clone: Path) -> None:
    other = git(origin, "rev-parse", "other")
    hook = Path(git(clone, "rev-parse", "--path-format=absolute", "--git-path", "hooks")) / "reference-transaction"
    hook.write_text(
        "#!/bin/sh\n"
        f'[ "$1" = committed ] && printf "{other}\\t\\tbranch other of origin\\n" '
        '>> "$(git rev-parse --git-path FETCH_HEAD)"\n'
        "exit 0\n"
    )
    hook.chmod(0o755)


def test_pull_fails_when_a_concurrent_fetch_rewrites_fetch_head(repos: tuple[Path, Path]) -> None:
    origin, clone = repos
    install_concurrent_fetch_hook(origin, clone)
    pulled = subprocess.run(["git", "pull", "--ff-only", "origin", "main"], cwd=clone, capture_output=True, text=True)
    assert pulled.returncode != 0
    assert "Cannot fast-forward to multiple branches" in pulled.stderr


def test_sync_succeeds_where_pull_failed(repos: tuple[Path, Path]) -> None:
    origin, clone = repos
    install_concurrent_fetch_hook(origin, clone)
    assert sync_main.sync_main_worktree(clone) == git(origin, "rev-parse", "main")


def test_sync_ignores_the_shared_fetch_head(repos: tuple[Path, Path]) -> None:
    origin, clone = repos
    git(clone, "fetch", "-q", "origin", "main", "other")
    before = for_merge_heads(clone)
    assert sync_main.sync_main_worktree(clone) == git(origin, "rev-parse", "main")
    assert for_merge_heads(clone) == before


def test_sync_survives_concurrent_fetches_in_the_same_worktree(repos: tuple[Path, Path]) -> None:
    origin, clone = repos
    stop = threading.Event()

    def keep_fetching() -> None:
        while not stop.is_set():
            subprocess.run(["git", "fetch", "-q", "origin", "main", "other"], cwd=clone, capture_output=True)

    fetchers = [threading.Thread(target=keep_fetching) for _ in range(2)]
    for fetcher in fetchers:
        fetcher.start()
    try:
        results = [sync_main.sync_main_worktree(clone, sleep=lambda _: None) for _ in range(5)]
    finally:
        stop.set()
        for fetcher in fetchers:
            fetcher.join()
    assert set(results) == {git(origin, "rev-parse", "main")}


def test_sync_refuses_a_main_worktree_off_main(repos: tuple[Path, Path]) -> None:
    _, clone = repos
    git(clone, "checkout", "-q", "-b", "elsewhere")
    with pytest.raises(sync_main.SyncError, match="not main"):
        sync_main.sync_main_worktree(clone)


def _scripted_git(monkeypatch: pytest.MonkeyPatch, replies: list[tuple[int, str]]) -> list[tuple[str, ...]]:
    calls: list[tuple[str, ...]] = []

    def fake(repo: Path, *arguments: str) -> subprocess.CompletedProcess[str]:
        calls.append(arguments)
        code, stderr = replies.pop(0)
        return subprocess.CompletedProcess(arguments, code, stdout="", stderr=stderr)

    monkeypatch.setattr(sync_main, "git", fake)
    return calls


def test_fetch_retries_on_ref_lock_contention(monkeypatch: pytest.MonkeyPatch) -> None:
    contention = "error: cannot lock ref 'refs/remotes/origin/main': is at abc but expected def"
    calls = _scripted_git(monkeypatch, [(1, contention), (1, contention), (0, "")])
    waits: list[float] = []
    sync_main.fetch_main(Path("."), sleep=waits.append)
    assert len(calls) == 3 and len(waits) == 2
    assert all("--no-write-fetch-head" in call for call in calls)


def test_fetch_does_not_retry_other_failures(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = _scripted_git(monkeypatch, [(128, "fatal: could not read from remote repository")])
    with pytest.raises(sync_main.SyncError, match="could not read"):
        sync_main.fetch_main(Path("."), sleep=lambda _: None)
    assert len(calls) == 1


def test_fetch_gives_up_after_its_attempts(monkeypatch: pytest.MonkeyPatch) -> None:
    contention = "fatal: Unable to create '/x/refs/remotes/origin/main.lock': File exists."
    _scripted_git(monkeypatch, [(1, contention)] * 2)
    with pytest.raises(sync_main.SyncError, match="main.lock"):
        sync_main.fetch_main(Path("."), attempts=2, sleep=lambda _: None)


def test_main_reports_each_worktree(repos: tuple[Path, Path], capsys: pytest.CaptureFixture[str]) -> None:
    _, clone = repos
    assert sync_main.main([str(clone)]) == 0
    assert str(clone) in capsys.readouterr().out


FLOW = "4711 /opt/tools/holon/bin/python -m sandbox_executor.cli flow intent.json"


@pytest.mark.parametrize("name", ["holon-agentic-coder", "holon-coherence"])
def test_a_live_flow_keeps_the_main_worktree_until_it_has_ended(
    repos: tuple[Path, Path], tmp_path: Path, name: str
) -> None:
    origin, clone = repos
    worktree = tmp_path / "root" / "apps" / name / "main"
    worktree.parent.mkdir(parents=True)
    clone.rename(worktree)
    before = git(worktree, "rev-parse", "HEAD")
    programs, flows = tmp_path / "bin", tmp_path / "flows"
    programs.mkdir()
    for program, text in (("ps", f"cat '{flows}'"), ("docker", "true")):
        (programs / program).write_text(f"#!/bin/sh\n{text}\n")
        (programs / program).chmod(0o755)
    environment = {**os.environ, "HOME": str(tmp_path), "PATH": f"{programs}{os.pathsep}{os.environ['PATH']}"}

    def sync() -> subprocess.CompletedProcess[str]:
        command = [sys.executable, str(_scripts / "sync_main.py"), str(worktree)]
        return subprocess.run(command, capture_output=True, text=True, env=environment, check=False)

    flows.write_text(f"{FLOW}\n")
    refused = sync()
    assert refused.returncode == sync_main.IN_USE_EXIT
    assert refused.stderr.startswith("POSTPONED") and "flow process 4711" in refused.stderr
    assert git(worktree, "rev-parse", "HEAD") == before
    flows.write_text("")
    assert sync().returncode == 0
    assert git(worktree, "rev-parse", "HEAD") == git(origin, "rev-parse", "main") != before


def test_a_postponed_worktree_hides_neither_a_failure_nor_the_next_worktree(
    repos: tuple[Path, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _, clone = repos
    roots: list[Path] = []
    monkeypatch.setattr(sync_main.engine_in_use, "reasons", lambda root, **_options: roots.append(root) or ["flow x"])
    target = tmp_path / "root" / "apps" / "holon-agentic-coder" / "main"
    assert sync_main.main([str(target), str(clone)]) == sync_main.IN_USE_EXIT
    assert str(clone) in capsys.readouterr().out
    assert roots == [(tmp_path / "root").resolve()]
    git(clone, "checkout", "-q", "-b", "elsewhere")
    assert sync_main.main([str(target), str(clone)]) == 1


def test_the_program_starts_with_any_python_from_any_folder(tmp_path: Path) -> None:
    command = [sys.executable, "-S", str(_scripts / "sync_main.py"), "--help"]
    done = subprocess.run(command, cwd=tmp_path, capture_output=True, text=True, check=False)
    assert done.returncode == 0, done.stderr


def worktree_paths(repo: Path) -> set[Path]:
    listing = git(repo, "worktree", "list", "--porcelain")
    return {Path(line.split(" ", 1)[1]).resolve() for line in listing.splitlines() if line.startswith("worktree ")}


@pytest.mark.parametrize("module", [install_holon, install_coherence])
def test_build_worktree_leaves_a_stale_same_name_worktree_alone_and_cleans_up(
    repos: tuple[Path, Path], module: ModuleType
) -> None:
    _, clone = repos
    git(clone, "fetch", "-q", "origin")
    sha = git(clone, "rev-parse", "--short", "origin/main")
    stale = clone.parent / f"build-images-{sha}"
    git(clone, "worktree", "add", "-q", "--detach", str(stale), "origin/main")
    before = worktree_paths(clone)
    with module.build_worktree(clone) as first, module.build_worktree(clone) as second:
        assert first != second and first.is_dir() and second.is_dir()
        assert stale.resolve() not in {first.resolve(), second.resolve()}
    assert worktree_paths(clone) == before
    assert stale.is_dir()


@pytest.mark.parametrize("module", [install_holon, install_coherence])
def test_build_worktree_is_removed_when_the_build_fails(repos: tuple[Path, Path], module: ModuleType) -> None:
    _, clone = repos
    before = worktree_paths(clone)
    with pytest.raises(RuntimeError), module.build_worktree(clone) as path:
        assert path.is_dir()
        raise RuntimeError("build failed")
    assert worktree_paths(clone) == before
    assert not path.exists()


def test_a_second_install_waits_on_the_lock(repos: tuple[Path, Path]) -> None:
    _, clone = repos
    events: list[str] = []
    holding = threading.Event()
    release = threading.Event()

    def first_install() -> None:
        with install_holon.install_lock(clone):
            events.append("first in")
            holding.set()
            release.wait(10)
            events.append("first out")

    def second_install() -> None:
        holding.wait(10)
        with harness_lock.exclusive_lock(clone, install_coherence.INSTALL_LOCK_NAME, 10, on_wait=release.set):
            events.append("second in")

    threads = [threading.Thread(target=first_install), threading.Thread(target=second_install)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(15)
    assert events == ["first in", "first out", "second in"]
    assert install_holon.INSTALL_LOCK_NAME == install_coherence.INSTALL_LOCK_NAME
