import json
import subprocess
from collections.abc import Sequence
from pathlib import Path
from typing import Any, Never

import pr_readiness
import pr_readiness_report
import pytest

Candidate = pr_readiness.combined_check.Candidate


@pytest.fixture(autouse=True)
def isolated_batch_ledger(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pr_readiness.batch_ledger, "LEDGER", tmp_path / "batch-readiness.jsonl")


def _sample_pr(
    *,
    title: str = "fix(review): distinguish asked file changes from mention-only paths",
    reviews: list[dict[str, Any]] | None = None,
    files: list[dict[str, Any]] | None = None,
    checks: list[dict[str, Any]] | None = None,
    head_sha: str = "abcdef1234567890",
) -> dict[str, Any]:
    return {
        "number": 455,
        "url": "https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/455",
        "title": title,
        "state": "OPEN",
        "baseRefName": "main",
        "headRefName": "I-1795819107-demo/P-1795819130/E-1795819432/_",
        "headRefOid": head_sha,
        "mergeable": "MERGEABLE",
        "mergeStateStatus": "CLEAN",
        "reviews": reviews
        if reviews is not None
        else [
            {
                "state": "COMMENTED",
                "author": {"login": "thomashan"},
                "commit": {"oid": "23ba28bc41e81a74"},
                "body": "## ✅ Ensemble Consensus Review — APPROVED (3/3)\n**Ensemble Consensus Verdict**: `APPROVED`",
            }
        ],
        "files": files
        if files is not None
        else [
            {"path": "plans/I-1795819107-demo/P-1795819130-ANA-G4N_calibration.md"},
            {"path": "apps/sandbox-executor/src/sandbox_executor/touch_set.py"},
        ],
        "statusCheckRollup": checks
        if checks is not None
        else [
            {"name": "unit (ubuntu-latest)", "status": "COMPLETED", "conclusion": "SUCCESS"},
            {"name": "unit (macos-latest, shard 1 of 2)", "status": "COMPLETED", "conclusion": "SUCCESS"},
        ],
    }


def test_ready_pr_formats_ready_line_and_exits_zero(capsys: pytest.CaptureFixture[str]) -> None:
    code = pr_readiness.main(
        ["https://github.com/Holon-Agentic-Coder/holon-agentic-coder/pull/455"], fetcher=lambda r, n: _sample_pr()
    )
    out = capsys.readouterr().out
    first_line = out.splitlines()[0]
    assert code == 0
    assert first_line.startswith("READY: PR #455 (Holon-Agentic-Coder/holon-agentic-coder)")
    assert "abcdef12" in first_line
    assert "| `unit (ubuntu-latest)` | `COMPLETED` | `SUCCESS` |" in out


def test_pending_ci_prints_not_ready_ci_pending_and_exits_one(capsys: pytest.CaptureFixture[str]) -> None:
    data = _sample_pr(
        checks=[
            {"name": "unit (ubuntu-latest)", "status": "COMPLETED", "conclusion": "SUCCESS"},
            {"name": "unit (macos-latest, shard 1 of 2)", "status": "IN_PROGRESS", "conclusion": None},
        ]
    )
    code = pr_readiness.main(["455"], fetcher=lambda r, n: data)
    out = capsys.readouterr().out
    first_line = out.splitlines()[0]
    assert code == 1
    assert first_line.startswith("not ready: CI pending")
    assert "outstanding gates: pipeline" in first_line
    assert "| `unit (macos-latest, shard 1 of 2)` | `IN_PROGRESS` | `PENDING` |" in out


def test_failed_ci_prints_not_ready_ci_failed_and_exits_one(capsys: pytest.CaptureFixture[str]) -> None:
    data = _sample_pr(
        checks=[
            {"name": "hygiene (ubuntu-latest)", "status": "COMPLETED", "conclusion": "FAILURE"},
            {"name": "scan", "status": "COMPLETED", "conclusion": "SUCCESS"},
        ]
    )
    code = pr_readiness.main(["455"], fetcher=lambda r, n: data)
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert first_line.startswith("not ready: CI failed")
    assert "pipeline" in first_line


