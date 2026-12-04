from __future__ import annotations

import ast
import io
import json
import re
import subprocess
import sys
import tokenize
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / ".agents" / "skills" / "ecosystem_audit"
SCRIPTS_DIR = SKILL_DIR / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

import ast_metrics  # noqa: E402
import ecosystem_audit  # noqa: E402
import measure_agent_loop  # noqa: E402
import measure_codebase  # noqa: E402
import worktree  # noqa: E402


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
    assert "tokens_per_verified_merge" in res["not_measured"]
    assert "held_out_pass_at_1" in res["not_measured"]

    assert gh["revert_commits"] == 1
    assert gh["guardrail_touch_count"] == 2
    assert any(h["path"] == "src/core.py" and h["touches"] == 4 for h in gh["hot_files"])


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

    rc_md = ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--out-dir", str(out_dir)])
    rc_json = ecosystem_audit.main(["--repo", str(repo), "--ref", "HEAD", "--json", "--out-dir", str(out_dir)])
    assert rc_md == 0
    assert rc_json == 0

    md_files = list(out_dir.glob("ecosystem-audit-report-*.md"))
    json_files = list(out_dir.glob("ecosystem-audit-report-*.json"))
    assert len(md_files) == 1
    assert len(json_files) == 1
    assert re.fullmatch(r"ecosystem-audit-report-\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.md", md_files[0].name)
    assert re.fullmatch(r"ecosystem-audit-report-\d{4}-\d{2}-\d{2}T\d{2}-\d{2}-\d{2}Z\.json", json_files[0].name)
    payload = json.loads(json_files[0].read_text(encoding="utf-8"))
    assert json_files[0].name == ecosystem_audit.timestamped_report_filename(payload["generated_at"], as_json=True)

    with pytest.raises(SystemExit):
        ecosystem_audit.main(
            ["--repo", str(repo), "--ref", "HEAD", "--out", str(tmp_path / "x.md"), "--out-dir", str(out_dir)]
        )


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
    py_files = sorted([*SCRIPTS_DIR.glob("*.py"), ROOT / "tests" / "test_ecosystem_audit.py"])
    assert len(py_files) == 6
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
    clean_task = '[tool.poe.tasks]\nclean = "find . -name .mypy_cache -o -name .pyright_cache | xargs rm -rf"\n'
    cache_only = tmp_path / "cache_only"
    _init_repo(
        cache_only,
        {
            "pyproject.toml": clean_task,
            ".github/workflows/ci.yml": "jobs:\n  test:\n    steps:\n      - run: rm -rf .mypy_cache\n",
        },
    )
    assert measure_codebase.audit_tooling_and_supply_chain(cache_only)["static_typecheckers_configured"] == []

    configured = tmp_path / "configured"
    _init_repo(
        configured,
        {
            "pyproject.toml": clean_task + "\n[tool.mypy]\nstrict = true\n",
            ".github/workflows/ci.yml": "jobs:\n  types:\n    steps:\n      - run: uv run basedpyright src\n",
        },
    )
    assert measure_codebase.audit_tooling_and_supply_chain(configured)["static_typecheckers_configured"] == [
        "mypy",
        "pyright",
    ]


def _benchmark_worktree(tmp_path: Path) -> Path:
    worktree = tmp_path / "with_benchmark"
    entrypoint = worktree / measure_agent_loop.BENCHMARK_ENTRYPOINT
    entrypoint.parent.mkdir(parents=True)
    entrypoint.write_text("", encoding="utf-8")
    return worktree


def _report_writer(report: dict[str, object]):
    def write_report(worktree: Path, commit_sha: str, report_path: Path) -> str | None:
        report_path.write_text(json.dumps(report), encoding="utf-8")
        return None

    return write_report


def test_held_out_pass_at_1_reads_the_pass_at_one_report_for_the_audited_commit(tmp_path: Path) -> None:
    sha = "693f8178909d68f8c57b3636e03b9350bcba3cfe"
    report = {
        "commit_sha": sha,
        "created_at": "2026-12-04T03:05:38+00:00",
        "metric": "held_out_pass_at_1",
        "pass_at_1": 0.875,
        "passed": 7,
        "total": 8,
        "results": [],
        "schema_version": 1,
    }
    measured = measure_agent_loop.measure_held_out_pass_at_1(_benchmark_worktree(tmp_path), sha, _report_writer(report))
    assert measured == {
        "status": "MEASURED",
        "commit_sha": sha,
        "pass_at_1": 0.875,
        "passed": 7,
        "total": 8,
        "schema_version": 1,
    }


@pytest.mark.parametrize(
    ("report", "reason"),
    [
        ({"metric": "held_out_pass_at_1", "commit_sha": "0000000", "pass_at_1": 1.0, "passed": 1, "total": 1}, "match"),
        ({"metric": "other", "commit_sha": "693f817", "pass_at_1": 1.0, "passed": 1, "total": 1}, "PassAtOneReport"),
        ({"metric": "held_out_pass_at_1", "commit_sha": "693f817", "pass_at_1": 1.0}, "integer"),
    ],
)
def test_held_out_pass_at_1_refuses_a_report_for_another_commit_or_shape(
    tmp_path: Path, report: dict[str, object], reason: str
) -> None:
    measured = measure_agent_loop.measure_held_out_pass_at_1(
        _benchmark_worktree(tmp_path), "693f8178909d", _report_writer(report)
    )
    assert measured["status"] == "NOT_MEASURED"
    assert reason in measured["reason"]


def test_held_out_pass_at_1_is_not_measured_without_a_benchmark_or_when_the_runner_fails(tmp_path: Path) -> None:
    def must_not_run(worktree: Path, commit_sha: str, report_path: Path) -> str | None:
        raise AssertionError("runner called without a benchmark entrypoint")

    absent = measure_agent_loop.measure_held_out_pass_at_1(tmp_path, "693f817", must_not_run)
    assert absent["status"] == "NOT_MEASURED"
    assert "no sandbox_executor.benchmark entrypoint" in absent["reason"]

    def failing_runner(worktree: Path, commit_sha: str, report_path: Path) -> str | None:
        return "sandbox_executor.benchmark exited 2: boom"

    failed = measure_agent_loop.measure_held_out_pass_at_1(_benchmark_worktree(tmp_path), "693f817", failing_runner)
    assert failed == {"status": "NOT_MEASURED", "reason": "sandbox_executor.benchmark exited 2: boom"}


def test_measure_agent_loop_reports_pass_at_1_and_drops_the_gap_when_measured(tmp_path: Path) -> None:
    repo = tmp_path / "bench_repo"
    sha = _init_repo(repo, {str(measure_agent_loop.BENCHMARK_ENTRYPOINT): ""})
    report = {"metric": "held_out_pass_at_1", "commit_sha": sha, "pass_at_1": 1.0, "passed": 8, "total": 8}
    res = measure_agent_loop.measure_agent_loop(
        repo, repo / ".git", sha, window=5, benchmark_runner=_report_writer(report)
    )
    assert res["held_out_benchmark"]["pass_at_1"] == 1.0
    assert "held_out_pass_at_1" not in res["not_measured"]

    plain = tmp_path / "plain_repo"
    plain_sha = _init_repo(plain, {"src/app.py": "x = 1\n"})
    plain_res = measure_agent_loop.measure_agent_loop(plain, plain / ".git", plain_sha, window=5)
    assert plain_res["held_out_benchmark"]["status"] == "NOT_MEASURED"
    assert plain_res["not_measured"]["held_out_pass_at_1"].startswith("NOT_MEASURED: no sandbox_executor.benchmark")
