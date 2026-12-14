from __future__ import annotations

import functools
import json
import subprocess
from pathlib import Path
from typing import Any

import ecosystem_audit
import gh_ci_verification
import measure_agent_loop
import pytest
import verification_history

ROOT = Path(__file__).resolve().parent.parent

REPO_SLUG = "Org/sample-service"
SHA_FLAKY = "1111111111111111111111111111111111111111"
SHA_CLEAN = "2222222222222222222222222222222222222222"
SHA_MAIN = "3333333333333333333333333333333333333333"
SHA_PENDING = "4444444444444444444444444444444444444444"


def _init_git_repo(repo_dir: Path) -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    for args in (
        ["init", "-b", "main"],
        ["remote", "add", "origin", f"https://github.com/{REPO_SLUG}.git"],
    ):
        subprocess.run(["git", *args], cwd=str(repo_dir), check=True, capture_output=True)
    (repo_dir / "src").mkdir()
    (repo_dir / "src" / "app.py").write_text("def ok() -> int:\n    return 1\n", encoding="utf-8")
    for args in (
        ["add", "."],
        ["-c", "user.name=Test", "-c", "user.email=t@example.com", "commit", "-m", "init"],
    ):
        subprocess.run(["git", *args], cwd=str(repo_dir), check=True, capture_output=True)
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=str(repo_dir), text=True).strip()


def _check_run(name: str, conclusion: str, started: str, completed: str) -> dict[str, Any]:
    return {
        "name": name,
        "status": "COMPLETED",
        "conclusion": conclusion,
        "startedAt": started,
        "completedAt": completed,
    }


