import os
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

import merge_handover
from fake_event_gh import REPO, FakeEventGh, event_gh

__all__ = ["event_gh"]

SCRIPTS = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
UV_THAT_WAITS_FOR_THE_CI = """#!%s -I
import pathlib, sys, time
with pathlib.Path(%r).open("a") as log:
    log.write(sys.argv[3] + "\\n")
if "main_ci_check" in sys.argv[3]:
    time.sleep(60)
"""


def until(is_true: Callable[[], bool], seconds: float = 60) -> None:
    end = time.monotonic() + seconds
    while not is_true():
        assert time.monotonic() < end, "it did not happen in time"
        time.sleep(0.05)


def test_with_apply_a_second_merge_is_queued_while_the_ci_of_main_runs(event_gh: FakeEventGh, tmp_path: Path) -> None:
    root, steps, said = tmp_path / "root", tmp_path / "steps.log", tmp_path / "said.log"
    (root / ".agents" / "scripts").mkdir(parents=True)
    (event_gh.home / "uv").write_text(UV_THAT_WAITS_FOR_THE_CI % (sys.executable, str(steps)))
    (event_gh.home / "uv").chmod(0o755)
    queue = merge_handover.queue_path(root / ".subagent")
    event_gh.opens(7, 8)
    for number in (7, 8):
        event_gh.is_pull(number, event_gh.pull(number))
    command = [sys.executable, str(SCRIPTS / "merge_queue_watcher.py"), "--apply", "--repo", REPO, "--root", str(root)]
    with said.open("w") as output:
        watcher = subprocess.Popen(command, stdout=output, env={**os.environ, "HOME": str(tmp_path)})
    try:
        until(lambda: len(event_gh.calls("event", "listen")) == 2)
        for number, merged_at in ((7, "2026-12-30T12:40:55Z"), (8, "2026-12-30T12:41:12Z")):
            event_gh.is_pull(number, event_gh.pull(number, merged_at))
            event_gh.event(number)
            until(lambda ref=f"{REPO}#{number}": ref in merge_handover.read(queue)["waiting"], seconds=20)
        assert watcher.poll() is None
        assert not steps.exists()
        assert "--apply runs no post-merge steps while listening" in said.read_text()
    finally:
        watcher.terminate()
        watcher.wait(30)
