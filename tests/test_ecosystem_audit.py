from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import tokenize
from pathlib import Path

import ast_metrics
import ecosystem_audit
import measure_agent_loop
import measure_codebase
import pytest
import worktree

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit"
SCRIPTS_DIR = SKILL_DIR / "scripts"


def _git(cwd: Path, *args: str) -> str:
    res = subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
        cwd=str(cwd),
        capture_output=True,
        text=True,
        check=True,
    )
    return res.stdout.strip()


def _init_repo(repo_dir: Path, files: dict[str, str], message: str = "init") -> str:
    repo_dir.mkdir(parents=True, exist_ok=True)
    _git(repo_dir, "init", "-b", "main")
    for rel, content in files.items():
        path = repo_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-m", message)
    return _git(repo_dir, "rev-parse", "HEAD")


def _commit_files(repo_dir: Path, files: dict[str, str], message: str) -> str:
    for rel, content in files.items():
        path = repo_dir / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    _git(repo_dir, "add", ".")
    _git(repo_dir, "commit", "-m", message)
    return _git(repo_dir, "rev-parse", "HEAD")


def test_discover_repos_handles_bare_worktree_and_standard_layouts(tmp_path: Path) -> None:
    apps = tmp_path / "apps"

    seed_alpha = tmp_path / "seed_alpha"
    _init_repo(seed_alpha, {"src/alpha.py": "def fn() -> int:\n    return 1\n"})
    bare_alpha = apps / "alpha" / ".git"
    bare_alpha.parent.mkdir(parents=True)
    subprocess.run(["git", "clone", "--bare", str(seed_alpha), str(bare_alpha)], check=True, capture_output=True)
    subprocess.run(
        ["git", "--git-dir", str(bare_alpha), "worktree", "add", str(apps / "alpha" / "main"), "main"],
        check=True,
        capture_output=True,
    )

    beta_main = apps / "beta" / "main"
    _init_repo(beta_main, {"src/beta.py": "def fn() -> int:\n    return 2\n"})

    (apps / "not_a_repo").mkdir()

    discovered = worktree.discover_repos(tmp_path)
    assert [p.name for p in discovered] == ["alpha", "beta"]

    alpha_target = worktree.build_repo_target(apps / "alpha")
    beta_target = worktree.build_repo_target(apps / "beta")
    assert alpha_target.name == "alpha"
    assert beta_target.name == "beta"
    assert alpha_target.git_dir == bare_alpha.resolve()
    assert beta_target.git_dir == (beta_main / ".git").resolve()


def test_temporary_worktree_does_not_touch_main_worktree_and_cleans_up(tmp_path: Path) -> None:
    repo = tmp_path / "custom_project" / "main"
    _init_repo(repo, {"pkg/core.py": "def ok() -> int:\n    return 42\n"})
    dirty_marker = repo / "UNTRACKED_SENTINEL.txt"
    dirty_marker.write_text("keep-me\n", encoding="utf-8")

    target = worktree.build_repo_target(repo.parent, requested_ref="HEAD")
    seen_paths: list[Path] = []
    with worktree.temporary_worktree(target.git_dir, target.commit_sha) as wt:
        seen_paths.append(wt)
        assert wt != repo
        assert (wt / "pkg" / "core.py").is_file()
        assert not (wt / "UNTRACKED_SENTINEL.txt").exists()

    assert len(seen_paths) == 1
    assert not seen_paths[0].exists()
    assert dirty_marker.read_text(encoding="utf-8") == "keep-me\n"

    with (
        pytest.raises(RuntimeError, match="boom"),
        worktree.temporary_worktree(target.git_dir, target.commit_sha) as wt2,
    ):
        created_path = wt2
        assert created_path.is_dir()
        raise RuntimeError("boom")

    assert not created_path.exists()
    worktrees_out = _git(repo, "worktree", "list")
    assert str(seen_paths[0]) not in worktrees_out
    assert str(created_path) not in worktrees_out


