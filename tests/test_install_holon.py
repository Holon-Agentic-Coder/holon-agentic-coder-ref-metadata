import argparse
import importlib.util
import json
import subprocess
import threading
import time
from pathlib import Path
from types import ModuleType

import image_build_guard
import pytest
import sync_main

_scripts = Path(__file__).resolve().parents[1] / ".agents" / "scripts"


def _load(name: str, path: Path) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


install_holon = _load(
    "install_holon_0653_test",
    _scripts.parent / "skills" / "install_holon" / "scripts" / "install_holon.py",
)
install_coherence = _load(
    "install_coherence_0653_test",
    _scripts.parent / "skills" / "install_coherence" / "scripts" / "install_coherence.py",
)


@pytest.fixture(autouse=True)
def no_flow_lives(monkeypatch: pytest.MonkeyPatch) -> None:
    # why: the installers look at the processes and containers of the real host
    monkeypatch.setattr(sync_main.engine_in_use, "reasons", lambda *_args, **_options: [])


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@t", *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def _commit_file(repo: Path, rel_path: str, content: str, message: str) -> str:
    target = repo / rel_path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    _git(repo, "add", rel_path)
    _git(repo, "commit", "-q", "-m", message)
    return _git(repo, "rev-parse", "HEAD")


def _make_repo(root: Path, name: str, files: dict[str, str]) -> tuple[Path, Path, str]:
    origin = root / f"{name}-origin"
    origin.mkdir(parents=True)
    _git(origin, "init", "-q", "-b", "main")
    for rel, content in files.items():
        target = origin / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
    _git(origin, "add", ".")
    _git(origin, "commit", "-q", "-m", "initial")
    clone = root / "apps" / name / "main"
    clone.parent.mkdir(parents=True)
    _git(root, "clone", "-q", str(origin), str(clone))
    return origin, clone, _git(origin, "rev-parse", "HEAD")


def _fake_docker(
    image_commits: dict[str, str | None],
    image_ids: dict[str, str] | None = None,
) -> image_build_guard.Runner:
    def runner(cmd: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        if cmd[:3] == ["docker", "image", "inspect"]:
            image = cmd[-1]
            if image not in image_commits:
                return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="No such image")
            img_id = (image_ids or {}).get(image, f"sha256:{image}")
            commit = image_commits[image]
            labels = {image_build_guard.SOURCE_COMMIT_LABEL: commit} if commit else {}
            payload = json.dumps({"id": img_id, "labels": labels})
            return subprocess.CompletedProcess(cmd, 0, stdout=payload, stderr="")
        cwd = kwargs.get("cwd")
        return subprocess.run(
            cmd,
            cwd=cwd if isinstance(cwd, Path) else None,
            check=False,
            capture_output=True,
            text=True,
        )

    return runner


def test_decide_reuses_when_built_commit_matches_origin_main(tmp_path: Path) -> None:
    _, clone, head = _make_repo(
        tmp_path,
        "holon-agentic-coder",
        {"apps/sandbox-executor/Dockerfile": "FROM scratch\n"},
    )
    runner = _fake_docker({img: head for img in image_build_guard.HOLON_IMAGES})
    decision = image_build_guard.decide_image_build(
        clone,
        image_build_guard.HOLON_SPEC,
        run=runner,
        state_path=tmp_path / "state.json",
    )
    assert decision.should_build is False
    assert decision.reused is True
    assert "reused" in decision.reason


def test_decide_skips_holon_build_when_merge_touches_no_image_input(tmp_path: Path) -> None:
    origin, clone, first = _make_repo(
        tmp_path,
        "holon-agentic-coder",
        {"apps/sandbox-executor/Dockerfile": "FROM scratch\n", "README.md": "hi\n"},
    )
    _commit_file(origin, "apps/sandbox-executor/tests/test_cli.py", "def test_x(): pass\n", "test only")
    _commit_file(origin, "docs/notes.md", "docs\n", "docs only")
    _git(clone, "fetch", "-q", "origin")
    runner = _fake_docker({img: first for img in image_build_guard.HOLON_IMAGES})
    decision = image_build_guard.decide_image_build(
        clone,
        image_build_guard.HOLON_SPEC,
        run=runner,
        state_path=tmp_path / "state.json",
    )
    assert decision.should_build is False
    assert decision.reused is False
    assert "no image inputs changed" in decision.reason


