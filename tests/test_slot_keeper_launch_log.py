import json
from pathlib import Path

import post_merge_next
import slot_keeper
import slot_keeper_launch_log
from test_slot_keeper import Harness, ref


def _rows(root: Path) -> list[dict[str, str | None]]:
    path = slot_keeper_launch_log.launch_log_path(root)
    return [json.loads(line) for line in path.read_text().splitlines()]


def test_each_pick_appends_one_entry_with_decision_blocker_and_clock_stamp(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    launched = harness.entry(ref(1), "n1", ["src/a.py"])
    waiting = harness.entry(ref(2), "n2", ["src/a.py"])
    refused = slot_keeper.Entry(issue=ref(3), intent_path="todo/missing.json")
    slot_keeper.write_queue(tmp_path / "todo" / "queue.json", [launched, waiting, refused])
    slot_keeper.pass_once(harness.environment, tmp_path / "todo" / "queue.json", tmp_path / "todo" / "keeper.log")
    rows = _rows(tmp_path)
    assert [(row["issue"], row["decision"]) for row in rows] == [
        (ref(1), "launched"),
        (ref(2), "waiting"),
        (ref(3), "refused"),
    ]
    assert rows[0]["blocker"] is None
    assert rows[1]["blocker"] == "overlap:src/a.py:launched:holon-agentic-coder#1"
    assert rows[2]["blocker"] == "check:intent-missing"
    assert {row["timestamp"] for row in rows} == {"2026-11-27T05:00:00Z"}
    assert (tmp_path / "todo" / "keeper.log").read_text().startswith("2026-11-27T05:00:00Z live=0 cap=11 launched=")


def test_dry_run_writes_no_launch_log(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    queue = tmp_path / "todo" / "queue.json"
    slot_keeper.write_queue(queue, [harness.entry(ref(1), "n1", ["src/a.py"])])
    slot_keeper.pass_once(harness.environment, queue, tmp_path / "todo" / "keeper.log", dry_run=True)
    assert not slot_keeper_launch_log.launch_log_path(tmp_path).exists()


def test_read_picks_skips_unreadable_lines(tmp_path: Path) -> None:
    path = tmp_path / "log.jsonl"
    pick = slot_keeper_launch_log.LaunchPick("r#1", "i.json", "launched", None, "2026-11-27T05:00:00Z")
    slot_keeper_launch_log.append_picks(path, [pick])
    with path.open("a") as log:
        log.write("not json\n{}\n")
    assert slot_keeper_launch_log.read_picks(path) == [pick]


def _recommendation(issue: str) -> dict[str, str]:
    return {"issue": issue, "kind": "next", "priority": "p1", "title": "t", "evidence": "e", "slug": ""}


def test_post_merge_next_skips_a_launched_issue_still_running_and_surfaces_last_refusal() -> None:
    picks = [
        slot_keeper_launch_log.LaunchPick("r#1", "todo/a.json", "launched", None, "2026-12-18T01:00:00Z"),
        slot_keeper_launch_log.LaunchPick("r#2", "todo/b.json", "refused", "check:scope-empty", "2026-12-18T01:01:00Z"),
        slot_keeper_launch_log.LaunchPick("r#2", "todo/b.json", "waiting", "cap", "2026-12-18T01:02:00Z"),
        slot_keeper_launch_log.LaunchPick("r#3", "todo/c.json", "launched", None, "2026-12-18T01:03:00Z"),
    ]
    recs = [_recommendation("r#1"), _recommendation("r#2"), _recommendation("r#3")]
    kept, skipped = post_merge_next.apply_launch_log(recs, picks, {"todo/a.json"})
    assert [rec["issue"] for rec in kept] == ["r#2", "r#3"]
    assert kept[0]["last_refusal"] == {"blocker": "check:scope-empty", "timestamp": "2026-12-18T01:01:00Z"}
    assert "last_refusal" not in kept[1]
    assert [row["issue"] for row in skipped] == ["r#1"]
    text = post_merge_next.format_recommendations(
        {"recommendations": kept, "skipped_merged": [], "skipped_launched": skipped}
    )
    assert "last refusal: check:scope-empty at 2026-12-18T01:01:00Z" in text
    assert "SKIPPED (launched) issue r#1" in text


def test_build_recommendations_reads_the_launch_log_beside_the_card_buckets(tmp_path: Path) -> None:
    log = slot_keeper_launch_log.launch_log_path(tmp_path)
    slot_keeper_launch_log.append_picks(
        log,
        [
            slot_keeper_launch_log.LaunchPick(
                "holon-coherence#653", "todo/x.json", "launched", None, "2026-12-18T01:00:00Z"
            )
        ],
    )
    card = {
        "state": "OPEN",
        "number": 653,
        "title": "Ready todo",
        "repository": "Holon-Agentic-Coder/holon-coherence",
        "status": "Ready",
    }
    report = post_merge_next.build_recommendations(
        tmp_path,
        pr_fetcher=lambda repo, state: [],
        container_lister=lambda: [],
        card_fetcher=lambda: [],
        live_intents=lambda: {"todo/x.json"},
    )
    assert report["skipped_launched"] == [] and report["recommendations"] == [] and card["number"] == 653
