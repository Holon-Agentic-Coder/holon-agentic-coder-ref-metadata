from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ecosystem_audit  # noqa: E402
import slow_improvements  # noqa: E402

REPO_URL = "https://github.com/Org/sample-service"


def _init_repo(repo: Path, calibrations: list[dict[str, object]] | None = None) -> Path:
    repo.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-b", "main"], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(
        ["git", "remote", "add", "origin", f"{REPO_URL}.git"], cwd=str(repo), check=True, capture_output=True
    )
    (repo / "src").mkdir()
    (repo / "src" / "app.py").write_text("def ok() -> int:\n    return 1\n", encoding="utf-8")
    if calibrations is not None:
        ledger = repo / "holon-knowledge" / "ledger"
        ledger.mkdir(parents=True)
        (ledger / "executions.jsonl").write_text(
            "".join(json.dumps(row) + "\n" for row in calibrations), encoding="utf-8"
        )
    subprocess.run(["git", "add", "."], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=t@example.com", "commit", "-m", "init"],
        cwd=str(repo),
        check=True,
        capture_output=True,
    )
    return repo


def _write_bean(harness: Path, bean_id: str, status: str) -> None:
    beans_dir = harness / ".beans"
    beans_dir.mkdir(parents=True, exist_ok=True)
    (beans_dir / f"sample-{bean_id}--task.md").write_text(
        f"---\n# sample-{bean_id}\nstatus: {status}\n---\n", encoding="utf-8"
    )


def _write_flow_log(harness: Path, slug: str, bean_id: str, blocks: list[tuple[int, str, str, int]]) -> None:
    todo_dir = harness / "todo"
    todo_dir.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    for pid, start, end, exit_code in blocks:
        kind = "LAUNCH" if not lines else "RESUME"
        lines.extend(
            [
                f"[{start}] ===== {kind} run_holon_flow.py pid={pid} "
                f"todo/intent-{bean_id}-{slug}.json --bean {bean_id} =====",
                f"[{start}] INFO: Resolved target repository: sample-service (/apps/sample-service/main)",
                f"[{start}] INFO: step start: stage:intent",
                f"[{end}] INFO: step end: holon-run:agent:model (exit {exit_code}, 100.0 s, wall 100 s)",
            ]
        )
    (todo_dir / f"flow-{slug}.log").write_text("\n".join(lines) + "\n", encoding="utf-8")


def test_audit_flags_bean_with_more_than_two_attempts_and_no_large_increment(tmp_path: Path) -> None:
    repo = _init_repo(
        tmp_path / "sample-service",
        calibrations=[
            {
                "action_origin": "calibration",
                "calibration_report_path": "plans/big_calibration.md",
                "predicted_metrics": {"ev": 40.0},
                "actual_metrics": {"ev": 42.0, "files_changed": 25},
            }
        ],
    )
    harness = tmp_path / "harness"
    (harness / ".subagent").mkdir(parents=True)
    _write_bean(harness, "0409", "in-progress")
    _write_bean(harness, "0700", "completed")
    _write_bean(harness, "0701", "in-progress")
    _write_bean(harness, "0702", "in-progress")

    _write_flow_log(
        harness,
        "recheck-v1",
        "0409",
        [
            (101, "2026-12-10T00:00:00Z", "2026-12-10T01:00:00Z", 1),
            (102, "2026-12-10T01:10:00Z", "2026-12-10T02:10:00Z", 1),
        ],
    )
    _write_flow_log(
        harness,
        "recheck-v2",
        "0409",
        [(103, "2026-12-10T02:20:00Z", "2026-12-10T03:20:00Z", 1)],
    )
    _write_flow_log(
        harness,
        "closed-three-attempts",
        "0700",
        [
            (201, "2026-12-10T00:00:00Z", "2026-12-10T00:10:00Z", 1),
            (202, "2026-12-10T00:20:00Z", "2026-12-10T00:30:00Z", 1),
            (203, "2026-12-10T00:40:00Z", "2026-12-10T00:50:00Z", 0),
        ],
    )
    _write_flow_log(
        harness,
        "two-attempts-only",
        "0701",
        [
            (301, "2026-12-10T00:00:00Z", "2026-12-10T00:30:00Z", 1),
            (302, "2026-12-10T00:40:00Z", "2026-12-10T01:10:00Z", 1),
        ],
    )
    _write_flow_log(
        harness,
        "large-merged-cut",
        "0702",
        [
            (401, "2026-12-10T00:00:00Z", "2026-12-10T00:30:00Z", 1),
            (402, "2026-12-10T00:40:00Z", "2026-12-10T01:10:00Z", 1),
            (403, "2026-12-10T01:20:00Z", "2026-12-10T01:50:00Z", 0),
        ],
    )
    log_702 = harness / "todo" / "flow-large-merged-cut.log"
    log_702.write_text(
        log_702.read_text(encoding="utf-8")
        + "[2026-12-10T01:50:00Z] ✅ Calibration report included in PR diff: plans/big_calibration.md\n",
        encoding="utf-8",
    )

    flagged = slow_improvements.flag_slow_beans(repo, repo / ".git", harness, lambda _pid: False)
    assert [item["bean"] for item in flagged] == ["0409"]
    assert flagged[0]["attempts"] == 3
    assert flagged[0]["cuts"] == 2
    assert flagged[0]["merged_flows"] == 0
    assert flagged[0]["slot_hours"] == 3.0


