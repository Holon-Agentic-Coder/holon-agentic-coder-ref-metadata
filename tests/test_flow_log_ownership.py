import contextlib
import json
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "skills" / "holon_flow" / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import run_holon_flow as rhf  # noqa: E402

STAMP = r"\[\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z\]"
ENGINE_OUTPUT = [
    "[2026-12-04T03:03:37Z] --> [Flow Engine] Entering stage: INTENT\n",
    "intent agent says hello\n",
    "[2026-12-04T03:03:53Z] <-- [Flow Engine] Exited stage: INTENT (status=success)\n",
    "[2026-12-04T03:03:53Z] --> [Flow Engine] Entering stage: PLAN\n",
]


def _intent(tmp_path: Path, slug: str = "demo") -> tuple[Path, Path]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": slug, "goal": "g"}))
    worktree = tmp_path / f"flow-{slug}"
    (worktree / ".git").mkdir(parents=True)
    return intent, worktree


def _fake_engine(
    cmd: list[str],
    dry_run: bool = False,
    env: dict[str, str] | None = None,
    on_line: Callable[[str], None] | None = None,
) -> tuple[int, str]:
    for line in ENGINE_OUTPUT:
        print(line, end="")
        if on_line is not None:
            on_line(line)
    return 0, "".join(ENGINE_OUTPUT)


