from __future__ import annotations

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import flow_recovery
import gh_card_intent
import gh_cross_host_checkpoint
import pytest


def _sample_project_card(
    number: int = 412,
    *,
    status: str = "Ready",
    priority: str = "P1",
    ev: float = 40.0,
    host: str = "",
    lease_until: str = "",
    scope: list[str] | None = None,
    blocked_by: str = "",
    parent: str = "",
    sub_issues: str = "",
) -> dict[str, Any]:
    paths = ["src/pkg/alpha.py", "tests/test_alpha.py"] if scope is None else scope
    scope_lines = "\n".join(f"- `{p}`" for p in paths)
    meta_lines = []
    if blocked_by:
        meta_lines.append(f"Blocked by: {blocked_by}")
    if parent:
        meta_lines.append(f"Parent: {parent}")
    if sub_issues:
        meta_lines.append(f"Sub-Issues: {sub_issues}")
    meta_block = ("\n".join(meta_lines) + "\n\n") if meta_lines else ""
    body = (
        f"{meta_block}"
        f"## Scope\n\n{scope_lines}\n\n"
        "## Acceptance\n\n"
        "- [ ] Update alpha helper cleanly\n"
        "- [ ] Verify uv run pytest passes\n"
    )
    return {
        "id": f"PVTI_{number}",
        "number": number,
        "repo": "Holon-Agentic-Coder/holon-agentic-coder",
        "title": f"Fix alpha flow #{number}",
        "url": f"https://github.com/Holon-Agentic-Coder/holon-agentic-coder/issues/{number}",
        "body": body,
        "fieldValues": {
            "nodes": [
                {"field": {"name": "Status"}, "name": status},
                {"field": {"name": "Priority"}, "name": priority},
                {"field": {"name": "Predicted EV"}, "number": ev},
                {"field": {"name": "Host"}, "text": host},
                {"field": {"name": "Lease Until"}, "text": lease_until},
            ]
        },
    }


def test_compile_issue_intent_parses_project_card_and_validates_static_rules(tmp_path: Path) -> None:
    card = gh_card_intent.parse_card(_sample_project_card(412, parent="#400", sub_issues="#413, #414"))
    assert card.issue_number == 412
    assert card.status == "Ready"
    assert card.priority == "P1"
    assert card.predicted_ev == 40.0
    assert card.parent_issue == 400
    assert card.sub_issues == (413, 414)
    assert card.scope == ("src/pkg/alpha.py", "tests/test_alpha.py")

    intent = gh_card_intent.compile_issue_intent(card)
    assert len(intent["slug"]) <= 32
    assert intent["scope"] == ["src/pkg/alpha.py", "tests/test_alpha.py"]
    assert intent["acceptance_criteria"] == ["Update alpha helper cleanly", "Verify uv run pytest passes"]
    assert intent["parent_issue"] == 400
    assert intent["sub_issues"] == [413, 414]
    assert intent["predicted_ev"] == 40.0
    assert any("self-explaining" in c.lower() for c in intent["constraints"])

    bad_harness_ref = _sample_project_card(415, scope=[".beans/0001.md"])
    with pytest.raises(gh_card_intent.CardCompilationError, match="harness-reference"):
        gh_card_intent.compile_issue_intent(bad_harness_ref)

    missing_scope = _sample_project_card(416, scope=[])
    with pytest.raises(gh_card_intent.CardCompilationError, match="scope"):
        gh_card_intent.compile_issue_intent(missing_scope)

    cli_in = tmp_path / "card.json"
    cli_out = tmp_path / "intent.json"
    cli_in.write_text(json.dumps(_sample_project_card(412)), encoding="utf-8")
    assert gh_card_intent.main(["compile", "--input", str(cli_in), "--out", str(cli_out)]) == 0
    assert json.loads(cli_out.read_text(encoding="utf-8"))["issue_number"] == 412