def _snapshot(generated_at: str, shallow_wrappers: int, files_over_350: int) -> dict[str, Any]:
    return {
        "generated_at": generated_at,
        "repos": [
            {
                "name": "sample-service",
                "codebase": {
                    "src": {
                        "shallow_wrappers": shallow_wrappers,
                        "files_over_350": files_over_350,
                        "max_cc": 12,
                        "bare_except": 0,
                        "broad_except": 0,
                        "silent_except_pass": 0,
                        "docstrings_total": 0,
                        "other_prose_comments": 0,
                    },
                    "architecture": {"import_cycle_count": 0},
                    "tests": {"unittest_imports": 0},
                    "budgets": {},
                },
                "agent_loop": {"knowledge": {}},
            }
        ],
    }


def test_audit_flags_tracked_metric_after_more_than_two_small_increments_not_large_increments() -> None:
    slow_snaps = [
        _snapshot("2026-12-01T00:00:00Z", 260, 20),
        _snapshot("2026-12-02T00:00:00Z", 252, 8),
        _snapshot("2026-12-03T00:00:00Z", 244, 0),
        _snapshot("2026-12-04T00:00:00Z", 236, 0),
    ]
    flagged = slow_improvements.flag_slow_metrics(slow_snaps, "sample-service")
    assert [item["metric"] for item in flagged] == ["src.shallow_wrappers"]
    assert flagged[0]["attempts"] == 3
    assert flagged[0]["large_increments"] == 0
    assert flagged[0]["small_increments"] == 3

    large_snaps = [
        _snapshot("2026-12-01T00:00:00Z", 256, 10),
        _snapshot("2026-12-02T00:00:00Z", 90, 4),
        _snapshot("2026-12-03T00:00:00Z", 0, 0),
    ]
    assert slow_improvements.flag_slow_metrics(large_snaps, "sample-service") == []


def test_ecosystem_audit_emits_slow_improvement_flags_in_json_and_markdown(tmp_path: Path) -> None:
    repo = _init_repo(tmp_path / "sample-service")
    wrappers = "\n".join(f"def w_{i}(x: int) -> int:\n    return ok()\n" for i in range(22))
    (repo / "src" / "app.py").write_text("def ok() -> int:\n    return 1\n\n" + wrappers, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=str(repo), check=True, capture_output=True)
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=t@example.com", "commit", "-m", "wrappers"],
        cwd=str(repo),
        check=True,
        capture_output=True,
    )
    harness = tmp_path / "harness"
    (harness / ".subagent").mkdir(parents=True)
    _write_bean(harness, "0409", "in-progress")
    _write_flow_log(
        harness,
        "recheck",
        "0409",
        [
            (101, "2026-12-10T00:00:00Z", "2026-12-10T01:00:00Z", 1),
            (102, "2026-12-10T01:05:00Z", "2026-12-10T02:05:00Z", 1),
            (103, "2026-12-10T02:10:00Z", "2026-12-10T03:10:00Z", 1),
        ],
    )
    out_dir = tmp_path / "docs"
    snapshot_dir = tmp_path / "todo"
    snapshot_dir.mkdir()
    for day, count in ((1, 26), (2, 25), (3, 24), (4, 23)):
        snap = _snapshot(f"2026-12-0{day}T00:00:00Z", count, 0)
        (snapshot_dir / f"ecosystem-audit-report-2026-12-0{day}T00-00-00Z.json").write_text(
            json.dumps(snap), encoding="utf-8"
        )

    assert (
        ecosystem_audit.main(
            [
                "--repo",
                str(repo),
                "--ref",
                "HEAD",
                "--harness-root",
                str(harness),
                "--out-dir",
                str(out_dir),
                "--snapshot-dir",
                str(snapshot_dir),
            ]
        )
        == 0
    )

    [current_json] = [p for p in snapshot_dir.glob("*.json") if "2026-12-0" not in p.name]
    payload = json.loads(current_json.read_text(encoding="utf-8"))
    slow = payload["repos"][0]["agent_loop"]["slow_improvement_flags"]
    assert slow["status"] == "MEASURED"
    assert slow["flagged_count"] == 2
    assert [item["bean"] for item in slow["flagged_beans"]] == ["0409"]
    assert [item["metric"] for item in slow["flagged_metrics"]] == ["src.shallow_wrappers"]

    [md_path] = list(out_dir.glob("*.md"))
    markdown = md_path.read_text(encoding="utf-8")
    assert "## Slow Improvement Flags (>2 Attempts Without Large Increments)" in markdown
    assert "`sample-service` `bean:0409`:" in markdown
    assert "`sample-service` `metric:src.shallow_wrappers`:" in markdown
    assert "slow_improvements=2 (bean:0409, src.shallow_wrappers)" in markdown
