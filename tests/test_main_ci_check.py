import json
import subprocess
from collections.abc import Callable, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, Protocol, cast

import main_ci_check
import pytest
from fake_project_gh import FakeProjectGh

REPO = "Holon-Agentic-Coder/holon-coherence"
BASE, SHA_111, SHA_115, SHA_116 = "b" * 40, "1" * 40, "5" * 40, "6" * 40
RED_UNIT = [{"name": "unit (ubuntu-latest)", "status": "completed", "conclusion": "failure"}]
GREEN_UNIT = [{"name": "unit (ubuntu-latest)", "status": "completed", "conclusion": "success"}]
PENDING_UNIT = [{"name": "unit (ubuntu-latest)", "status": "in_progress", "conclusion": None}]
FakeApi = Callable[[str], dict[str, Any]]


class RecordingApi(Protocol):
    calls: list[str]

    def __call__(self, path: str) -> dict[str, Any]: ...


def fake_api(runs_by_sha: Mapping[str, Sequence[Mapping[str, str | None]]]) -> RecordingApi:
    pulls = {
        111: (SHA_111, "2026-12-05T09:53:00Z"),
        115: (SHA_115, "2026-12-05T09:56:00Z"),
        116: (SHA_116, "2026-12-05T10:00:00Z"),
    }
    calls: list[str] = []

    def api(path: str) -> dict[str, Any]:
        calls.append(path)
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            sha, merged_at = pulls[int(parts[4])]
            return {"merge_commit_sha": sha, "merged_at": merged_at}
        if parts[-1] == "check-runs":
            return {"check_runs": runs_by_sha[parts[4]]}
        return {"parents": [{"sha": BASE}]}

    recording = cast(RecordingApi, api)
    recording.calls = calls
    return recording