def _recorded_gh_fixture(args: list[str]) -> subprocess.CompletedProcess[str]:
    joined = " ".join(args)
    if f"repos/{REPO_SLUG}/actions/runs?per_page=" in joined:
        payload: Any = {
            "workflow_runs": [
                {
                    "id": 9001,
                    "name": "Test - Integration",
                    "event": "pull_request",
                    "head_branch": "feature-a",
                    "head_sha": SHA_FLAKY,
                    "run_attempt": 2,
                    "conclusion": "success",
                },
                {
                    "id": 9002,
                    "name": "Test - Unit",
                    "event": "push",
                    "head_branch": "main",
                    "head_sha": SHA_MAIN,
                    "run_attempt": 1,
                    "conclusion": "success",
                },
            ]
        }
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")

    if f"repos/{REPO_SLUG}/actions/runs/9001/attempts/1/jobs" in joined:
        jobs = [
            {
                "name": "integration (ubuntu-latest)",
                "conclusion": "failure",
                "started_at": "2026-12-10T10:01:00Z",
                "completed_at": "2026-12-10T10:03:00Z",
            }
        ]
        return subprocess.CompletedProcess(args, 0, json.dumps({"jobs": jobs}), "")

    if f"repos/{REPO_SLUG}/actions/runs/9001/attempts/2/jobs" in joined:
        jobs = [
            {
                "name": "integration (ubuntu-latest)",
                "conclusion": "success",
                "started_at": "2026-12-10T10:05:00Z",
                "completed_at": "2026-12-10T10:07:00Z",
            }
        ]
        return subprocess.CompletedProcess(args, 0, json.dumps({"jobs": jobs}), "")

    if f"repos/{REPO_SLUG}/rules/branches/main" in joined:
        rules = [
            {
                "type": "required_status_checks",
                "parameters": {
                    "required_status_checks": [
                        {"context": "unit (ubuntu-latest)"},
                        {"context": "integration (ubuntu-latest)"},
                    ]
                },
            }
        ]
        return subprocess.CompletedProcess(args, 0, json.dumps(rules), "")

    if args[:2] == ["api", "graphql"]:
        gql = {
            "data": {
                "repository": {
                    "pullRequests": {
                        "nodes": [
                            {
                                "number": 101,
                                "commits": {
                                    "nodes": [
                                        {
                                            "commit": {
                                                "oid": SHA_FLAKY,
                                                "pushedDate": "2026-12-10T10:00:00Z",
                                                "committedDate": "2026-12-10T09:59:00Z",
                                                "checkSuites": {
                                                    "nodes": [
                                                        {
                                                            "createdAt": "2026-12-10T10:00:05Z",
                                                            "workflowRun": {"event": "pull_request"},
                                                            "checkRuns": {
                                                                "nodes": [
                                                                    _check_run(
                                                                        "unit (ubuntu-latest)",
                                                                        "SUCCESS",
                                                                        "2026-12-10T10:00:10Z",
                                                                        "2026-12-10T10:02:00Z",
                                                                    ),
                                                                    _check_run(
                                                                        "integration (ubuntu-latest)",
                                                                        "SUCCESS",
                                                                        "2026-12-10T10:05:00Z",
                                                                        "2026-12-10T10:07:00Z",
                                                                    ),
                                                                    _check_run(
                                                                        "optional-lint",
                                                                        "SUCCESS",
                                                                        "2026-12-10T10:00:10Z",
                                                                        "2026-12-10T10:50:00Z",
                                                                    ),
                                                                ]
                                                            },
                                                        }
                                                    ]
                                                },
                                            }
                                        }
                                    ]
                                },
                                "timelineItems": {"nodes": []},
                            },
                            {
                                "number": 102,
                                "commits": {
                                    "nodes": [
                                        {
                                            "commit": {
                                                "oid": SHA_CLEAN,
                                                "pushedDate": None,
                                                "committedDate": "2026-12-10T11:00:00Z",
                                                "checkSuites": {
                                                    "nodes": [
                                                        {
                                                            "createdAt": "2026-12-10T11:01:00Z",
                                                            "workflowRun": {"event": "pull_request"},
                                                            "checkRuns": {
                                                                "nodes": [
                                                                    _check_run(
                                                                        "unit (ubuntu-latest)",
                                                                        "SUCCESS",
                                                                        "2026-12-10T11:01:05Z",
                                                                        "2026-12-10T11:02:40Z",
                                                                    ),
                                                                    _check_run(
                                                                        "integration (ubuntu-latest)",
                                                                        "SUCCESS",
                                                                        "2026-12-10T11:01:05Z",
                                                                        "2026-12-10T11:02:00Z",
                                                                    ),
                                                                ]
                                                            },
                                                        }
                                                    ]
                                                },
                                            }
                                        }
                                    ]
                                },
                                "timelineItems": {"nodes": []},
                            },
                            {
                                "number": 103,
                                "commits": {
                                    "nodes": [
                                        {
                                            "commit": {
                                                "oid": SHA_PENDING,
                                                "pushedDate": "2026-12-10T12:00:00Z",
                                                "committedDate": "2026-12-10T12:00:00Z",
                                                "checkSuites": {
                                                    "nodes": [
                                                        {
                                                            "createdAt": "2026-12-10T12:00:05Z",
                                                            "workflowRun": {"event": "pull_request"},
                                                            "checkRuns": {
                                                                "nodes": [
                                                                    _check_run(
                                                                        "unit (ubuntu-latest)",
                                                                        "SUCCESS",
                                                                        "2026-12-10T12:00:10Z",
                                                                        "2026-12-10T12:01:00Z",
                                                                    )
                                                                ]
                                                            },
                                                        }
                                                    ]
                                                },
                                            }
                                        }
                                    ]
                                },
                                "timelineItems": {"nodes": []},
                            },
                        ]
                    },
                    "defaultBranchRef": {
                        "target": {
                            "history": {
                                "nodes": [
                                    {
                                        "oid": SHA_MAIN,
                                        "pushedDate": None,
                                        "committedDate": "2026-12-10T09:00:00Z",
                                        "checkSuites": {
                                            "nodes": [
                                                {
                                                    "createdAt": "2026-12-10T09:00:05Z",
                                                    "workflowRun": {"event": "push"},
                                                    "checkRuns": {
                                                        "nodes": [
                                                            _check_run(
                                                                "unit (ubuntu-latest)",
                                                                "SUCCESS",
                                                                "2026-12-10T09:00:10Z",
                                                                "2026-12-10T09:01:00Z",
                                                            )
                                                        ]
                                                    },
                                                }
                                            ]
                                        },
                                    }
                                ]
                            }
                        }
                    },
                }
            }
        }
        return subprocess.CompletedProcess(args, 0, json.dumps(gql), "")

    return subprocess.CompletedProcess(args, 1, "", f"unexpected gh call: {joined}")


def test_ci_verification_measures_same_sha_rerun_flake_rate_and_patch_to_verdict_latency() -> None:
    result = gh_ci_verification.measure_ci_verification(REPO_SLUG, runner=_recorded_gh_fixture)
    assert result["status"] == "MEASURED"
    assert result["flaky_runs"] == 1
    assert result["total_job_runs"] == 7
    assert result["flake_rate"] == round(1 / 7, 4)
    assert result["flake_rate_by_job"]["integration (ubuntu-latest)"] == {
        "flake_rate": 0.5,
        "flaky_runs": 1,
        "total_runs": 2,
    }
    assert result["flake_rate_by_job"]["unit (ubuntu-latest)"] == {
        "flake_rate": 0.0,
        "flaky_runs": 0,
        "total_runs": 4,
    }
    assert result["patch_to_verdict_samples"] == 2
    assert result["patch_to_verdict_seconds_median"] == 260.0


