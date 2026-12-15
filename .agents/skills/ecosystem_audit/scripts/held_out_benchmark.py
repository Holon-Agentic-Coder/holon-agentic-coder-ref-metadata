from __future__ import annotations

import json
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

PASS_AT_ONE_METRIC = "held_out_pass_at_1"
BENCHMARK_TIMEOUT_SECONDS = 300
BENCHMARK_ENTRYPOINT_GLOBS = ("src/*/benchmark/__main__.py", "apps/*/src/*/benchmark/__main__.py")
OPEN_TASK_FLOORS_RELATIVE_PATH = Path(".agents") / "held_out_open_task_floors.json"
SATURATED = "SATURATED"


@dataclass(frozen=True)
class BenchmarkEntrypoint:
    project: Path
    module: str

    def label(self) -> str:
        return f"{self.project.as_posix()}:{self.module}"

    @classmethod
    def parse(cls, spec: str) -> BenchmarkEntrypoint:
        project, separator, module = spec.rpartition(":")
        if not separator or not module:
            raise ValueError(f"benchmark entrypoint {spec!r} is not PROJECT:MODULE")
        return cls(Path(project or "."), module)


BenchmarkRunner = Callable[[Path, BenchmarkEntrypoint, str, Path], "str | None"]


def _module_source_exists(project_dir: Path, module: str) -> bool:
    module_path = project_dir / "src" / Path(*module.split("."))
    return (module_path / "__main__.py").is_file() or module_path.with_suffix(".py").is_file()


def discover_benchmark_entrypoints(worktree: Path) -> list[BenchmarkEntrypoint]:
    found: set[BenchmarkEntrypoint] = set()
    for pattern in BENCHMARK_ENTRYPOINT_GLOBS:
        for main_file in worktree.glob(pattern):
            package_dir = main_file.parent.parent
            project_dir = package_dir.parent.parent
            if (project_dir / "pyproject.toml").is_file():
                project = project_dir.relative_to(worktree)
                found.add(BenchmarkEntrypoint(project, f"{package_dir.name}.benchmark"))
    return sorted(found, key=BenchmarkEntrypoint.label)


def resolve_benchmark_entrypoint(worktree: Path, configured: BenchmarkEntrypoint | None) -> BenchmarkEntrypoint | str:
    if configured is not None:
        project_dir = worktree / configured.project
        if not (project_dir / "pyproject.toml").is_file():
            return f"configured benchmark project {configured.project.as_posix()} has no pyproject.toml"
        if not _module_source_exists(project_dir, configured.module):
            return f"configured benchmark module {configured.label()} not found under src/"
        return configured
    discovered = discover_benchmark_entrypoints(worktree)
    if len(discovered) == 1:
        return discovered[0]
    if not discovered:
        return "no benchmark entrypoint (src/<pkg>/benchmark/__main__.py in a pyproject project)"
    labels = ", ".join(entry.label() for entry in discovered)
    return f"ambiguous benchmark entrypoints ({labels}); pick one with --benchmark-entrypoint"


