from __future__ import annotations

import functools
import io
import json
import subprocess
import sys
from collections.abc import Mapping
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ecosystem_audit  # noqa: E402
import held_out_benchmark  # noqa: E402
import held_out_history  # noqa: E402
import measure_agent_loop  # noqa: E402

SHA = "693f8178909d68f8c57b3636e03b9350bcba3cfe"
NESTED_BENCHMARK = "apps/sandbox/src/sandbox_pkg/benchmark/__main__.py"
ROOT_BENCHMARK = "src/root_pkg/benchmark/__main__.py"


def _write(worktree: Path, files: dict[str, str]) -> Path:
    for rel, content in files.items():
        path = worktree / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    return worktree


def _nested_project(worktree: Path) -> Path:
    return _write(worktree, {"apps/sandbox/pyproject.toml": "", NESTED_BENCHMARK: ""})


def _root_project(worktree: Path) -> Path:
    return _write(worktree, {"pyproject.toml": "", ROOT_BENCHMARK: ""})


def _report_writer(
    report: Mapping[str, object], seen: list[held_out_benchmark.BenchmarkEntrypoint] | None = None
) -> held_out_benchmark.BenchmarkRunner:
    def write_report(
        worktree: Path, entrypoint: held_out_benchmark.BenchmarkEntrypoint, commit_sha: str, report_path: Path
    ) -> str | None:
        if seen is not None:
            seen.append(entrypoint)
        report_path.write_text(json.dumps(report), encoding="utf-8")
        return None

    return write_report


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _init_repo(repo_dir: Path, files: dict[str, str]) -> str:
    _write(repo_dir, files)
    _git(repo_dir, "init", "-b", "main")
    _git(repo_dir, "add", *files)
    _git(repo_dir, "commit", "-m", "init")
    return _git(repo_dir, "rev-parse", "HEAD")


def test_discovery_finds_nested_and_root_level_benchmark_projects(tmp_path: Path) -> None:
    nested = held_out_benchmark.discover_benchmark_entrypoints(_nested_project(tmp_path / "nested"))
    assert [entry.label() for entry in nested] == ["apps/sandbox:sandbox_pkg.benchmark"]
    root_level = held_out_benchmark.discover_benchmark_entrypoints(_root_project(tmp_path / "root"))
    assert [entry.label() for entry in root_level] == [".:root_pkg.benchmark"]
    no_pyproject = _write(tmp_path / "bare", {ROOT_BENCHMARK: ""})
    assert held_out_benchmark.discover_benchmark_entrypoints(no_pyproject) == []


def test_held_out_pass_at_1_reads_the_report_for_the_audited_commit_via_the_discovered_entrypoint(
    tmp_path: Path,
) -> None:
    report = {
        "commit_sha": SHA,
        "metric": "held_out_pass_at_1",
        "pass_at_1": 0.738,
        "passed": 31,
        "total": 42,
        "results": [],
        "schema_version": 1,
    }
    seen: list[held_out_benchmark.BenchmarkEntrypoint] = []
    measured = held_out_benchmark.measure_held_out_pass_at_1(_root_project(tmp_path), SHA, _report_writer(report, seen))
    assert measured == {
        "status": "MEASURED",
        "commit_sha": SHA,
        "pass_at_1": 0.738,
        "passed": 31,
        "total": 42,
        "open_tasks": 11,
        "schema_version": 1,
        "entrypoint": ".:root_pkg.benchmark",
    }
    assert seen == [held_out_benchmark.BenchmarkEntrypoint(Path("."), "root_pkg.benchmark")]


@pytest.mark.parametrize(
    ("report", "reason"),
    [
        ({"metric": "held_out_pass_at_1", "commit_sha": "0000000", "pass_at_1": 1.0, "passed": 1, "total": 1}, "match"),
        ({"metric": "other", "commit_sha": "693f817", "pass_at_1": 1.0, "passed": 1, "total": 1}, "PassAtOneReport"),
        ({"metric": "held_out_pass_at_1", "commit_sha": "693f817", "pass_at_1": 1.0}, "integer"),
    ],
)
def test_held_out_pass_at_1_refuses_a_report_for_another_commit_or_shape(
    tmp_path: Path, report: dict[str, object], reason: str
) -> None:
    measured = held_out_benchmark.measure_held_out_pass_at_1(
        _nested_project(tmp_path), "693f8178909d", _report_writer(report)
    )
    assert measured["status"] == "NOT_MEASURED"
    assert reason in measured["reason"]