def test_missing_calibration_report_prints_not_ready(capsys: pytest.CaptureFixture[str]) -> None:
    data = _sample_pr(files=[{"path": "apps/sandbox-executor/src/sandbox_executor/touch_set.py"}])
    code = pr_readiness.main(["455"], fetcher=lambda r, n: data)
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert first_line.startswith("not ready: Stage 5 calibration missing")
    assert "outstanding gates: calibration" in first_line


def test_missing_consensus_review_prints_not_ready(capsys: pytest.CaptureFixture[str]) -> None:
    data = _sample_pr(reviews=[])
    code = pr_readiness.main(["455"], fetcher=lambda r, n: data)
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert first_line.startswith("not ready:")
    assert "consensus" in first_line


def test_combined_missing_calibration_and_pending_ci(capsys: pytest.CaptureFixture[str]) -> None:
    data = _sample_pr(
        files=[{"path": "README.md"}],
        checks=[{"name": "unit (macos-latest)", "status": "QUEUED", "conclusion": None}],
    )
    code = pr_readiness.main(["455"], fetcher=lambda r, n: data)
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert "Stage 5 calibration missing" in first_line
    assert "CI pending" in first_line
    assert "calibration, pipeline" in first_line


def test_url_parsing_json_and_record_flag(capsys: pytest.CaptureFixture[str]) -> None:
    seen: list[tuple[str, int]] = []

    def fetcher(repo: str, num: int) -> dict[str, Any]:
        seen.append((repo, num))
        return _sample_pr(checks=[])

    code = pr_readiness.main(
        ["https://github.com/Holon-Agentic-Coder/holon-coherence/pull/94", "--json", "--record"],
        fetcher=fetcher,
    )
    payload = json.loads(capsys.readouterr().out)
    assert code == 0
    assert seen == [("Holon-Agentic-Coder/holon-coherence", 94)]
    assert payload["ready"] is False
    assert payload["outstanding_gates"] == ["pipeline"]


def test_checkpoint_must_show_completed_calibration(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cp = tmp_path / "checkpoint.json"
    cp.write_text(json.dumps({"current_stage": "review"}), encoding="utf-8")
    code = pr_readiness.main(["455", "--checkpoint", str(cp)], fetcher=lambda r, n: _sample_pr())
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert "Stage 5 calibration missing" in first_line


def _batch_result(green: bool, breaking: int | None = None) -> pr_readiness.combined_check.CombinedResult:
    return pr_readiness.combined_check.CombinedResult(
        green=green,
        base_sha="feedface12345678",
        merged=(455, 456),
        reason="combined suites green" if green else "adding PR #456 turns the combined suites red",
        breaking_pr=breaking,
    )


def _two_prs(repo: str, number: int) -> dict[str, Any]:
    data = _sample_pr(head_sha=f"{number}abcdef")
    data["number"] = number
    return data


def test_a_batch_of_ready_prs_is_not_ready_when_the_combined_check_is_red(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    seen: list[tuple[Path, list[int], list[str]]] = []

    def combine(
        target_dir: Path, candidates: Sequence[Candidate], commands: dict[str, str]
    ) -> pr_readiness.combined_check.CombinedResult:
        seen.append((target_dir, [c.number for c in candidates], sorted(commands)))
        return _batch_result(False, breaking=456)

    code = pr_readiness.main(["455", "456", "--target-dir", str(tmp_path)], fetcher=_two_prs, combine=combine)
    out = capsys.readouterr().out
    assert code == 1
    assert out.count("READY: PR #") == 2
    assert "batch not ready: combined check red" in out
    assert "PR #456" in out.splitlines()[-1]
    assert seen == [(tmp_path, [455, 456], ["integration", "unit"])]


def test_a_batch_is_ready_only_when_every_pr_is_ready_and_the_combined_check_is_green(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    code = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)], fetcher=_two_prs, combine=lambda *a: _batch_result(True)
    )
    assert code == 0
    assert capsys.readouterr().out.splitlines()[-1].startswith("BATCH READY: #455 #456")