@pytest.fixture
def harness(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    return tmp_path


@pytest.fixture
def gh() -> FakeProjectGh:
    return FakeProjectGh()


def _run(
    api: FakeApi,
    harness: Path,
    gh: FakeProjectGh,
    prs: Iterable[int] = (116, 111, 115),
    extra: Iterable[str] = (),
    **kwargs: Any,
) -> int:
    argv = ["--repo", REPO, *[arg for pr in prs for arg in ("--pr", str(pr))], *extra]
    return main_ci_check.main(argv, api=api, repo_root=harness, gh=gh, sleep=lambda s: None, **kwargs)


def _filed_issue(gh: FakeProjectGh) -> dict[str, Any]:
    assert len(gh.created) == 1
    return gh.created[0]


def test_a_red_merged_head_bisects_to_the_first_red_pr_and_files_one_p0_issue_on_the_ready_board(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    api = fake_api({BASE: GREEN_UNIT, SHA_111: GREEN_UNIT, SHA_115: RED_UNIT, SHA_116: RED_UNIT})
    assert _run(api, harness, gh) == 1
    out = capsys.readouterr().out
    assert "first red at PR #115" in out
    assert "HOLD LAUNCHES: Holon-Agentic-Coder/holon-coherence" in out
    assert "issue holon-coherence#900" in out
    issue = _filed_issue(gh)
    assert issue["repo"] == REPO
    assert issue["labels"] == ["bug", "priority:P0"]
    assert f"Breaking commit: {SHA_115}" in issue["body"]
    assert "https://github.com/Holon-Agentic-Coder/holon-coherence/pull/115" in issue["body"]
    card = "ITEM_NODE_holon-coherence_900"
    assert gh.field_values[card] == {"Status": "Ready", "Priority": "P0"}
    gh.open_lists[REPO] = [
        {"number": 900, "title": issue["title"], "body": issue["body"], "labels": [], "comments": []}
    ]
    assert _run(api, harness, gh) == 1
    assert len(gh.created) == 1
    assert gh.comments == []


def test_a_green_merged_head_files_nothing_and_checks_only_the_last_merge(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    api = fake_api({SHA_116: GREEN_UNIT})
    assert _run(api, harness, gh) == 0
    assert capsys.readouterr().out.startswith("MAIN GREEN")
    assert [path for path in api.calls if "check-runs" in path] == [
        f"repos/{REPO}/commits/{SHA_116}/check-runs?per_page=100"
    ]
    assert gh.calls == []


def test_a_head_still_pending_at_the_deadline_is_not_reported_green(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    ticks = iter(range(0, 10_000, 600))
    api = fake_api({SHA_116: PENDING_UNIT})
    assert _run(api, harness, gh, clock=lambda: next(ticks)) == 2
    assert "not confirmed" in capsys.readouterr().out
    assert gh.calls == []


def test_a_base_already_red_is_not_blamed_on_the_sweep(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    api = fake_api({BASE: RED_UNIT, SHA_111: RED_UNIT, SHA_115: RED_UNIT, SHA_116: RED_UNIT})
    assert _run(api, harness, gh) == 1
    assert "origin/main was already red" in capsys.readouterr().out


def open_issue(
    number: int,
    body: str,
    *,
    labels: Iterable[str] = ("priority:P0",),
    title: str = "known",
    comments: Iterable[str] = (),
) -> dict[str, Any]:
    return {
        "number": number,
        "title": title,
        "body": body,
        "labels": [{"name": name} for name in labels],
        "comments": [{"body": text} for text in comments],
    }


RED_HEAD = {BASE: RED_UNIT, SHA_111: RED_UNIT, SHA_115: RED_UNIT, SHA_116: RED_UNIT}


def test_an_open_p0_issue_with_the_same_failing_jobs_gets_the_evidence_instead_of_a_duplicate(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    gh.open_lists[REPO] = [open_issue(700, "- Canary `unit (ubuntu-latest)` fails on main in holon-coherence.")]
    assert _run(fake_api(RED_HEAD), harness, gh) == 1
    assert gh.created == []
    [(number, evidence)] = gh.comments
    assert number == 700
    assert SHA_116 in evidence
    assert "issue holon-coherence#700" in capsys.readouterr().out


def test_a_rerun_does_not_append_the_same_evidence_twice(harness: Path, gh: FakeProjectGh) -> None:
    gh.open_lists[REPO] = [open_issue(700, "- `unit (ubuntu-latest)` red in holon-coherence.")]
    _run(fake_api(RED_HEAD), harness, gh)
    [(_, evidence)] = gh.comments
    gh.open_lists[REPO] = [open_issue(700, "- `unit (ubuntu-latest)` red in holon-coherence.", comments=[evidence])]
    _run(fake_api(RED_HEAD), harness, gh)
    assert len(gh.comments) == 1


def test_an_issue_whose_signature_differs_or_that_is_not_p0_does_not_absorb_the_failure(
    harness: Path, gh: FakeProjectGh
) -> None:
    gh.open_lists[REPO] = [
        open_issue(700, "- `lint (ubuntu-latest)` red in holon-coherence."),
        open_issue(702, "- `unit (ubuntu-latest)` red in holon-coherence.", labels=("priority:P1",)),
        open_issue(703, "- `unit (ubuntu-latest)` red in holon-coherence-ref-metadata."),
    ]
    assert _run(fake_api(RED_HEAD), harness, gh) == 1
    assert len(gh.created) == 1
    assert gh.comments == []


def test_the_harness_prefix_does_not_count_as_naming_the_target_repository(harness: Path, gh: FakeProjectGh) -> None:
    target = "Holon-Agentic-Coder/holon-agentic-coder"
    gh.open_lists[target] = [open_issue(700, "- `unit (ubuntu-latest)` red in holon-agentic-coder-ref-metadata.")]
    argv = ["--repo", target, "--pr", "116"]
    assert main_ci_check.main(argv, api=fake_api(RED_HEAD), repo_root=harness, gh=gh, sleep=lambda s: None) == 1
    assert len(gh.created) == 1


def test_an_explicit_known_issue_gets_the_evidence_even_without_a_matching_signature(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    gh.open_lists[REPO] = [open_issue(700, "- flaky canary.", labels=("priority:P1",))]
    assert _run(fake_api(RED_HEAD), harness, gh, extra=("--known-issue", "holon-coherence#700")) == 1
    assert gh.created == []
    assert [number for number, _ in gh.comments] == [700]
    assert "issue holon-coherence#700" in capsys.readouterr().out


def test_an_unknown_known_issue_is_refused(harness: Path, gh: FakeProjectGh) -> None:
    gh.open_lists[REPO] = [open_issue(700, "- flaky canary.")]
    with pytest.raises(SystemExit, match="799"):
        _run(fake_api(RED_HEAD), harness, gh, extra=("--known-issue", "799"))


def test_classify_treats_any_failing_run_as_red_even_while_others_run() -> None:
    assert main_ci_check.classify(RED_UNIT + PENDING_UNIT) == ("red", ("unit (ubuntu-latest)",))
    assert main_ci_check.classify([]) == ("pending", ())
    assert main_ci_check.classify(GREEN_UNIT) == ("green", ())


def test_an_unmerged_pr_is_refused(harness: Path) -> None:
    def api(path: str) -> dict[str, Any]:
        return {"merge_commit_sha": None, "merged_at": None}

    with pytest.raises(SystemExit, match="not merged"):
        main_ci_check.main(["--repo", REPO, "--pr", "9"], api=api, repo_root=harness)


def test_the_post_merge_skill_runs_the_check() -> None:
    skill = (Path(__file__).resolve().parents[1] / ".agents" / "skills" / "post_pr_merge" / "SKILL.md").read_text()
    assert "uv run python .agents/scripts/main_ci_check.py" in skill
    assert json.dumps("HOLD LAUNCHES")[1:-1] in skill


def test_shared_merged_at_orders_by_commit_topology_regardless_of_cli_order(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    sha_661, sha_658 = "791ef018" + "0" * 32, "9d933e61" + "0" * 32
    shared_ts = "2026-12-07T11:32:04Z"
    calls: list[str] = []

    def api(path: str) -> dict[str, Any]:
        calls.append(path)
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            pr_num = int(parts[4])
            sha = sha_658 if pr_num == 658 else sha_661
            return {"merge_commit_sha": sha, "merged_at": shared_ts}
        if parts[-1] == "check-runs":
            return {"check_runs": [] if parts[4] == sha_661 else GREEN_UNIT}
        if parts[4] == sha_658:
            return {"parents": [{"sha": sha_661}], "commit": {"committer": {"date": "2026-12-07T11:31:58Z"}}}
        return {"parents": [{"sha": BASE}], "commit": {"committer": {"date": "2026-12-07T11:31:45Z"}}}

    ticks = iter(range(0, 10_000, 600))
    for order in ((658, 661), (661, 658)):
        calls.clear()
        rc = main_ci_check.main(
            ["--repo", "Holon-Agentic-Coder/holon-agentic-coder", "--pr", str(order[0]), "--pr", str(order[1])],
            api=api,
            repo_root=harness,
            sleep=lambda s: None,
            clock=lambda: next(ticks),
        )
        assert rc == 0
        out = capsys.readouterr().out
        assert "9d933e61" in out
        assert [c for c in calls if "check-runs" in c] == [
            f"repos/Holon-Agentic-Coder/holon-agentic-coder/commits/{sha_658}/check-runs?per_page=100"
        ]


def test_bisect_skips_superseded_intermediate_commit_with_zero_check_runs(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    sha_661, sha_658 = "791ef018" + "0" * 32, "9d933e61" + "0" * 32
    shared_ts = "2026-12-07T11:32:04Z"
    sleeps: list[float] = []

    def api(path: str) -> dict[str, Any]:
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            pr_num = int(parts[4])
            return {"merge_commit_sha": sha_658 if pr_num == 658 else sha_661, "merged_at": shared_ts}
        if parts[-1] == "check-runs":
            if parts[4] == sha_661:
                return {"check_runs": []}
            return {"check_runs": RED_UNIT if parts[4] == sha_658 else GREEN_UNIT}
        if parts[4] == sha_658:
            return {"parents": [{"sha": sha_661}], "commit": {"committer": {"date": "2026-12-07T11:31:58Z"}}}
        return {"parents": [{"sha": BASE}], "commit": {"committer": {"date": "2026-12-07T11:31:45Z"}}}

    rc = main_ci_check.main(
        ["--repo", REPO, "--pr", "658", "--pr", "661"],
        api=api,
        repo_root=harness,
        gh=gh,
        sleep=lambda s: sleeps.append(s),
    )
    assert rc == 1
    assert sleeps == []
    assert "first red at PR #658" in capsys.readouterr().out


def test_e5ee26ef_replay_ignores_schedule_runs_and_treats_capacity_cancel_as_pending(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    sha = "e5ee26ef" + "0" * 32

    def api(path: str) -> dict[str, Any]:
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            return {"merge_commit_sha": sha, "merged_at": "2026-12-07T13:28:48Z"}
        if parts[-1] == "check-runs":
            return {
                "check_runs": [
                    {
                        "id": 1001,
                        "name": "unit (macos-latest, shard 1 of 2)",
                        "status": "completed",
                        "conclusion": "cancelled",
                        "html_url": f"https://github.com/{REPO}/actions/runs/47830993575/job/1001",
                        "check_suite": {"id": 9001},
                    },
                    {
                        "id": 1002,
                        "name": "unit (macos-latest, shard 1 of 2)",
                        "status": "completed",
                        "conclusion": "success",
                        "html_url": f"https://github.com/{REPO}/actions/runs/47830993575/job/1002",
                        "check_suite": {"id": 9001},
                    },
                    {
                        "id": 2001,
                        "name": "unit (macos-latest, shard 2 of 2)",
                        "status": "completed",
                        "conclusion": "cancelled",
                        "html_url": f"https://github.com/{REPO}/actions/runs/47835136401/job/2001",
                        "check_suite": {"id": 9002},
                    },
                ]
            }
        if parts[3] == "actions" and parts[4] == "runs":
            return {"event": "schedule" if parts[5] == "47835136401" else "push"}
        return {"parents": [{"sha": BASE}]}

    assert main_ci_check.main(["--repo", REPO, "--pr", "667"], api=api, repo_root=harness, gh=gh) == 0
    assert "MAIN GREEN" in capsys.readouterr().out
    assert gh.created == []


def test_pre_step_capacity_cancel_is_reported_at_once_while_post_step_cancel_is_red(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    sha_cap = "c" * 40
    sha_real = "d" * 40
    sleeps: list[float] = []

    def cap_api(path: str) -> dict[str, Any]:
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            return {"merge_commit_sha": sha_cap, "merged_at": "2026-12-07T14:00:00Z"}
        if parts[-1] == "check-runs":
            return {
                "check_runs": [
                    {
                        "id": 3001,
                        "name": "unit (macos-latest, shard 2 of 2)",
                        "status": "completed",
                        "conclusion": "cancelled",
                        "html_url": f"https://github.com/{REPO}/actions/runs/500/job/3001",
                    }
                ]
            }
        if parts[3] == "actions" and parts[4] == "runs":
            return {"event": "push"}
        if parts[3] == "actions" and parts[4] == "jobs":
            return {"runner_name": "", "steps": []}
        return {"parents": [{"sha": BASE}]}

    rc_cap = main_ci_check.main(
        ["--repo", REPO, "--pr", "667"],
        api=cap_api,
        repo_root=harness,
        gh=gh,
        sleep=sleeps.append,
    )
    assert rc_cap == 2
    assert sleeps == []
    out = capsys.readouterr().out
    assert "MAIN CI CAPACITY-CANCELLED" in out
    assert "unit (macos-latest, shard 2 of 2) (run 500, job 3001)" in out
    assert f"gh run rerun 500 --repo {REPO} --failed" in out
    assert "still pending" not in out
    assert "MAIN GREEN" not in out
    assert "HOLD LAUNCHES" not in out
    assert gh.created == []

    ticks = iter(range(0, 10_000, 600))
    waited: list[float] = []
    base_gate = main_ci_check.settled_ci(cap_api, REPO, sha_cap, 1200, sleep=waited.append, clock=lambda: next(ticks))
    assert base_gate.state == "pending"
    assert waited == [main_ci_check.POLL_SECONDS]
    assert [cancel.run_id for cancel in base_gate.capacity_cancelled] == ["500"]

    def real_api(path: str) -> dict[str, Any]:
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            return {"merge_commit_sha": sha_real, "merged_at": "2026-12-07T14:00:00Z"}
        if parts[-1] == "check-runs":
            return {
                "check_runs": [
                    {
                        "id": 4001,
                        "name": "unit (macos-latest, shard 2 of 2)",
                        "status": "completed",
                        "conclusion": "cancelled",
                        "html_url": f"https://github.com/{REPO}/actions/runs/501/job/4001",
                    }
                ]
            }
        if parts[3] == "actions" and parts[4] == "runs":
            return {"event": "push"}
        if parts[3] == "actions" and parts[4] == "jobs":
            return {"runner_name": "GitHub Actions 4", "steps": [{"name": "pytest"}]}
        return {"parents": [{"sha": BASE}]}

    assert main_ci_check.main(["--repo", REPO, "--pr", "667"], api=real_api, repo_root=harness, gh=gh) == 1
    assert "MAIN RED" in capsys.readouterr().out


def test_action_metadata_errors_fail_closed_and_pagination_fetches_all_pages() -> None:
    sha = "e" * 40
    page_one = [{"name": f"job-{i}", "status": "completed", "conclusion": "success"} for i in range(100)]
    page_two = [
        {
            "id": 5001,
            "name": "job-100",
            "status": "completed",
            "conclusion": "cancelled",
            "html_url": f"https://github.com/{REPO}/actions/runs/600/job/5001",
        }
    ]

    def api(path: str) -> dict[str, Any]:
        if path.endswith("/check-runs?per_page=100"):
            return {"check_runs": page_one}
        if path.endswith("/check-runs?per_page=100&page=2"):
            return {"check_runs": page_two}
        raise OSError("gh transient error")

    ci = main_ci_check.commit_ci(api, REPO, sha)
    assert ci.state == "red"
    assert ci.failing == ("job-100",)


def test_a_real_failure_beside_a_capacity_cancel_is_red_and_a_rerun_that_passes_is_green(
    harness: Path, gh: FakeProjectGh, capsys: pytest.CaptureFixture[str]
) -> None:
    sha = "f" * 40
    cancelled = {
        "id": 6001,
        "name": "unit (macos-latest, shard 2 of 2)",
        "status": "completed",
        "conclusion": "cancelled",
        "html_url": f"https://github.com/{REPO}/actions/runs/700/job/6001",
    }
    rerun = {**cancelled, "id": 6002, "conclusion": "success"}
    failed = {
        "id": 6003,
        "name": "unit (ubuntu-latest)",
        "status": "completed",
        "conclusion": "failure",
        "html_url": f"https://github.com/{REPO}/actions/runs/700/job/6003",
    }

    def api_for(check_runs: list[dict[str, Any]]) -> FakeApi:
        def api(path: str) -> dict[str, Any]:
            parts = path.split("?")[0].split("/")
            if parts[3] == "pulls":
                return {"merge_commit_sha": sha, "merged_at": "2026-12-08T22:00:00Z"}
            if parts[-1] == "check-runs":
                return {"check_runs": check_runs if parts[4] == sha else GREEN_UNIT}
            if parts[3] == "actions" and parts[4] == "runs":
                return {"event": "push"}
            if parts[3] == "actions" and parts[4] == "jobs":
                return {"runner_name": "", "steps": []} if parts[5] == "6001" else {"runner_name": "r", "steps": [{}]}
            return {"parents": [{"sha": BASE}]}

        return api

    argv = ["--repo", REPO, "--pr", "693"]
    assert (
        main_ci_check.main(argv, api=api_for([cancelled, failed]), repo_root=harness, gh=gh, sleep=lambda s: None) == 1
    )
    red = capsys.readouterr().out
    assert "MAIN RED" in red and "unit (ubuntu-latest)" in red and "CAPACITY-CANCELLED" not in red
    assert (
        main_ci_check.main(argv, api=api_for([cancelled, rerun]), repo_root=harness, gh=gh, sleep=lambda s: None) == 0
    )
    assert "MAIN GREEN" in capsys.readouterr().out