def test_held_out_pass_at_1_is_not_measured_without_a_benchmark_when_ambiguous_or_when_the_runner_fails(
    tmp_path: Path,
) -> None:
    def must_not_run(*_: object) -> str | None:
        raise AssertionError("runner called without a single benchmark entrypoint")

    absent = held_out_benchmark.measure_held_out_pass_at_1(tmp_path / "empty", "693f817", must_not_run)
    assert absent["status"] == "NOT_MEASURED"
    assert absent["reason"].startswith("no benchmark entrypoint")

    both = _root_project(_nested_project(tmp_path / "both"))
    ambiguous = held_out_benchmark.measure_held_out_pass_at_1(both, "693f817", must_not_run)
    assert "ambiguous" in ambiguous["reason"]
    assert "--benchmark-entrypoint" in ambiguous["reason"]

    def failing_runner(*_: object) -> str | None:
        return "sandbox_pkg.benchmark exited 2: boom"

    failed = held_out_benchmark.measure_held_out_pass_at_1(_nested_project(tmp_path / "f"), "693f817", failing_runner)
    assert failed == {"status": "NOT_MEASURED", "reason": "sandbox_pkg.benchmark exited 2: boom"}


def test_a_configured_entrypoint_overrides_discovery_and_is_validated(tmp_path: Path) -> None:
    both = _root_project(_nested_project(tmp_path / "both"))
    report = {"metric": "held_out_pass_at_1", "commit_sha": SHA, "pass_at_1": 0.5, "passed": 1, "total": 2}
    seen: list[held_out_benchmark.BenchmarkEntrypoint] = []
    configured = held_out_benchmark.BenchmarkEntrypoint.parse("apps/sandbox:sandbox_pkg.benchmark")
    measured = held_out_benchmark.measure_held_out_pass_at_1(both, SHA, _report_writer(report, seen), configured)
    assert measured["entrypoint"] == "apps/sandbox:sandbox_pkg.benchmark"
    assert seen == [configured]

    missing = held_out_benchmark.BenchmarkEntrypoint.parse("apps/sandbox:other.benchmark")
    refused = held_out_benchmark.measure_held_out_pass_at_1(both, SHA, _report_writer(report), missing)
    assert refused["reason"] == "configured benchmark module apps/sandbox:other.benchmark not found under src/"
    with pytest.raises(ValueError):
        held_out_benchmark.BenchmarkEntrypoint.parse("no-module-separator")
    with pytest.raises(ValueError):
        ecosystem_audit.parse_benchmark_entrypoints(["apps/sandbox:sandbox_pkg.benchmark"])
    assert ecosystem_audit.parse_benchmark_entrypoints(["coh=.:pkg.benchmark"]) == {
        "coh": held_out_benchmark.BenchmarkEntrypoint(Path("."), "pkg.benchmark")
    }


def test_measure_agent_loop_reports_pass_at_1_and_drops_the_gap_when_measured(tmp_path: Path) -> None:
    repo = tmp_path / "bench_repo"
    sha = _init_repo(repo, {"pyproject.toml": "", ROOT_BENCHMARK: ""})
    report = {"metric": "held_out_pass_at_1", "commit_sha": sha, "pass_at_1": 1.0, "passed": 8, "total": 8}
    res = measure_agent_loop.measure_agent_loop(
        repo, repo / ".git", sha, window=5, benchmark_runner=_report_writer(report)
    )
    assert res["held_out_benchmark"]["pass_at_1"] == 1.0
    assert "held_out_pass_at_1" not in res["not_measured"]

    plain = tmp_path / "plain_repo"
    plain_sha = _init_repo(plain, {"src/app.py": "x = 1\n"})
    plain_res = measure_agent_loop.measure_agent_loop(plain, plain / ".git", plain_sha, window=5)
    assert plain_res["held_out_benchmark"]["status"] == "NOT_MEASURED"
    assert plain_res["not_measured"]["held_out_pass_at_1"].startswith("NOT_MEASURED: no benchmark entrypoint")


def _snapshot(generated_at: str, held_out: Mapping[str, object]) -> dict[str, object]:
    return {
        "generated_at": generated_at,
        "repos": [{"name": "svc", "commit_sha": SHA, "agent_loop": {"held_out_benchmark": held_out}}],
    }


