import json
import subprocess
from pathlib import Path
from typing import Any, Never

import beans_to_issues_parse as parse
import beans_to_project as proj
import beans_to_project_plan as pplan
import pytest

BEANS = Path(__file__).resolve().parent.parent / ".beans"


def _write_bean(
    d: Path,
    bid: str,
    *,
    title: str,
    status: str = "todo",
    priority: str = "normal",
    typ: str = "task",
    tags: list[str] | None = None,
    blocked_by: list[str] | None = None,
    parent: str | None = None,
    body: str = "Body.",
) -> str:
    tag_lines = "".join(f"  - {t}\n" for t in (tags or []))
    blocked_lines = "blocked_by:\n" + "".join(f"  - {parse.ID_PREFIX}{b}\n" for b in blocked_by) if blocked_by else ""
    parent_line = f"parent: {parse.ID_PREFIX}{parent}\n" if parent else ""
    content = (
        f"---\n# {parse.ID_PREFIX}{bid}\n"
        f"title: {title}\nstatus: {status}\ntype: {typ}\npriority: {priority}\n"
        f"tags:\n{tag_lines}{blocked_lines}{parent_line}"
        "created_at: 2026-01-01T00:00:00Z\nupdated_at: 2026-01-01T00:00:00Z\n---\n\n"
        f"{body}\n"
    )
    (d / f"{parse.ID_PREFIX}{bid}--item-{bid}.md").write_text(content, encoding="utf-8")
    return bid


def test_real_corpus_plans_all_beans_across_three_repos_without_leaks() -> None:
    beans = parse.load_beans(BEANS)
    plan = pplan.build_project_plan(beans)
    assert plan["total"] == len(beans)
    assert plan["open_count"] + plan["closed_count"] == len(beans)
    assert plan["unmapped"] == []
    repos = {iss["repo_short"] for iss in plan["issues"].values()}
    assert repos == set(pplan.TARGET_REPOS)
    for bid, iss in plan["issues"].items():
        assert not parse.PLACEHOLDER_RE.search(iss["title"]), bid
        assert parse.ID_PREFIX not in iss["title"] and parse.ID_PREFIX not in iss["body"], bid
        assert f"bean {bid}" not in iss["title"].lower()
        if iss["repo_short"] != pplan.HARNESS_REPO:
            for marker in (".beans/", "todo/", ".agents/"):
                assert marker not in iss["title"] and marker not in iss["body"], (bid, marker)


def test_bean_number_stripping_preserves_cf_and_octal_modes() -> None:
    known = {"0123", "0124", "0125", "0600"}
    title = parse.Counter()
    cleaned_title = pplan.sanitize_title(
        "Fix Bean 0123 and beans 0123-0125 (0124) after CF-0123",
        known,
        "0125",
        title,
    )
    assert "0123" not in cleaned_title.replace("CF-0123", "")
    assert "0124" not in cleaned_title
    assert "CF-0123" in cleaned_title
    assert "{{" not in cleaned_title

    body_stats = parse.Counter()
    cleaned_body = pplan.sanitize_body(
        "See Bean `0123`, (#0124), " + parse.ID_PREFIX + "0125, CF-0123, `0600` permissions, and `0600`.",
        known,
        "0125",
        body_stats,
    )
    assert "{{issue:0123}}" in cleaned_body
    assert "{{issue:0124}}" in cleaned_body
    assert "this issue" in cleaned_body
    assert "CF-0123" in cleaned_body
    assert "`0600` permissions" in cleaned_body
    assert "{{issue:0600}}" in cleaned_body
    assert "`{{issue:" not in cleaned_body