def _run_main(monkeypatch: pytest.MonkeyPatch, tmp_path: Path, argv: list[str]) -> str | int | None:
    monkeypatch.setenv(rhf.LOG_DIR_ENV, str(tmp_path / "todo"))
    monkeypatch.setattr(rhf, "STATE_DIR", tmp_path / ".subagent")
    monkeypatch.setattr(rhf, "run_prerequisites_check", lambda w: print("\x1b[1;32mprereqs ok\x1b[0m"))
    monkeypatch.setattr(rhf, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(rhf, "execute_flow_process", _fake_engine)
    monkeypatch.setattr(rhf, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": [], "pr": None})
    monkeypatch.setattr(rhf, "_notify_outcome", lambda *a: None)
    monkeypatch.setattr(rhf, "host_kept_awake", lambda log, warn: contextlib.nullcontext())
    monkeypatch.setattr(sys, "argv", ["run_holon_flow.py", *argv])
    original_stdout = sys.stdout
    with pytest.raises(SystemExit) as caught:
        rhf.main()
    assert sys.stdout is original_stdout
    return caught.value.code


def test_the_wrapper_writes_its_own_stamped_log_whatever_launched_it(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    intent, worktree = _intent(tmp_path)
    code = _run_main(monkeypatch, tmp_path, [str(intent), "--target-worktree", str(worktree)])
    assert code == 0
    log = (tmp_path / "todo" / "flow-demo.log").read_text()
    lines = log.splitlines()
    assert re.match(STAMP + r" ===== LAUNCH run_holon_flow.py pid=\d+ ", lines[0])
    assert any(re.fullmatch(STAMP + " prereqs ok", line) for line in lines)
    assert "\x1b[" not in log
    assert "[2026-12-04T03:03:37Z] --> [Flow Engine] Entering stage: INTENT" in lines
    assert any(re.fullmatch(STAMP + " intent agent says hello", line) for line in lines)
    assert re.search(STAMP + r" INFO: step end: preflight \(ok, [\d.]+ s, wall [\d.]+ s\)", log)
    assert "prereqs ok" in capsys.readouterr().out


def test_the_state_file_records_step_timings_and_the_log_path(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    intent, worktree = _intent(tmp_path)
    _run_main(monkeypatch, tmp_path, [str(intent), "--target-worktree", str(worktree)])
    state = json.loads((tmp_path / ".subagent" / "flow_demo_state.json").read_text())
    assert state["log_path"] == str(tmp_path / "todo" / "flow-demo.log")
    by_name = {step["step"]: step for step in state["steps"]}
    for name in ("preflight", "preflight:worktree", "preflight:prerequisites", "preflight:auth-env", "verify"):
        assert by_name[name]["status"] == "ok"
    assert by_name["stage:intent"]["status"] == "success"
    assert by_name["stage:plan"]["status"] == "interrupted"
    assert by_name["holon-run:antigravity-agent:gemini-4-neon"]["status"] == "exit 0"
    for step in state["steps"]:
        assert re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", step["start"])
        assert step["end"] is not None and step["elapsed_seconds"] >= 0


def test_a_resume_appends_to_the_same_log_under_a_resume_header(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    intent, worktree = _intent(tmp_path)
    argv = [str(intent), "--target-worktree", str(worktree)]
    _run_main(monkeypatch, tmp_path, argv)
    _run_main(monkeypatch, tmp_path, [*argv, "--from-stage", "review"])
    headers = [line for line in (tmp_path / "todo" / "flow-demo.log").read_text().splitlines() if "=====" in line]
    assert [" LAUNCH " in headers[0], " RESUME " in headers[1]] == [True, True]


def test_a_refused_launch_still_logs_and_closes_its_preflight(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    intent, worktree = _intent(tmp_path)
    code = _run_main(monkeypatch, tmp_path, [str(intent), "--target-worktree", str(worktree), "--skip-review"])
    assert code == 2
    log = (tmp_path / "todo" / "flow-demo.log").read_text()
    assert "--skip-review" in log and "step end: preflight (stopped" in log


def test_a_long_slug_logs_under_the_truncated_slug(tmp_path: Path) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "a-very-long-slug-that-is-over-thirty-two-chars", "goal": "g"}))
    assert rhf.flow_log_slug(intent) == rhf.truncate_slug("a-very-long-slug-that-is-over-thirty-two-chars")
    assert rhf.flow_log_slug(tmp_path / "missing.json") is None


DRIVER = """
import sys
sys.path.insert(0, {scripts!r})
import run_holon_flow as r
log = r.open_flow_log("demo", ["x"], resuming=False, log_dir=__import__("pathlib").Path({log_dir!r}))
print("wrapper line")
print("[2026-12-04T00:00:00Z] engine line", file=sys.stderr)
log.close()
"""


def test_a_launch_already_redirected_into_the_log_writes_each_line_once(tmp_path: Path) -> None:
    log_path = tmp_path / "flow-demo.log"
    with log_path.open("a") as out:
        subprocess.run(
            [sys.executable, "-c", DRIVER.format(scripts=str(SCRIPTS), log_dir=str(tmp_path))],
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    lines = log_path.read_text().splitlines()
    assert len(lines) == 3
    assert re.fullmatch(STAMP + " wrapper line", lines[1])
    assert lines[2] == "[2026-12-04T00:00:00Z] engine line"


@pytest.mark.parametrize("resuming", [False, True])
def test_a_launch_or_resume_teed_into_the_log_writes_each_line_once(tmp_path: Path, resuming: bool) -> None:
    log_path = tmp_path / "flow-demo.log"
    log_path.write_text("[2026-12-04T00:00:00Z] earlier run\n")
    driver = DRIVER.replace("resuming=False", f"resuming={resuming}")
    driver = driver.format(scripts=str(SCRIPTS), log_dir=str(tmp_path))
    subprocess.run(
        f"{shlex.quote(sys.executable)} -c {shlex.quote(driver)} 2>&1 | tee -a {shlex.quote(str(log_path))}",
        shell=True,
        check=True,
        stdout=subprocess.DEVNULL,
    )
    lines = log_path.read_text().splitlines()
    assert len(lines) == 4
    assert re.match(STAMP + (" ===== RESUME " if resuming else " ===== LAUNCH "), lines[1])
    assert re.fullmatch(STAMP + " wrapper line", lines[2])
    assert lines[3] == "[2026-12-04T00:00:00Z] engine line"


def test_a_launch_piped_elsewhere_keeps_its_own_output_too(tmp_path: Path) -> None:
    other = tmp_path / "subagent.out"
    driver = DRIVER.format(scripts=str(SCRIPTS), log_dir=str(tmp_path / "todo"))
    subprocess.run(
        f"{shlex.quote(sys.executable)} -c {shlex.quote(driver)} 2>&1 | cat > {shlex.quote(str(other))}",
        shell=True,
        check=True,
    )
    assert "wrapper line" in other.read_text()
    assert "wrapper line" in (tmp_path / "todo" / "flow-demo.log").read_text()


def test_proc_scan_finds_only_other_writers_of_the_log(tmp_path: Path) -> None:
    log_path = tmp_path / "flow-demo.log"
    log_path.write_text("")
    proc = tmp_path / "proc"
    for pid, fd, target, flags in [
        ("101", "3", log_path, "0102001"),
        ("102", "4", log_path, "0100000"),
        ("103", "5", tmp_path / "other.log", "0102001"),
        (str(os.getpid()), "6", log_path, "0102001"),
    ]:
        (proc / pid / "fd").mkdir(parents=True)
        (proc / pid / "fdinfo").mkdir()
        (proc / pid / "fd" / fd).symlink_to(target)
        (proc / pid / "fdinfo" / fd).write_text(f"pos:\t0\nflags:\t{flags}\n")
    (proc / "self").mkdir()
    assert rhf.proc_writer_pids(log_path, proc) == {101}


def test_a_launch_redirected_elsewhere_keeps_its_own_output_too(tmp_path: Path) -> None:
    other = tmp_path / "subagent.out"
    with other.open("w") as out:
        subprocess.run(
            [sys.executable, "-c", DRIVER.format(scripts=str(SCRIPTS), log_dir=str(tmp_path / "todo"))],
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert "wrapper line" in other.read_text()
    assert "wrapper line" in (tmp_path / "todo" / "flow-demo.log").read_text()


def test_engine_stage_lines_open_and_close_stage_steps() -> None:
    steps = rhf.StepLog()
    track = rhf.engine_stage_tracker(steps)
    for line in ENGINE_OUTPUT:
        track(line)
    steps.end_matching("stage:", "interrupted")
    assert [(s["step"], s["status"]) for s in steps.steps] == [
        ("stage:intent", "success"),
        ("stage:plan", "interrupted"),
    ]


def test_a_state_file_without_timings_stays_readable() -> None:
    state = rhf.build_flow_state("demo", 1, {}, None)
    assert state["steps"] == [] and state["log_path"] is None
