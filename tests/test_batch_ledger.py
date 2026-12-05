import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import batch_ledger  # noqa: E402
import main_ci_check  # noqa: E402
import pr_readiness  # noqa: E402
import timestamps  # noqa: E402
from test_main_ci_check import GREEN_UNIT, REPO, SHA_111, SHA_115, SHA_116  # noqa: E402
from test_pr_readiness import _batch_result, _sample_pr  # noqa: E402

HEADS = {111: "a1" * 20, 115: "a5" * 20, 116: "a6" * 20}


def fetch(repo, number):
    data = _sample_pr(head_sha=HEADS[number])
    data["number"] = number
    return data


def readiness(tmp_path, ledger, combine, prs=("111", "115")):
    argv = [*prs, "--repo", REPO, "--target-dir", str(tmp_path)]
    return pr_readiness.main(argv, fetcher=fetch, combine=combine, ledger=ledger)


def test_a_green_batch_appends_one_ready_row_with_heads_base_and_a_clock_read_time(tmp_path, capsys):
    ledger = tmp_path / "batch-readiness.jsonl"
    assert readiness(tmp_path, ledger, lambda *a: _batch_result(True)) == 0
    rows = [json.loads(line) for line in ledger.read_text().splitlines()]
    assert len(rows) == 1
    row = rows[0]
    assert row["repo"] == REPO
    assert row["prs"] == [{"number": 111, "head_sha": HEADS[111]}, {"number": 115, "head_sha": HEADS[115]}]
    assert row["base_sha"] == "feedface12345678"
    assert row["verdict"] == "ready"
    assert row["summary"].startswith("BATCH READY: #111 #115")
    assert timestamps.parse_strict(row["recorded_at"]) is not None
    assert str(ledger) in capsys.readouterr().out


def test_a_red_batch_and_a_check_that_cannot_run_are_recorded_not_ready_and_the_ledger_only_grows(tmp_path):
    ledger = tmp_path / "batch-readiness.jsonl"

    def broken(*arguments):
        raise pr_readiness.combined_check.CombinedCheckError("git fetch failed")

    assert readiness(tmp_path, ledger, lambda *a: _batch_result(False, breaking=456)) == 1
    first = ledger.read_text()
    assert readiness(tmp_path, ledger, broken) == 1
    text = ledger.read_text()
    assert text.startswith(first)
    rows = [json.loads(line) for line in text.splitlines()]
    assert [row["verdict"] for row in rows] == ["not-ready", "not-ready"]
    assert rows[1]["base_sha"] is None


def test_a_single_pr_readiness_check_records_nothing(tmp_path):
    ledger = tmp_path / "batch-readiness.jsonl"
    pr_readiness.main(["111", "--repo", REPO], fetcher=fetch, ledger=ledger)
    assert not ledger.exists()


def sweep_api(heads):
    pulls = {111: SHA_111, 115: SHA_115, 116: SHA_116}

    def api(path):
        parts = path.split("?")[0].split("/")
        if parts[3] == "pulls":
            number = int(parts[4])
            return {
                "merge_commit_sha": pulls[number],
                "merged_at": f"2026-12-05T09:5{number % 10}:00Z",
                "head": {"sha": heads[number]},
            }
        return {"check_runs": GREEN_UNIT}

    return api


@pytest.fixture
def harness(tmp_path):
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".beans").mkdir()
    return tmp_path


def post_merge(harness, prs, heads=HEADS):
    argv = ["--repo", REPO, *[arg for pr in prs for arg in ("--pr", str(pr))]]
    return main_ci_check.main(argv, api=sweep_api(heads), repo_root=harness, sleep=lambda s: None)


def record_ready(harness, prs):
    ledger = batch_ledger.ledger_path(harness)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    readiness(harness, ledger, lambda *a: _batch_result(True), prs=[str(pr) for pr in prs])


def test_a_sweep_of_two_prs_without_a_recorded_batch_verdict_warns(harness, capsys):
    assert post_merge(harness, (111, 115)) == 0
    out = capsys.readouterr().out
    assert out.startswith("MAIN GREEN")
    assert "WARN: no BATCH READY verdict recorded for sweep #111 #115" in out


def test_a_sweep_covered_by_a_ready_row_on_the_same_heads_does_not_warn(harness, capsys):
    record_ready(harness, (111, 115, 116))
    capsys.readouterr()
    assert post_merge(harness, (111, 115)) == 0
    assert "WARN" not in capsys.readouterr().out


def test_a_ready_row_on_other_heads_does_not_cover_the_sweep(harness, capsys):
    record_ready(harness, (111, 115))
    capsys.readouterr()
    assert post_merge(harness, (111, 115), heads={**HEADS, 115: "ff" * 20}) == 0
    assert "WARN: no BATCH READY verdict" in capsys.readouterr().out


def test_a_single_merge_needs_no_batch_verdict(harness, capsys):
    assert post_merge(harness, (116,)) == 0
    assert "WARN" not in capsys.readouterr().out
