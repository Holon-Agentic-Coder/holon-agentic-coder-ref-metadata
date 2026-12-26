import json
import os
import subprocess
from collections.abc import Callable, Iterable
from pathlib import Path
from typing import Any

import launch_readiness
import launch_readiness_checks
import launch_readiness_resume
import pytest
import resume_retire
import run_holon_flow
from github_issue_fakes import fake_issue_bodies

REPO = "owner/target"
ISSUE_637 = "holon-agentic-coder#637"

FAKE_GH = """#!/usr/bin/env python3
import json, os, sys
data = json.load(open(os.environ["FAKE_GH_DATA"]))
args = sys.argv[1:]
if args[:2] == ["pr", "list"]:
    print(json.dumps(data["prs"]))
elif args[:2] == ["pr", "diff"]:
    print("\\n".join(data["files"].get(args[2], [])))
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

    def serve(prs: Iterable[dict[str, object]] = (), files: dict[str, list[str]] | None = None) -> None:
        data_file.write_text(json.dumps({"prs": list(prs), "files": files or {}}))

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


def commit_file(repo: Path, path: str, text: str) -> str:
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text)
    git(repo, "add", path)
    git(repo, "commit", "-q", "-m", f"add {path}")
    return git(repo, "rev-parse", "HEAD").strip()


def make_repo(path: Path) -> Path:
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "remote", "add", "origin", f"https://github.com/{REPO}.git")
    commit_file(path, "README.md", "base\n")
    for directory in ("src", "src/pkg", "src/held"):
        commit_file(path, f"{directory}/.keep", "")
    git(path, "update-ref", "refs/remotes/origin/main", "HEAD")
    return path


def test_cf_0133_0140_parked_checkpoint_blocks_overlap_and_superseded_is_skipped(
    tmp_path: Path, fake_gh: Callable[..., None]
) -> None:
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")
    parked = make_repo(apps / "flow-parked-one")
    cp_dir = parked / ".holon" / "flow"
    cp_dir.mkdir(parents=True)
    (cp_dir / "checkpoint-parked-one.json").write_text(
        json.dumps(
            {
                "intent_slug": "parked-one",
                "status": "parked",
                "context": {"intent_data": {"slug": "parked-one", "scope": ["src/shared.py"]}},
            }
        )
    )
    refusal = launch_readiness.launch_refusal(main, {"slug": "new-one", "scope": ["src/shared.py"]})
    assert refusal is not None and "flow parked-one (parked checkpoint)" in refusal

    (cp_dir / "checkpoint-parked-one.json").write_text(
        json.dumps(
            {
                "intent_slug": "parked-one",
                "status": "superseded",
                "superseded_by": "parked-one-v2",
                "context": {"intent_data": {"slug": "parked-one", "scope": ["src/shared.py"]}},
            }
        )
    )
    assert launch_readiness.launch_refusal(main, {"slug": "new-one", "scope": ["src/shared.py"]}) is None


def test_cf_0133_run_flow_checks_overlap_on_pre_review_resume(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    intent = tmp_path / "intent.json"
    intent.write_text(json.dumps({"slug": "s", "goal": "g", "scope": ["src/a.py"]}))
    seen: list[str] = []

    def refuse(*_a: object) -> str:
        seen.append("checked")
        return "Refusing to launch: overlap"

    monkeypatch.setattr(run_holon_flow, "forbidden_flag_refusal", lambda flags: None)
    monkeypatch.setattr(run_holon_flow, "launch_refusal", refuse)
    monkeypatch.setattr(run_holon_flow, "target_mismatch_refusal", lambda *a: None)
    monkeypatch.setattr(run_holon_flow, "base_ci_refusal", lambda *a, **_k: None)
    monkeypatch.setattr(run_holon_flow, "run_prerequisites_check", lambda w: None)
    monkeypatch.setattr(run_holon_flow, "build_flow_env", lambda agent: {})
    monkeypatch.setattr(run_holon_flow, "verify_pr_and_calibration", lambda *a, **k: {"ok": True, "problems": []})
    monkeypatch.setattr(run_holon_flow, "execute_flow_process", lambda *a, **k: (0, ""))

    assert run_holon_flow.run_flow(intent, tmp_path, "claude-agent", "m", from_stage="plan") == 2
    assert seen == ["checked"]
    assert run_holon_flow.run_flow(intent, tmp_path, "claude-agent", "m", from_stage="review") == 0


def test_cf_0137_maintainer_only_unchecked_acceptance_is_refused_unless_authorised(
    tmp_path: Path, fake_gh: Callable[..., None], monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    root = tmp_path / "harness"
    root.mkdir(parents=True)
    fake_issue_bodies(
        monkeypatch,
        {
            ISSUE_637: (
                "# Budgets\n\n## Acceptance Criteria\n\n"
                "- [x] scripts/check_module_budgets.py fails on missing path.\n"
                "- [ ] Prune stale overrides from `holon-config/hygiene/module_budgets.json`.\n"
                "- [ ] Document the budget pruning rule in the README.\n"
            )
        },
    )
    (root / "todo").mkdir()
    (root / "todo" / "intent-coverage-holon-agentic-coder-637.json").write_text(
        json.dumps(
            {
                "full_suite": {"base_sha": "0123abcd", "exit_code": 0, "passed": 10, "failed": 0},
                "excluded": {
                    "Prune stale overrides from `holon-config/hygiene/module_budgets.json`.": {
                        "reason": "out of scope: waiting"
                    }
                },
            }
        )
    )
    monkeypatch.setattr(launch_readiness, "HARNESS_ROOT", root)
    monkeypatch.setattr(launch_readiness_checks, "HARNESS_ROOT", root)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    intent_path = tmp_path / "intent.json"
    intent_data: dict[str, Any] = {
        "slug": "budgets",
        "goal": "Update checks.",
        "scope": ["src/a.py"],
        "acceptance_criteria": ["Document the budget pruning rule in the README."],
    }
    intent_path.write_text(json.dumps(intent_data))
    (root / "todo" / "prototype-budgets.patch").write_text(
        "diff --git a/src/a.py b/src/a.py\nnew file mode 100644\n--- /dev/null\n+++ b/src/a.py\n@@ -0,0 +1 @@\n+x = 1\n"
    )
    args = ["--repo", str(main.parent), "--intent", str(intent_path), "--issue", ISSUE_637, "--base", "HEAD"]
    assert launch_readiness.main(args) == 1
    assert "Refused (maintainer-only acceptance)" in capsys.readouterr().out

    intent_data["module_budget_change"] = "Maintainer, 2026-12-05: prune dashboard.py"
    intent_path.write_text(json.dumps(intent_data))
    assert launch_readiness.main(args) == 0


def test_cf_0134_from_stage_plan_prints_newest_complete_plan_and_requires_confirm_or_retire(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    git(main, "checkout", "-q", "-b", "I-100-demo/P-200-OLD/_")
    commit_file(main, "plans/I-100-demo/P-200-OLD.md", "## Touch Set\n- `src/a.py`\n")
    git(main, "checkout", "-q", "main")
    git(main, "checkout", "-q", "-b", "I-100-demo/P-300-NEW/_")
    commit_file(main, "plans/I-100-demo/P-300-NEW.md", "## Touch Set\n- `src/a.py`\n")
    git(main, "checkout", "-q", "main")

    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py"]}))
    base_args = ["--repo", str(main.parent), "--intent", str(intent_file), "--from-stage", "plan"]

    assert launch_readiness.main(base_args) == 1
    out = capsys.readouterr().out
    assert "I-100-demo/P-300-NEW/_" in out and "Refused (plan-branch-pick)" in out

    assert launch_readiness.main([*base_args, "--confirm-adopt-plan"]) == 0
    assert launch_readiness.main([*base_args, "--retire-plan", "I-100-demo/P-300-NEW/_"]) == 1
    assert "I-100-demo/P-200-OLD/_" in capsys.readouterr().out

    git(main, "remote", "remove", "origin")
    messages = resume_retire.retire_plan_branches(main, "demo", ["I-100-demo/P-300-NEW/_"])
    assert any("refs/backup/demo/P-300-NEW" in m for m in messages)


def test_cf_0135_from_stage_plan_refuses_when_intent_json_scope_diverges_from_i_branch(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    main = make_repo(tmp_path / "apps" / "target" / "main")
    git(main, "checkout", "-q", "-b", "I-100-demo/_")
    commit_file(
        main,
        "holon-knowledge/ledger/intents.jsonl",
        json.dumps({"branch": "I-100-demo/_", "slug": "demo", "scope": ["src/a.py", "tests/test_b.py"]}) + "\n",
    )
    git(main, "checkout", "-q", "main")

    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py"]}))
    args = ["--repo", str(main.parent), "--intent", str(intent_file), "--from-stage", "plan"]
    assert launch_readiness.main(args) == 1
    out = capsys.readouterr().out
    assert "Refused (intent-scope-freshness)" in out and "never re-cut" in out and "tests/test_b.py" in out

    intent_file.write_text(json.dumps({"slug": "demo", "goal": "g", "scope": ["src/a.py", "tests/test_b.py"]}))
    assert launch_readiness.main(args) == 0


def test_cf_0139_prettier_check_reads_pinned_version_and_runs_after_stage_2_and_3(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    worktree = make_repo(tmp_path / "apps" / "target" / "flow-demo")
    commit_file(
        worktree,
        ".github/workflows/test-hygiene.yml",
        "steps:\n  - run: npx --yes prettier@3.8.4 --check '**/*.md'\n",
    )
    git(worktree, "update-ref", "refs/remotes/origin/main", "HEAD")
    commit_file(worktree, "plans/I-1-demo/P-2.md", "# Plan\n")

    seen_cmds: list[list[str]] = []

    def fake_run(cmd: list[str], **_kw: object) -> subprocess.CompletedProcess[str]:
        seen_cmds.append(cmd)
        if cmd[1:] == ["--version"]:
            return subprocess.CompletedProcess(cmd, 0, "3.8.4\n", "")
        return subprocess.CompletedProcess(cmd, 1, "", "plans/I-1-demo/P-2.md\n")

    monkeypatch.setattr(launch_readiness_resume.shutil, "which", lambda _name: "/usr/local/bin/prettier")
    err = launch_readiness_resume.prettier_check_refusal(worktree, run=fake_run)
    assert err is not None and "prettier@3.8.4" in err and "plans/I-1-demo/P-2.md" in err
    assert seen_cmds[-1] == [
        "/usr/local/bin/prettier",
        "--no-config",
        "--no-editorconfig",
        "--check",
        "plans/I-1-demo/P-2.md",
    ]

    checked: list[tuple[str, str]] = []
    tracker = run_holon_flow.engine_stage_tracker(
        run_holon_flow.StepLog(), lambda stage, status: checked.append((stage, status))
    )
    tracker("[2026-12-05T14:00:00Z] <-- [Flow Engine] Exited stage: PLAN (status=success)\n")
    tracker("[2026-12-05T14:10:00Z] <-- [Flow Engine] Exited stage: EXECUTE (status=success)\n")
    assert checked == [("plan", "success"), ("execute", "success")]


def test_cf_0136_cf_0138_cf_0141_and_stale_base_advisories(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = tmp_path / "harness"
    (root / "todo").mkdir(parents=True)
    main = make_repo(tmp_path / "apps" / "target" / "main")
    old_sha = commit_file(main, "src/pkg/__init__.py", "")
    commit_file(main, "tests/test_init_no_logic.py", "Path('src').rglob('__init__.py')\n")
    commit_file(
        main,
        "tests/conftest.py",
        "_FEATURE_WORKTREE_CWD_TESTS = frozenset({('flow/test_pipeline.py', 'TestFlowCLI')})\n",
    )
    new_sha = commit_file(main, "README.md", "updated\n")
    assert old_sha != new_sha
    git(main, "update-ref", "refs/remotes/origin/main", new_sha)
    (root / "todo" / "intent-coverage-holon-agentic-coder-754.json").write_text(
        json.dumps({"full_suite": {"base_sha": old_sha[:8], "exit_code": 0, "passed": 10, "failed": 0}})
    )

    intent = {
        "slug": "adv",
        "goal": "Add a new public function in flow/stage.py and run git fetch on origin.",
        "scope": ["src/pkg/__init__.py", "apps/sandbox-executor/src/sandbox_executor/flow/stage.py"],
    }
    advisories = launch_readiness_checks.launch_advisories(intent, main, issue="holon-agentic-coder#754", root=root)
    joined = "\n".join(advisories)
    assert "Advisory (file-shape-tests)" in joined and "tests/test_init_no_logic.py" in joined
    assert "Advisory (lazy-exports)" in joined and "flow_export_map --write" in joined
    assert "Advisory (feature-worktree-cwd-tests)" in joined and "flow/test_pipeline.py::TestFlowCLI" in joined
    assert "Advisory (stale-full-suite-base)" in joined and old_sha[:8] in joined


def test_0628_parked_worktree_touch_set_without_queue_or_branch_prints_oldest_chain_head(
    tmp_path: Path, fake_gh: Callable[..., None], capsys: pytest.CaptureFixture[str]
) -> None:
    fake_gh(prs=[{"number": 400, "headRefName": "I-99-done/P-1/_", "state": "MERGED"}])
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")

    older = make_repo(apps / "flow-older-head")
    (older / "plans" / "I-100-older-head").mkdir(parents=True)
    (older / "plans" / "I-100-older-head" / "P-200-CLA.md").write_text(
        "# Plan\n\n## Touch Set\n\n- `src/flow/plan.py`\n"
    )
    (older / ".holon" / "flow").mkdir(parents=True)
    (older / ".holon" / "flow" / "checkpoint-older-head.json").write_text(
        json.dumps(
            {
                "intent_slug": "older-head",
                "status": "parked",
                "admission": {
                    "state": "blocked",
                    "blocked_since": "2026-11-26T21:23:42Z",
                    "blocked_by": [{"kind": "pull_request", "number": 400}],
                },
            }
        )
    )

    newer = make_repo(apps / "flow-newer-child")
    (newer / ".holon" / "flow").mkdir(parents=True)
    (newer / ".holon" / "flow" / "checkpoint-newer-child.json").write_text(
        json.dumps(
            {
                "intent_slug": "newer-child",
                "status": "parked",
                "admission": {
                    "state": "blocked",
                    "blocked_since": "2026-11-27T07:00:00Z",
                    "blocked_by": [{"kind": "local_flow", "slug": "older-head"}],
                },
                "context": {"intent_data": {"slug": "newer-child", "scope": ["src/flow/other.py"]}},
            }
        )
    )

    refusal = launch_readiness.launch_refusal(main, {"slug": "new-flow", "scope": ["src/flow/plan.py"]})
    assert refusal is not None
    assert "src/flow/plan.py: flow older-head" in refusal
    assert "Oldest unblocked chain head: flow older-head (blocked_since 2026-11-26T21:23:42Z" in refusal

    intent_file = tmp_path / "intent.json"
    intent_file.write_text(json.dumps({"slug": "new-flow", "goal": "g", "scope": ["src/flow/plan.py"]}))
    assert launch_readiness.main(["--repo", str(apps), "--intent", str(intent_file)]) == 1
    out = capsys.readouterr().out
    assert "flow older-head" in out and "Oldest unblocked chain head: flow older-head" in out


def test_empty_worktree_ignores_merged_plans_from_other_slugs(tmp_path: Path, fake_gh: Callable[..., None]) -> None:
    fake_gh()
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")
    empty = make_repo(apps / "flow-new-empty")
    other_plan = empty / "plans" / "I-999-merged-other" / "P-999-CLA.md"
    other_plan.parent.mkdir(parents=True)
    other_plan.write_text("# Plan\n\n## Touch Set\n\n- `src/flow/cards.py`\n")

    assert launch_readiness.launch_refusal(main, {"slug": "candidate", "scope": ["src/flow/cards.py"]}) is None


def test_checkpoint_with_empty_touch_set_plan_does_not_fall_through_to_other_slug_plans(
    tmp_path: Path, fake_gh: Callable[..., None]
) -> None:
    fake_gh()
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")
    deferred = make_repo(apps / "flow-deferred")
    git(deferred, "checkout", "-q", "-b", "I-100-deferred/P-200-PIA/_")
    commit_file(deferred, "plans/I-100-deferred/P-200-PIA.md", "# Plan\n\n## Touch Set\n\n- none\n")
    git(deferred, "checkout", "-q", "main")
    other_plan = deferred / "plans" / "I-999-merged-other" / "P-999-CLA.md"
    other_plan.parent.mkdir(parents=True)
    other_plan.write_text("# Plan\n\n## Touch Set\n\n- `src/flow/cards.py`\n")
    (deferred / ".holon" / "flow").mkdir(parents=True)
    (deferred / ".holon" / "flow" / "checkpoint-deferred.json").write_text(
        json.dumps(
            {
                "intent_slug": "deferred",
                "context": {
                    "plan_branch": "I-100-deferred/P-200-PIA/_",
                    "intent_data": {"slug": "deferred", "scope": ["src/flow/resume.py"]},
                },
            }
        )
    )

    assert launch_readiness.launch_refusal(main, {"slug": "candidate", "scope": ["src/flow/cards.py"]}) is None
    refusal = launch_readiness.launch_refusal(main, {"slug": "candidate", "scope": ["src/flow/resume.py"]})
    assert refusal is not None and "flow deferred (parked checkpoint)" in refusal


def test_worktree_own_slug_disk_plan_still_blocks_overlap(tmp_path: Path, fake_gh: Callable[..., None]) -> None:
    fake_gh()
    apps = tmp_path / "apps" / "target"
    main = make_repo(apps / "main")
    own = make_repo(apps / "flow-own-slug")
    other_plan = own / "plans" / "I-999-merged-other" / "P-999-CLA.md"
    other_plan.parent.mkdir(parents=True)
    other_plan.write_text("# Plan\n\n## Touch Set\n\n- `src/other.py`\n")
    own_plan = own / "plans" / "I-100-own-slug" / "P-200-CLA.md"
    own_plan.parent.mkdir(parents=True)
    own_plan.write_text("# Plan\n\n## Touch Set\n\n- `src/own.py`\n")

    refusal = launch_readiness.launch_refusal(main, {"slug": "candidate", "scope": ["src/own.py"]})
    assert refusal is not None and "flow own-slug (disk plan touch set)" in refusal
    assert launch_readiness.launch_refusal(main, {"slug": "candidate", "scope": ["src/other.py"]}) is None