@pytest.mark.parametrize(
    "changed_path",
    [
        "apps/sandbox-executor/src/sandbox_executor/cli.py",
        "apps/sandbox-executor/entrypoint/role_dispatcher.sh",
        "apps/sandbox-executor/Dockerfile",
        "apps/sandbox-executor/docker-bake.hcl",
        "apps/sandbox-executor/build_all_images.sh",
        "apps/sandbox-executor/pyproject.toml",
        "apps/sandbox-executor/uv.lock",
        "uv.lock",
    ],
)
def test_decide_rebuilds_holon_when_image_input_changes(tmp_path: Path, changed_path: str) -> None:
    origin, clone, first = _make_repo(
        tmp_path,
        "holon-agentic-coder",
        {"apps/sandbox-executor/Dockerfile": "FROM scratch\n"},
    )
    _commit_file(origin, changed_path, "changed\n", "touch input")
    _git(clone, "fetch", "-q", "origin")
    runner = _fake_docker({img: first for img in image_build_guard.HOLON_IMAGES})
    decision = image_build_guard.decide_image_build(
        clone,
        image_build_guard.HOLON_SPEC,
        run=runner,
        state_path=tmp_path / "state.json",
    )
    assert decision.should_build is True
    assert changed_path in decision.changed_inputs


def test_decide_rebuilds_when_force_or_no_cache_or_missing_image(tmp_path: Path) -> None:
    _, clone, head = _make_repo(
        tmp_path,
        "holon-agentic-coder",
        {"apps/sandbox-executor/Dockerfile": "FROM scratch\n"},
    )
    runner = _fake_docker({img: head for img in image_build_guard.HOLON_IMAGES})
    forced = image_build_guard.decide_image_build(
        clone, image_build_guard.HOLON_SPEC, force=True, run=runner, state_path=tmp_path / "state.json"
    )
    no_cache = image_build_guard.decide_image_build(
        clone, image_build_guard.HOLON_SPEC, no_cache=True, run=runner, state_path=tmp_path / "state.json"
    )
    partial = _fake_docker({img: head for img in image_build_guard.HOLON_IMAGES[:-1]})
    missing = image_build_guard.decide_image_build(
        clone, image_build_guard.HOLON_SPEC, run=partial, state_path=tmp_path / "state.json"
    )
    assert forced.should_build is True and "--force" in forced.reason
    assert no_cache.should_build is True and "--no-cache" in no_cache.reason
    assert missing.should_build is True and "missing" in missing.reason


def test_coherence_state_tracks_unlabelled_image_and_filters_inputs(tmp_path: Path) -> None:
    origin, clone, first = _make_repo(
        tmp_path,
        "holon-coherence",
        {"Dockerfile": "FROM scratch\n", "src/holon_coherence/cli.py": "x = 1\n"},
    )
    state_path = tmp_path / "state.json"
    ids_v1 = {"holon-coherence:latest": "sha256:v1"}
    runner_v1 = _fake_docker({"holon-coherence:latest": None}, ids_v1)

    initial = image_build_guard.decide_image_build(
        clone, image_build_guard.COHERENCE_SPEC, run=runner_v1, state_path=state_path
    )
    assert initial.should_build is True

    image_build_guard.record_built_images(image_build_guard.COHERENCE_SPEC, first, run=runner_v1, state_path=state_path)
    reused = image_build_guard.decide_image_build(
        clone, image_build_guard.COHERENCE_SPEC, run=runner_v1, state_path=state_path
    )
    assert reused.should_build is False and reused.reused is True

    _commit_file(origin, "tests/test_cli.py", "def test_a(): pass\n", "test only")
    _git(clone, "fetch", "-q", "origin")
    skipped = image_build_guard.decide_image_build(
        clone, image_build_guard.COHERENCE_SPEC, run=runner_v1, state_path=state_path
    )
    assert skipped.should_build is False and "no image inputs changed" in skipped.reason

    replaced_runner = _fake_docker({"holon-coherence:latest": None}, {"holon-coherence:latest": "sha256:other"})
    stale_id = image_build_guard.decide_image_build(
        clone, image_build_guard.COHERENCE_SPEC, run=replaced_runner, state_path=state_path
    )
    assert stale_id.should_build is True

    _commit_file(origin, "src/holon_coherence/cli.py", "x = 2\n", "source change")
    _git(clone, "fetch", "-q", "origin")
    rebuilt = image_build_guard.decide_image_build(
        clone, image_build_guard.COHERENCE_SPEC, run=runner_v1, state_path=state_path
    )
    assert rebuilt.should_build is True
    assert "src/holon_coherence/cli.py" in rebuilt.changed_inputs