def test_ast_metrics_complexity_cycles_wrappers_typing_and_comments(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    sample_a = "\n".join(
        [
            '"""module doc."""',
            "import os",
            "import sys",
            "import pkg.b",
            "",
            "def complex_fn(x: int, y: int) -> int:",
            "    if x > 0 and y > 0:",
            "        for i in range(x):",
            "            if i % 2 == 0 or i == 3:",
            "                return i",
            "    return int(os.environ.get('X', '0'))",
            "",
            "def shallow_wrap(val):",
            "    return complex_fn(val, 1)",
            "",
            "def noisy():  # noqa: E501",
            "    # normal explanatory comment",
            "    # why: legitimate rationale",
            "    try:",
            "        sys.exit(1)",
            "    except Exception:",
            "        pass",
        ]
    )
    sample_b = "import pkg.a\n\ndef helper() -> int:\n    return 1\n"
    sample_test = "import unittest\n\ndef test_something() -> None:\n    assert True\n"
    _init_repo(
        repo,
        {
            "src/pkg/__init__.py": "",
            "src/pkg/a.py": sample_a + "\n",
            "src/pkg/b.py": sample_b,
            "tests/test_pkg.py": sample_test,
        },
    )

    metrics = measure_codebase.measure_codebase(repo)
    src = metrics["src"]
    tests = metrics["tests"]
    arch = metrics["architecture"]

    assert src["files"] == 3
    assert src["functions"] == 4
    assert src["return_typed"] == 2
    assert src["return_typed_pct"] == 50.0
    assert src["max_cc"] == 6
    assert src["shallow_wrappers"] == 1
    assert src["shallow_wrapper_list"] == [{"path": "src/pkg/a.py", "name": "shallow_wrap", "line": 13}]
    assert src["broad_except"] == 1
    assert src["silent_except_pass"] == 1
    assert src["sys_exit_calls"] == 1
    assert src["direct_env_reads"] == 1
    assert src["docstrings_total"] == 1
    assert src["why_comments"] == 1
    assert src["other_prose_comments"] == 1
    assert src["noqa_comments"] == 1

    assert arch["import_cycle_count"] == 1
    assert arch["import_cycles"] == [["pkg.a", "pkg.b"]]
    assert tests["files"] == 1
    assert tests["test_functions"] == 1
    assert tests["unittest_imports"] == 1


def test_module_budgets_compliance_and_missing_budget_not_measured(tmp_path: Path) -> None:
    plain_repo = tmp_path / "plain"
    _init_repo(plain_repo, {"src/app.py": "def ok() -> int:\n    return 1\n"})
    plain_metrics = measure_codebase.measure_codebase(plain_repo)
    assert plain_metrics["budgets"]["present"] is False
    assert plain_metrics["budgets"]["status"] == "NOT_MEASURED"

    budget_repo = tmp_path / "budgeted"
    long_body = "\n".join(f"x_{i} = {i}" for i in range(12)) + "\n"
    short_body = "x = 1\n"
    _init_repo(
        budget_repo,
        {
            "holon-config/hygiene/module_budgets.json": json.dumps(
                {
                    "default_max_lines": 5,
                    "exclude": [],
                    "overrides": {
                        "src/missing_mod.py": 50,
                        "src/stale_mod.py": 20,
                    },
                }
            ),
            "src/over_mod.py": long_body,
            "src/stale_mod.py": short_body,
        },
    )
    budget_metrics = measure_codebase.measure_codebase(budget_repo)
    budgets = budget_metrics["budgets"]
    assert budgets["present"] is True
    assert budgets["over_budget_count"] == 1
    assert budgets["over_budget_files"][0]["path"] == "src/over_mod.py"
    assert budgets["orphaned_override_count"] == 1
    assert budgets["orphaned_overrides"] == ["src/missing_mod.py"]
    assert budgets["stale_override_count"] == 1
    assert budgets["stale_overrides"][0]["path"] == "src/stale_mod.py"


def test_agent_loop_ledger_calibration_git_oscillation_and_not_measured(tmp_path: Path) -> None:
    repo = tmp_path / "holon_target"
    exec_rows = [
        json.dumps(
            {
                "action_id": "ACT-1",
                "outcome": "success",
                "created_at": "2026-12-01T02:00:00Z",
            }
        ),
        json.dumps(
            {
                "action_id": "ACT-CAL-1",
                "action_origin": "calibration",
                "outcome": "success",
                "created_at": "2026-12-01T01:00:00Z",
                "actual_metrics": {
                    "duration_seconds": 120.0,
                    "tokens": None,
                    "insertions": 20,
                    "deletions": 5,
                },
                "calibration_deltas": {"ev_error": 4.5, "bug_ev_drag": 0.0},
                "touch_set_accuracy": {"precision": 0.8, "recall": 0.6},
            }
        ),
    ]
    files = {
        "src/core.py": "def run() -> int:\n    return 1\n",
        "holon-config/hygiene/module_budgets.json": json.dumps({"default_max_lines": 350, "overrides": {}}),
        "holon-knowledge/ledger/intents.jsonl": json.dumps({"id": "I-1", "created_at": "2026-12-01T00:00:00Z"}) + "\n",
        "holon-knowledge/ledger/plans.jsonl": json.dumps({"id": "P-1", "created_at": "2026-12-01T00:05:00Z"}) + "\n",
        "holon-knowledge/ledger/executions.jsonl": "\n".join(exec_rows) + "\n",
        "holon-knowledge/ledger/extra.jsonl": "{}\n",
        "holon-knowledge/ledger/pending/frag1.jsonl": json.dumps({"action_id": "ACT-2", "outcome": "failed"}) + "\n",
        "holon-knowledge/kb/note.md": "# Note\n",
        "holon-knowledge/wisdom/w.md": "# Wisdom\n",
    }
    _init_repo(repo, files, message="feat: initial")
    _commit_files(repo, {"src/core.py": "def run() -> int:\n    return 2\n"}, "feat: v2")
    _commit_files(repo, {"src/core.py": "def run() -> int:\n    return 3\n"}, 'Revert "feat: v2"')
    _commit_files(
        repo,
        {
            "src/core.py": "def run() -> int:\n    return 4\n",
            "holon-config/hygiene/module_budgets.json": json.dumps({"default_max_lines": 360, "overrides": {}}),
        },
        "chore: adjust budget",
    )

    sha = _git(repo, "rev-parse", "HEAD")
    res = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha, window=20)
    knowledge = res["knowledge"]
    gh = res["git_history"]

    assert knowledge["present"] is True
    assert knowledge["extra_ledger_stores"] == ["extra.jsonl"]
    assert knowledge["chronological_violations"] == 1
    assert knowledge["pending_fragment_files"] == 1
    assert knowledge["pending_fragment_rows"] == 1
    assert knowledge["kb_files"] == 1
    assert knowledge["wisdom_files"] == 1
    assert knowledge["calibration_rows"] == 1
    assert knowledge["ev_error_median"] == 4.5
    assert knowledge["touch_set_precision_mean"] == 0.8
    assert knowledge["duration_seconds_median"] == 120.0
    assert knowledge["tokens_median"] is None
    assert knowledge["tokens_measured_count"] == 0
    assert knowledge["tokens_total_count"] == 1
    assert knowledge["tool_call_failure_rate"] is None
    assert knowledge["tool_call_measured_count"] == 0
    assert res["not_measured"]["tool_call_failure_rate"] == (
        "NOT_MEASURED: per-turn tool telemetry not present in checked-in repo ledgers "
        "(0/0 execution summary rows carry tool_call_count)"
    )
    assert "tokens_per_verified_merge" in res["not_measured"]
    assert "held_out_pass_at_1" in res["not_measured"]

    assert gh["revert_commits"] == 1
    assert gh["guardrail_touch_count"] == 2
    assert any(h["path"] == "src/core.py" and h["touches"] == 4 for h in gh["hot_files"])