def test_a_combined_check_that_cannot_run_fails_closed(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    def broken(*arguments: object) -> Never:
        raise pr_readiness.combined_check.CombinedCheckError("git fetch failed")

    code = pr_readiness.main(["455", "456", "--target-dir", str(tmp_path)], fetcher=_two_prs, combine=broken)
    assert code == 1
    assert "batch not ready: combined check could not run: git fetch failed" in capsys.readouterr().out


def test_a_batch_with_a_pr_not_ready_merges_only_the_ready_ones_and_stays_not_ready(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    def fetch(repo: str, number: int) -> dict[str, Any]:
        data = _two_prs(repo, number)
        if number == 456:
            data["reviews"] = []
        return data

    merged: list[int] = []

    def combine(
        target_dir: Path, candidates: Sequence[Candidate], commands: dict[str, str]
    ) -> pr_readiness.combined_check.CombinedResult:
        merged.extend(c.number for c in candidates)
        return _batch_result(True)

    code = pr_readiness.main(["455", "456", "--target-dir", str(tmp_path)], fetcher=fetch, combine=combine)
    assert code == 1
    assert merged == [455]
    assert "batch not ready: #456 not ready" in capsys.readouterr().out


def test_a_single_pr_with_combined_runs_the_check(capsys: pytest.CaptureFixture[str], tmp_path: Path) -> None:
    calls: list[list[int]] = []

    def combine(
        target_dir: Path, candidates: Sequence[Candidate], commands: dict[str, str]
    ) -> pr_readiness.combined_check.CombinedResult:
        calls.append([c.number for c in candidates])
        return _batch_result(False, breaking=455)

    code = pr_readiness.main(["455", "--combined", "--target-dir", str(tmp_path)], fetcher=_two_prs, combine=combine)
    assert code == 1
    assert calls == [[455]]


def test_a_flaky_test_is_named_in_the_verdict_and_the_ledger_row(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    flaky = pr_readiness.combined_check.CombinedResult(
        True, "feedface12345678", (455, 456), "combined suites green", flaky=("tests/test_a.py::test_b",)
    )
    code = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)], fetcher=_two_prs, combine=lambda *a: flaky, ledger=ledger
    )
    last = capsys.readouterr().out.splitlines()[-1]
    assert code == 0
    assert last.endswith("; flaky (passed on rerun): tests/test_a.py::test_b")
    row = json.loads(ledger.read_text())
    assert row["flaky"] == ["tests/test_a.py::test_b"]
    assert "flaky (passed on rerun)" in row["summary"]


def test_a_red_base_with_green_main_ci_and_a_teardown_error_is_reported_local_only(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    red_base = pr_readiness.combined_check.CombinedResult(
        False,
        "feedface12345678",
        (455, 456),
        "origin/main itself is red",
        base_red=True,
        output_tail="ERROR tests/test_a.py::test_b - PermissionError: [Errno 13] Permission denied",
    )
    code = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)],
        fetcher=_two_prs,
        combine=lambda *a: red_base,
        ledger=tmp_path / "batch-readiness.jsonl",
        ci_state=lambda repo, sha: "green",
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "local-only failure" in out
    assert "origin/main itself is red" not in out