def test_ci_verification_reports_not_measured_with_reason_when_gh_unavailable() -> None:
    def failing_gh(args: list[str]) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args, 1, "", "gh auth login required")

    def missing_gh(args: list[str]) -> subprocess.CompletedProcess[str]:
        raise FileNotFoundError("gh not installed")

    for runner, expected_fragment in ((failing_gh, "gh exited 1"), (missing_gh, "gh unavailable")):
        result = gh_ci_verification.measure_ci_verification(REPO_SLUG, runner=runner)
        assert result["status"] == "NOT_MEASURED"
        assert result["flake_rate"] == "NOT_MEASURED"
        assert result["patch_to_verdict_seconds_median"] == "NOT_MEASURED"
        assert expected_fragment in result["reason"]


def test_ecosystem_audit_json_and_markdown_include_ci_verification_and_history(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    repo = tmp_path / "sample-service"
    _init_git_repo(repo)
    out_dir = tmp_path / "docs"
    snapshot_dir = tmp_path / "todo"
    snapshot_dir.mkdir()

    earlier_snapshot = {
        "schema_version": 1,
        "generated_at": "2026-12-09T10:00:00Z",
        "repos": [
            {
                "name": "sample-service",
                "commit_sha": "0" * 40,
                "agent_loop": {
                    "held_out_benchmark": {"status": "NOT_MEASURED", "reason": "none"},
                    "ci_verification": {
                        "status": "MEASURED",
                        "flake_rate": 0.0,
                        "flaky_runs": 0,
                        "total_job_runs": 4,
                        "patch_to_verdict_seconds_median": 180.0,
                    },
                },
            }
        ],
    }
    (snapshot_dir / "ecosystem-audit-report-2026-12-09T10-00-00Z.json").write_text(
        json.dumps(earlier_snapshot), encoding="utf-8"
    )

    monkeypatch.setattr(
        ecosystem_audit,
        "measure_agent_loop",
        functools.partial(measure_agent_loop.measure_agent_loop, gh_runner=_recorded_gh_fixture),
    )

    assert (
        ecosystem_audit.main(
            [
                "--repo",
                str(repo),
                "--ref",
                "HEAD",
                "--out-dir",
                str(out_dir),
                "--snapshot-dir",
                str(snapshot_dir),
            ]
        )
        == 0
    )

    [json_path] = [p for p in snapshot_dir.glob("*.json") if "2026-12-09" not in p.name]
    payload = json.loads(json_path.read_text(encoding="utf-8"))
    ci = payload["repos"][0]["agent_loop"]["ci_verification"]
    assert ci["flake_rate"] == round(1 / 7, 4)
    assert ci["flake_rate_by_job"]["integration (ubuntu-latest)"]["flake_rate"] == 0.5
    assert ci["patch_to_verdict_seconds_median"] == 260.0
    assert "test_flakiness_rate" not in payload["repos"][0]["agent_loop"]["not_measured"]
    assert "patch_to_verdict_latency_seconds" not in payload["repos"][0]["agent_loop"]["not_measured"]

    [md_path] = list(out_dir.glob("*.md"))
    markdown = md_path.read_text(encoding="utf-8")
    assert "| CI flake rate | 0.1429 (1/7) |" in markdown
    assert "| Patch-to-verdict latency (median) | 260.0s |" in markdown
    assert "| 7. Testability, Verification & Determinism |" in markdown
    assert "flake_rate=0.1429 (1/7), patch_to_verdict_seconds_median=260.0s" in markdown
    assert "## Verification per Audit" in markdown
    assert "| 2026-12-09T10:00:00Z | sample-service | 0.0 (0/4) | 180.0s |" in markdown
    assert f"| {payload['generated_at']} | sample-service | 0.1429 (1/7) | 260.0s |" in markdown

    rows = verification_history.collect_verification_history(snapshot_dir)
    assert len(rows) == 2


def test_split_graphql_ci_paginates_and_backs_off_on_resource_limits() -> None:
    seen_calls: list[dict[str, str]] = []

    def _arg_map(args: list[str]) -> dict[str, str]:
        out: dict[str, str] = {}
        for idx in range(len(args) - 1):
            if args[idx] in {"-f", "-F"} and "=" in args[idx + 1]:
                k, v = args[idx + 1].split("=", 1)
                out[k] = v
        return out

    def paginated_gh(args: list[str]) -> subprocess.CompletedProcess[str]:
        joined = " ".join(args)
        if f"repos/{REPO_SLUG}/actions/runs?per_page=" in joined:
            return subprocess.CompletedProcess(args, 0, json.dumps({"workflow_runs": []}), "")
        if f"repos/{REPO_SLUG}/rules/branches/main" in joined:
            return subprocess.CompletedProcess(args, 0, json.dumps([]), "")
        if args[:2] != ["api", "graphql"]:
            return subprocess.CompletedProcess(args, 1, "", f"unexpected: {joined}")
        params = _arg_map(args)
        seen_calls.append(params)
        query = params.get("query", "")
        limit = int(params.get("limit", "10"))
        assert not ("pullRequests(" in query and "defaultBranchRef" in query)
        if "pullRequests(" in query:
            if limit > 5:
                return subprocess.CompletedProcess(args, 1, "", "gh: Resource limits for this query exceeded.")
            cursor = params.get("cursor")
            if cursor is None:
                nodes = [
                    {
                        "number": 201,
                        "commits": {
                            "nodes": [
                                {
                                    "commit": {
                                        "oid": SHA_CLEAN,
                                        "pushedDate": "2026-12-10T11:00:00Z",
                                        "committedDate": "2026-12-10T11:00:00Z",
                                        "checkSuites": {
                                            "nodes": [
                                                {
                                                    "createdAt": "2026-12-10T11:00:05Z",
                                                    "workflowRun": {"event": "pull_request"},
                                                    "checkRuns": {
                                                        "nodes": [
                                                            _check_run(
                                                                "unit",
                                                                "SUCCESS",
                                                                "2026-12-10T11:00:10Z",
                                                                "2026-12-10T11:01:00Z",
                                                            )
                                                        ]
                                                    },
                                                }
                                            ]
                                        },
                                    }
                                }
                            ]
                        },
                        "timelineItems": {"nodes": []},
                    }
                ]
                page_info = {"hasNextPage": True, "endCursor": "pr-c1"}
            else:
                nodes = [
                    {
                        "number": 202,
                        "commits": {
                            "nodes": [
                                {
                                    "commit": {
                                        "oid": SHA_PENDING,
                                        "pushedDate": "2026-12-10T12:00:00Z",
                                        "committedDate": "2026-12-10T12:00:00Z",
                                        "checkSuites": {
                                            "nodes": [
                                                {
                                                    "createdAt": "2026-12-10T12:00:05Z",
                                                    "workflowRun": {"event": "pull_request"},
                                                    "checkRuns": {
                                                        "nodes": [
                                                            _check_run(
                                                                "unit",
                                                                "SUCCESS",
                                                                "2026-12-10T12:00:10Z",
                                                                "2026-12-10T12:02:00Z",
                                                            )
                                                        ]
                                                    },
                                                }
                                            ]
                                        },
                                    }
                                }
                            ]
                        },
                        "timelineItems": {"nodes": []},
                    }
                ]
                page_info = {"hasNextPage": False, "endCursor": None}
            payload = {"data": {"repository": {"pullRequests": {"pageInfo": page_info, "nodes": nodes}}}}
            return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")
        main_node = {
            "oid": SHA_MAIN,
            "pushedDate": None,
            "committedDate": "2026-12-10T09:00:00Z",
            "checkSuites": {
                "nodes": [
                    {
                        "createdAt": "2026-12-10T09:00:05Z",
                        "workflowRun": {"event": "push"},
                        "checkRuns": {
                            "nodes": [
                                _check_run(
                                    "unit",
                                    "SUCCESS",
                                    "2026-12-10T09:00:10Z",
                                    "2026-12-10T09:01:00Z",
                                )
                            ]
                        },
                    }
                ]
            },
        }
        history_conn = {"pageInfo": {"hasNextPage": False, "endCursor": None}, "nodes": [main_node]}
        return subprocess.CompletedProcess(
            args,
            0,
            json.dumps({"data": {"repository": {"defaultBranchRef": {"target": {"history": history_conn}}}}}),
            "",
        )

    result = gh_ci_verification.measure_ci_verification(REPO_SLUG, graphql_limit=15, runner=paginated_gh)
    assert result["status"] == "MEASURED"
    assert result["prs_analyzed"] == 2
    assert result["total_job_runs"] == 3
    assert result["patch_to_verdict_seconds_median"] == 90.0
    assert any(c.get("limit") == "5" for c in seen_calls)
    assert any(c.get("cursor") == "pr-c1" for c in seen_calls)