def test_three_repo_routing_and_project_status_priority_mapping(tmp_path: Path) -> None:
    d = tmp_path / "beans"
    d.mkdir()
    _write_bean(d, "0001", title="Draft item", status="draft", priority="critical", tags=["holon-agentic-coder"])
    _write_bean(d, "0002", title="Done item", status="completed", priority="high", tags=["holon-coherence"])
    _write_bean(d, "0003", title="Scrapped item", status="scrapped", priority="low", tags=["harness"])
    _write_bean(
        d,
        "0004",
        title="Blocked todo",
        status="todo",
        priority="normal",
        tags=["holon-agentic-coder"],
        blocked_by=["0001"],
    )
    _write_bean(
        d,
        "0005",
        title="Ready todo",
        status="todo",
        priority="medium",
        tags=["holon-agentic-coder"],
        blocked_by=["0002"],
    )
    _write_bean(d, "0006", title="Active", status="in-progress", priority="high", tags=["dev-env"])
    _write_bean(d, "0007", title="In review", status="in-progress", priority="high", tags=["holon-coherence"])

    plan = pplan.build_project_plan(parse.load_beans(d), in_review_ids={"0007"})
    iss = plan["issues"]
    assert iss["0001"]["repo_short"] == "holon-agentic-coder"
    assert iss["0002"]["repo_short"] == "holon-coherence"
    assert iss["0003"]["repo_short"] == "holon-agentic-coder-ref-metadata"
    assert iss["0006"]["repo_short"] == "holon-agentic-coder-ref-metadata"
    assert iss["0001"]["project_status"] == "Backlog"
    assert iss["0001"]["status_option_id"] == pplan.STATUS_OPTIONS["Backlog"]
    assert iss["0001"]["priority_option_id"] == pplan.PRIORITY_OPTIONS["P0"]
    assert iss["0002"]["project_status"] == "Done" and iss["0002"]["close_reason"] == "completed"
    assert iss["0003"]["project_status"] == "Done" and iss["0003"]["close_reason"] == "not planned"
    assert iss["0004"]["project_status"] == "Blocked"
    assert iss["0005"]["project_status"] == "Ready"
    assert iss["0006"]["project_status"] == "In progress"
    assert iss["0007"]["project_status"] == "In review"
    assert iss["0005"]["priority"] == "P2"
    for item in iss.values():
        assert all(not lab.startswith("status:") for lab in item["labels"])