def test_agent_loop_computes_live_tool_call_failure_rate_when_recorded(tmp_path: Path) -> None:
    repo = tmp_path / "holon_with_tools"
    exec_rows = [
        json.dumps({"action_id": "ACT-1", "outcome": "success", "tool_call_count": 10, "tool_call_failure_count": 1}),
        json.dumps({"action_id": "ACT-2", "outcome": "failed", "tool_call_count": 30, "tool_call_failure_count": 3}),
        json.dumps({"action_id": "ACT-3", "outcome": "success"}),
    ]
    _init_repo(
        repo,
        {
            "src/core.py": "def run() -> int:\n    return 1\n",
            "holon-knowledge/ledger/executions.jsonl": "\n".join(exec_rows) + "\n",
        },
        message="feat: with tool telemetry",
    )
    sha = _git(repo, "rev-parse", "HEAD")
    res = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha, window=10)
    knowledge = res["knowledge"]

    assert knowledge["tool_call_count"] == 40
    assert knowledge["tool_call_failure_count"] == 4
    assert knowledge["tool_call_failure_rate"] == 0.1
    assert "tool_call_failure_rate" not in res["not_measured"]


def _summary_row(execution_id: str, **fields: object) -> str:
    return json.dumps({"entry_type": "summary", "execution_id": execution_id, **fields})


