import json
import subprocess
from pathlib import Path

import flow_holon_check
import pytest
import run_holon_flow

REF = "holon-agentic-coder#1443"
HELP_WITH_COVERAGE = "usage: holon launch-check [--issue REF] [--coverage RECORD]"
HOLON_MESSAGE = "  error: acceptance item is not covered or excluded with a reason: the wrapper delegates"
FULL_SUITE_MESSAGE = "  error: the coverage record carries no passing full-suite run"


def completed(code: int, stdout: str = "") -> subprocess.CompletedProcess[str]:
    return subprocess.CompletedProcess([], code, stdout=stdout, stderr="")


class FakeHolon:
    def __init__(
        self, check: subprocess.CompletedProcess[str], help_run: subprocess.CompletedProcess[str] | None = None
    ) -> None:
        self.check = check
        self.help_run = help_run or completed(0, HELP_WITH_COVERAGE)
        self.commands: list[list[str]] = []

    def __call__(self, command: list[str], **_: object) -> subprocess.CompletedProcess[str]:
        self.commands.append(command)
        return self.help_run if "--help" in command else self.check


def record_path(root: Path) -> Path:
    return flow_holon_check.coverage_path(REF, root, "slug")


LONG_ITEM = (
    "Every acceptance item longer than eighty characters is matched by its full text and never by a prefix of it"
)
OTHER_LONG_ITEM = "Every acceptance item longer than eighty characters is reported once with its own coverage entry"
BODY = f"## Acceptance\n\n- [ ] {LONG_ITEM}\n- [ ] {OTHER_LONG_ITEM}\n- [ ] short item\n"
PREFIX_CHARS = 80


def holon_item_key(text: str) -> str:
    return " ".join(text.replace("~~", "").strip().lstrip("-*").strip().lower().split())


@pytest.fixture(autouse=True)
def no_github(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(flow_holon_check, "issue_acceptance_markdown", lambda _: None)
    monkeypatch.setattr(flow_holon_check, "issue_comment_bodies", lambda _: [])


@pytest.fixture
def root(tmp_path: Path) -> Path:
    (tmp_path / "todo").mkdir()
    record_path(tmp_path).write_text(json.dumps({"excluded": {}}))
    return tmp_path


def check(
    root: Path, fake: FakeHolon, environ: dict[str, str] | None = None, which: str | None = "/bin/holon"
) -> flow_holon_check.HolonCheck:
    return flow_holon_check.holon_launch_check(
        Path("intent.json"),
        Path("target"),
        REF,
        "slug",
        "claude-agent",
        "m",
        root=root,
        environ=environ or {},
        which=lambda _: which,
        runner=fake,
    )


def test_the_check_is_delegated_to_holon_launch_check_with_the_qualified_issue_and_record(root: Path) -> None:
    fake = FakeHolon(completed(0, "launch-check intent.json: ok"))
    result = check(root, fake)
    assert result == flow_holon_check.HolonCheck(True)
    command = fake.commands[-1]
    assert command[:2] == ["holon", "launch-check"]
    assert command[command.index("--issue") + 1] == f"Holon-Agentic-Coder/{REF}"
    assert command[command.index("--coverage") + 1] == str(record_path(root))
    assert command[-1] == "intent.json"


def test_a_holon_refusal_is_returned_with_holons_message(root: Path) -> None:
    result = check(root, FakeHolon(completed(1, f"launch-check intent.json: blocked\n{HOLON_MESSAGE}\n")))
    assert result.ran
    assert result.refusal is not None and HOLON_MESSAGE in result.refusal


def test_the_full_suite_verdict_blocks_only_when_opted_in(root: Path) -> None:
    fake = FakeHolon(completed(1, f"launch-check intent.json: blocked\n{FULL_SUITE_MESSAGE}\n"))
    assert check(root, fake) == flow_holon_check.HolonCheck(True)
    opted_in = check(root, fake, {flow_holon_check.FULL_SUITE_OPT_IN_ENV: "1"})
    assert opted_in.refusal is not None and FULL_SUITE_MESSAGE in opted_in.refusal


def test_a_red_base_verdict_from_launch_check_never_blocks_a_launch(root: Path) -> None:
    gate_error = "  error: gate base_ci blocked: base main abc1234 is failed: unit"
    only_base = FakeHolon(completed(1, f"launch-check intent.json: blocked\n{gate_error}\n"))
    assert check(root, only_base) == flow_holon_check.HolonCheck(True)
    with_coverage = FakeHolon(completed(1, f"{gate_error}\n{HOLON_MESSAGE}\n"))
    result = check(root, with_coverage)
    assert result.refusal == HOLON_MESSAGE


@pytest.mark.parametrize(
    ("which", "fake", "reason"),
    [
        (None, FakeHolon(completed(0)), "not on PATH"),
        ("/bin/holon", FakeHolon(completed(0), completed(0, "usage: holon launch-check [--json]")), "no launch-check"),
        ("/bin/holon", FakeHolon(completed(0), completed(2)), "no launch-check"),
        ("/bin/holon", FakeHolon(completed(2)), "exited 2"),
    ],
)
def test_the_check_reports_unavailable_when_holon_lacks_the_command(
    root: Path, which: str | None, fake: FakeHolon, reason: str
) -> None:
    result = check(root, fake, which=which)
    assert not result.ran
    assert result.refusal is None
    assert reason in result.reason


def test_the_check_reports_unavailable_without_a_coverage_record(tmp_path: Path) -> None:
    result = check(tmp_path, FakeHolon(completed(0)))
    assert not result.ran
    assert "no coverage record" in result.reason


@pytest.fixture
def intent_file(tmp_path: Path) -> Path:
    path = tmp_path / "intent.json"
    path.write_text(json.dumps({"slug": "s", "goal": "g", "acceptance_criteria": ["x"]}))
    return path


def test_run_flow_stops_the_launch_with_holons_message(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        run_holon_flow,
        "holon_launch_check",
        lambda *a, **k: flow_holon_check.HolonCheck(True, refusal=HOLON_MESSAGE),
    )
    monkeypatch.setattr(
        run_holon_flow, "coverage_refusal", lambda *a: pytest.fail("the wrapper check must not run when holon ran")
    )
    code = run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF)
    output = "".join(capsys.readouterr())
    assert code == 2
    assert HOLON_MESSAGE in output
    assert "delegated to 'holon launch-check --issue'" in output