def test_select_claimable_cards_enforces_leases_expiry_hierarchy_and_disjoint_scopes() -> None:
    now = datetime(2026, 12, 13, 22, 0, 0, tzinfo=UTC)
    cards = [
        _sample_project_card(
            10, status="In progress", host="m5-max.local", lease_until="2026-12-13T22:30:00Z", scope=["src/active.py"]
        ),
        _sample_project_card(11, status="In review", scope=["src/review.py"]),
        _sample_project_card(12, status="Ready", priority="P0", ev=90.0, scope=["src/active.py"]),
        _sample_project_card(13, status="Ready", priority="P0", ev=80.0, scope=["src/pr_held.py"]),
        _sample_project_card(
            14,
            status="In progress",
            priority="P1",
            ev=60.0,
            host="m5-max.local",
            lease_until="2026-12-13T21:30:00Z",
            scope=["src/expired.py"],
        ),
        _sample_project_card(15, status="Ready", priority="P0", ev=95.0, scope=["src/blocked.py"], blocked_by="#10"),
        _sample_project_card(16, status="Ready", priority="P0", ev=99.0, scope=["src/parent.py"], sub_issues="#17"),
        _sample_project_card(17, status="Ready", priority="P2", ev=25.0, scope=["src/sub.py"], parent="#16"),
        _sample_project_card(18, status="Ready", priority="P1", ev=30.0, scope=["src/expired.py"]),
    ]
    picked = gh_card_intent.select_claimable_cards(
        cards,
        host="m1-max.local",
        now=now,
        open_pr_files={777: ["src/pr_held.py"]},
        max_cards=4,
    )
    assert [c.issue_number for c in picked] == [14, 17]

    claim = gh_card_intent.build_claim_payload(picked[0], "m1-max.local", now, lease_seconds=1800)
    assert claim == {
        "issue_number": 14,
        "item_id": "PVTI_14",
        "status": "In progress",
        "host": "m1-max.local",
        "lease_until": "2026-12-13T22:30:00Z",
    }
    released = gh_card_intent.build_release_payload(picked[0], halt_reason="stage4-stall")
    assert released["status"] == "Ready"
    assert released["host"] == ""
    assert released["lease_until"] == ""
    assert released["halt_reason"] == "stage4-stall"


def test_cross_host_checkpoint_roundtrip_comment_selection_and_resume_reconstruction(tmp_path: Path) -> None:
    local_cp = {
        "schema_version": 1,
        "intent_slug": "hac-distributed-resume",
        "current_stage": "execute",
        "completed_stages": ["intent", "plan"],
        "base_sha": "111111111111",
        "halt_reason": "host rebooted",
        "updated_at": "2026-12-13T21:55:00Z",
        "context": {
            "intent_branch": "I-200-hac-distributed-resume",
            "plan_branch": "P-200-hac-distributed-resume",
            "exec_branch": "E-200-hac-distributed-resume",
            "head_sha": "222222222222",
        },
    }
    remote_cp = gh_cross_host_checkpoint.from_local_checkpoint(
        local_cp,
        host="m5-max.local",
        lease_until="2026-12-13T22:25:00Z",
        repo="Holon-Agentic-Coder/holon-agentic-coder",
        issue_number=200,
        pr_number=810,
    )
    comment_body = gh_cross_host_checkpoint.format_checkpoint_comment(remote_cp)
    assert comment_body.startswith("<!-- HOLON_CHECKPOINT ")

    older_cp = gh_cross_host_checkpoint.from_local_checkpoint(
        {**local_cp, "current_stage": "plan", "completed_stages": ["intent"], "updated_at": "2026-12-13T21:00:00Z"},
        host="m5-max.local",
    )
    older_comment = gh_cross_host_checkpoint.format_checkpoint_comment(older_cp)

    calls: list[list[str]] = []

    def fake_gh(cmd: list[str], **_kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        if cmd[:2] == ["gh", "pr"] and cmd[2] == "comment":
            return subprocess.CompletedProcess(
                cmd, 0, stdout="https://github.com/org/repo/pull/810#issuecomment-1\n", stderr=""
            )
        return subprocess.CompletedProcess(
            cmd,
            0,
            stdout=json.dumps(
                {"body": "PR description", "comments": [{"body": older_comment}, {"body": comment_body}]}
            ),
            stderr="",
        )

    gh_cross_host_checkpoint.publish_checkpoint_comment(
        "Holon-Agentic-Coder/holon-agentic-coder", 810, remote_cp, runner=fake_gh
    )
    fetched = gh_cross_host_checkpoint.fetch_latest_checkpoint(
        "Holon-Agentic-Coder/holon-agentic-coder", 810, runner=fake_gh
    )
    assert fetched is not None
    assert fetched.current_stage == "execute"
    assert fetched.exec_branch == "E-200-hac-distributed-resume"
    assert fetched.host == "m5-max.local"

    m1_worktree = tmp_path / "apps" / "holon-agentic-coder" / "flow-hac-distributed-resume"
    written = gh_cross_host_checkpoint.write_reconstructed_checkpoint(
        fetched,
        m1_worktree,
        intent_data={"slug": "hac-distributed-resume", "scope": ["src/a.py"]},
        agent="pi-agent",
        model="local-qwen",
    )
    assert written == m1_worktree / ".holon" / "flow" / "checkpoint-hac-distributed-resume.json"
    reconstructed = json.loads(written.read_text(encoding="utf-8"))
    assert flow_recovery._is_resumable_checkpoint_data(reconstructed) is True
    assert reconstructed["resumed_from_host"] == "m5-max.local"
    assert reconstructed["context"]["plan_branch"] == "P-200-hac-distributed-resume"
    assert reconstructed["context"]["exec_branch"] == "E-200-hac-distributed-resume"

    cmd = gh_cross_host_checkpoint.resume_command(
        fetched, tmp_path / "intent.json", m1_worktree, agent="pi-agent", model="local-qwen"
    )
    assert "--from-stage" in cmd and cmd[cmd.index("--from-stage") + 1] == "execute"