def test_history_collects_pass_at_1_per_audit_from_json_and_markdown_snapshots(tmp_path: Path) -> None:
    measured = {"status": "MEASURED", "pass_at_1": 0.75, "passed": 30, "total": 40}
    (tmp_path / "ecosystem-audit-report-2026-12-04T01-00-00Z.json").write_text(
        json.dumps(_snapshot("2026-12-04T01:00:00Z", measured)), encoding="utf-8"
    )
    markdown = (
        "# Ecosystem Audit Report (2026-12-03T01:00:00Z)\n\n"
        "## 12-Aspect Signals: `svc`\n\n| 11. Self | reverts=0/5, pass@1=1.0 (8/8) | 9.5+ |\n\n"
        "## 12-Aspect Signals: `other`\n\n| 11. Self | reverts=0/5, pass@1=NOT_MEASURED | 9.5+ |\n"
    )
    (tmp_path / "ecosystem-audit-report-2026-12-03T01-00-00Z.md").write_text(markdown, encoding="utf-8")
    (tmp_path / "ecosystem-audit-report-2026-12-02T01-00-00Z.json").write_text("{broken", encoding="utf-8")
    current = _snapshot("2026-12-05T01:00:00Z", {"status": "NOT_MEASURED", "reason": "x"})

    rows = held_out_history.collect_history(tmp_path, current)
    assert [(row["generated_at"], row["repo"], row["pass_at_1"]) for row in rows] == [
        ("2026-12-03T01:00:00Z", "other", None),
        ("2026-12-03T01:00:00Z", "svc", 1.0),
        ("2026-12-04T01:00:00Z", "svc", 0.75),
        ("2026-12-05T01:00:00Z", "svc", None),
    ]
    rendered = "\n".join(held_out_history.render_history(rows))
    assert "## Held-out pass@1 per Audit" in rendered
    assert "| 2026-12-04T01:00:00Z | svc | 0.750 | 30/40 | `###############.....` |" in rendered

    stream = io.StringIO()
    held_out_history.write_csv(rows, stream)
    assert stream.getvalue().splitlines()[0] == "generated_at,repo,commit_sha,status,pass_at_1,passed,total"
    assert f"2026-12-04T01:00:00Z,svc,{SHA},MEASURED,0.75,30,40" in stream.getvalue()


def test_out_dir_report_records_pass_at_1_and_plots_earlier_runs(tmp_path: Path) -> None:
    repo = tmp_path / "svc"
    _init_repo(repo, {"src/app.py": "x = 1\n"})
    out_dir = tmp_path / "reports"
    out_dir.mkdir()
    earlier = _snapshot("2026-12-01T00:00:00Z", {"status": "MEASURED", "pass_at_1": 0.5, "passed": 21, "total": 42})
    (out_dir / "ecosystem-audit-report-2026-12-01T00-00-00Z.json").write_text(json.dumps(earlier), encoding="utf-8")

    assert ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(out_dir)]) == 0
    [written] = [p for p in out_dir.glob("*.md")]
    text = written.read_text(encoding="utf-8")
    assert "| Held-out pass@1 | NOT_MEASURED |" in text
    assert "| 2026-12-01T00:00:00Z | svc | 0.500 | 21/42 |" in text
    rows = held_out_history.collect_history(out_dir)
    assert [row["status"] for row in rows] == ["MEASURED", "NOT_MEASURED"]