def test_run_flow_falls_back_to_the_wrapper_check_when_holon_is_unavailable(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        run_holon_flow,
        "holon_launch_check",
        lambda *a, **k: flow_holon_check.HolonCheck(False, reason="this holon has no launch-check --issue/--coverage"),
    )
    monkeypatch.setattr(run_holon_flow, "coverage_refusal", lambda intent, issue: "wrapper refusal")
    code = run_holon_flow.run_flow(intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF)
    output = "".join(capsys.readouterr())
    assert code == 2
    assert "wrapper refusal" in output
    assert "holon check unavailable" in output


def test_run_flow_does_not_call_holon_on_a_resume(
    intent_file: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        run_holon_flow, "holon_launch_check", lambda *a, **k: pytest.fail("a resume skips the issue check")
    )
    monkeypatch.setattr(
        run_holon_flow, "resolve_flow_worktree", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("past gate"))
    )
    with pytest.raises(RuntimeError, match="past gate"):
        run_holon_flow.run_flow(
            intent_file, tmp_path, "claude-agent", "m", dry_run=True, issue=REF, from_stage="review"
        )


class RecordingHolon(FakeHolon):
    def __init__(self) -> None:
        super().__init__(completed(0, "ok"))
        self.seen: list[tuple[Path, dict[str, object]]] = []

    def __call__(self, command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        if "--coverage" in command:
            path = Path(command[command.index("--coverage") + 1])
            self.seen.append((path, json.loads(path.read_text())))
        return super().__call__(command, **kwargs)


def with_issue(monkeypatch: pytest.MonkeyPatch, body: str) -> None:
    monkeypatch.setattr(flow_holon_check, "issue_acceptance_markdown", lambda _: body)


def test_a_prefix_key_over_eighty_characters_is_expanded_so_holons_matching_passes(
    root: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    with_issue(monkeypatch, BODY)
    original = {LONG_ITEM[:PREFIX_CHARS]: "intent item", "excluded": {OTHER_LONG_ITEM[:PREFIX_CHARS]: {"reason": "x"}}}
    record_path(root).write_text(json.dumps(original))
    fake = RecordingHolon()
    result = check(root, fake)
    sent_path, sent = fake.seen[0]
    excluded = sent["excluded"]
    assert isinstance(excluded, dict)
    excluded_keys = {holon_item_key(key) for key in excluded}
    assert sent_path != record_path(root)
    assert holon_item_key(LONG_ITEM) in {holon_item_key(key) for key in sent}
    assert holon_item_key(OTHER_LONG_ITEM) in excluded_keys
    assert LONG_ITEM[:PREFIX_CHARS] in sent
    assert result.expanded_keys == 2
    assert "expanded 2 prefix coverage key(s)" in capsys.readouterr().err


def test_the_original_record_is_left_untouched(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with_issue(monkeypatch, BODY)
    text = json.dumps({LONG_ITEM[:PREFIX_CHARS]: "intent item"})
    record_path(root).write_text(text)
    check(root, RecordingHolon())
    assert record_path(root).read_text() == text


def test_an_ambiguous_prefix_is_not_expanded(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with_issue(monkeypatch, BODY)
    shared = "Every acceptance item longer than eighty characters is"
    record_path(root).write_text(json.dumps({shared: "intent item"}))
    fake = RecordingHolon()
    result = check(root, fake)
    assert fake.seen[0][0] == record_path(root)
    assert result.expanded_keys == 0


def test_a_full_text_key_is_left_alone(root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    with_issue(monkeypatch, BODY)
    record_path(root).write_text(json.dumps({LONG_ITEM: "intent item"}))
    fake = RecordingHolon()
    assert check(root, fake).expanded_keys == 0
    assert fake.seen[0][0] == record_path(root)
