from flow_resume_hint import is_halted_needs_recut, stop_hint_lines


def _hint(checkpoint: dict, exists: bool = True) -> tuple[str, str]:
    return stop_hint_lines(checkpoint, "i.json", "/w", "claude-agent", "opus", "/w/chk.json", exists)


def test_halted_needs_recut_stage_result_prints_recut_hint() -> None:
    checkpoint = {"context": {"stage_results": {"execute": {"status": "halted-needs-recut"}}}}
    title, command = _hint(checkpoint)
    assert "Never re-cut" in title
    assert "amend" in title
    assert "--checkpoint /w/chk.json --amend-intent" in command


def test_top_level_halted_needs_recut_status_is_detected() -> None:
    assert is_halted_needs_recut({"status": "halted-needs-recut"})


def test_other_status_keeps_resume_hint_with_checkpoint() -> None:
    title, command = _hint({"status": "failed", "context": {"stage_results": {"execute": {"status": "failed"}}}})
    assert "resume this flow manually" in title
    assert "--checkpoint /w/chk.json" in command


def test_missing_checkpoint_keeps_from_stage_hint() -> None:
    title, command = _hint({}, exists=False)
    assert "resume this flow manually" in title
    assert "--from-stage <stage>" in command