def run_held_out_benchmark(
    worktree: Path, entrypoint: BenchmarkEntrypoint, commit_sha: str, report_path: Path
) -> str | None:
    command = ["uv", "run", "--frozen", "python", "-m", entrypoint.module]
    command += ["--commit-sha", commit_sha, "--out", str(report_path)]
    try:
        completed = subprocess.run(
            command,
            cwd=worktree / entrypoint.project,
            capture_output=True,
            text=True,
            timeout=BENCHMARK_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return f"{entrypoint.module} timed out after {BENCHMARK_TIMEOUT_SECONDS}s"
    except OSError as error:
        return f"{entrypoint.module} could not start: {error}"
    if completed.returncode != 0:
        last_line = (completed.stderr or completed.stdout).strip().splitlines()[-1:] or [""]
        return f"{entrypoint.module} exited {completed.returncode}: {last_line[0]}"
    return None


def not_measured(reason: str) -> dict[str, Any]:
    return {"status": "NOT_MEASURED", "reason": reason}


def _same_commit(report_sha: str, commit_sha: str) -> bool:
    report_sha, commit_sha = report_sha.lower(), commit_sha.lower()
    return bool(report_sha) and (commit_sha.startswith(report_sha) or report_sha.startswith(commit_sha))


def _open_tasks(report: dict[str, Any], counts: dict[str, Any]) -> int:
    reported = report.get("open_tasks")
    if isinstance(reported, int) and not isinstance(reported, bool):
        return reported
    return int(counts["total"]) - int(counts["passed"])


def load_open_task_floors(path: Path | None) -> dict[str, dict[str, Any]]:
    if path is None or not path.is_file():
        return {}
    document = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(document, dict):
        raise ValueError(f"{path} is not a JSON object of repo name to floor entry")
    for name, entry in document.items():
        floor = entry.get("open_task_floor") if isinstance(entry, dict) else None
        if not isinstance(floor, int) or isinstance(floor, bool) or not str(entry.get("issue", "")).strip():
            raise ValueError(f"{path}: entry {name!r} needs an integer open_task_floor and an issue")
    return document


def saturation_verdict(held_out: dict[str, Any], floor_entry: dict[str, Any] | None) -> dict[str, Any]:
    if floor_entry is None or held_out.get("status") != "MEASURED":
        return {}
    floor = floor_entry["open_task_floor"]
    return {
        "open_task_floor": floor,
        "floor_issue": str(floor_entry["issue"]),
        "saturated": held_out["open_tasks"] < floor,
    }


def saturation_note(held_out: dict[str, Any]) -> str:
    if not held_out.get("saturated"):
        return ""
    return (
        f"{SATURATED}: {held_out['open_tasks']} open tasks, below the floor of {held_out['open_task_floor']}; "
        f"see issue {held_out['floor_issue']}"
    )


def held_out_summary(held_out: dict[str, Any]) -> str:
    if held_out.get("status") != "MEASURED":
        return "NOT_MEASURED"
    open_tasks = held_out.get("open_tasks", held_out["total"] - held_out["passed"])
    summary = f"{held_out['pass_at_1']} ({held_out['passed']}/{held_out['total']}), open {open_tasks}"
    note = saturation_note(held_out)
    return f"{summary}, {note}" if note else summary


def read_pass_at_one_report(report_path: Path, commit_sha: str) -> dict[str, Any]:
    try:
        report = json.loads(report_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return not_measured(f"unreadable PassAtOneReport: {error}")
    if not isinstance(report, dict) or report.get("metric") != PASS_AT_ONE_METRIC:
        return not_measured(f"report is not a {PASS_AT_ONE_METRIC} PassAtOneReport")
    if not _same_commit(str(report.get("commit_sha", "")), commit_sha):
        return not_measured(f"report commit_sha {report.get('commit_sha')!r} does not match {commit_sha}")
    counts = {key: report.get(key) for key in ("passed", "total")}
    counts_are_integers = all(isinstance(value, int) for value in counts.values())
    if not counts_are_integers or not isinstance(report.get("pass_at_1"), int | float):
        return not_measured("report lacks integer passed/total or numeric pass_at_1")
    return {
        "status": "MEASURED",
        "commit_sha": report["commit_sha"],
        "pass_at_1": float(report["pass_at_1"]),
        **counts,
        "open_tasks": _open_tasks(report, counts),
        "schema_version": report.get("schema_version"),
    }


def measure_held_out_pass_at_1(
    worktree: Path,
    commit_sha: str,
    runner: BenchmarkRunner = run_held_out_benchmark,
    configured: BenchmarkEntrypoint | None = None,
) -> dict[str, Any]:
    entrypoint = resolve_benchmark_entrypoint(worktree, configured)
    if isinstance(entrypoint, str):
        return not_measured(entrypoint)
    with tempfile.TemporaryDirectory(prefix="held-out-pass-at-1-") as scratch:
        report_path = Path(scratch) / "pass_at_1.json"
        failure = runner(worktree, entrypoint, commit_sha, report_path)
        if failure is not None:
            return not_measured(failure)
        if not report_path.is_file():
            return not_measured(f"{entrypoint.module} wrote no PassAtOneReport")
        measured = read_pass_at_one_report(report_path, commit_sha)
    return {**measured, "entrypoint": entrypoint.label()}
