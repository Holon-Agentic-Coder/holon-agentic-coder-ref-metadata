from __future__ import annotations

import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ecosystem_audit_aspects  # noqa: E402
import measure_agent_loop_knowledge  # noqa: E402
import measure_agent_loop_ledger  # noqa: E402
import measure_codebase  # noqa: E402


def _write_files(root: Path, files: dict[str, str]) -> None:
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def test_detect_import_cycles_catches_init_reexports_and_submodule_init_traversal(tmp_path: Path) -> None:
    submodule_init_repo = tmp_path / "submodule_init_cycle"
    _write_files(
        submodule_init_repo,
        {
            "src/pkg/__init__.py": "from .actual import compute\n",
            "src/pkg/actual.py": "from .predicted import predict\n",
            "src/pkg/predicted.py": "from flat_predicted import helper\n",
            "src/pkg/ev.py": "def compute_ev() -> int:\n    return 1\n",
            "src/flat_predicted.py": "from pkg.ev import compute_ev\n",
        },
    )
    submodule_arch = measure_codebase.measure_codebase(submodule_init_repo)["architecture"]
    assert submodule_arch["import_cycle_count"] == 1
    assert submodule_arch["import_cycles"] == [["flat_predicted", "pkg", "pkg.actual", "pkg.predicted"]]

    reexport_repo = tmp_path / "from_pkg_reexport_cycle"
    _write_files(
        reexport_repo,
        {
            "src/reexport/__init__.py": "from .impl import helper\n",
            "src/reexport/impl.py": "from consumer import run\n",
            "src/consumer.py": "from reexport import helper\n",
        },
    )
    reexport_arch = measure_codebase.measure_codebase(reexport_repo)["architecture"]
    assert reexport_arch["import_cycle_count"] == 1
    assert reexport_arch["import_cycles"] == [["consumer", "reexport", "reexport.impl"]]

    acyclic_repo = tmp_path / "acyclic_pkg"
    _write_files(
        acyclic_repo,
        {
            "src/pkg/__init__.py": "from .a import run\n",
            "src/pkg/a.py": "from . import b\n",
            "src/pkg/b.py": "def leaf() -> int:\n    return 1\n",
        },
    )
    acyclic_arch = measure_codebase.measure_codebase(acyclic_repo)["architecture"]
    assert acyclic_arch["import_cycle_count"] == 0


def test_chronological_violations_separates_history_promotions_and_precisions(tmp_path: Path) -> None:
    rows = [
        {"execution_id": "E-HIST-1", "action_id": "ACT-1", "created_at": "2026-11-20T05:00:09.100000+00:00"},
        {
            "entry_type": "summary",
            "execution_id": "E-HIST-1",
            "plan_branch": "I-100-hist/P-1/_",
            "created_at": "2026-11-20T04:40:00.000000+00:00",
        },
        {
            "execution_id": "REV-HIST-1",
            "target": "I-101-hist/P-1/E-1/_",
            "created_at": "2026-11-24T08:05:47.692887+00:00",
        },
        {
            "entry_type": "summary",
            "execution_id": "REV-HIST-1",
            "execution_branch": "I-101-hist/P-1/E-1/_",
            "created_at": "2026-11-24T08:05:47.692Z",
        },
        {"execution_id": "E-CUR-1", "action_id": "ACT-2", "created_at": "2026-12-13T10:00:00Z"},
        {
            "entry_type": "summary",
            "execution_id": "E-CUR-2",
            "plan_branch": "I-202-other/P-1/_",
            "created_at": "2026-12-13T11:00:00Z",
        },
        {
            "entry_type": "summary",
            "execution_id": "E-CUR-1",
            "plan_branch": "I-201-first/P-1/_",
            "created_at": "2026-12-13T10:05:00Z",
        },
        {
            "execution_id": "REV-CUR-1",
            "target": "I-203-prec/P-1/E-1/_",
            "created_at": "2026-12-13T12:00:00.692887+00:00",
        },
        {
            "entry_type": "summary",
            "execution_id": "REV-CUR-1",
            "execution_branch": "I-203-prec/P-1/E-1/_",
            "created_at": "2026-12-13T12:00:00.692Z",
        },
    ]

    assert measure_agent_loop_ledger.count_raw_chronological_violations(rows) == 4
    since = datetime(2026, 12, 13, 0, 0, 0, tzinfo=UTC)
    assert measure_agent_loop_ledger.count_chronological_violations(rows, since=since) == 0

    with_same_intent_violation = [
        *rows,
        {"intent_id": "I-204-bad", "action_id": "ACT-3", "created_at": "2026-12-13T12:10:00Z"},
        {"intent_id": "I-204-bad", "action_id": "ACT-4", "created_at": "2026-12-13T12:05:00Z"},
    ]
    assert measure_agent_loop_ledger.count_raw_chronological_violations(with_same_intent_violation) == 5
    assert measure_agent_loop_ledger.count_chronological_violations(with_same_intent_violation, since=since) == 1

    repo = tmp_path / "repo"
    _write_files(
        repo,
        {
            "holon-knowledge/ledger/intents.jsonl": "",
            "holon-knowledge/ledger/plans.jsonl": "",
            "holon-knowledge/ledger/executions.jsonl": "".join(json.dumps(r) + "\n" for r in rows),
        },
    )
    kn = measure_agent_loop_knowledge.inspect_holon_knowledge(repo, window_since=since)
    assert kn["chronological_violations"] == 0
    assert kn["chronological_violations_historical"] == 4

    summary_rows = ecosystem_audit_aspects.build_aspect_summary(
        {
            "codebase": {
                "src": {
                    "files": 1,
                    "loc": 10,
                    "files_over_200": 0,
                    "files_over_350": 0,
                    "shallow_wrappers": 0,
                    "max_cc": 1,
                    "max_nesting": 1,
                    "noqa_comments": 0,
                    "return_typed_pct": 100.0,
                    "direct_env_reads": 0,
                    "sys_exit_calls": 0,
                    "docstrings_total": 0,
                    "why_comments": 0,
                    "other_prose_comments": 0,
                    "bare_except": 0,
                    "broad_except": 0,
                    "silent_except_pass": 0,
                },
                "tests": {"files": 0, "loc": 0, "test_functions": 0, "unittest_imports": 0, "files_over_900": 0},
                "architecture": {"import_cycle_count": 0, "hub_modules": [], "unimported_module_count": 0},
                "budgets": {"present": False, "status": "NOT_MEASURED"},
                "tooling": {
                    "static_typecheckers_configured": ["ty"],
                    "unpinned_github_actions_count": 0,
                    "unpinned_docker_from_count": 0,
                },
            },
            "agent_loop": {
                "knowledge": kn,
                "git_history": {
                    "guardrail_touch_count": 0,
                    "skip_review_commit_mentions": 0,
                    "revert_commits": 0,
                    "commits_analyzed": 1,
                    "revert_rate_pct": 0.0,
                    "hot_files": [],
                },
            },
        }
    )
    assert "chrono_bad=0, chrono_hist=4" in summary_rows[9]["signals"]