class FakeGhProject:
    def __init__(self, *, fail_rate_limits: int = 0) -> None:
        self.calls: list[tuple[list[str], str | None]] = []
        self.counters: dict[str, int] = {}
        self.issues_body: dict[tuple[str, int], str] = {}
        self.existing_labels: dict[str, set[str]] = {}
        self.fail_rate_limits = fail_rate_limits

    def __call__(
        self, cmd: list[str], capture_output: bool, text: bool, input: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        self.calls.append((cmd, input))
        if self.fail_rate_limits > 0 and cmd[1] == "api":
            self.fail_rate_limits -= 1
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 403 secondary rate limit exceeded")
        out = self._dispatch(cmd, input)
        return subprocess.CompletedProcess(cmd, 0, stdout=out, stderr="")

    def _dispatch(self, cmd: list[str], stdin: str | None) -> str:
        if cmd[1:3] == ["label", "list"]:
            repo = cmd[cmd.index("--repo") + 1].split("/")[1]
            return json.dumps([{"name": n} for n in sorted(self.existing_labels.get(repo, set()))])
        if cmd[1:3] == ["label", "create"]:
            repo = cmd[cmd.index("--repo") + 1].split("/")[1]
            self.existing_labels.setdefault(repo, set()).add(cmd[3])
            return ""
        if cmd[1:3] == ["pr", "list"]:
            return "[]"
        if cmd[1] == "api":
            return self._dispatch_api(cmd, stdin)
        if cmd[1:3] == ["issue", "edit"]:
            repo = cmd[cmd.index("--repo") + 1].split("/")[1]
            self.issues_body[(repo, int(cmd[3]))] = stdin or ""
            return ""
        return ""

    def _dispatch_api(self, cmd: list[str], stdin: str | None) -> str:
        if cmd[2] == "graphql":
            query = next(a for a in cmd if a.startswith("query="))
            if "addProjectV2ItemById" in query:
                return json.dumps({"data": {"addProjectV2ItemById": {"item": {"id": "PVTI_1"}}}})
            return json.dumps({"data": {"s": {"projectV2Item": {"id": "PVTI_1"}}}})
        endpoint = next(a for a in cmd[2:] if a.startswith("repos/"))
        if endpoint.endswith("/issues") and "POST" in cmd:
            repo = endpoint.split("/")[1]
            n = self.counters.get(repo, 0) + 1
            self.counters[repo] = n
            db_id = 1000 + sum(self.counters.values())
            payload = json.loads(stdin or "{}")
            self.issues_body[(repo, n)] = payload.get("body", "")
            return json.dumps({"number": n, "id": db_id, "node_id": f"I_{repo}_{n}"})
        return ""


def test_open_then_all_phases_link_cross_repo_and_resume_idempotently(tmp_path: Path) -> None:
    d = tmp_path / "beans"
    d.mkdir()
    _write_bean(
        d,
        "0010",
        title="Open HAC item",
        status="todo",
        tags=["holon-agentic-coder"],
        blocked_by=["0011"],
        parent="0012",
        body="Wait on Bean 0011 and Bean 0012.",
    )
    _write_bean(d, "0011", title="Closed coherence item", status="completed", tags=["holon-coherence"])
    _write_bean(d, "0012", title="Open harness parent", status="in-progress", tags=["harness"])
    plan = pplan.build_project_plan(parse.load_beans(d))
    map_path = tmp_path / "map.json"
    gh = FakeGhProject()
    sleeps: list[float] = []

    proj.apply_project_import(plan, map_path, phase="open", pace_seconds=1.5, runner=gh, sleep=sleeps.append)
    mapping = proj.load_mapping(map_path)
    assert set(mapping) == {"0010", "0012"}
    assert mapping["0010"]["linked"] is False
    assert mapping["0012"]["linked"] is True
    assert sleeps == [1.5, 1.5]
    assert len(
        [c for c in gh.calls if c[0][1] == "api" and c[0][-1].endswith("/issues") or "/issues" in " ".join(c[0])]
    )

    proj.apply_project_import(plan, map_path, phase="all", pace_seconds=1.5, runner=gh, sleep=sleeps.append)
    mapping = proj.load_mapping(map_path)
    assert set(mapping) == {"0010", "0011", "0012"}
    assert mapping["0011"]["closed"] is True
    assert mapping["0010"]["linked"] is True
    assert "blocked_by:0011" in mapping["0010"]["deps"]
    assert "sub_issues:0010" in mapping["0012"]["deps"]
    body_0010 = gh.issues_body[("holon-agentic-coder", mapping["0010"]["issue"])]
    assert f"{parse.ORG}/holon-coherence#{mapping['0011']['issue']}" in body_0010
    assert f"{parse.ORG}/holon-agentic-coder-ref-metadata#{mapping['0012']['issue']}" in body_0010

    gh2 = FakeGhProject()
    proj.apply_project_import(plan, map_path, phase="all", pace_seconds=0.0, runner=gh2, sleep=sleeps.append)
    assert not any("POST" in c[0] for c in gh2.calls)
    assert not any(c[0][1:3] == ["issue", "edit"] for c in gh2.calls)
    assert not any(c[0][1:3] == ["issue", "close"] for c in gh2.calls)


def test_partial_checkpoint_resumes_project_item_and_fields_without_recreating(tmp_path: Path) -> None:
    d = tmp_path / "beans"
    d.mkdir()
    _write_bean(d, "0020", title="Partial item", status="completed", tags=["holon-agentic-coder"])
    plan = pplan.build_project_plan(parse.load_beans(d))
    map_path = tmp_path / "map.json"
    proj.save_mapping(
        map_path,
        {
            "0020": {
                "repo": "holon-agentic-coder",
                "issue": 7,
                "db_id": 777,
                "node_id": "I_partial_7",
                "project_item_id": None,
                "fields_set": False,
                "closed": False,
                "linked": True,
                "deps": [],
            }
        },
    )
    gh = FakeGhProject()
    mapping = proj.apply_project_import(plan, map_path, phase="all", pace_seconds=0.0, runner=gh, sleep=lambda _: None)
    assert mapping["0020"]["issue"] == 7
    assert mapping["0020"]["project_item_id"] == "PVTI_1"
    assert mapping["0020"]["fields_set"] is True
    assert mapping["0020"]["closed"] is True
    assert not any(
        c[0][1:3] == ["api", "-X"] and "repos/Holon-Agentic-Coder/holon-agentic-coder/issues" in c[0] for c in gh.calls
    )


def test_gh_retry_handles_secondary_rate_limit_backoff_and_exhaustion() -> None:
    attempts = 0
    sleeps: list[float] = []

    def flaky(
        cmd: list[str], capture_output: bool, text: bool, input: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="You have exceeded a secondary rate limit")
        if attempts == 2:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 429 Retry-After: 75")
        if attempts == 3:
            return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 403 rate limit")
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    assert proj.gh_retry("api", "user", runner=flaky, sleep=sleeps.append, base_backoff=30.0, max_retries=6) == "ok"
    assert sleeps == [30.0, 75.0, 120.0]

    def always_limited(
        cmd: list[str], capture_output: bool, text: bool, input: str | None = None
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 429 secondary rate limit")

    sleeps2: list[float] = []
    with pytest.raises(RuntimeError, match="secondary rate limit"):
        proj.gh_retry("api", "user", runner=always_limited, sleep=sleeps2.append, base_backoff=30.0, max_retries=2)
    assert sleeps2 == [30.0, 60.0]


def test_dry_run_writes_summary_without_calling_gh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def boom(*a: Any, **k: Any) -> Never:
        raise AssertionError("dry run must not call gh")

    monkeypatch.setattr(proj.subprocess, "run", boom)
    out = tmp_path / "out"
    code = proj.main(["--out", str(out), "--map", str(tmp_path / "map.json")])
    assert code == 0
    summary = json.loads((out / "summary.json").read_text(encoding="utf-8"))
    assert summary["total"] == summary["open_count"] + summary["closed_count"]
    assert not (tmp_path / "map.json").exists()
