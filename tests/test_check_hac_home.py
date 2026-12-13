import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT_DIR = ROOT / ".agents" / "scripts"
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import check_hac_home  # noqa: E402
import stamp  # noqa: E402


def _ledger_row(cf_id: str, **extra: object) -> str:
    row: dict[str, object] = {
        "id": cf_id,
        "created_at": "2026-12-14T00:00:00Z",
        "session_date": "2026-12-14",
        "category": "brief",
        "failure": "f",
        "my_part": "m",
        "cost": "c",
        "rule": "r",
        "refs": [],
    }
    row.update(extra)
    return json.dumps(row)


def test_real_workspace_passes_hac_home_check() -> None:
    assert check_hac_home.tree_problems(ROOT) == []
    assert check_hac_home.main([str(ROOT)]) == 0


def test_new_ledger_rule_without_hac_home_fails_and_with_hac_home_passes() -> None:
    legacy = _ledger_row("CF-0219")
    missing = _ledger_row("CF-0220")
    problems = check_hac_home.ledger_hac_home_problems([legacy, missing])
    assert len(problems) == 1
    assert "CF-0220 names no HAC home" in problems[0]

    placeholder = _ledger_row("CF-0220", hac_home="TBD")
    assert check_hac_home.ledger_hac_home_problems([placeholder])

    with_field = _ledger_row("CF-0220", hac_home="apps/sandbox-executor/src/sandbox_executor/launcher/")
    with_rule = _ledger_row("CF-0221", rule="Do X. HAC home: holon intent-check")
    assert check_hac_home.ledger_hac_home_problems([legacy, with_field, with_rule]) == []


def test_new_harness_bean_without_hac_home_fails_and_target_bean_passes(tmp_path: Path) -> None:
    bean_path = tmp_path / "holon-agentic-coder-ref-metadata-0948--harness-new-check.md"
    missing_text = (
        "---\n# holon-agentic-coder-ref-metadata-0948\n"
        'title: "Harness check missing home"\nstatus: todo\ntags:\n  - harness\n'
        "created_at: 2026-12-14T00:00:00Z\nupdated_at: 2026-12-14T00:00:00Z\n---\n\n## Notes\n\n- gap\n"
    )
    problems = check_hac_home.bean_hac_home_problems(bean_path, missing_text)
    assert len(problems) == 1
    assert "0948--harness-new-check.md" in problems[0]

    with_home = missing_text + "\nHAC home: apps/sandbox-executor/src/sandbox_executor/launcher/\n"
    assert check_hac_home.bean_hac_home_problems(bean_path, with_home) == []

    target_path = tmp_path / "holon-agentic-coder-ref-metadata-0948--hac-engine-fix.md"
    target_text = (
        "---\n# holon-agentic-coder-ref-metadata-0948\n"
        'title: "HAC: fix review loop"\nstatus: todo\n'
        "created_at: 2026-12-14T00:00:00Z\nupdated_at: 2026-12-14T00:00:00Z\n---\n\n## Notes\n\n- engine fix\n"
    )
    assert check_hac_home.bean_hac_home_problems(target_path, target_text) == []


def test_new_audit_report_harness_finding_requires_hac_home(tmp_path: Path) -> None:
    report = tmp_path / "ecosystem-audit-report-2026-12-14T00-00-00Z.md"
    bad_text = (
        "# Ecosystem Audit Report\n\n## Findings Ranked by Value\n\n"
        "1. **Harness slot_keeper misses check.**\n   Needs fix.\n"
    )
    problems = check_hac_home.audit_report_hac_home_problems(report, bad_text)
    assert len(problems) == 1
    assert "harness audit finding names no HAC home" in problems[0]

    good_text = (
        "# Ecosystem Audit Report\n\n## Findings Ranked by Value\n\n"
        "1. **Harness slot_keeper misses check.**\n   HAC home: launcher/admission.\n"
    )
    assert check_hac_home.audit_report_hac_home_problems(report, good_text) == []


def test_stamp_ledger_append_accepts_hac_home(tmp_path: Path) -> None:
    ledger = tmp_path / "ledger.jsonl"
    ledger.write_text("")
    fields = {"failure": "f", "my_part": "m", "cost": "c", "rule": "r"}
    row = stamp.append_ledger_row("brief", fields, [], ledger=ledger, hac_home="launcher/admission")
    assert row["hac_home"] == "launcher/admission"
    with pytest.raises(SystemExit, match="empty --hac-home"):
        stamp.append_ledger_row("brief", fields, [], ledger=ledger, hac_home="   ")
