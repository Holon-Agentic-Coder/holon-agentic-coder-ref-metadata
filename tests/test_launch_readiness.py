import json
import os
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import issue_ref
import launch_readiness
import launch_readiness_checks
import launch_readiness_reserved
import pytest
import run_holon_flow
from github_issue_fakes import fake_issue_bodies

REPO = "owner/target"
PLAN_MARKDOWN = """# Plan

## Touch Set

- `src/pkg/core.py`
- **src/pkg/cli.py** gains a flag
- tests/test_core.py: pins the flag
- The executor keeps every other file untouched.

```
- src/pkg/fenced.py
```

## Step 1

- `src/pkg/later.py`
"""

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
if data.get("fail"):
    sys.stderr.write("gh: HTTP 502\\n")
    sys.exit(1)
args = sys.argv[1:]
if args[:2] == ["pr", "list"]:
    print(json.dumps(data["prs"]))
elif args[:2] == ["pr", "diff"]:
    print("\\n".join(data["files"][args[2]]))
else:
    sys.exit(3)
"""


@pytest.fixture
def fake_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Callable[..., None]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(FAKE_GH)
    gh.chmod(0o755)
    data_file = tmp_path / "gh-data.json"
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_GH_DATA", str(data_file))

    def serve(
        prs: Iterable[dict[str, object]] = (), files: dict[str, list[str]] | None = None, fail: bool = False
    ) -> None:
        data_file.write_text(json.dumps({"prs": list(prs), "files": files or {}, "fail": fail}))

    serve()
    return serve


@pytest.fixture(autouse=True)
def isolated_git(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "gitconfig"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for key, value in {
        "GIT_AUTHOR_NAME": "t",
        "GIT_AUTHOR_EMAIL": "t@example.com",
        "GIT_COMMITTER_NAME": "t",
        "GIT_COMMITTER_EMAIL": "t@example.com",
    }.items():
        monkeypatch.setenv(key, value)


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def commit_file(repo: Path, path: str, text: str) -> None:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"add {path}")


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "remote", "add", "origin", f"https://github.com/{REPO}.git")
    commit_file(path, "README.md", "base\n")
    for directory in ("src", "src/pkg", "src/held"):
        commit_file(path, f"{directory}/.keep", "")
    git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return path


def open_pr(number: int, head: str, state: str = "OPEN") -> dict[str, object]:
    return {"number": number, "headRefName": head, "state": state}


def test_touch_set_keeps_path_bullets_and_skips_prose_fences_and_later_sections() -> None:
    assert launch_readiness.parse_touch_set(PLAN_MARKDOWN) == {
        "src/pkg/core.py",
        "src/pkg/cli.py",
        "tests/test_core.py",
    }


def test_intent_scope_drops_the_new_marker_and_generated_ledger_files() -> None:
    intent = {"scope": ["src/a.py (new)", "plans/x.md", "holon-knowledge/ledger/intents.jsonl", "`src/b.py`"]}
    assert launch_readiness.intent_files(intent) == {"src/a.py", "src/b.py"}


def test_source_and_test_modules_under_ledger_directories_are_kept_for_overlap(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    kept_paths = [
        "apps/sandbox-executor/src/sandbox_executor/ledger/route.py",
        "tests/test_ledger_route.py",
    ]
    exempted = [
        "holon-knowledge/ledger/intents.jsonl",
        "holon-knowledge/ledger/pending/executions/I-1.jsonl",
        "plans/I-1/P-2.md",
        "executions/E-3.md",
    ]
    assert launch_readiness.kept([*kept_paths, *exempted]) == set(kept_paths)
    fake_gh(prs=[open_pr(200, "I-1-other/P-2-X/_")], files={"200": kept_paths})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--files", *kept_paths]) == 1
    out = capsys.readouterr().out
    assert "route.py: PR #200" in out and "test_ledger_route.py: PR #200" in out


def test_an_open_pr_holding_a_file_is_named_and_exits_one(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh(
        prs=[open_pr(135, "I-1-other/P-2-X/E-3-X/_"), open_pr(90, "old", state="MERGED")],
        files={"135": ["src/pkg/core.py", "executions/E-3.md", "holon-knowledge/ledger/plans.jsonl"]},
    )
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    code = launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py", "executions/E-3.md", "README.md"])
    out = capsys.readouterr().out
    assert code == 1
    assert "src/pkg/core.py: PR #135" in out
    assert "executions/E-3.md" not in out and "README.md" not in out


def test_no_overlap_exits_zero(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh(prs=[open_pr(7, "feature")], files={"7": ["src/other.py"]})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py"]) == 0
    assert "No overlap" in capsys.readouterr().out


def test_a_gh_failure_fails_closed_with_exit_two(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh(fail=True)
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--files", "src/pkg/core.py"]) == 2
    assert "failing closed" in capsys.readouterr().err


def test_a_local_flow_plan_touch_set_overlap_names_the_slug_and_exclude_slug_skips_it(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-busy-flow")
    git(flow, "checkout", "-q", "-b", "I-100-busy-flow/P-200-CLA/_")
    commit_file(flow, "plans/I-100-busy-flow/P-200-CLA.md", PLAN_MARKDOWN)
    git(flow, "checkout", "-q", "main")
    code = launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/cli.py"])
    assert code == 1
    assert "src/pkg/cli.py: flow busy-flow (plan touch set)" in capsys.readouterr().out
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/cli.py", "--exclude-slug", "busy-flow"]) == 0


def test_a_local_flow_without_a_plan_branch_is_read_from_its_diff(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-early")
    commit_file(flow, "src/pkg/core.py", "changed\n")
    (flow / "src" / "pkg" / "dirty.py").write_text("untracked")
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/core.py"]) == 1
    assert "flow early (diff vs origin/main)" in capsys.readouterr().out


def test_a_finished_flow_whose_pr_merged_holds_nothing(tmp_path: Path, fake_gh: Callable[..., None]) -> None:
    fake_gh(prs=[open_pr(40, "I-1-done-flow/P-2-X/E-3-X/_", state="MERGED")])
    apps = tmp_path / "apps" / "target"
    make_repo(apps / "main")
    flow = make_repo(apps / "flow-done-flow")
    commit_file(flow, "src/pkg/core.py", "changed\n")
    assert launch_readiness.main(["--repo", str(apps), "--files", "src/pkg/core.py"]) == 0


def test_an_intent_scope_is_checked_and_its_own_slug_and_pr_are_skipped(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh(
        prs=[open_pr(11, "I-1-mine/P-2-X/E-3-X/_"), open_pr(12, "I-4-theirs/P-5-X/E-6-X/_")],
        files={"11": ["src/pkg/core.py"], "12": ["src/pkg/cli.py"]},
    )
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "mine", "scope": ["src/pkg/core.py", "src/pkg/cli.py (new)"]}))
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent)]) == 1
    out = capsys.readouterr().out
    assert "src/pkg/cli.py: PR #12" in out and "#11" not in out


def test_an_owner_name_repo_maps_to_its_apps_directory(tmp_path: Path) -> None:
    (tmp_path / "apps" / "target").mkdir(parents=True)
    assert launch_readiness.resolve_repo(REPO, tmp_path) == (tmp_path / "apps" / "target", REPO)


def test_launch_refusal_lists_the_overlap_and_honours_supersedes(tmp_path: Path, fake_gh: Callable[..., None]) -> None:
    fake_gh(prs=[open_pr(135, "I-1-other/P-2-X/E-3-X/_")], files={"135": ["src/pkg/core.py"]})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    intent = {"slug": "new-flow", "scope": ["src/pkg/core.py"]}
    refusal = launch_readiness.launch_refusal(main, intent)
    assert refusal is not None
    assert "src/pkg/core.py: PR #135" in refusal and "--allow-overlap" in refusal
    assert launch_readiness.launch_refusal(main, intent, skip_prs=(135,)) is None


def test_launch_refusal_supersedes_skips_the_superseded_prs_local_worktree(
    tmp_path: Path, fake_gh: Callable[..., None]
) -> None:
    fake_gh(prs=[open_pr(135, "I-1-other/P-2-X/E-3-X/_")], files={"135": ["src/pkg/core.py"]})
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")
    flow = make_repo(apps / "flow-other")
    commit_file(flow, "src/pkg/core.py", "changed\n")
    intent = {"slug": "new-flow", "scope": ["src/pkg/core.py"]}
    refusal = launch_readiness.launch_refusal(main, intent)
    assert refusal is not None
    assert "PR #135" in refusal and "flow other" in refusal
    assert launch_readiness.launch_refusal(main, intent, skip_prs=(135,)) is None


def test_launch_refusal_fails_closed_when_gh_fails(tmp_path: Path, fake_gh: Callable[..., None]) -> None:
    fake_gh(fail=True)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    refusal = launch_readiness.launch_refusal(main, {"slug": "s", "scope": ["a.py"]})
    assert refusal is not None
    assert "could not read" in refusal


def run_launch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    refusal: str | None,
    scope: Iterable[str] = ("src/pkg/core.py",),
    target: Path | None = None,
    **kwargs: Any,
) -> tuple[int, list[tuple[int, ...]], list[tuple[object, ...]]]:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "s", "goal": "g", "scope": list(scope)}))
    checked: list[tuple[int, ...]] = []
    launched: list[tuple[object, ...]] = []

    def record_launch_check(w: Path, i: object, s: tuple[int, ...]) -> str | None:
        checked.append(s)
        return refusal

    def record_execution(*a: object, **k: object) -> tuple[int, str]:
        launched.append(a)
        return (0, "")

    monkeypatch.setattr(run_holon_flow, "forbidden_flag_refusal", lambda flags: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", record_launch_check)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", record_execution)
    code = run_holon_flow.run_flow(intent, target or tmp_path, "claude-agent", "claude-opus-5-5", **kwargs)
    return code, checked, launched


def test_run_flow_refuses_an_overlapping_launch_before_any_stage(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    code, checked, launched = run_launch(tmp_path, monkeypatch, "Refusing to launch: src/pkg/core.py: PR #9")
    assert code == 2 and checked and not launched
    captured = capsys.readouterr()
    assert "PR #9" in captured.out + captured.err


def test_allow_overlap_and_resumes_skip_the_launch_preflight(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    variants: tuple[dict[str, Any], ...] = ({"allow_overlap": True}, {"from_stage": "review"})
    for kwargs in variants:
        code, checked, launched = run_launch(tmp_path, monkeypatch, "Refusing to launch", **kwargs)
        assert not checked and launched


def test_run_flow_passes_superseded_prs_to_the_preflight(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    code, checked, launched = run_launch(tmp_path, monkeypatch, None, supersedes=(135,))
    assert checked == [(135,)] and launched


RATCHETS_CONFIG = json.dumps(
    {
        "scan_roots": ["src/"],
        "ratchet_paths": ["tests/test_complexity_gate.py"],
    }
)


def make_ratcheted_main(tmp_path: Path) -> Path:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, launch_readiness.WHOLE_TREE_RATCHETS_PATH, RATCHETS_CONFIG)
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")
    return main


def test_whole_tree_ratchet_held_by_pr_or_flow_blocks_scan_root_intent(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_ratcheted_main(tmp_path)
    repo = main.parent
    fake_gh(
        prs=[open_pr(634, "I-1-ratchet-holder/P-2-X/E-3-X/_")],
        files={"634": ["tests/test_complexity_gate.py"]},
    )
    intent = {"slug": "scan-worker", "scope": ["src/pkg/core.py"]}
    refusal = launch_readiness.launch_refusal(main, intent)
    assert refusal is not None
    assert "PR #634" in refusal
    assert "tests/test_complexity_gate.py" in refusal
    assert "src/" in refusal

    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps(intent))
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent_file)]) == 1
    out = capsys.readouterr().out
    assert "PR #634" in out and "tests/test_complexity_gate.py" in out and "src/" in out

    assert launch_readiness.launch_refusal(main, intent, skip_prs=(634,)) is None
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent_file), "--skip-pr", "634"]) == 0

    flow = make_repo(repo / "flow-local-ratchet")
    commit_file(flow, "tests/test_complexity_gate.py", "assert True\n")
    refusal_with_flow = launch_readiness.launch_refusal(main, intent, skip_prs=(634,))
    assert refusal_with_flow is not None
    assert "flow local-ratchet" in refusal_with_flow
    assert "tests/test_complexity_gate.py" in refusal_with_flow and "src/" in refusal_with_flow


def test_scan_root_pr_blocks_intent_modifying_ratchet_or_config(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_ratcheted_main(tmp_path)
    repo = main.parent
    fake_gh(
        prs=[open_pr(700, "I-1-feature/P-2-X/E-3-X/_")],
        files={"700": ["src/pkg/feature.py"]},
    )
    for ratchet_target in ("tests/test_complexity_gate.py", launch_readiness.WHOLE_TREE_RATCHETS_PATH):
        intent = {"slug": "ratchet-edit", "scope": [ratchet_target]}
        refusal = launch_readiness.launch_refusal(main, intent)
        assert refusal is not None
        assert "PR #700" in refusal and ratchet_target in refusal and "src/" in refusal

    intent_file = tmp_path / "ratchet-intent.json"
    intent_file.write_text(json.dumps({"slug": "ratchet-edit", "scope": [launch_readiness.WHOLE_TREE_RATCHETS_PATH]}))
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent_file)]) == 1
    out = capsys.readouterr().out
    assert "PR #700" in out and launch_readiness.WHOLE_TREE_RATCHETS_PATH in out and "src/" in out


def make_main_with_ratchets_config(tmp_path: Path, config_text: str) -> Path:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, launch_readiness.WHOLE_TREE_RATCHETS_PATH, config_text)
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")
    return main


RATCHET_FILES_ONLY_CONFIG = json.dumps({"scan_roots": ["src", "scripts"], "ratchet_files": ["tests/test_budgets.py"]})


def test_a_ratchet_files_only_config_fails_closed_while_another_pr_is_open(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_main_with_ratchets_config(tmp_path, RATCHET_FILES_ONLY_CONFIG)
    fake_gh(prs=[open_pr(154, "I-1-other/P-2-X/E-3-X/_")], files={"154": ["docs/unrelated.md"]})
    intent = {"slug": "scan-worker", "scope": ["src/pkg/core.py"]}
    refusal = launch_readiness.launch_refusal(main, intent)
    assert refusal is not None
    assert launch_readiness.WHOLE_TREE_RATCHETS_PATH in refusal and "'ratchet_paths'" in refusal
    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps(intent))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_file)]) == 2
    err = capsys.readouterr().err
    assert launch_readiness.WHOLE_TREE_RATCHETS_PATH in err and "'ratchet_paths'" in err and "failing closed" in err


def test_a_ratchet_files_only_config_fails_closed_while_a_local_flow_exists(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_main_with_ratchets_config(tmp_path, RATCHET_FILES_ONLY_CONFIG)
    make_repo(main.parent / "flow-busy-flow")
    refusal = launch_readiness.launch_refusal(main, {"slug": "scan-worker", "scope": ["src/a.py"]})
    assert refusal is not None
    assert "'ratchet_paths'" in refusal
    assert launch_readiness.main(["--repo", str(main.parent), "--files", "src/a.py"]) == 2
    assert "'ratchet_paths'" in capsys.readouterr().err


def test_an_unparseable_ratchets_config_passes_when_nothing_else_is_in_flight(
    tmp_path: Path, fake_gh: Callable[..., None]
) -> None:
    main = make_main_with_ratchets_config(tmp_path, RATCHET_FILES_ONLY_CONFIG)
    assert launch_readiness.launch_refusal(main, {"slug": "scan-worker", "scope": ["src/a.py"]}) is None
    assert launch_readiness.main(["--repo", str(main.parent), "--files", "src/a.py"]) == 0


@pytest.mark.parametrize(
    ("config_text", "named"),
    [
        ("{not json", "is not valid JSON"),
        ("[]", "must contain a JSON object"),
        (json.dumps({"ratchet_paths": ["tests/t.py"]}), "'scan_roots'"),
        (json.dumps({"scan_roots": "src", "ratchet_paths": ["tests/t.py"]}), "'scan_roots'"),
        (json.dumps({"scan_roots": ["src"], "ratchet_paths": "tests/t.py"}), "'ratchet_paths'"),
        (json.dumps({"scan_roots": ["src"], "ratchet_paths": ["tests/t.py", " "]}), "'ratchet_paths'"),
        (json.dumps({"scan_roots": ["src", 3], "ratchet_paths": ["tests/t.py"]}), "'scan_roots'"),
    ],
)
def test_every_config_the_engine_parser_rejects_fails_closed(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str], config_text: str, named: str
) -> None:
    main = make_main_with_ratchets_config(tmp_path, config_text)
    fake_gh(prs=[open_pr(154, "I-1-other/P-2-X/E-3-X/_")], files={"154": ["docs/unrelated.md"]})
    refusal = launch_readiness.launch_refusal(main, {"slug": "scan-worker", "scope": ["src/a.py"]})
    assert refusal is not None
    assert launch_readiness.WHOLE_TREE_RATCHETS_PATH in refusal and named in refusal
    assert launch_readiness.main(["--repo", str(main.parent), "--files", "src/a.py"]) == 2
    assert named in capsys.readouterr().err


ISSUE_876 = "holon-agentic-coder#876"
ISSUE_TWO_ITEMS = """# Mutants