def test_pending_execution_summary_rows_give_the_tool_call_failure_rate_with_coverage(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "holon_with_summaries"
    pending_rows = [
        _summary_row("E-1", ledger_revision=1, tool_call_count=69, tool_call_failure_count=2),
        _summary_row("E-1", ledger_revision=2, tool_call_count=69, tool_call_failure_count=2),
        _summary_row("E-1", ledger_revision=3, status="integrated"),
        _summary_row("E-3", ledger_revision=1),
        _summary_row("REV-1", execution_branch="I-1/P-1/E-1/_", tool_call_count=500),
        json.dumps({"action_id": "ACT-9", "execution_id": "E-1", "outcome": "success"}),
    ]
    _init_repo(
        repo,
        {
            "src/core.py": "def run() -> int:\n    return 1\n",
            "holon-knowledge/ledger/executions.jsonl": "\n",
            "holon-knowledge/ledger/pending/executions/I-1.jsonl": "\n".join(pending_rows) + "\n",
            "holon-knowledge/ledger/pending/executions/I-2.jsonl": _summary_row(
                "E-2", ledger_revision=1, tool_call_count=38, tool_call_failure_count=0
            )
            + "\n",
        },
    )

    knowledge = measure_agent_loop.inspect_holon_knowledge(repo)
    assert knowledge["tool_call_count"] == 107
    assert knowledge["tool_call_failure_count"] == 2
    assert knowledge["tool_call_failure_rate"] == 0.0187
    assert knowledge["tool_call_measured_count"] == 2
    assert knowledge["tool_call_total_count"] == 3

    assert ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD"]) == 0
    markdown = capsys.readouterr().out
    assert "| Tool-call failure rate (measured/total executions) | 0.0187 (2/107 calls, 2/3 executions) |" in markdown
    assert "tool_fail_rate=0.0187 (2/107 calls, 2/3 executions)" in markdown
    assert "- `tool_call_failure_rate`" not in markdown


def test_summary_rows_without_tool_counts_stay_not_measured_with_their_coverage(tmp_path: Path) -> None:
    repo = tmp_path / "holon_unmeasured"
    _init_repo(
        repo,
        {
            "src/core.py": "def run() -> int:\n    return 1\n",
            "holon-knowledge/ledger/executions.jsonl": "\n",
            "holon-knowledge/ledger/pending/executions/I-1.jsonl": _summary_row("E-1", ledger_revision=1) + "\n",
        },
    )
    sha = _git(repo, "rev-parse", "HEAD")
    res = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha, window=5)

    assert res["knowledge"]["tool_call_count"] is None
    assert res["knowledge"]["tool_call_failure_rate"] is None
    assert res["not_measured"]["tool_call_failure_rate"].endswith("(0/1 execution summary rows carry tool_call_count)")


RATCHET_SCRIPT = "scripts/check_shallow_wrappers.py"
RATCHET_REPORT = {"total_functions": 400, "wrapper_count": 22, "wrapper_ratio": 0.055, "passed": False, "wrappers": []}
REPORTING_RATCHET = f"import json\nimport sys\n\nprint(json.dumps({RATCHET_REPORT!r}))\nsys.exit(1)\n"
CRASHING_RATCHET = "import sys\n\nprint('scan root missing', file=sys.stderr)\nsys.exit(2)\n"