def test_merged_and_closed_prs_are_reported_post_merge_due_and_never_ready(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    seen: list[tuple[str, int]] = []

    def fetch_state(repo: str, number: int) -> dict[str, Any]:
        seen.append((repo, number))
        data = _sample_pr(head_sha=f"{number:040x}")
        data["number"] = number
        data["state"] = "MERGED" if number == 740 else "CLOSED"
        return data

    code_merged = pr_readiness.main(["740"], fetcher=fetch_state)
    out_merged = capsys.readouterr().out
    assert code_merged == 2
    assert out_merged.splitlines()[0].startswith("MERGED: PR #740")
    assert "post-merge due" in out_merged.splitlines()[0]
    assert "READY:" not in out_merged

    assert pr_readiness.main(["740", "--record"], fetcher=fetch_state) == 0
    capsys.readouterr()

    code_closed_md = pr_readiness.main(["741"], fetcher=fetch_state)
    out_closed_md = capsys.readouterr().out
    assert code_closed_md == 3
    assert out_closed_md.splitlines()[0].startswith("CLOSED: PR #741")
    assert "READY:" not in out_closed_md

    code_closed = pr_readiness.main(["741", "--json"], fetcher=fetch_state)
    payload = json.loads(capsys.readouterr().out)
    assert code_closed == 3
    assert payload["ready"] is False
    assert payload["state"] == "CLOSED"
    assert any("post-merge due" in reason for reason in payload["reasons"])
    assert seen == [
        ("Holon-Agentic-Coder/holon-agentic-coder", 740),
        ("Holon-Agentic-Coder/holon-agentic-coder", 740),
        ("Holon-Agentic-Coder/holon-agentic-coder", 741),
        ("Holon-Agentic-Coder/holon-agentic-coder", 741),
    ]

    ledger = tmp_path / "batch-readiness.jsonl"
    base_sha = "feedface" + "0" * 32
    pr_readiness.batch_ledger.append(
        pr_readiness.batch_ledger.batch_row(
            "Holon-Agentic-Coder/holon-agentic-coder",
            [(740, f"{740:040x}")],
            base_sha,
            True,
            "BATCH READY: #740",
        ),
        ledger,
    )
    capsys.readouterr()
    sweep_code = pr_readiness.main(
        ["740", "--verify-sweep", "--target-dir", str(tmp_path)],
        fetcher=fetch_state,
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
    )
    sweep_out = capsys.readouterr().out
    assert sweep_code == 1
    assert "SWEEP BLOCKED" in sweep_out
    assert "post-merge due" in sweep_out


def test_verify_sweep_blocks_omitted_ready_open_pr_unless_allow_partial_sweep(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    repo = "Holon-Agentic-Coder/holon-coherence"
    base_sha = "94e7b768" + "0" * 32
    heads = {143: "1" * 40, 145: "2" * 40, 146: "3" * 40, 147: "4" * 40, 148: "5" * 40}

    def pr_payload(number: int, *, ready: bool = True, draft: bool = False) -> dict[str, Any]:
        data = _sample_pr(head_sha=heads[number], reviews=None if ready else [])
        data["number"] = number
        data["isDraft"] = draft
        return data

    pr_readiness.batch_ledger.append(
        pr_readiness.batch_ledger.batch_row(
            repo, [(143, heads[143]), (146, heads[146])], base_sha, True, "BATCH READY: #143 #146"
        ),
        ledger,
    )
    capsys.readouterr()

    open_prs = [
        pr_payload(143, ready=True),
        pr_payload(145, ready=True),
        pr_payload(146, ready=True),
        pr_payload(147, ready=False),
        pr_payload(148, ready=True, draft=True),
    ]
    blocked_code = pr_readiness.main(
        ["143", "146", "--repo", repo, "--verify-sweep", "--target-dir", str(tmp_path)],
        fetcher=lambda _r, n: pr_payload(n),
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
        list_open_prs=lambda _r: open_prs,
    )
    blocked_out = capsys.readouterr().out
    assert blocked_code == 1
    assert "SWEEP BLOCKED" in blocked_out
    assert "Omitted ready open PR(s): #145" in blocked_out

    allowed_code = pr_readiness.main(
        ["143", "146", "--repo", repo, "--verify-sweep", "--allow-partial-sweep", "--target-dir", str(tmp_path)],
        fetcher=lambda _r, n: pr_payload(n),
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
        list_open_prs=lambda _r: open_prs,
    )
    allowed_out = capsys.readouterr().out
    assert allowed_code == 0
    assert "SWEEP VERIFIED: #143 #146" in allowed_out
    assert "WARN: omitted ready open PR(s) #145 (--allow-partial-sweep)" in allowed_out


def test_all_ready_certifies_and_verifies_all_ready_open_prs(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    repo = "Holon-Agentic-Coder/holon-coherence"
    base_sha = "feedface12345678"

    def pr_payload(number: int, *, ready: bool = True, draft: bool = False) -> dict[str, Any]:
        data = _sample_pr(head_sha=f"{number:040x}", reviews=None if ready else [])
        data["number"] = number
        data["isDraft"] = draft
        return data

    open_prs = [
        pr_payload(143, ready=True),
        pr_payload(145, ready=True),
        pr_payload(147, ready=False),
        pr_payload(148, ready=True, draft=True),
    ]
    batch_code = pr_readiness.main(
        ["--repo", repo, "--all-ready", "--target-dir", str(tmp_path)],
        combine=lambda *_: pr_readiness.combined_check.CombinedResult(
            True, base_sha, (143, 145), "combined suites green"
        ),
        ledger=ledger,
        list_open_prs=lambda _r: open_prs,
    )
    batch_out = capsys.readouterr().out
    assert batch_code == 0
    assert "BATCH READY: #143 #145" in batch_out

    verify_code = pr_readiness.main(
        ["--repo", repo, "--all-ready", "--verify-sweep", "--target-dir", str(tmp_path)],
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
        list_open_prs=lambda _r: open_prs,
    )
    verify_out = capsys.readouterr().out
    assert verify_code == 0
    assert "SWEEP VERIFIED: #143 #145" in verify_out


@pytest.mark.parametrize(
    ("overrides", "expected_fragment"),
    [
        ({"isDraft": True}, "PR is draft"),
        ({"mergeable": "UNKNOWN", "mergeStateStatus": "UNKNOWN"}, "retry later"),
        ({"mergeable": "CONFLICTING", "mergeStateStatus": "DIRTY"}, "not cleanly mergeable"),
        ({"state": "UNKNOWN"}, "retry later"),
    ],
)
def test_ready_requires_open_non_draft_mergeable_clean(
    overrides: dict[str, Any], expected_fragment: str, capsys: pytest.CaptureFixture[str]
) -> None:
    data = {**_sample_pr(), **overrides}
    code = pr_readiness.main(["455"], fetcher=lambda _r, _n: data)
    out = capsys.readouterr().out
    first_line = out.splitlines()[0]
    assert code == 1
    assert not first_line.startswith("READY:")
    assert expected_fragment in first_line


def test_0864_batch_superseded_before_run_records_superseded_and_skips_tests(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"

    def fetch_merged(repo: str, number: int) -> dict[str, Any]:
        data = _two_prs(repo, number)
        if number == 456:
            data["state"] = "MERGED"
            data["mergedAt"] = "2026-12-09T05:08:58Z"
        return data

    def forbid_combine(*_a: object, **_k: object) -> Never:
        raise AssertionError("combine must not run when a PR is already merged")

    code = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)],
        fetcher=fetch_merged,
        combine=forbid_combine,
        ledger=ledger,
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "batch superseded: #456 merged at 2026-12-09T05:08:58Z" in out
    rows = pr_readiness.batch_ledger.rows(ledger)
    assert len(rows) == 1
    assert rows[0]["verdict"] == "superseded"
    assert "started_at" in rows[0] and "ended_at" in rows[0]


def test_0864_batch_merged_while_running_records_superseded_not_red(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    calls = {"456": 0}

    def fetch_merging(repo: str, number: int) -> dict[str, Any]:
        data = _two_prs(repo, number)
        if number == 456:
            calls["456"] += 1
            if calls["456"] >= 3:
                data["state"] = "MERGED"
                data["mergedAt"] = "2026-12-09T05:09:10Z"
        return data

    def deleted_branch_combine(*_a: object, **_k: object) -> Never:
        raise pr_readiness.combined_check.CombinedCheckError("git fetch failed: couldn't find remote ref")

    code = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)],
        fetcher=fetch_merging,
        combine=deleted_branch_combine,
        ledger=ledger,
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "batch superseded: #456 merged at 2026-12-09T05:09:10Z" in out
    rows = pr_readiness.batch_ledger.rows(ledger)
    assert len(rows) == 1
    assert rows[0]["verdict"] == "superseded"
    assert rows[0]["verdict"] != "not-ready"


def test_0864_environment_failure_and_red_details_recorded_in_ledger_with_times(
    capsys: pytest.CaptureFixture[str], tmp_path: Path
) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    env_result = pr_readiness.combined_check.CombinedResult(
        green=False,
        base_sha="feedface12345678",
        merged=(455, 456),
        reason="environment failure: TLS certificate verification (UNABLE_TO_VERIFY_LEAF_SIGNATURE)",
        failed_tests=("tests/test_prettier.py::test_format",),
        first_error="E   RuntimeError: UNABLE_TO_VERIFY_LEAF_SIGNATURE",
        environment_cause="TLS certificate verification (UNABLE_TO_VERIFY_LEAF_SIGNATURE)",
    )
    code_env = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)],
        fetcher=_two_prs,
        combine=lambda *_a, **_k: env_result,
        ledger=ledger,
    )
    out_env = capsys.readouterr().out
    assert code_env == 1
    assert "batch environment:" in out_env

    red_result = pr_readiness.combined_check.CombinedResult(
        green=False,
        base_sha="feedface12345678",
        merged=(455, 456),
        reason="adding PR #456 turns the combined suites red",
        breaking_pr=456,
        failed_tests=("tests/test_a.py::test_x",),
        first_error="E   AssertionError: boom",
    )
    code_red = pr_readiness.main(
        ["455", "456", "--target-dir", str(tmp_path)],
        fetcher=_two_prs,
        combine=lambda *_a, **_k: red_result,
        ledger=ledger,
    )
    assert code_red == 1
    rows = pr_readiness.batch_ledger.rows(ledger)
    assert [row["verdict"] for row in rows] == ["environment", "not-ready"]
    assert rows[0]["environment"] == "TLS certificate verification (UNABLE_TO_VERIFY_LEAF_SIGNATURE)"
    assert rows[0]["started_at"] and rows[0]["ended_at"]
    assert rows[1]["failed_tests"] == ["tests/test_a.py::test_x"]
    assert rows[1]["first_error"] == "E   AssertionError: boom"
    assert "tests/test_a.py::test_x" in rows[1]["summary"]


