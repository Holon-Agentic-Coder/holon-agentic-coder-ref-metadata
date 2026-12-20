import json
import subprocess
from collections.abc import Iterable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any, Never

import pytest
import slot_keeper
import slot_keeper_queue
from github_issue_fakes import fake_issue_states

SCRIPT_DIR = Path(__file__).resolve().parent.parent / ".agents" / "scripts"

NOW = datetime(2026, 11, 27, 5, 0, 0, tzinfo=UTC)


@pytest.fixture(autouse=True)
def stub_model_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(slot_keeper_queue.flow_fallback, "probe_runner_tiers", lambda r, tier="top": None)


def ref(number: int) -> str:
    return f"holon-agentic-coder#{number}"


@pytest.fixture(autouse=True)
def offline_github_issues(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_issue_states(monkeypatch, {})


class Harness:
    def __init__(
        self,
        root: Path,
        live: Iterable[str] = (),
        pr_files: slot_keeper_queue.OpenPrFiles | None = None,
        pr_heads: slot_keeper_queue.OpenPrHeads | None = None,
        merged_heads: slot_keeper_queue.MergedPrHeads | None = None,
    ) -> None:
        self.root = root
        self.live = list(live)
        self.pr_files: slot_keeper_queue.OpenPrFiles = pr_files or {}
        self.pr_heads: slot_keeper_queue.OpenPrHeads = pr_heads or {}
        self.merged_heads: slot_keeper_queue.MergedPrHeads = merged_heads or {}
        self.launches: list[tuple[list[str], Path, Path]] = []
        self.environment = slot_keeper.Environment(
            root=root,
            process_lines=lambda: self.live,
            open_pr_files=lambda: self.pr_files,
            launch=lambda argv, cwd, log: self.launches.append((argv, cwd, log)),
            now=lambda: NOW,
            open_pr_heads=lambda: self.pr_heads,
            merged_pr_heads=lambda: self.merged_heads,
        )

    def intent(self, name: str, scope: list[str]) -> str:
        path = self.root / "todo" / f"intent-{name}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"slug": name, "scope": scope}))
        return f"todo/intent-{name}.json"

    def entry(self, issue: str, name: str, scope: list[str], **fields: Any) -> slot_keeper.Entry:
        return slot_keeper.Entry(issue=issue, intent_path=self.intent(name, scope), **fields)

    def live_line(self, intent_path: str) -> str:
        return f"python .agents/skills/holon_flow/scripts/run_holon_flow.py {intent_path} --issue 1 --agent a"


def test_live_count_dedupes_wrapper_and_child_processes_by_intent() -> None:
    lines = [
        "uv run python .agents/skills/holon_flow/scripts/run_holon_flow.py todo/i-a.json --issue 1 --model m",
        "/venv/bin/python .agents/skills/holon_flow/scripts/run_holon_flow.py todo/i-a.json --issue 1 --model m",
        "python run_holon_flow.py todo/i-b.json --target-worktree apps/x/main --agent claude-agent",
        "python run_holon_flow.py --checkpoint todo/checkpoint-c.json todo/i-c.json",
        "grep run_holon_flow",
        "python something_else.py",
    ]
    keys = slot_keeper.live_flow_keys(lines)
    assert keys == {"todo/i-a.json", "todo/i-b.json", "todo/i-c.json", "grep"} - {"grep"}


def test_live_4_cap_8_launches_disjoint_until_cap_and_logs_reason_for_each_held(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    live = [harness.live_line(harness.intent(f"live{i}", [f"src/live{i}.py"])) for i in range(4)]
    harness.live = live
    entries = [
        harness.entry(ref(400), "q400", ["src/a.py"]),
        harness.entry(ref(532), "q532", ["src/b.py"]),
        harness.entry(ref(570), "q570", ["src/shared.py"]),
        harness.entry(ref(558), "q558", ["src/shared.py"]),
        harness.entry(ref(559), "q559", ["src/live1.py"]),
        harness.entry(ref(560), "q560", ["src/c.py"]),
    ]
    result, remaining = slot_keeper.run_pass(harness.environment, entries)
    assert result.live == 4
    assert result.launched == [
        ref(400),
        ref(532),
        ref(570),
        ref(560),
    ]
    assert dict(result.held) == {
        ref(558): "overlap:src/shared.py:launched:holon-agentic-coder#570",
        ref(559): "overlap:src/live1.py:live:intent-live1",
    }
    assert [entry.issue for entry in remaining] == [ref(558), ref(559)]


def test_cap_reached_holds_the_rest_with_reason_cap(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    harness.live = [harness.live_line(harness.intent(f"live{i}", [f"src/live{i}.py"])) for i in range(10)]
    entries = [
        harness.entry(ref(1), "n1", ["a.py"]),
        harness.entry(ref(2), "n2", ["b.py"]),
    ]
    result, _ = slot_keeper.run_pass(harness.environment, entries)
    assert result.launched == [ref(1)]
    assert result.held == [(ref(2), "cap")]


def test_open_pr_files_hold_a_candidate_and_own_pr_does_not(tmp_path: Path) -> None:
    harness = Harness(tmp_path, pr_files={7: ["src/a.py"], 9: ["src/z.py"]})
    blocked = harness.entry(ref(1), "n1", ["src/a.py"])
    own = harness.entry(ref(2), "n2", ["src/z.py"], own_pr=9)
    result, _ = slot_keeper.run_pass(harness.environment, [blocked, own])
    assert result.held == [(ref(1), "overlap:src/a.py:pr:7")]
    assert result.launched == [ref(2)]


def test_pr_holds_are_scoped_to_the_entry_target_repo(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    harness.environment.open_pr_files_by_repo = lambda: {
        "Holon-Agentic-Coder/holon-agentic-coder": {7: ["src/a.py"]},
        "Holon-Agentic-Coder/holon-coherence": {185: [".github/workflows/test-hygiene.yml"]},
    }
    coh_entry = harness.entry(
        ref(1),
        "n1",
        [".github/workflows/test-hygiene.yml"],
        target_worktree="apps/holon-coherence/main",
    )
    hac_entry = harness.entry(ref(2), "n2", [".github/workflows/test-hygiene.yml"])
    result, _ = slot_keeper.run_pass(harness.environment, [coh_entry, hac_entry])
    assert result.held == [(ref(1), "overlap:.github/workflows/test-hygiene.yml:pr:185")]
    assert result.launched == [ref(2)]


def test_pr_hold_with_the_same_number_in_both_repos_only_blocks_its_own_repo(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    harness.environment.open_pr_files_by_repo = lambda: {
        "Holon-Agentic-Coder/holon-agentic-coder": {7: ["src/a.py"]},
        "Holon-Agentic-Coder/holon-coherence": {7: ["src/a.py"]},
    }
    hac_entry = harness.entry(ref(1), "n1", ["src/a.py"])
    result, _ = slot_keeper.run_pass(harness.environment, [hac_entry])
    assert result.held == [(ref(1), "overlap:src/a.py:pr:7")]
    assert result.launched == []


def test_plan_touch_set_of_a_live_flow_blocks_a_candidate(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    live_intent = harness.intent("liveone", ["src/declared.py"])
    plan_dir = tmp_path / "apps" / "repo" / "flow-liveone" / "plans" / "I-1-liveone"
    plan_dir.mkdir(parents=True)
    (plan_dir / "P-1.md").write_text("# Plan\n\n## Touch Set\n\n- `src/planned.py`\n- `src/other.py`\n\n## Next\n")
    (plan_dir / "P-1_calibration.md").write_text("## Touch Set\n\n- `src/ignored.py`\n")
    harness.live = [harness.live_line(live_intent)]
    entries = [
        harness.entry(ref(1), "n1", ["src/planned.py"]),
        harness.entry(ref(2), "n2", ["src/ignored.py"]),
    ]
    result, _ = slot_keeper.run_pass(harness.environment, entries)
    assert result.held == [(ref(1), "overlap:src/planned.py:live:intent-liveone")]
    assert result.launched == [ref(2)]


def test_parked_resume_reserves_files_and_launches_before_new_entries(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    harness = Harness(tmp_path)
    checkpoint = tmp_path / "todo" / "checkpoint.json"
    checkpoint.parent.mkdir(parents=True, exist_ok=True)
    checkpoint.write_text("{}")
    resume = harness.entry(
        ref(10),
        "p10",
        ["src/p.py"],
        kind="resume",
        checkpoint="todo/checkpoint.json",
        blocked_by=(ref(11),),
    )
    fake_issue_states(monkeypatch, {ref(11): "open"})
    fresh = harness.entry(ref(1), "n1", ["src/p.py"])
    result, remaining = slot_keeper.run_pass(harness.environment, [fresh, resume])
    assert result.held == [
        (ref(10), "blocked_by:holon-agentic-coder#11"),
        (ref(1), "overlap:src/p.py:parked:holon-agentic-coder#10"),
    ]
    assert result.launched == []
    assert len(remaining) == 2


def test_resume_launches_with_checkpoint_and_never_when_already_live(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    (tmp_path / "todo").mkdir(exist_ok=True)
    (tmp_path / "todo" / "checkpoint.json").write_text("{}")
    resume = harness.entry(ref(10), "p10", ["src/p.py"], kind="resume", checkpoint="todo/checkpoint.json")
    result, _ = slot_keeper.run_pass(harness.environment, [resume])
    argv = harness.launches[0][0]
    assert result.launched == [ref(10)]
    assert argv[argv.index("--checkpoint") + 1] == "todo/checkpoint.json"
    assert "--issue" not in argv
    assert "--no-wait-on-overlap" in argv
    harness.live = [harness.live_line(resume.intent_path)]
    harness.launches.clear()
    result, _ = slot_keeper.run_pass(harness.environment, [resume])
    assert result.held == [(ref(10), "already-live")]
    assert harness.launches == []


def _quota_parked_resume(harness: Harness, tmp_path: Path, resume_after: str) -> slot_keeper.Entry:
    (tmp_path / "todo").mkdir(exist_ok=True)
    (tmp_path / "todo" / "checkpoint.json").write_text(
        json.dumps({"status": "parked_quota", "stage": "plan", "resume_after": resume_after})
    )
    return harness.entry(ref(10), "p10", ["src/p.py"], kind="resume", checkpoint="todo/checkpoint.json")


def test_a_quota_parked_resume_waits_until_resume_after_and_holds_no_slot(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    later = slot_keeper.stamp(NOW + timedelta(minutes=30))
    resume = _quota_parked_resume(harness, tmp_path, later)
    fresh = harness.entry(ref(1), "n1", ["src/other.py"])
    result, remaining = slot_keeper.run_pass(harness.environment, [fresh, resume])
    assert result.held == [(ref(10), f"parked_quota:until:{later}")]
    assert result.launched == [ref(1)]
    assert remaining == [resume]


def test_a_quota_parked_resume_launches_from_its_checkpoint_once_resume_after_passes(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    resume = _quota_parked_resume(harness, tmp_path, slot_keeper.stamp(NOW - timedelta(minutes=1)))
    result, remaining = slot_keeper.run_pass(harness.environment, [resume])
    argv = harness.launches[0][0]
    assert result.launched == [ref(10)]
    assert argv[argv.index("--checkpoint") + 1] == "todo/checkpoint.json"
    assert remaining == []


def test_a_checkpoint_without_quota_fields_or_unreadable_does_not_hold(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    (tmp_path / "todo").mkdir(exist_ok=True)
    (tmp_path / "todo" / "checkpoint.json").write_text("{not json")
    resume = harness.entry(ref(10), "p10", ["src/p.py"], kind="resume", checkpoint="todo/checkpoint.json")
    result, _ = slot_keeper.run_pass(harness.environment, [resume])
    assert result.launched == [ref(10)]


def test_new_launch_passes_issue_agent_and_model(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    slot_keeper.run_pass(harness.environment, [harness.entry(ref(42), "n42", ["src/a.py"])])
    argv = harness.launches[0][0]
    assert slot_keeper.DEFAULT_AGENT == "antigravity-agent"
    assert slot_keeper.default_model("antigravity-agent") == "gemini-4-neon"
    assert argv[:4] == ["uv", "run", "python", slot_keeper.FLOW_SCRIPT_PATH]
    assert argv[argv.index("--issue") + 1] == ref(42)
    assert argv[argv.index("--agent") + 1] == "antigravity-agent"
    assert argv[argv.index("--model") + 1] == "gemini-4-neon"
    assert harness.launches[0][2] == tmp_path / "todo" / "flow-n42.log"


def test_default_model_resolves_from_lowest_model_probe(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        slot_keeper_queue.flow_fallback,
        "probe_runner_tiers",
        lambda r, tier="top": {"model": "claude-fable-5-2", "ladder": ["claude-fable-5-2"]},
    )
    assert slot_keeper_queue.default_model("claude-agent") == "claude-fable-5-2"


def test_slot_keeper_main_resolves_tier_and_keeps_explicit_model(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    seen: list[str | None] = []
    monkeypatch.setattr(slot_keeper, "list_process_lines", list)
    monkeypatch.setattr(slot_keeper, "fetch_open_pr_files", dict)
    monkeypatch.setattr(slot_keeper, "fetch_open_pr_heads", dict)
    monkeypatch.setattr(slot_keeper, "fetch_merged_pr_heads", dict)
    monkeypatch.setattr(
        slot_keeper_queue.flow_fallback,
        "probe_runner_tiers",
        lambda r, tier="top": {"model": f"{r}-{tier}", "ladder": []},
    )

    def fake_pass(env: slot_keeper.Environment, q: Path, log: Path, dry: bool) -> slot_keeper.PassResult:
        seen.append(env.model)
        return slot_keeper.PassResult("2026-12-13T00:00:00Z", 0, 8)

    monkeypatch.setattr(slot_keeper, "pass_once", fake_pass)
    assert slot_keeper.main(["--root", str(tmp_path), "--agent", "claude-agent", "--dry-run"]) == 0
    assert (
        slot_keeper.main(["--root", str(tmp_path), "--agent", "claude-agent", "--model", "explicit-m", "--dry-run"])
        == 0
    )
    assert seen == ["claude-agent-top", "explicit-m"]


def test_check_failures_are_held_with_a_reason(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    directory = harness.entry(ref(1), "n1", ["src/pkg/"])
    empty = harness.entry(ref(2), "n2", [])
    missing = slot_keeper.Entry(issue=ref(3), intent_path="todo/nope.json")
    result, _ = slot_keeper.run_pass(harness.environment, [directory, empty, missing])
    assert result.held == [
        (ref(1), "check:scope-has-directory"),
        (ref(2), "check:scope-empty"),
        (ref(3), "check:intent-missing"),
    ]


def test_log_line_lists_only_this_pass_and_queue_drops_launched(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    queue = tmp_path / "todo" / "slot-queue.json"
    log = tmp_path / "todo" / "slot-keeper.log"
    entries = [
        harness.entry(ref(1), "n1", ["src/a.py"]),
        harness.entry(ref(2), "n2", ["src/a.py"]),
    ]
    slot_keeper.write_queue(queue, entries)
    first = slot_keeper.pass_once(harness.environment, queue, log)
    assert first.launched == [ref(1)]
    assert [entry.issue for entry in slot_keeper.read_queue(queue)] == [ref(2)]
    harness.live = [harness.live_line(entries[0].intent_path)]
    slot_keeper.pass_once(harness.environment, queue, log)
    lines = log.read_text().splitlines()
    assert (
        lines[0] == "2026-11-27T05:00:00Z live=0 cap=11 launched=holon-agentic-coder#1 "
        "held=holon-agentic-coder#2:overlap:src/a.py:launched:holon-agentic-coder#1"
    )
    assert (
        lines[1]
        == "2026-11-27T05:00:00Z live=1 cap=11 launched=- held=holon-agentic-coder#2:overlap:src/a.py:live:intent-n1"
    )


def test_dry_run_launches_nothing_and_keeps_the_queue(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    queue = tmp_path / "todo" / "slot-queue.json"
    slot_keeper.write_queue(queue, [harness.entry(ref(1), "n1", ["src/a.py"])])
    slot_keeper.pass_once(harness.environment, queue, tmp_path / "log", dry_run=True)
    assert [entry.issue for entry in slot_keeper.read_queue(queue)] == [ref(1)]


def test_pull_request_lookup_failure_is_logged_not_swallowed(tmp_path: Path) -> None:
    harness = Harness(tmp_path)

    def broken() -> Never:
        raise RuntimeError("gh pr list failed")

    harness.environment.open_pr_files = broken
    queue = tmp_path / "q.json"
    slot_keeper.write_queue(queue, [harness.entry(ref(1), "n1", ["src/a.py"])])
    result = slot_keeper.pass_once(harness.environment, queue, tmp_path / "log")
    assert result.held == [("all", "check:gh pr list failed")]
    assert harness.launches == []


def test_heartbeat_notice_after_120_seconds_without_a_pass(tmp_path: Path) -> None:
    log = tmp_path / "slot-keeper.log"
    alerts = tmp_path / "slot-keeper-alerts.log"
    log.write_text("2026-11-27T05:00:00Z live=8 cap=8 launched=- held=-\n")
    assert slot_keeper.check_heartbeat(log, alerts, NOW + timedelta(seconds=120)) == 0
    assert not alerts.exists()
    assert slot_keeper.check_heartbeat(log, alerts, NOW + timedelta(seconds=121)) == 3
    assert "silent for 121s" in alerts.read_text()


def test_heartbeat_notice_when_the_log_is_missing(tmp_path: Path) -> None:
    assert slot_keeper.check_heartbeat(tmp_path / "none.log", tmp_path / "alerts", NOW) == 3


def test_flow_state_change_triggers_a_pass_within_one_poll(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    passes = []
    ticks = {"count": 0}

    def sleep(_: float) -> None:
        ticks["count"] += 1
        if ticks["count"] == 2:
            (state_dir / "flow_x_state.json").write_text("{}")

    clock_values = iter(range(0, 1000))
    slot_keeper.loop_forever(
        lambda: passes.append(ticks["count"]),
        state_dir,
        interval_seconds=10_000,
        sleep=sleep,
        clock=lambda: next(clock_values) * 0.001,
        max_ticks=5,
    )
    assert passes == [0, 2]


def test_parse_queue_accepts_the_entries_shape(tmp_path: Path) -> None:
    path = tmp_path / "slot-queue.json"
    path.write_text(
        json.dumps({"entries": [{"issue": ref(931), "intent_path": "todo/intent-0931-x.json", "kind": "new"}]})
    )
    assert [entry.issue for entry in slot_keeper_queue.read_queue(path)] == [ref(931)]


def test_loop_forever_survives_a_raising_pass(tmp_path: Path) -> None:
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    calls: list[int] = []

    def failing_pass() -> None:
        calls.append(len(calls))
        if len(calls) == 1:
            raise KeyError("queue")

    slot_keeper.loop_forever(
        failing_pass,
        state_dir,
        interval_seconds=0,
        sleep=lambda _: None,
        clock=lambda: 0.0,
        max_ticks=2,
    )
    assert calls == [0, 1]


def test_main_check_heartbeat_exit_code(tmp_path: Path) -> None:
    (tmp_path / "todo").mkdir()
    assert slot_keeper.main(["--root", str(tmp_path), "--check-heartbeat"]) == 3


def test_open_pr_files_are_scoped_by_target_repo(tmp_path: Path, monkeypatch: Any) -> None:
    def fake_run(cmd: list[str], **_kwargs: Any) -> Any:
        repo = cmd[cmd.index("--repo") + 1]
        if repo.endswith("holon-coherence"):
            payload = [
                {
                    "number": 185,
                    "files": [{"path": ".github/workflows/test-hygiene.yml"}, {"path": ".github/workflows/ci.yml"}],
                }
            ]
        else:
            payload = [{"number": 185, "files": [{"path": "apps/sandbox-executor/src/a.py"}]}]

        class Output:
            returncode = 0
            stdout = json.dumps(payload)
            stderr = ""

        return Output()

    monkeypatch.setattr(slot_keeper.subprocess, "run", fake_run)
    fetched = slot_keeper.fetch_open_pr_files()
    assert fetched == {
        "Holon-Agentic-Coder/holon-agentic-coder": {185: ["apps/sandbox-executor/src/a.py"]},
        "Holon-Agentic-Coder/holon-coherence": {
            185: [".github/workflows/test-hygiene.yml", ".github/workflows/ci.yml"]
        },
    }

    harness = Harness(tmp_path, pr_files=fetched)
    hac_ok = harness.entry(ref(933), "hac-ty", [".github/workflows/test-hygiene.yml"])
    hac_blocked = harness.entry(ref(934), "hac-a", ["apps/sandbox-executor/src/a.py"])
    coh_ok = harness.entry(
        ref(936),
        "coh-free",
        ["apps/sandbox-executor/src/a.py"],
        target_worktree="apps/holon-coherence/main",
    )
    coh_blocked = harness.entry(
        ref(935),
        "coh-hygiene",
        [".github/workflows/ci.yml"],
        target_worktree="apps/holon-coherence/main",
    )
    result, _ = slot_keeper.run_pass(harness.environment, [hac_ok, hac_blocked, coh_ok, coh_blocked])
    assert result.launched == [ref(933), ref(936)]
    assert result.held == [
        (ref(934), "overlap:apps/sandbox-executor/src/a.py:pr:185"),
        (ref(935), "overlap:.github/workflows/ci.yml:pr:185"),
    ]


def test_tuple_keyed_open_pr_files_do_not_collide_across_repos(tmp_path: Path) -> None:
    pr_files: slot_keeper_queue.OpenPrFiles = {
        ("Holon-Agentic-Coder/holon-agentic-coder", 185): ["shared/path.py"],
        ("Holon-Agentic-Coder/holon-coherence", 185): ["shared/path.py", "coh/only.py"],
    }
    harness = Harness(tmp_path, pr_files=pr_files)
    hac_entry = harness.entry(ref(950), "hac-other", ["coh/only.py"])
    coh_entry = harness.entry(ref(951), "coh-same", ["shared/path.py"], target_worktree="apps/holon-coherence/main")
    result, _ = slot_keeper.run_pass(harness.environment, [hac_entry, coh_entry])
    assert result.launched == [ref(950)]
    assert result.held == [(ref(951), "overlap:shared/path.py:pr:185")]


def test_fulfilled_entries_are_skipped_and_dropped_from_queue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    fake_issue_states(
        monkeypatch,
        {
            ref(920): "closed",
            ref(921): "closed",
            ref(928): "open",
            ref(933): "open",
        },
    )

    harness = Harness(
        tmp_path,
        merged_heads={"Holon-Agentic-Coder/holon-agentic-coder": ["I-1796944528-hac-merged-slug/P-1-MOD/_"]},
    )
    (tmp_path / "todo").mkdir(exist_ok=True)
    (tmp_path / "todo" / "cp-done.json").write_text("{}")
    done_resume = harness.entry(ref(920), "done-slug", ["src/shared.py"], kind="resume", checkpoint="todo/cp-done.json")
    scrapped = harness.entry(ref(921), "scrapped-slug", ["src/b.py"])
    merged_pr = harness.entry(ref(928), "hac-merged-slug", ["src/shared.py"])
    live_v2 = harness.entry(ref(933), "hac-merged-slug-v2", ["src/shared.py"])
    queue = tmp_path / "todo" / "slot-queue.json"
    log = tmp_path / "todo" / "slot-keeper.log"
    slot_keeper.write_queue(queue, [done_resume, scrapped, merged_pr, live_v2])

    result = slot_keeper.pass_once(harness.environment, queue, log)
    assert result.launched == [ref(933)]
    assert result.held == []
    assert result.dropped == [
        (ref(920), "fulfilled:issue-closed"),
        (ref(921), "fulfilled:issue-closed"),
        (ref(928), "fulfilled:merged-pr"),
    ]
    assert slot_keeper.read_queue(queue) == []
    assert "dropped=holon-agentic-coder#920:fulfilled:issue-closed" in log.read_text()


def test_fulfilled_entry_on_local_origin_main_is_dropped(tmp_path: Path) -> None:
    wt = tmp_path / "apps" / "holon-coherence" / "main"
    wt.mkdir(parents=True)
    for args in (
        ["git", "-C", str(wt), "init", "-q"],
        ["git", "-C", str(wt), "config", "user.email", "test@example.com"],
        ["git", "-C", str(wt), "config", "user.name", "Test"],
    ):
        subprocess.run(args, check=True)
    plan_dir = wt / "plans" / "I-1796944528-coh-already-landed"
    plan_dir.mkdir(parents=True)
    (plan_dir / "P-1.md").write_text("# Plan\n")
    subprocess.run(["git", "-C", str(wt), "add", "plans"], check=True)
    subprocess.run(["git", "-C", str(wt), "commit", "-q", "-m", "landed"], check=True)
    subprocess.run(["git", "-C", str(wt), "update-ref", "refs/remotes/origin/main", "HEAD"], check=True)

    harness = Harness(tmp_path)
    landed = harness.entry(ref(940), "coh-already-landed", ["src/a.py"], target_worktree="apps/holon-coherence/main")
    pending = harness.entry(
        ref(941), "coh-already-landed-v2", ["src/b.py"], target_worktree="apps/holon-coherence/main"
    )
    result, remaining = slot_keeper.run_pass(harness.environment, [landed, pending])
    assert result.dropped == [(ref(940), "fulfilled:merged-pr")]
    assert result.launched == [ref(941)]
    assert remaining == []


def test_own_pr_is_auto_detected_by_slug_and_avoids_self_overlap(tmp_path: Path) -> None:
    harness = Harness(
        tmp_path,
        pr_files={
            "Holon-Agentic-Coder/holon-agentic-coder": {
                796: ["src/target.py"],
                797: ["src/other.py"],
                798: ["src/target.py"],
            },
            "Holon-Agentic-Coder/holon-coherence": {
                796: ["src/target.py"],
            },
        },
        pr_heads={
            "Holon-Agentic-Coder/holon-agentic-coder": {
                796: "I-1796944528-hac-my-feature/P-1-MOD/_",
                797: "I-1796944528-hac-my-feature-v2/P-1-MOD/_",
                798: "I-1796944528-unrelated/P-1-MOD/_",
            },
            "Holon-Agentic-Coder/holon-coherence": {
                796: "I-1796944528-hac-my-feature/P-1-MOD/_",
            },
        },
    )
    own_without_field = harness.entry(ref(931), "hac-my-feature", ["src/target.py"])
    result, _ = slot_keeper.run_pass(harness.environment, [own_without_field])
    assert result.held == [(ref(931), "overlap:src/target.py:pr:798")]

    harness.pr_files = {
        "Holon-Agentic-Coder/holon-agentic-coder": {
            796: ["src/target.py"],
            797: ["src/other.py"],
        }
    }
    result, _ = slot_keeper.run_pass(harness.environment, [own_without_field])
    assert result.held == []
    assert result.launched == [ref(931)]
    argv = harness.launches[0][0]
    assert argv[argv.index("--supersedes") + 1] == "796"


def test_script_has_no_docstrings_or_explanatory_comments() -> None:
    for name in ("slot_keeper.py", "slot_keeper_holds.py", "slot_keeper_queue.py", "slot_keeper_wake.py"):
        source = (SCRIPT_DIR / name).read_text().splitlines()
        comments = [
            line for line in source[1:] if line.strip().startswith("#") and not line.strip().startswith("# why:")
        ]
        assert comments == []
        assert '"""' not in "\n".join(source)


def test_0628_slot_keeper_blocks_on_disk_parked_touch_set_outside_queue(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    harness = Harness(tmp_path)
    parked = tmp_path / "apps" / "holon-agentic-coder" / "flow-parked-0216"
    (parked / ".git").mkdir(parents=True)
    plan_dir = parked / "plans" / "I-100-parked-0216"
    plan_dir.mkdir(parents=True)
    (plan_dir / "P-200-CLA.md").write_text("# Plan\n\n## Touch Set\n\n- `src/flow/stages/plan.py`\n")
    cp_dir = parked / ".holon" / "flow"
    cp_dir.mkdir(parents=True)
    (cp_dir / "checkpoint-parked-0216.json").write_text(
        json.dumps(
            {
                "intent_slug": "parked-0216",
                "status": "parked",
                "admission": {
                    "state": "blocked",
                    "blocked_since": "2026-11-26T21:23:42Z",
                    "blocked_by": [{"kind": "pull_request", "number": 400}],
                },
            }
        )
    )

    candidate = harness.entry(ref(610), "s2-in-scope", ["src/flow/stages/plan.py"])
    result, remaining = slot_keeper.run_pass(harness.environment, [candidate])
    assert result.launched == []
    assert [entry.issue for entry in remaining] == [ref(610)]
    assert len(result.held) == 1
    issue, reason = result.held[0]
    assert issue == ref(610)
    assert "src/flow/stages/plan.py:disk-parked:parked-0216" in reason
    assert "Oldest unblocked chain head: flow parked-0216" in reason
    assert "Oldest unblocked chain head: flow parked-0216" in capsys.readouterr().err


def test_0862_slot_keeper_resumes_stale_dead_flow_after_wake_once(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import slot_keeper_wake

    harness = Harness(tmp_path)
    intent_rel = harness.intent("holon-agentic-coder-862-sleep", ["src/sleep.py"])
    wt = tmp_path / "apps" / "holon-agentic-coder" / "flow-holon-agentic-coder-862-sleep"
    (wt / ".git").mkdir(parents=True)
    (wt / ".git" / "holon-flow-run-holon-agentic-coder-862-sleep.lock").write_text(
        json.dumps({"pid": 999998, "slug": "holon-agentic-coder-862-sleep", "run_id": "r1"}), encoding="utf-8"
    )
    chk = wt / ".holon" / "flow" / "checkpoint-holon-agentic-coder-862-sleep.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"current_stage": "execute", "completed_stages": ["intent", "plan"]}), encoding="utf-8")

    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    state_file = state_dir / "flow_holon-agentic-coder-862-sleep_state.json"
    state_file.write_text(
        json.dumps(
            {
                "slug": "holon-agentic-coder-862-sleep",
                "status": "running",
                "exit_code": None,
                "pid": 999999,
                "heartbeat_at": slot_keeper.stamp(NOW - timedelta(minutes=10)),
                "worktree": str(wt),
                "intent_path": intent_rel,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(slot_keeper_wake.flow_recovery, "is_pid_dead", lambda pid: pid >= 999998)

    first, _ = slot_keeper.run_pass(harness.environment, [])
    assert first.launched == [ref(862)]
    argv = harness.launches[0][0]
    assert "--checkpoint" in argv
    assert argv[argv.index("--checkpoint") + 1].endswith("checkpoint-holon-agentic-coder-862-sleep.json")

    harness.launches.clear()
    second, _ = slot_keeper.run_pass(harness.environment, [])
    assert second.launched == []
    assert harness.launches == []


def test_0523_slot_keeper_auto_resumes_parked_flow_when_blocker_merges(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import slot_keeper_wake

    harness = Harness(
        tmp_path,
        pr_files={"Holon-Agentic-Coder/holon-agentic-coder": {400: ["src/other.py"]}},
        pr_heads={"Holon-Agentic-Coder/holon-agentic-coder": {400: "I-100-blocker/P-1/_"}},
    )
    intent_rel = harness.intent("holon-agentic-coder-523-parked", ["src/p.py"])
    wt = tmp_path / "apps" / "holon-agentic-coder" / "flow-holon-agentic-coder-523-parked"
    (wt / ".git").mkdir(parents=True)
    chk = wt / ".holon" / "flow" / "checkpoint-holon-agentic-coder-523-parked.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(
        json.dumps(
            {
                "current_stage": "execute",
                "completed_stages": ["intent", "plan"],
                "admission": {"state": "blocked", "blocked_by": [{"kind": "pull_request", "number": 400}]},
            }
        ),
        encoding="utf-8",
    )
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    state_file = state_dir / "flow_holon-agentic-coder-523-parked_state.json"
    state_file.write_text(
        json.dumps(
            {
                "slug": "holon-agentic-coder-523-parked",
                "status": "parked",
                "exit_code": 1,
                "pid": 888888,
                "blocking_prs": [400],
                "blocking_flows": [],
                "worktree": str(wt),
                "intent_path": intent_rel,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(slot_keeper_wake.flow_recovery, "is_pid_dead", lambda _pid: True)

    while_blocked, _ = slot_keeper.run_pass(harness.environment, [])
    assert while_blocked.launched == []
    assert harness.launches == []

    harness.pr_files = {"Holon-Agentic-Coder/holon-agentic-coder": {}}
    harness.pr_heads = {"Holon-Agentic-Coder/holon-agentic-coder": {}}
    unblocked, _ = slot_keeper.run_pass(harness.environment, [])
    assert unblocked.launched == [ref(523)]
    argv = harness.launches[0][0]
    assert argv[argv.index("--checkpoint") + 1].endswith("checkpoint-holon-agentic-coder-523-parked.json")
    assert "--no-wait-on-overlap" in argv

    harness.launches.clear()
    repeat, _ = slot_keeper.run_pass(harness.environment, [])
    assert repeat.launched == []


def test_0480_slot_keeper_resumes_parked_outage_after_cooldown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import slot_keeper_wake

    harness = Harness(tmp_path)
    intent_rel = harness.intent("holon-agentic-coder-480-outage", ["src/o.py"])
    wt = tmp_path / "apps" / "holon-agentic-coder" / "flow-holon-agentic-coder-480-outage"
    (wt / ".git").mkdir(parents=True)
    chk = wt / ".holon" / "flow" / "checkpoint-holon-agentic-coder-480-outage.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"current_stage": "execute", "completed_stages": ["intent", "plan"]}), encoding="utf-8")
    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    state_file = state_dir / "flow_holon-agentic-coder-480-outage_state.json"
    state_file.write_text(
        json.dumps(
            {
                "slug": "holon-agentic-coder-480-outage",
                "status": "parked_outage",
                "exit_code": 4,
                "pid": 777777,
                "parked_at": slot_keeper.stamp(NOW - timedelta(minutes=2)),
                "worktree": str(wt),
                "intent_path": intent_rel,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(slot_keeper_wake.flow_recovery, "is_pid_dead", lambda _pid: True)

    too_soon, _ = slot_keeper.run_pass(harness.environment, [])
    assert too_soon.launched == []

    state_file.write_text(
        json.dumps(
            {
                "slug": "holon-agentic-coder-480-outage",
                "status": "parked_outage",
                "exit_code": 4,
                "pid": 777777,
                "parked_at": slot_keeper.stamp(NOW - timedelta(minutes=10)),
                "worktree": str(wt),
                "intent_path": intent_rel,
            }
        ),
        encoding="utf-8",
    )
    ready, _ = slot_keeper.run_pass(harness.environment, [])
    assert ready.launched == [ref(480)]
    assert "--checkpoint" in harness.launches[0][0]


def test_0523_parked_flows_on_blocker_queries_states_and_checkpoints(tmp_path: Path) -> None:
    import launch_readiness_parked

    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    (state_dir / "flow_alpha_state.json").write_text(
        json.dumps({"slug": "alpha", "status": "parked", "blocking_prs": [681], "blocking_flows": []}),
        encoding="utf-8",
    )
    (state_dir / "flow_beta_state.json").write_text(
        json.dumps({"slug": "beta", "status": "parked_outage", "next_action": "TLS outage"}),
        encoding="utf-8",
    )
    cp = tmp_path / "apps" / "holon-agentic-coder" / "flow-gamma" / ".holon" / "flow" / "checkpoint-gamma.json"
    cp.parent.mkdir(parents=True)
    cp.write_text(
        json.dumps({"status": "parked", "admission": {"state": "blocked", "blocked_by": [{"number": 681}]}}),
        encoding="utf-8",
    )
    by_pr = launch_readiness_parked.parked_flows_on_blocker(tmp_path, "#681")
    assert [row["slug"] for row in by_pr] == ["alpha", "gamma"]
    by_cause = launch_readiness_parked.parked_flows_on_blocker(tmp_path, "tls")
    assert [row["slug"] for row in by_cause] == ["beta"]


def test_slot_keeper_wake_reads_legacy_run_record_heartbeat_fallback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import slot_keeper_wake

    harness = Harness(tmp_path)
    intent_rel = harness.intent("holon-agentic-coder-862-legacy", ["src/legacy.py"])
    wt = tmp_path / "apps" / "holon-agentic-coder" / "flow-holon-agentic-coder-862-legacy"
    (wt / ".git").mkdir(parents=True)
    chk = wt / ".holon" / "flow" / "checkpoint-holon-agentic-coder-862-legacy.json"
    chk.parent.mkdir(parents=True)
    chk.write_text(json.dumps({"current_stage": "execute", "completed_stages": ["intent", "plan"]}), encoding="utf-8")
    legacy_run = slot_keeper_wake.flow_recovery.legacy_run_record_path(wt, "holon-agentic-coder-862-legacy")
    legacy_run.write_text(
        json.dumps({"heartbeat_at": slot_keeper.stamp(NOW - timedelta(minutes=10))}),
        encoding="utf-8",
    )

    state_dir = tmp_path / ".subagent"
    state_dir.mkdir()
    (state_dir / "flow_holon-agentic-coder-862-legacy_state.json").write_text(
        json.dumps(
            {
                "slug": "holon-agentic-coder-862-legacy",
                "status": "running",
                "exit_code": None,
                "pid": 999999,
                "worktree": str(wt),
                "intent_path": intent_rel,
            }
        ),
        encoding="utf-8",
    )
    monkeypatch.setattr(slot_keeper_wake.flow_recovery, "is_pid_dead", lambda pid: pid >= 999998)
    first, _ = slot_keeper.run_pass(harness.environment, [])
    assert first.launched == [ref(862)]


def test_unmet_acceptance_entries_are_picked_up_before_resumes_and_new(tmp_path: Path) -> None:
    harness = Harness(tmp_path)
    harness.environment.cap = 1
    new_intent = harness.intent("1500-new", ["src/new.py"])
    resume_intent = harness.intent("1501-resume", ["src/resume.py"])
    unmet_intent = harness.intent("1502-unmet", ["src/unmet.py"])
    entries = [
        slot_keeper.Entry(issue=ref(1500), intent_path=new_intent, kind="new"),
        slot_keeper.Entry(issue=ref(1501), intent_path=resume_intent, kind="resume"),
        slot_keeper.Entry(issue=ref(1502), intent_path=unmet_intent, kind="new", labels=("unmet-acceptance",)),
    ]
    queue_file = tmp_path / "queue.json"
    slot_keeper.write_queue(queue_file, entries)
    loaded = slot_keeper.read_queue(queue_file)
    assert [entry.issue for entry in slot_keeper.ordered(loaded)] == [
        ref(1502),
        ref(1501),
        ref(1500),
    ]
    result, _ = slot_keeper.run_pass(harness.environment, loaded)
    assert result.launched == [ref(1502)]