## Acceptance

- [ ] The review report lists each surviving mutant by file and line.
- [ ] The resolver gets every surviving mutant as a Nit.
"""
COVERED_CRITERIA = [
    "The review report lists each surviving mutant by file and line.",
    "The resolver gets every surviving mutant as a Nit.",
]
PASSING_SUITE = {"base_sha": "0123abcd", "exit_code": 0, "passed": 812, "failed": 0}


def issue_harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, coverage: dict[str, Any]) -> Path:
    root = tmp_path / "harness"
    fake_issue_bodies(monkeypatch, {ISSUE_876: ISSUE_TWO_ITEMS})
    (root / "todo").mkdir(parents=True)
    (root / "todo" / "intent-coverage-holon-agentic-coder-876.json").write_text(json.dumps(coverage))
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", root)
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "mutants", "scope": ["src/a.py"], "acceptance_criteria": COVERED_CRITERIA}))
    return intent


def test_cf_0180_issue_runs_the_wrappers_coverage_check_and_exits_one(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    intent = issue_harness(
        tmp_path,
        monkeypatch,
        {"excluded": {COVERED_CRITERIA[0]: {"reason": "already done"}}, "full_suite": PASSING_SUITE},
    )
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert launch_readiness.main(["--repo", str(repo), "--intent", str(intent), "--issue", ISSUE_876]) == 1
    assert "Refused (intent-coverage): Invalid exclusions" in capsys.readouterr().out


def test_cf_0175_issue_refuses_an_intent_with_no_full_suite_result(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    intent = issue_harness(tmp_path, monkeypatch, {})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    args = ["--repo", str(repo), "--intent", str(intent), "--issue", ISSUE_876]
    assert launch_readiness.main([*args, "--full-suite"]) == 1
    assert "Refused (full-suite)" in capsys.readouterr().out
    launch_readiness.main(args)
    assert "Refused (full-suite)" not in capsys.readouterr().out


NEW_FILE_PATCH = """diff --git a/src/a.py b/src/a.py
new file mode 100644
--- /dev/null
+++ b/src/a.py
@@ -0,0 +1 @@
+from pkg import core
"""
PRIVATE_USE_PATCH = NEW_FILE_PATCH.replace("+from pkg import core", "+from pkg import core\n+core._helper()").replace(
    "@@ -0,0 +1 @@", "@@ -0,0 +1,2 @@"
)


def test_a_covered_intent_with_a_passing_full_suite_and_no_overlap_exits_zero(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch
) -> None:
    intent = issue_harness(tmp_path, monkeypatch, {"full_suite": PASSING_SUITE})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    assert (
        launch_readiness.main(["--repo", str(repo), "--intent", str(intent), "--issue", ISSUE_876, "--base", "HEAD"])
        == 0
    )


def test_cf_0192_issue_refuses_a_given_missing_patch_and_never_reads_the_slug_named_one(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    intent = issue_harness(tmp_path, monkeypatch, {"full_suite": PASSING_SUITE})
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    args = ["--repo", str(repo), "--intent", str(intent), "--issue", ISSUE_876, "--full-suite"]
    assert launch_readiness.main([*args, "--prototype", str(tmp_path / "absent.patch")]) == 1
    assert "Refused (prototype): no prototype patch" in capsys.readouterr().out
    (tmp_path / "harness" / "todo" / "prototype-mutants.patch").write_text(PRIVATE_USE_PATCH)
    assert launch_readiness.main([*args, "--base", "HEAD"]) == 0 and "prototype" not in capsys.readouterr().out


def test_cf_0192_the_prototype_patch_is_checked_against_the_intent_scope(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    intent = issue_harness(tmp_path, monkeypatch, {"full_suite": PASSING_SUITE})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "pkg/core.py", "def _helper():\n    return 1\n")
    patch = tmp_path / "proto.patch"
    patch.write_text(PRIVATE_USE_PATCH)
    args = ["--repo", str(main.parent), "--intent", str(intent), "--prototype", str(patch), "--base", "HEAD"]
    assert launch_readiness.main(args) == 1
    assert "Refused (prototype private-names): pkg/core.py is out of scope" in capsys.readouterr().out


def test_issue_without_an_intent_is_a_usage_error() -> None:
    with pytest.raises(SystemExit) as stopped:
        launch_readiness.main(["--repo", "owner/name", "--files", "src/a.py", "--issue", ISSUE_876])
    assert stopped.value.code == 2


RESERVED_ENTRIES = {REPO: [{"path": "src/held/*.py", "issues": ["holon-coherence#881"]}]}
RESERVED_PATCH = NEW_FILE_PATCH.replace("src/a.py", "src/held/cache.py")
RESERVED_REFUSAL = (
    "Refused (reserved path): src/held/cache.py in the {where} is reserved by the maintainer "
    "for issue(s) holon-coherence#881"
)


@pytest.fixture
def reserved_list(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    source = tmp_path / "reserved_paths.json"
    source.write_text(json.dumps(RESERVED_ENTRIES))
    monkeypatch.setattr(launch_readiness_reserved, "RESERVED_PATHS_FILE", source)
    return source


def reserved_launch(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, scope: list[str], patch: str) -> list[str]:
    intent = issue_harness(tmp_path, monkeypatch, {"full_suite": PASSING_SUITE})
    intent.write_text(json.dumps({"slug": "mutants", "scope": scope, "acceptance_criteria": COVERED_CRITERIA}))
    patch_file = tmp_path / "harness" / "todo" / "prototype-mutants.patch"
    patch_file.write_text(patch)
    repo = make_repo(tmp_path / "apps" / "target" / "main").parent
    return [
        *["--repo", str(repo), "--intent", str(intent), "--issue", ISSUE_876, "--base", "HEAD"],
        *["--prototype", str(patch_file)],
    ]


def test_cf_0206_issue_refuses_a_reserved_path_in_the_intent_scope_naming_its_issue(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reserved_list: Path,
) -> None:
    args = reserved_launch(tmp_path, monkeypatch, ["src/a.py", "src/held/cache.py"], NEW_FILE_PATCH)
    assert launch_readiness.main(args) == 1
    assert RESERVED_REFUSAL.format(where="intent scope") in capsys.readouterr().out


def test_cf_0206_issue_refuses_a_reserved_path_in_the_prototype_patch(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reserved_list: Path,
) -> None:
    args = reserved_launch(tmp_path, monkeypatch, ["src/a.py"], NEW_FILE_PATCH + RESERVED_PATCH)
    assert launch_readiness.main(args) == 1
    out = capsys.readouterr().out
    assert RESERVED_REFUSAL.format(where="prototype patch") in out
    assert "in the intent scope" not in out


def test_an_intent_and_patch_clear_of_reserved_paths_pass(
    tmp_path: Path,
    fake_gh: Callable[..., None],
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    reserved_list: Path,
) -> None:
    args = reserved_launch(tmp_path, monkeypatch, ["src/a.py"], NEW_FILE_PATCH)
    assert launch_readiness.main(args) == 0
    assert "reserved path" not in capsys.readouterr().out


def test_a_scope_path_missing_from_origin_main_is_refused_but_a_new_file_in_an_existing_directory_is_not(
    tmp_path: Path,
) -> None:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    wrong = {"slug": "s", "scope": ["tests/flow/x.py", "src/a.py (new)", "src/pkg/.keep", "src/*.py"]}
    refusal = launch_readiness_checks.hygiene_refusals(wrong, main)
    assert len(refusal) == 1 and "tests/flow/x.py" in refusal[0] and "src/a.py" not in refusal[0]
    assert launch_readiness_checks.hygiene_refusals({"slug": "s", "scope": ["src/a.py"]}, main) == []


def test_run_flow_refuses_a_reserved_path_before_any_stage_even_with_allow_overlap(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str], reserved_list: Path
) -> None:
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", tmp_path)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    for kwargs in ({}, {"allow_overlap": True}):
        code, checked, launched = run_launch(
            tmp_path, monkeypatch, None, scope=["src/held/cache.py"], target=main, **kwargs
        )
        assert code == 2 and not checked and not launched
        captured = capsys.readouterr()
        assert RESERVED_REFUSAL.format(where="intent scope") in captured.out + captured.err


def test_the_wrapper_preflight_never_looks_for_a_prototype_patch_by_slug(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, reserved_list: Path
) -> None:
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", tmp_path)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    intent = {"slug": "s", "scope": ["src/a.py"]}
    (tmp_path / "todo").mkdir()
    (tmp_path / "todo" / "prototype-s.patch").write_text(RESERVED_PATCH)
    assert launch_readiness.reserved_path_refusal(main, intent) is None


@pytest.mark.parametrize(
    "text",
    [
        "[]",
        "not json",
        json.dumps({REPO: [{"path": "src/held.py"}]}),
        json.dumps({REPO: [{"issues": ["holon-coherence#881"]}]}),
    ],
)
def test_an_unreadable_reserved_list_fails_closed(tmp_path: Path, text: str) -> None:
    source = tmp_path / "reserved_paths.json"
    source.write_text(text)
    refusals = launch_readiness_reserved.reserved_refusals(REPO, ["src/a.py"], source=source)
    assert len(refusals) == 1 and "fails closed" in refusals[0]


def test_a_renamed_file_counts_both_its_old_and_new_path() -> None:
    patch = "diff --git a/src/held/cache.py b/src/moved.py\nrename from src/held/cache.py\nrename to src/moved.py\n"
    assert launch_readiness_reserved.patch_paths(patch) == {"src/held/cache.py", "src/moved.py"}


def test_the_checked_in_reserved_list_parses_and_names_issue_references() -> None:
    reservations = launch_readiness_reserved.load_reservations()
    coherence = reservations["holon-agentic-coder/holon-coherence"]
    hits = launch_readiness_reserved.reserved_hits(
        "Holon-Agentic-Coder/holon-coherence",
        [
            "src/holon_coherence/scrubbing.py",
            "tests/test_hybrid_cache.py",
            "src/holon_coherence/benchmark/pass_at_1.py",
        ],
        reservations,
    )
    assert len(hits) == 3
    named = {issue for entries in reservations.values() for entry in entries for issue in entry.issues}
    assert coherence and named
    assert [issue for issue in sorted(named) if not issue_ref.is_issue_ref(issue)] == []


def install_fake_holon(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, report: dict[str, object]) -> None:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    data_file = tmp_path / "holon-intent-check.json"
    data_file.write_text(json.dumps(report))
    holon = bin_dir / "holon"
    holon.write_text(
        "#!/usr/bin/env python3\n"
        "import os\n"
        "from pathlib import Path\n"
        "print(Path(os.environ['FAKE_HOLON_DATA']).read_text())\n"
    )
    holon.chmod(0o755)
    monkeypatch.setenv("PATH", f"{bin_dir}:{os.environ['PATH']}")
    monkeypatch.setenv("FAKE_HOLON_DATA", str(data_file))


def _coh_148_intent(include_a3: bool = False) -> dict[str, Any]:
    validations = [{"assumption_id": "A1", "method": "unit test"}, {"assumption_id": "A2", "method": "unit test"}]
    risks = [
        {"assumption_id": "A1", "likelihood": "low", "testability": "testable", "score": 1, "response": "fail"},
        {"assumption_id": "A2", "likelihood": "low", "testability": "testable", "score": 1, "response": "fail"},
    ]
    if include_a3:
        validations.append({"assumption_id": "A3", "method": "unit test"})
        risks.append(
            {"assumption_id": "A3", "likelihood": "low", "testability": "testable", "score": 2, "response": "fail"}
        )
    return {
        "slug": "coh-retire-steps-compat",
        "goal": "Retire legacy compat shim.",
        "scope": ["src/a.py"],
        "assumptions": [
            {"id": "A1", "statement": "First.", "impact": "low"},
            {"id": "A2", "statement": "Second.", "impact": "low"},
            {"id": "A3", "statement": "Third.", "impact": "medium"},
        ],
        "assumption_validation": validations,
        "assumption_risk": risks,
    }


def test_coh_148_missing_a3_assumption_fields_refused_before_worktree_creation(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "src/a.py", "x = 1\n")
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(_coh_148_intent(include_a3=False)))

    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "A3" in out and "assumption_validation" in out and "assumption_risk" in out

    worktree_calls: list[object] = []

    def fake_worktree(*a: object, **k: object) -> Path:
        worktree_calls.append(a)
        return tmp_path

    monkeypatch.setattr(run_holon_flow, "forbidden_flag_refusal", lambda flags: None)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "resolve_flow_worktree", fake_worktree)
    code = run_holon_flow.run_flow(intent_path, main, "claude-agent", "claude-opus-5-5", dry_run=True)
    assert code == 2 and not worktree_calls
    err = capsys.readouterr().err
    assert "A3" in err and "assumption_validation" in err and "assumption_risk" in err

    intent_path.write_text(json.dumps(_coh_148_intent(include_a3=True)))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0


def test_cf_0148_split_sibling_omission_refused_and_acknowledged(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    install_fake_holon(tmp_path, monkeypatch, {"missing": [], "proposed": [], "warnings": []})
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "tests/commands/test_start.py", "def test_help():\n    assert True\n")
    commit_file(main, "tests/commands/test_start_web.py", 'def test_raw_web_token():\n    assert "tok123" in logs\n')
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    intent_data = {
        "slug": "coh-restore-why-tests-batch2",
        "goal": "Restore '# why:' comment on the raw web-token check ('tok123' / docker logs).",
        "scope": ["tests/commands/test_start.py"],
    }
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent_data))

    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Split sibling: tests/commands/test_start_web.py" in out
    assert "Refused (excluded companion): tests/commands/test_start_web.py" in out

    ack_args = [
        "--repo",
        str(main.parent),
        "--intent",
        str(intent_path),
        "--ack-excluded-companions",
        "covered in another slice",
    ]
    assert launch_readiness.main(ack_args) == 0
    assert "Acknowledged excluded companions" in capsys.readouterr().out

    intent_data["scope"] = ["tests/commands/test_start.py", "tests/commands/test_start_web.py"]
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0


def test_cf_0149_dropped_proposed_companion_refused_and_acknowledged(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    commit_file(main, "src/holon_coherence/mitm_addon.py", "ctx = None\n")
    commit_file(main, "tests/test_mitm_addon.py", "import holon_coherence.mitm_addon\n")
    commit_file(
        main,
        "src/holon_coherence/proxy/wire_log.py",
        'import sys\ndef log_telemetry():\n    return sys.modules.get("holon_coherence.mitm_addon")\n',
    )
    commit_file(
        main,
        "tests/proxy/test_wire_log.py",
        'import sys\ndef test_log():\n    assert "holon_coherence.mitm_addon" in sys.modules\n',
    )
    commit_file(
        main,
        "tests/test_mitm_addon_wire_and_edge.py",
        "from holon_coherence import mitm_addon\ndef test_edge():\n    return mitm_addon.ctx\n",
    )
    git(main, "update-ref", "refs/remotes/origin/main", "HEAD")

    install_fake_holon(
        tmp_path,
        monkeypatch,
        {
            "missing": [],
            "proposed": [
                {
                    "path": "src/holon_coherence/proxy/wire_log.py",
                    "reason": "co-changed 3x with src/holon_coherence/mitm_addon.py",
                    "source": "src/holon_coherence/mitm_addon.py",
                },
                {
                    "path": "tests/proxy/test_wire_log.py",
                    "reason": "test imports listed module",
                    "source": "src/holon_coherence/proxy/wire_log.py",
                },
            ],
            "warnings": [],
        },
    )
    intent_data = {
        "slug": "coh-retire-steps-compat",
        "goal": "Retire sys.modules.get('holon_coherence.mitm_addon') probes and mitm_addon compat helpers.",
        "scope": ["src/holon_coherence/mitm_addon.py", "tests/test_mitm_addon.py"],
    }
    intent_path = tmp_path / "intent.json"
    intent_path.write_text(json.dumps(intent_data))

    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 1
    out = capsys.readouterr().out
    assert "Proposed companion: src/holon_coherence/proxy/wire_log.py" in out
    assert "Proposed companion: tests/proxy/test_wire_log.py" in out
    assert "Refused (excluded companion): src/holon_coherence/proxy/wire_log.py" in out
    assert "Refused (excluded companion): tests/proxy/test_wire_log.py" in out
    assert "Refused (excluded companion): tests/test_mitm_addon_wire_and_edge.py" in out

    ack_args = [
        "--repo",
        str(main.parent),
        "--intent",
        str(intent_path),
        "--ack-excluded-companions",
        "verified probes already removed",
    ]
    assert launch_readiness.main(ack_args) == 0

    intent_data["scope"] = [
        "src/holon_coherence/mitm_addon.py",
        "tests/test_mitm_addon.py",
        "src/holon_coherence/proxy/wire_log.py",
        "tests/proxy/test_wire_log.py",
        "tests/test_mitm_addon_wire_and_edge.py",
    ]
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(["--repo", str(main.parent), "--intent", str(intent_path)]) == 0