def test_0552_paginated_files_api_hydrates_truncated_pr_over_300_files(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    truncated = [{"path": f"knowledge/fail_{i:03d}.jsonl"} for i in range(100)]
    payload = _sample_pr(files=truncated)
    payload["number"] = 344
    payload["changedFiles"] = 350

    page1 = [{"filename": f"knowledge/fail_{i:03d}.jsonl"} for i in range(200)]
    page2 = [{"filename": f"knowledge/fail_{i:03d}.jsonl"} for i in range(200, 349)] + [
        {"filename": "plans/I-1795696249-demo/P-1795696276-CLA-CO5.5_calibration.md"}
    ]

    def fake_check_output(cmd: list[str], **_kwargs: object) -> str:
        if cmd[:3] == ["gh", "pr", "view"]:
            return json.dumps(payload)
        if cmd[:2] == ["gh", "api"] and "--paginate" in cmd:
            return json.dumps([page1, page2])
        raise AssertionError(f"unexpected command: {cmd}")

    monkeypatch.setattr(pr_readiness_report.subprocess, "check_output", fake_check_output)
    code = pr_readiness.main(["344"])
    out = capsys.readouterr().out
    assert code == 0
    assert out.splitlines()[0].startswith("READY: PR #344")
    assert "plans/I-1795696249-demo/P-1795696276-CLA-CO5.5_calibration.md" in out


def test_0552_git_diff_fallback_recovers_from_http_406_too_large_and_fails_closed_without_repo(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    repo = tmp_path / "repo"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init", "-q", "-b", "main"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "README.md"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "base"], check=True)
    subprocess.run(["git", "-C", str(repo), "checkout", "-q", "-b", "pr-344"], check=True)
    cal = repo / "plans" / "I-1795696249-demo" / "P-1795696276-CLA-CO5.5_calibration.md"
    cal.parent.mkdir(parents=True, exist_ok=True)
    cal.write_text("# calibration\n", encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", str(cal.relative_to(repo))], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "calibrate"], check=True)
    head_sha = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()

    truncated = [{"path": f"knowledge/fail_{i:03d}.jsonl"} for i in range(100)]
    payload = _sample_pr(files=truncated, head_sha=head_sha)
    payload["number"] = 344
    payload["changedFiles"] = 3019

    def fake_check_output(cmd: list[str], **_kwargs: object) -> str:
        if cmd[:3] == ["gh", "pr", "view"]:
            return json.dumps(payload)
        if cmd[:2] == ["gh", "api"]:
            raise subprocess.CalledProcessError(1, cmd, stderr="HTTP 406: diff too_large")
        raise AssertionError(f"unexpected command: {cmd}")

    monkeypatch.setattr(pr_readiness_report.subprocess, "check_output", fake_check_output)
    monkeypatch.setattr(
        pr_readiness_report.combined_check,
        "default_target_dir",
        lambda _repo: tmp_path / "missing-checkout",
    )

    fail_code = pr_readiness.main(["344"])
    fail_out = capsys.readouterr().out
    assert fail_code == 1
    assert "PR file list truncated (>100 files); calibration report unverified" in fail_out

    pass_code = pr_readiness.main(["344", "--target-dir", str(repo)])
    pass_out = capsys.readouterr().out
    assert pass_code == 0
    assert pass_out.splitlines()[0].startswith("READY: PR #344")


@pytest.mark.parametrize(
    "title",
    [
        "fix(review): distinguish asked file changes from mention-only paths",
        "feat(hac): turn kind and stage",
        "feat(hac): setup guided creds",
        "chore(ledger): promote pending fragments",
        "fix(agy): handle quota exhaustion cleanly",
        "Add explicit PR title readiness check",
    ],
)
def test_intention_revealing_pr_titles_pass_readiness(title: str, capsys: pytest.CaptureFixture[str]) -> None:
    code = pr_readiness.main(["455"], fetcher=lambda _r, _n: _sample_pr(title=title))
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 0
    assert first_line.startswith("READY: PR #455")


@pytest.mark.parametrize(
    "title",
    [
        "",
        "feat(agy): 4 c2356",
        "fix(core): c2356",
        "feat(agy): 1234",
        "feat(hac): 2411",
        "fix: 123",
        "feat(pi): 3 c1998",
        "chore(claude): 2-c1998",
        "feat(agy): agy-4-c2356",
        "feat(agy): 4 c2356 extra",
        "fix(core): short fix",
        "feat(core): agy 4 c2356",
        "feat(core): fix 1234",
    ],
)
def test_non_intention_revealing_pr_titles_fail_readiness(title: str, capsys: pytest.CaptureFixture[str]) -> None:
    code = pr_readiness.main(["455"], fetcher=lambda _r, _n: _sample_pr(title=title))
    first_line = capsys.readouterr().out.splitlines()[0]
    assert code == 1
    assert first_line.startswith("not ready: PR title is not intention-revealing (")
    assert "outstanding gates: title" in first_line
