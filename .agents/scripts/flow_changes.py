from __future__ import annotations

import json
import sys
import time
from collections.abc import Callable, Iterator, Sequence
from datetime import datetime
from pathlib import Path

import loaded_code
import local_changes
import timestamps
from harness_shell import utc_stamp

REGISTRY = Path(".subagent") / "flows"
RUNS = Path(".subagent") / "flow_runs.jsonl"
# why: signs such as "30 minutes without a log line" have no event; this look reads local files
LOCAL_LOOK_SECONDS = 900.0
# why: a flow that ends writes its run record and leaves the registry within moments, and one look is enough for both
SETTLE_SECONDS = 5.0
START_LIMIT_SECONDS = 605.0


def say(text: str) -> None:
    print(f"{utc_stamp()} {text}", file=sys.stderr, flush=True)


def _registered(root: Path) -> Iterator[tuple[int, float]]:
    now = timestamps.utc_now()
    for path in sorted((root / REGISTRY).glob("*.json")):
        try:
            entry = json.loads(path.read_text(encoding="utf-8"))
            yield int(entry["pid"]), (now - datetime.fromisoformat(entry["claimed_at"])).total_seconds()
        except FileNotFoundError:
            continue
        except (OSError, ValueError, KeyError, TypeError) as failure:
            say(f"{path} could not be read, only the next look covers this flow: {type(failure).__name__}: {failure}")


class FlowChanges:
    def __init__(self, root: Path, watch_dirs: Sequence[Path] = ()) -> None:
        entries = list(_registered(root))
        ages = [age for _pid, age in entries if 0 <= age < START_LIMIT_SECONDS]
        self._start_limit = min((START_LIMIT_SECONDS - age for age in ages), default=LOCAL_LOOK_SECONDS)
        self._watch = local_changes.watch(
            [pid for pid, _age in entries], [root / REGISTRY, root / RUNS, *watch_dirs], say
        )

    def wait(self, seconds: float = LOCAL_LOOK_SECONDS) -> list[str]:
        try:
            found = self._watch.wait(max(0.0, min(seconds, self._start_limit, LOCAL_LOOK_SECONDS)))
        finally:
            self._watch.close()
        if found:
            time.sleep(SETTLE_SECONDS)
        return found


def seconds_to_repeat(state_path: Path, repeat_seconds: float) -> float:
    alarms = json.loads(state_path.read_text(encoding="utf-8")) if state_path.is_file() else {}
    left = (alarm["at"] + repeat_seconds - time.time() for alarm in alarms.values())
    return max(1.0, min(left, default=repeat_seconds))


def look_at_each_change(
    root: Path,
    look: Callable[[], bool],
    limit: Callable[[], float] | None = None,
    code: loaded_code.LoadedCode | None = None,
) -> None:
    watch_dirs = code.directories() if code is not None else ()
    while True:
        # why: registered before the look, so nothing that happens during the look is lost
        changes = FlowChanges(root, watch_dirs)
        if code is not None:
            code.renew(say)
        if look():
            return
        wait_seconds = limit() if limit else LOCAL_LOOK_SECONDS
        if code is not None and code.changed():
            wait_seconds = min(wait_seconds, loaded_code.JUST_WRITTEN_SECONDS + 1.0)
        changes.wait(wait_seconds)
        if code is not None:
            code.renew(say)
