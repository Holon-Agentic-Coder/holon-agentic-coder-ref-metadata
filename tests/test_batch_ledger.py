import json
import subprocess
import sys
from collections.abc import Callable, Iterable, Sequence
from pathlib import Path
from typing import Any, Never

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


def fetch(repo: str, number: int) -> dict[str, Any]:
    data = _sample_pr(head_sha=HEADS[number])
    data["number"] = number
    return data


def readiness(tmp_path: Path, ledger: Path, combine: Callable[..., Any], prs: Sequence[str] = ("111", "115")) -> int:
    argv = [*prs, "--repo", REPO, "--target-dir", str(tmp_path)]
    return pr_readiness.main(argv, fetcher=fetch, combine=combine, ledger=ledger)


def test_a_green_batch_appends_one_ready_row_with_heads_base_and_a_clock_read_time(tmp_path, capsys) -> None:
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


def test_a_red_batch_and_a_check_that_cannot_run_are_recorded_not_ready_and_the_ledger_only_grows(tmp_path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"

    def broken(*arguments) -> Never:
        raise pr_readiness.combined_check.CombinedCheckError("git fetch failed")

    assert readiness(tmp_path, ledger, lambda *a: _batch_result(False, breaking=456)) == 1
    first = ledger.read_text()
    assert readiness(tmp_path, ledger, broken) == 1
    text = ledger.read_text()
    assert text.startswith(first)
    rows = [json.loads(line) for line in text.splitlines()]
    assert [row["verdict"] for row in rows] == ["not-ready", "not-ready"]
    assert rows[1]["base_sha"] is None


def test_a_single_pr_readiness_check_records_nothing(tmp_path) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    pr_readiness.main(["111", "--repo", REPO], fetcher=fetch, ledger=ledger)
    assert not ledger.exists()


def sweep_api(heads: dict[int, str]) -> Callable[[str], dict[str, Any]]:
    pulls = {111: SHA_111, 115: SHA_115, 116: SHA_116}

    def api(path: str) -> dict[str, Any]:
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
def harness(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / ".beans").mkdir()
    return tmp_path


def post_merge(harness: Path, prs: Iterable[int], heads: dict[int, str] = HEADS) -> int:
    argv = ["--repo", REPO, *[arg for pr in prs for arg in ("--pr", str(pr))]]
    return main_ci_check.main(argv, api=sweep_api(heads), repo_root=harness, sleep=lambda s: None)


def record_ready(harness, prs) -> None:
    ledger = batch_ledger.ledger_path(harness)
    ledger.parent.mkdir(parents=True, exist_ok=True)
    readiness(harness, ledger, lambda *a: _batch_result(True), prs=[str(pr) for pr in prs])


def test_a_sweep_of_two_prs_without_a_recorded_batch_verdict_warns(harness, capsys) -> None:
    assert post_merge(harness, (111, 115)) == 0
    out = capsys.readouterr().out
    assert out.startswith("MAIN GREEN")
    assert "WARN: no BATCH READY verdict recorded for sweep #111 #115" in out


def test_a_sweep_covered_by_a_ready_row_on_the_same_heads_does_not_warn(harness, capsys) -> None:
    record_ready(harness, (111, 115, 116))
    capsys.readouterr()
    assert post_merge(harness, (111, 115)) == 0
    assert "WARN" not in capsys.readouterr().out


def test_a_ready_row_on_other_heads_does_not_cover_the_sweep(harness, capsys) -> None:
    record_ready(harness, (111, 115))
    capsys.readouterr()
    assert post_merge(harness, (111, 115), heads={**HEADS, 115: "ff" * 20}) == 0
    assert "WARN: no BATCH READY verdict" in capsys.readouterr().out


def test_a_single_merge_needs_no_batch_verdict(harness, capsys) -> None:
    assert post_merge(harness, (116,)) == 0
    assert "WARN" not in capsys.readouterr().out


def test_verify_sweep_passes_for_certified_batch_and_prints_merge_list(tmp_path, capsys) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    base_sha = "94e7b768df9102893236d31330d252116ab70497"
    heads = {143: "0dac35349b27f447b07c09b10f16cf2fb765b926", 146: "5b26a4c4b57ad9622c06e82f4ced2fa4bb3a7097"}
    cohort = "Holon-Agentic-Coder/holon-coherence"

    def fetch_coh(repo: str, number: int) -> dict[str, Any]:
        data = _sample_pr(head_sha=heads[number])
        data["number"] = number
        return data

    batch_ledger.append(
        batch_ledger.batch_row(cohort, list(heads.items()), base_sha, True, "BATCH READY: #143 #146"),
        ledger,
    )
    capsys.readouterr()
    code = pr_readiness.main(
        ["143", "146", "--repo", cohort, "--verify-sweep", "--target-dir", str(tmp_path)],
        fetcher=fetch_coh,
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
    )
    out = capsys.readouterr().out
    assert code == 0
    assert "SWEEP VERIFIED: #143 #146" in out
    assert "Merge list: #143 #146" in out


def test_verify_sweep_excludes_held_617_and_separates_ready_subset(tmp_path, capsys) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    base_sha = "82456afc691512fc1880168399c107c17ccf7590"
    prs = {n: f"{n:040x}" for n in (616, 617, 618, 619, 620)}

    def fetch_hac(repo: str, number: int) -> dict[str, Any]:
        data = _sample_pr(head_sha=prs[number])
        data["number"] = number
        return data

    batch_ledger.append(
        batch_ledger.batch_row(REPO, list(prs.items()), base_sha, False, "batch not ready: adding PR #617 turns red"),
        ledger,
    )
    batch_ledger.append(
        batch_ledger.batch_row(
            REPO,
            [(n, prs[n]) for n in (616, 618, 619, 620)],
            base_sha,
            True,
            "BATCH READY: #616 #618 #619 #620",
        ),
        ledger,
    )
    capsys.readouterr()
    code = pr_readiness.main(
        ["616", "617", "618", "619", "620", "--repo", REPO, "--verify-sweep", "--target-dir", str(tmp_path)],
        fetcher=fetch_hac,
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "SWEEP BLOCKED: #617" in out
    assert "Safe BATCH READY subset (merge only these): #616 #618 #619 #620" in out
    assert "Held / excluded: #617 (flagged not-ready on current origin/main)" in out


def test_verify_sweep_fails_closed_for_uncovered_621_623_624_or_moved_base(tmp_path, capsys) -> None:
    ledger = tmp_path / "batch-readiness.jsonl"
    base_sha = "debd441fd08d4ff1c8d83ed4d3ea46d3deb4a6a5"
    prs = {n: f"{n:040x}" for n in (621, 623, 624)}

    def fetch_hac(repo: str, number: int) -> dict[str, Any]:
        data = _sample_pr(head_sha=prs[number])
        data["number"] = number
        return data

    code = pr_readiness.main(
        ["621", "623", "624", "--repo", REPO, "--verify-sweep", "--target-dir", str(tmp_path)],
        fetcher=fetch_hac,
        ledger=ledger,
        base_sha_fn=lambda _: base_sha,
    )
    out = capsys.readouterr().out
    assert code == 1
    assert "SWEEP BLOCKED: #621 #623 #624" in out
    assert "Safe BATCH READY subset (merge only these): (none)" in out
    assert "no covering BATCH READY row on current origin/main" in out

    batch_ledger.append(
        batch_ledger.batch_row(REPO, list(prs.items()), "old_base_sha", True, "BATCH READY: #621 #623 #624"),
        ledger,
    )
    capsys.readouterr()
    assert (
        pr_readiness.main(
            ["621", "623", "624", "--repo", REPO, "--verify-sweep", "--target-dir", str(tmp_path)],
            fetcher=fetch_hac,
            ledger=ledger,
            base_sha_fn=lambda _: base_sha,
        )
        == 1
    )