def test_the_audit_reports_the_targets_own_shallow_wrapper_ratchet_from_its_throwaway_worktree(
    tmp_path: Path,
) -> None:
    shipping = tmp_path / "ships_ratchet"
    _init_repo(shipping, {"src/app.py": "def greet() -> str:\n    return 'hi'\n", RATCHET_SCRIPT: REPORTING_RATCHET})
    plain = tmp_path / "no_ratchet"
    _init_repo(plain, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"})
    crashing = tmp_path / "crashing_ratchet"
    _init_repo(crashing, {"src/app.py": "def greet() -> str:\n    return 'hi'\n", RATCHET_SCRIPT: CRASHING_RATCHET})
    out_dir = tmp_path / "reports"

    repo_args = [arg for repo in (shipping, plain, crashing) for arg in ("--repo", str(repo))]
    assert ecosystem_audit.main([*repo_args, "--ref", "HEAD", "--out-dir", str(out_dir)]) == 0

    [snapshot_path] = out_dir.glob("*.json")
    ratchets = {
        repo["name"]: repo["codebase"]["target_shallow_wrapper_ratchet"]
        for repo in json.loads(snapshot_path.read_text(encoding="utf-8"))["repos"]
    }
    assert ratchets["ships_ratchet"] == {
        "status": "MEASURED",
        "script": RATCHET_SCRIPT,
        "wrapper_count": 22,
        "total_functions": 400,
        "wrapper_ratio": 0.055,
        "ratchet_passed": False,
    }
    assert ratchets["no_ratchet"]["status"] == "NOT_MEASURED"
    assert ratchets["no_ratchet"]["wrapper_count"] is None
    assert ratchets["no_ratchet"]["reason"] == f"{RATCHET_SCRIPT} not present in repository"
    assert ratchets["crashing_ratchet"]["status"] == "NOT_MEASURED"
    assert ratchets["crashing_ratchet"]["reason"] == (
        f"{RATCHET_SCRIPT} --json exited 2 without a JSON report: scan root missing"
    )

    [markdown_path] = out_dir.glob("*.md")
    markdown = markdown_path.read_text(encoding="utf-8")
    assert (
        "| Shallow wrappers (target ratchet script: count/functions) "
        "| 22/400 (5.5%) | NOT_MEASURED | NOT_MEASURED |" in markdown
    )
    assert "ratchet_wrappers=22/400 (5.5%)" in markdown
    assert f"- `target_shallow_wrapper_ratchet`: NOT_MEASURED: {RATCHET_SCRIPT} not present in repository" in markdown
    assert not (shipping / "scripts" / "__pycache__").exists()


def test_a_ratchet_that_cannot_start_or_reports_no_counts_is_not_measured(tmp_path: Path) -> None:
    (tmp_path / "scripts").mkdir()
    (tmp_path / RATCHET_SCRIPT).write_text("", encoding="utf-8")

    def timed_out(worktree: Path) -> subprocess.CompletedProcess[str]:
        raise subprocess.TimeoutExpired(cmd="ratchet", timeout=120)

    def without_counts(worktree: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(args=[], returncode=0, stdout='{"passed": true}', stderr="")

    timed_out_result = measure_codebase.measure_target_shallow_wrapper_ratchet(tmp_path, timed_out)
    assert timed_out_result["status"] == "NOT_MEASURED"
    assert "did not run" in timed_out_result["reason"]
    countless = measure_codebase.measure_target_shallow_wrapper_ratchet(tmp_path, without_counts)
    assert countless["status"] == "NOT_MEASURED"
    assert countless["reason"].endswith("report lacks integer wrapper_count and total_functions")


def test_baseline_latch_comparison_and_advisory_exit_codes(tmp_path: Path) -> None:
    repo = tmp_path / "dynamic_service"
    _init_repo(repo, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"})
    baseline_path = tmp_path / "baseline.json"
    out_md = tmp_path / "report.md"

    rc_init = ecosystem_audit.main(
        ["--repo", str(repo), "--ref", "HEAD", "--write-baseline", str(baseline_path), "--out", str(out_md)]
    )
    assert rc_init == 0
    assert baseline_path.is_file()
    assert "advisory" in out_md.read_text(encoding="utf-8")

    _commit_files(
        repo,
        {"src/app.py": 'def greet() -> str:\n    """added docstring."""\n    return "hi"\n'},
        "add docstring regression",
    )

    rc_advisory = ecosystem_audit.main(
        [
            "--repo",
            str(repo),
            "--ref",
            "HEAD",
            "--baseline",
            str(baseline_path),
            "--json",
            "--out",
            str(tmp_path / "reg.json"),
        ]
    )
    assert rc_advisory == 0
    reg_payload = json.loads((tmp_path / "reg.json").read_text(encoding="utf-8"))
    regressions = reg_payload["baseline_comparison"]["regressions"]
    assert any(item["metric"] == "src.docstrings_total" for item in regressions)

    rc_strict = ecosystem_audit.main(
        [
            "--repo",
            str(repo),
            "--ref",
            "HEAD",
            "--baseline",
            str(baseline_path),
            "--fail-on-regression",
            "--out",
            str(tmp_path / "reg.md"),
        ]
    )
    assert rc_strict == 1

    _commit_files(repo, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"}, "remove docstring")
    rc_recovered = ecosystem_audit.main(
        [
            "--repo",
            str(repo),
            "--ref",
            "HEAD",
            "--baseline",
            str(baseline_path),
            "--fail-on-regression",
            "--out",
            str(tmp_path / "ok.md"),
        ]
    )
    assert rc_recovered == 0


def test_timestamped_report_filename_and_out_dir(tmp_path: Path) -> None:
    repo = tmp_path / "dynamic_service"
    _init_repo(repo, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"})
    out_dir = tmp_path / "reports"

    assert (
        ecosystem_audit.timestamped_report_filename("2026-12-03T11:45:09Z")
        == "ecosystem-audit-report-2026-12-03T11-45-09Z.md"
    )
    assert (
        ecosystem_audit.timestamped_report_filename("2026-12-03T11:45:09Z", as_json=True)
        == "ecosystem-audit-report-2026-12-03T11-45-09Z.json"
    )

    json_only_dir = tmp_path / "json_only"
    assert ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(out_dir)]) == 0
    assert ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--json", "--out-dir", str(json_only_dir)]) == 0

    [md_file] = out_dir.glob("ecosystem-audit-report-*.md")
    [json_file] = out_dir.glob("ecosystem-audit-report-*.json")
    assert re.fullmatch(r"ecosystem-audit-report-\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.md", md_file.name)
    payload = json.loads(json_file.read_text(encoding="utf-8"))
    assert json_file.name == ecosystem_audit.timestamped_report_filename(payload["generated_at"], as_json=True)
    assert md_file.name == ecosystem_audit.timestamped_report_filename(payload["generated_at"])
    assert [path.suffix for path in json_only_dir.iterdir()] == [".json"]

    with pytest.raises(SystemExit):
        ecosystem_audit.main(
            ["--repo", str(repo), "--ref", "HEAD", "--out", str(tmp_path / "x.md"), "--out-dir", str(out_dir)]
        )
    with pytest.raises(SystemExit):
        ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--snapshot-dir", str(out_dir)])


def test_one_run_writes_the_report_and_its_snapshot_under_one_timestamp(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    repo = tmp_path / "dynamic_service"
    _init_repo(repo, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"})
    docs_dir = tmp_path / "docs"
    todo_dir = tmp_path / "todo"

    arguments = ["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(docs_dir), "--snapshot-dir", str(todo_dir)]
    assert ecosystem_audit.main(arguments) == 0

    [markdown_path] = docs_dir.iterdir()
    [snapshot_path] = todo_dir.iterdir()
    generated_at = json.loads(snapshot_path.read_text(encoding="utf-8"))["generated_at"]
    assert markdown_path.name == ecosystem_audit.timestamped_report_filename(generated_at)
    assert snapshot_path.name == ecosystem_audit.timestamped_report_filename(generated_at, as_json=True)
    assert markdown_path.read_text(encoding="utf-8").startswith(f"# Ecosystem Audit Report ({generated_at})")
    assert capsys.readouterr().out.splitlines() == [str(markdown_path), str(snapshot_path)]


def test_self_improvement_audit_uses_ecosystem_audit_and_never_instructs_main_worktree() -> None:
    audit_doc = (ROOT / ".agents" / "self-improvement-audit.md").read_text(encoding="utf-8")
    agents_doc = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "ecosystem-audit" in audit_doc
    assert "ecosystem_audit.py" in audit_doc
    assert "ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md" in audit_doc
    assert "ecosystem-audit-report-YYYY-MM-DDTHH-MM-SSZ.md" in agents_doc
    assert "ecosystem-audit-report-YYYY-MM.md" not in audit_doc
    assert "ecosystem-audit-report-YYYY-MM.md" not in agents_doc
    assert "throwaway detached worktrees" in audit_doc
    assert "against `apps/*/main`" not in audit_doc
    assert "against current `apps/holon-agentic-coder/main`" not in audit_doc
    assert "against current `apps/holon-coherence/main`" not in audit_doc

    skill_files = list(SKILL_DIR.rglob("*"))
    for path in skill_files:
        if path.is_file() and "__pycache__" not in path.parts:
            content = path.read_text(encoding="utf-8")
            assert "holon-agentic-coder" not in content
            assert "holon-coherence" not in content


def test_ecosystem_audit_scripts_are_self_explaining() -> None:
    test_files = [ROOT / "tests" / "test_ecosystem_audit.py", ROOT / "tests" / "test_ecosystem_audit_held_out.py"]
    py_files = sorted([*SCRIPTS_DIR.glob("*.py"), *test_files])
    assert len(py_files) >= 9
    for path in py_files:
        text = path.read_text(encoding="utf-8")
        tree = ast.parse(text, filename=str(path))
        assert ast.get_docstring(tree, clean=False) is None, f"module docstring in {path}"
        for node in ast.walk(tree):
            if isinstance(node, ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
                assert ast.get_docstring(node, clean=False) is None, f"docstring on {node.name} in {path}"
        tokens = tokenize.generate_tokens(io.StringIO(text).readline)
        for tok in tokens:
            if tok.type != tokenize.COMMENT:
                continue
            c = tok.string.strip().lower()
            allowed = c.startswith("# why:") or any(c.startswith(p) for p in ast_metrics.TOOL_COMMENT_PREFIXES)
            assert allowed, f"disallowed comment {tok.string!r} in {path}"


def test_typecheckers_ignore_mypy_cache_paths_and_detect_real_configuration(tmp_path: Path) -> None:
    clean_task = (
        "[tool.poe.tasks]\n"
        'clean = "find . -name .mypy_cache -o -name .pyright_cache -o -name .ty_cache | xargs rm -rf"\n'
    )
    cache_only = tmp_path / "cache_only"
    _init_repo(
        cache_only,
        {
            "pyproject.toml": clean_task,
            ".github/workflows/ci.yml": "jobs:\n  test:\n    steps:\n      - run: rm -rf .mypy_cache .ty_cache\n",
        },
    )
    assert measure_codebase.audit_tooling_and_supply_chain(cache_only)["static_typecheckers_configured"] == []

    configured = tmp_path / "configured"
    _init_repo(
        configured,
        {
            "pyproject.toml": clean_task + "\n[tool.mypy]\nstrict = true\n\n[tool.ty.environment]\n",
            ".github/workflows/ci.yml": "jobs:\n  types:\n    steps:\n      - run: uv run basedpyright src\n",
        },
    )
    assert measure_codebase.audit_tooling_and_supply_chain(configured)["static_typecheckers_configured"] == [
        "mypy",
        "pyright",
        "ty",
    ]

    ty_ci_only = tmp_path / "ty_ci_only"
    _init_repo(
        ty_ci_only,
        {
            "pyproject.toml": clean_task,
            ".github/workflows/ci.yml": (
                "jobs:\n  types:\n    steps:\n      - run: uv run ty check --error-on-warning\n"
            ),
        },
    )
    assert measure_codebase.audit_tooling_and_supply_chain(ty_ci_only)["static_typecheckers_configured"] == ["ty"]


def test_package_imported_only_via_submodules_is_not_dead(tmp_path: Path) -> None:
    files = {
        "src/pkg/__init__.py": "",
        "src/pkg/sub/__init__.py": "",
        "src/pkg/sub/mod.py": "def value() -> int:\n    return 1\n",
        "src/pkg/rel/__init__.py": "",
        "src/pkg/rel/inner.py": "def value() -> int:\n    return 2\n",
        "src/pkg/rel/user.py": "from .inner import value\n",
        "src/pkg/plain/__init__.py": "",
        "src/pkg/plain/leaf.py": "import pkg.plain.other\n",
        "src/pkg/plain/other.py": "",
        "src/pkg/orphan.py": "",
        "src/caller.py": "from pkg.sub.mod import value\nimport pkg.rel.user\nimport pkg.plain.leaf\n",
    }
    src_imports: dict[str, set[str]] = {}
    for relpath, text in files.items():
        path = tmp_path / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = ast_metrics.analyze_python_file(path, relpath)
        src_imports[result["module"]] = set(result["imports"])

    hubs, dead = ast_metrics.compute_hub_and_dead_modules(src_imports, {})

    assert dead == ["caller", "pkg.orphan"]
    fan_in = {hub["module"]: hub["fan_in"] for hub in hubs}
    assert "pkg" not in fan_in
    assert "pkg.sub" not in fan_in
    assert "pkg.rel" not in fan_in
    assert fan_in["pkg.sub.mod"] == 1
    assert fan_in["pkg.rel.inner"] == 1


def test_hub_fan_in_counts_only_direct_imports_of_a_package(tmp_path: Path) -> None:
    files = {
        "src/pkg/__init__.py": "VERSION = 1\n",
        "src/pkg/core.py": "def value() -> int:\n    return 1\n",
        "src/pkg/deep/__init__.py": "",
        "src/pkg/deep/leaf.py": "def value() -> int:\n    return 2\n",
        "src/use_attr.py": "from pkg import VERSION\n",
        "src/use_plain.py": "import pkg\n",
        "src/use_submodule_name.py": "from pkg import core\n",
        "src/use_submodule_attr.py": "from pkg.core import value\n",
        "src/use_deep.py": "import pkg.deep.leaf\n",
        "src/use_from_subpackage.py": "from pkg.deep import leaf\n",
    }
    src_imports: dict[str, set[str]] = {}
    for relpath, text in files.items():
        path = tmp_path / relpath
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        result = ast_metrics.analyze_python_file(path, relpath)
        src_imports[result["module"]] = set(result["imports"])

    hubs, dead = ast_metrics.compute_hub_and_dead_modules(src_imports, {})

    fan_in = {hub["module"]: hub["fan_in"] for hub in hubs}
    assert fan_in["pkg"] == 2
    assert fan_in["pkg.core"] == 2
    assert fan_in["pkg.deep.leaf"] == 2
    assert "pkg.deep" not in fan_in
    assert "pkg.deep" not in dead


def _repo_with_calibration_tokens(repo: Path, token_values: list[int | None]) -> str:
    rows = [
        json.dumps(
            {
                "action_id": f"ACT-CAL-{i}",
                "action_origin": "calibration",
                "outcome": "success",
                "created_at": f"2026-12-01T00:{i:02d}:00Z",
                "actual_metrics": {"tokens": val, "duration_seconds": 10.0, "insertions": 2, "deletions": 1},
            }
        )
        for i, val in enumerate(token_values, start=1)
    ]
    intent_row = json.dumps({"id": "I-1", "created_at": "2026-12-01T00:00:00Z"}) + "\n"
    plan_row = json.dumps({"id": "P-1", "created_at": "2026-12-01T00:00:00Z"}) + "\n"
    _init_repo(
        repo,
        {
            "src/core.py": "def run() -> int:\n    return 1\n",
            "holon-knowledge/ledger/intents.jsonl": intent_row,
            "holon-knowledge/ledger/plans.jsonl": plan_row,
            "holon-knowledge/ledger/executions.jsonl": "\n".join(rows) + "\n",
        },
        message="feat: calibration tokens",
    )
    return _git(repo, "rev-parse", "HEAD")


def test_tokens_median_sample_coverage_and_minimum_threshold(tmp_path: Path) -> None:
    partial_repo = tmp_path / "partial_tokens"
    partial_sha = _repo_with_calibration_tokens(partial_repo, [100, 200, None, None])
    partial_res = measure_agent_loop.measure_agent_loop(partial_repo, partial_repo / ".git", partial_sha, window=10)
    partial_kn = partial_res["knowledge"]
    assert partial_kn["tokens_median"] == 150.0
    assert partial_kn["tokens_measured_count"] == 2
    assert partial_kn["tokens_total_count"] == 4
    assert "tokens_per_verified_merge" in partial_res["not_measured"]
    assert "PARTIAL (2/4" in partial_res["not_measured"]["tokens_per_verified_merge"]

    full_repo = tmp_path / "full_tokens"
    full_sha = _repo_with_calibration_tokens(full_repo, [100, 200, 300, 400, 500, None])
    full_res = measure_agent_loop.measure_agent_loop(full_repo, full_repo / ".git", full_sha, window=10)
    full_kn = full_res["knowledge"]
    assert full_kn["tokens_median"] == 300.0
    assert full_kn["tokens_measured_count"] == 5
    assert full_kn["tokens_total_count"] == 6
    assert "tokens_per_verified_merge" not in full_res["not_measured"]

    partial_out = tmp_path / "partial_out"
    assert ecosystem_audit.main(["--repo", str(partial_repo), "--ref", "HEAD", "--out-dir", str(partial_out)]) == 0
    partial_md = next(partial_out.glob("ecosystem-audit-report-*.md")).read_text(encoding="utf-8")
    assert "tokens_med=150.0 (2/4, 50.0% PARTIAL)" in partial_md

    full_out = tmp_path / "full_out"
    assert ecosystem_audit.main(["--repo", str(full_repo), "--ref", "HEAD", "--out-dir", str(full_out)]) == 0
    full_md = next(full_out.glob("ecosystem-audit-report-*.md")).read_text(encoding="utf-8")
    assert "tokens_med=300.0 (5/6, 83.3%)" in full_md


def test_skip_review_commit_mentions_respects_window(tmp_path: Path) -> None:
    repo = tmp_path / "skip_window"
    _init_repo(repo, {"src/core.py": "x = 1\n"}, message="feat: older --skip-review mention")
    for idx in range(3):
        _commit_files(repo, {"src/core.py": f"x = {idx + 2}\n"}, f"chore: step {idx}")

    sha_without = _git(repo, "rev-parse", "HEAD")
    res_outside = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha_without, window=3)
    assert res_outside["git_history"]["skip_review_commit_mentions"] == 0

    _commit_files(repo, {"src/core.py": "x = 99\n"}, "fix: body flag\n\nmention --skip-review in window")
    sha_with = _git(repo, "rev-parse", "HEAD")
    res_inside = measure_agent_loop.measure_agent_loop(repo, repo / ".git", sha_with, window=3)
    assert res_inside["git_history"]["skip_review_commit_mentions"] == 1


def test_ecosystem_audit_main_emits_deterministic_scorecard_and_deltas(tmp_path: Path) -> None:
    repo = tmp_path / "dynamic_service"
    _init_repo(repo, {"src/app.py": "def greet() -> str:\n    return 'hi'\n"})
    out_dir = tmp_path / "reports"
    out_dir.mkdir()
    prior_name = "ecosystem-audit-report-2026-01-01T00-00-00Z.md"
    (out_dir / prior_name).write_text(
        "\n".join(
            [
                "# Ecosystem Audit Report (2026-01-01T00:00:00Z)",
                "",
                "## Deterministic 12-Aspect Scorecard",
                "",
                "| # | Aspect | dynamic_service (no prior report) |",
                "| --- | --- | --- |",
                "| 1 | Clean Architecture & Layer Boundaries | 9.0 (new) |",
                "| | **Mean (12 aspects)** | **8.00 (new)** |",
                "",
            ]
        ),
        encoding="utf-8",
    )

    assert ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(out_dir)]) == 0
    new_reports = [p for p in out_dir.glob("ecosystem-audit-report-*.md") if p.name != prior_name]
    assert len(new_reports) == 1
    markdown = new_reports[0].read_text(encoding="utf-8")
    scorecard_pos = markdown.index("## Deterministic 12-Aspect Scorecard")
    snapshot_pos = markdown.index("## Snapshot Metrics")
    assert scorecard_pos < snapshot_pos
    assert f"vs {prior_name}" in markdown
    assert "| 1 | Clean Architecture & Layer Boundaries | 9.9 (+0.9) |" in markdown
    assert "| | **Mean (12 aspects)** |" in markdown
    assert markdown.count("## Deterministic 12-Aspect Scorecard") == 1
    assert "- Aspect 8 formula changed 2026-12-23" in markdown
    (snapshot,) = out_dir.glob("ecosystem-audit-report-*.json")
    assert json.loads(snapshot.read_text("utf-8"))["repos"][0]["aspect_8_legacy_broad_except_score"] == 10.0