def test_concurrent_install_holon_runs_build_once_and_second_reuses(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    _git(tmp_path, "init", "-q", "-b", "main")
    origin, clone, _ = _make_repo(
        tmp_path,
        "holon-agentic-coder",
        {"apps/sandbox-executor/Dockerfile": "FROM scratch\n"},
    )
    new_sha = _commit_file(origin, "apps/sandbox-executor/Dockerfile", "FROM python:3.13-slim\n", "update dockerfile")
    built_commit: dict[str, str | None] = {"sha": None}
    build_calls: list[Path] = []
    build_started = threading.Event()
    allow_finish = threading.Event()

    real_decide = image_build_guard.decide_image_build

    def fake_decide(
        repo: Path,
        spec: image_build_guard.ImageSpec,
        *,
        force: bool = False,
        no_cache: bool = False,
    ) -> image_build_guard.BuildDecision:
        runner = _fake_docker({img: built_commit["sha"] for img in spec.images} if built_commit["sha"] else {})
        return real_decide(
            repo,
            spec,
            force=force,
            no_cache=no_cache,
            run=runner,
            state_path=tmp_path / "state.json",
        )

    def fake_build(build_path: Path, no_cache: bool = False, dry_run: bool = False) -> None:
        build_calls.append(build_path)
        build_started.set()
        allow_finish.wait(5)
        built_commit["sha"] = new_sha

    monkeypatch.setattr(install_holon.image_build_guard, "decide_image_build", fake_decide)
    monkeypatch.setattr(install_holon.image_build_guard, "record_built_images", lambda *a, **k: None)
    monkeypatch.setattr(install_holon, "build_holon_agentic_coder_images", fake_build)
    monkeypatch.setattr(install_holon, "install_holon_cli", lambda *a, **k: None)

    targets = install_holon._InstallTargets(
        holon_repo=clone,
        coherence_repo=tmp_path / "missing-coherence",
        holon_package=clone / "apps" / "sandbox-executor",
        build_holon=True,
        build_coherence=False,
    )

    def run_once() -> None:
        args = argparse.Namespace(no_sync=False, skip_images=False, skip_tools=False, no_cache=False, dry_run=False)
        with install_holon.install_lock(tmp_path):
            install_holon._run_install_steps(args, targets, editable=True)

    first = threading.Thread(target=run_once)
    second = threading.Thread(target=run_once)
    first.start()
    assert build_started.wait(5)
    second.start()
    time.sleep(0.25)
    allow_finish.set()
    first.join(10)
    second.join(10)

    out = capsys.readouterr().out
    assert len(build_calls) == 1
    assert "Skipping holon image build" in out
    assert "reused existing build" in out


def test_install_coherence_skips_image_build_without_input_changes_and_force_overrides(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    origin, clone, first = _make_repo(
        tmp_path,
        "holon-coherence",
        {"Dockerfile": "FROM scratch\n", "src/holon_coherence/cli.py": "x = 1\n"},
    )
    state_path = tmp_path / "state.json"
    runner = _fake_docker({"holon-coherence:latest": None}, {"holon-coherence:latest": "sha256:c1"})
    image_build_guard.record_built_images(image_build_guard.COHERENCE_SPEC, first, run=runner, state_path=state_path)
    _commit_file(origin, "docs/guide.md", "docs\n", "docs only")
    install_coherence.sync_git_worktree(clone)

    builds: list[bool] = []
    real_decide = image_build_guard.decide_image_build
    real_record = image_build_guard.record_built_images
    monkeypatch.setattr(
        install_coherence.image_build_guard,
        "decide_image_build",
        lambda repo, spec, **kw: real_decide(repo, spec, run=runner, state_path=state_path, **kw),
    )
    monkeypatch.setattr(
        install_coherence.image_build_guard,
        "record_built_images",
        lambda spec, commit: real_record(spec, commit, run=runner, state_path=state_path),
    )
    monkeypatch.setattr(install_coherence, "build_image", lambda *a, **k: builds.append(True))

    install_coherence._build_coherence_image(clone, no_cache=False, dry_run=False, force=False)
    out = capsys.readouterr().out
    assert builds == []
    assert "Skipping coherence image build" in out
    assert "holon-coherence:latest" in out
    assert "no image inputs changed" in out

    install_coherence._build_coherence_image(clone, no_cache=False, dry_run=False, force=True)
    assert builds == [True]


def test_install_holon_parser_all_flag_has_no_true_default_in_mutex_group() -> None:
    parser = install_holon.build_parser()
    holon_only = parser.parse_args(["--holon-only"])
    assert holon_only.holon_only is True
    assert holon_only.all is False
    assert holon_only.coherence_only is False

    coherence_only = parser.parse_args(["--coherence-only"])
    assert coherence_only.coherence_only is True
    assert coherence_only.all is False

    default_args = parser.parse_args([])
    assert default_args.holon_only is False
    assert default_args.coherence_only is False