def test_history_reads_earlier_snapshots_beside_hand_written_reports(tmp_path: Path) -> None:
    repo = tmp_path / "svc"
    _init_repo(repo, {"src/app.py": "x = 1\n"})
    docs_dir = tmp_path / "docs"
    todo_dir = tmp_path / "todo"
    docs_dir.mkdir()
    todo_dir.mkdir()
    earlier_audits = {"2026-12-01T00:00:00Z": (21, 42), "2026-12-02T00:00:00Z": (30, 40)}
    for generated_at, (passed, total) in earlier_audits.items():
        stamp = generated_at.replace(":", "-")
        held_out = {"status": "MEASURED", "pass_at_1": passed / total, "passed": passed, "total": total}
        (todo_dir / f"ecosystem-audit-report-{stamp}.json").write_text(
            json.dumps(_snapshot(generated_at, held_out)), encoding="utf-8"
        )
        (docs_dir / f"ecosystem-audit-report-{stamp}.md").write_text(
            "# Self-improvement audit\n\nWritten by hand; no signal tables.\n", encoding="utf-8"
        )

    arguments = ["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(docs_dir), "--snapshot-dir", str(todo_dir)]
    assert ecosystem_audit.main(arguments) == 0

    earlier_names = {f"ecosystem-audit-report-{at.replace(':', '-')}.json" for at in earlier_audits}
    [snapshot_path] = [p for p in todo_dir.glob("*.json") if p.name not in earlier_names]
    snapshot = json.loads(snapshot_path.read_text(encoding="utf-8"))
    assert [(row["generated_at"], row["repo"], row["passed"]) for row in snapshot["held_out_history"]] == [
        ("2026-12-01T00:00:00Z", "svc", 21),
        ("2026-12-02T00:00:00Z", "svc", 30),
        (snapshot["generated_at"], "svc", None),
    ]
    text = (docs_dir / snapshot_path.with_suffix(".md").name).read_text(encoding="utf-8")
    assert "| 2026-12-01T00:00:00Z | svc | 0.500 | 21/42 |" in text
    assert "| 2026-12-02T00:00:00Z | svc | 0.750 | 30/40 |" in text

    stream = io.StringIO()
    held_out_history.write_csv(held_out_history.collect_history([docs_dir, todo_dir]), stream)
    assert len(stream.getvalue().splitlines()) == 4
    assert [row["generated_at"] for row in held_out_history.collect_history(docs_dir)] == [snapshot["generated_at"]]


def _measured(passed: int, total: int, **extra: object) -> dict[str, object]:
    return {"status": "MEASURED", "pass_at_1": round(passed / total, 6), "passed": passed, "total": total, **extra}


def test_report_open_tasks_is_read_or_derived_from_the_counts(tmp_path: Path) -> None:
    base = {"metric": "held_out_pass_at_1", "commit_sha": SHA, "pass_at_1": 0.8, "passed": 8, "total": 10}
    derived = held_out_benchmark.measure_held_out_pass_at_1(_root_project(tmp_path), SHA, _report_writer(base))
    assert derived["open_tasks"] == 2
    stated = held_out_benchmark.measure_held_out_pass_at_1(
        _root_project(tmp_path), SHA, _report_writer({**base, "open_tasks": 3})
    )
    assert stated["open_tasks"] == 3


def test_a_report_at_the_floor_is_not_saturated_and_one_below_it_is() -> None:
    floor = {"open_task_floor": 5, "bean": "0831"}
    at_floor = _measured(44, 49, open_tasks=5)
    at_floor.update(held_out_benchmark.saturation_verdict(at_floor, floor))
    assert at_floor["saturated"] is False
    assert held_out_benchmark.held_out_summary(at_floor) == "0.897959 (44/49), open 5"

    below = _measured(45, 49, open_tasks=4)
    below.update(held_out_benchmark.saturation_verdict(below, floor))
    assert below["saturated"] is True
    assert held_out_benchmark.held_out_summary(below) == (
        "0.918367 (45/49), open 4, SATURATED: 4 open tasks, below the floor of 5; see bean 0831"
    )

    assert held_out_benchmark.saturation_verdict(_measured(1, 1, open_tasks=0), None) == {}
    assert held_out_benchmark.saturation_verdict({"status": "NOT_MEASURED", "reason": "x"}, floor) == {}
    assert held_out_benchmark.held_out_summary({"status": "NOT_MEASURED"}) == "NOT_MEASURED"


def test_open_task_floors_file_is_validated_and_the_recorded_floor_loads(tmp_path: Path) -> None:
    assert held_out_benchmark.load_open_task_floors(tmp_path / "absent.json") == {}
    assert held_out_benchmark.load_open_task_floors(None) == {}
    recorded = held_out_benchmark.load_open_task_floors(ROOT / held_out_benchmark.OPEN_TASK_FLOORS_RELATIVE_PATH)
    assert recorded["holon-coherence"]["open_task_floor"] >= 1
    assert recorded["holon-coherence"]["bean"]
    broken = tmp_path / "floors.json"
    for content in ('{"svc": {"open_task_floor": "5", "bean": "1"}}', '{"svc": {"open_task_floor": 5}}', "[]"):
        broken.write_text(content, encoding="utf-8")
        with pytest.raises(ValueError):
            held_out_benchmark.load_open_task_floors(broken)


def test_the_audit_prints_saturated_for_a_repo_below_its_floor(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "svc"
    sha = _init_repo(repo, {"pyproject.toml": "", ROOT_BENCHMARK: ""})
    floors = tmp_path / "floors.json"
    floors.write_text(json.dumps({"svc": {"open_task_floor": 5, "bean": "0831"}}), encoding="utf-8")
    arguments = ["--repo", str(repo), "--ref", "HEAD", "--open-task-floors", str(floors)]

    def run_with(passed: int) -> tuple[str, str]:
        report = {"metric": "held_out_pass_at_1", "commit_sha": sha, "pass_at_1": passed / 10, "passed": passed}
        runner = _report_writer({**report, "total": 10})
        monkeypatch.setattr(
            ecosystem_audit,
            "measure_agent_loop",
            functools.partial(measure_agent_loop.measure_agent_loop, benchmark_runner=runner),
        )
        assert ecosystem_audit.main(arguments) == 0
        captured = capsys.readouterr()
        return captured.out, captured.err

    at_floor_out, at_floor_err = run_with(5)
    assert "| Held-out pass@1 | 0.5 (5/10), open 5 |" in at_floor_out
    assert "SATURATED" not in at_floor_out + at_floor_err

    below_out, below_err = run_with(6)
    assert "open 4, SATURATED: 4 open tasks, below the floor of 5; see bean 0831 |" in below_out
    assert "pass@1=0.6 (6/10) SATURATED" in below_out
    assert "svc held-out benchmark SATURATED" in below_err
